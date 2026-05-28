"""DecisionTracer: optional diagnostic logging for decision traceability.

5.0 principle: every large action should be explainable in terms of:
  - What range do we think the opponent has?
  - Where does the ChipEV come from?
  - Why does the situation allow this risk?
  - If blocked, which risk factor exceeded budget?

This module provides structured trace output for debugging and
evaluation without affecting the decision pipeline.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class DecisionSnapshot:
    """Features and predicted fold probability for a raise/all_in decision.

    Captured at decision time, with outcome resolved after the hand completes.
    """
    hand_id: str = ""
    street: str = ""
    action_type: str = ""
    # Features (fold probability inputs)
    amount: int = 0
    pot: int = 0
    owed: int = 0
    stack: int = 0
    active_opponents: int = 1
    scenario: str = ""
    wetness: int = 0
    monotone: bool = False
    connected: bool = False
    blockers: List[str] = field(default_factory=list)
    opponent_vpip: float = 0.30
    opponent_pfr: float = 0.20
    opponent_hands: int = 0
    opponent_fold_to_3bet: float = 0.60
    is_limp_pot: bool = False
    is_facing_bet: bool = False
    # Prediction
    predicted_fold_prob: float = 0.0
    # Outcome (filled after hand completes)
    opponent_folded: Optional[bool] = None

    def feature_dict(self) -> dict:
        """Return features as a JSON-serializable dict for export."""
        return {
            "hand_id": self.hand_id,
            "street": self.street,
            "action_type": self.action_type,
            "amount": self.amount,
            "pot": self.pot,
            "owed": self.owed,
            "stack": self.stack,
            "active_opponents": self.active_opponents,
            "scenario": self.scenario,
            "wetness": self.wetness,
            "monotone": self.monotone,
            "connected": self.connected,
            "blockers": self.blockers,
            "opponent_vpip": self.opponent_vpip,
            "opponent_pfr": self.opponent_pfr,
            "opponent_hands": self.opponent_hands,
            "opponent_fold_to_3bet": self.opponent_fold_to_3bet,
            "is_limp_pot": self.is_limp_pot,
            "is_facing_bet": self.is_facing_bet,
            "predicted_fold_prob": self.predicted_fold_prob,
            "opponent_folded": self.opponent_folded,
        }


class DecisionTracer:
    """Records structured decision traces for diagnostics.

    Traces are retained in memory for post-match analysis. The tracer is a
    no-op by default and deliberately exposes no file-write path so bundled
    submissions comply with the official sandbox restrictions.
    """

    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        self.traces: List[dict] = []
        self.hand_count = 0
        self.snapshots: List[DecisionSnapshot] = []
        self._pending: List[DecisionSnapshot] = []
        self._last_hand_id: str = ""

    def record_decision_snapshot(self, ctx, ev, opponent_signals: dict,
                                  hero_features) -> Optional[DecisionSnapshot]:
        """Capture features and predicted fold probability for a raise/all_in action.

        Called immediately after EV evaluation for each raise/all_in candidate
        that is being seriously considered (top 3 by chip_ev).
        """
        if ev.action_type not in ("raise", "all_in"):
            return None

        blockers = getattr(hero_features, 'blocker_features', []) if hero_features else []
        snap = DecisionSnapshot(
            hand_id=ctx.state.get("hand_id", ""),
            street=ctx.street,
            action_type=ev.action_type,
            amount=ev.amount,
            pot=ctx.pot,
            owed=ctx.owed,
            stack=ctx.stack,
            active_opponents=ctx.active_opponents,
            scenario=ctx.scenario,
            wetness=ctx.board_texture.get("wetness", 0),
            monotone=ctx.board_texture.get("monotone", False),
            connected=ctx.board_texture.get("connected", False),
            blockers=list(blockers),
            opponent_vpip=round(opponent_signals.get("vpip", 0.30), 4),
            opponent_pfr=round(opponent_signals.get("pfr", 0.20), 4),
            opponent_hands=opponent_signals.get("hands", 0),
            opponent_fold_to_3bet=round(opponent_signals.get("fold_to_3bet", 0.60), 4),
            is_limp_pot=getattr(ctx, 'last_aggressor_seat', None) is None,
            is_facing_bet=ctx.owed > 0,
            predicted_fold_prob=round(ev.fold_probability, 4),
        )
        self._pending.append(snap)
        return snap

    def resolve_hand_outcomes(self, ctx):
        """After a hand completes, resolve which opponent folds happened.

        Uses match_action_log to find the previous hand's actions, since
        ctx.action_log has already been reset for the new hand.

        We determine opponent_folded=True if within the same hand, after
        hero's raise/all_in, the next non-hero action was a fold (not a
        re-raise or call followed by later action).
        """
        if not self._pending:
            return

        hero_seat = ctx.hero_seat
        action_log = ctx.match_action_log

        # Get the hand IDs we need to resolve
        pending_hand_ids = {snap.hand_id for snap in self._pending}

        for snap in self._pending:
            # Find hero's action in the match log
            hero_action_idx = None
            for i, entry in enumerate(action_log):
                e_hand = entry.get("hand_num")
                e_seat = int(entry.get("seat", -1))
                e_action = entry.get("action", "")
                e_amount = entry.get("amount", 0) or 0
                # Match by hand_id (hand_num in match log)
                if e_seat == hero_seat and e_action == snap.action_type and e_amount == snap.amount:
                    # Check this is from the right hand
                    hero_action_idx = i
                    break

            if hero_action_idx is None:
                continue

            # Check subsequent actions until we see an opponent fold or
            # another action that indicates opponent didn't fold to us
            folded = False
            for j in range(hero_action_idx + 1, len(action_log)):
                entry = action_log[j]
                e_seat = int(entry.get("seat", -1))
                e_action = entry.get("action", "")
                if e_seat == hero_seat:
                    continue
                if e_action == "fold":
                    folded = True
                    break
                # If opponent re-raises/bets instead, they didn't fold to us
                if e_action in ("raise", "all_in", "bet"):
                    break

            snap.opponent_folded = folded
            self.snapshots.append(snap)

        self._pending.clear()

    def on_new_hand(self, ctx):
        """Called when a new hand is detected. Resolves previous hand outcomes."""
        if self._pending:
            self.resolve_hand_outcomes(ctx)

    def record(self, ctx, situation, opponent_signals: dict,
               hero_features, opponent_range,
               evaluations, selected):
        """Record a complete decision trace."""
        if not self.enabled:
            return

        self.hand_count += 1
        trace = {
            "hand_id": ctx.state.get("hand_id", "unknown"),
            "street": ctx.street,
            "hero_cards": ctx.cards,
            "board": ctx.board,
            "position": ctx.position,
            "scenario": ctx.scenario,
            "pot": ctx.pot,
            "stack": ctx.stack,
            "stack_bb": ctx.stack_bb,
            "spr": ctx.spr,
            "active_opponents": ctx.active_opponents,

            "situation": {
                "risk_mode": situation.risk_mode.value,
                "effective_stack_bb": situation.effective_stack_bb,
                "elimination_pressure": situation.elimination_pressure,
                "hero_chip_position": situation.hero_chip_position,
            },

            "opponent": {
                "style": self._classify_opponent(opponent_signals),
                "hands": opponent_signals.get("hands", 0),
                "vpip": opponent_signals.get("vpip", 0),
                "pfr": opponent_signals.get("pfr", 0),
                "threebet": opponent_signals.get("threebet", 0),
            },

            "hero_hand": {
                "rank": hero_features.made_hand_rank,
                "name": hero_features.made_hand_name,
                "draw_type": hero_features.draw_type,
                "showdown_hint": hero_features.showdown_strength_hint,
            },

            "range_info": {
                "combo_count": len(opponent_range) if opponent_range else 0,
            } if opponent_range else {},

            "candidates": [],
            "selected": {
                "action": selected.action_type,
                "amount": selected.amount,
                "equity": selected.equity,
                "chip_ev": selected.chip_ev,
                "risk_adjusted_ev": selected.risk_adjusted_ev,
                "reasons": selected.reasons,
            },
        }

        for ev in evaluations:
            trace["candidates"].append({
                "action": ev.action_type,
                "amount": ev.amount,
                "equity": round(ev.equity, 4),
                "chip_ev": round(ev.chip_ev, 2),
                "risk_adj_ev": round(ev.risk_adjusted_ev, 2),
                "fold_pct": round(ev.fold_probability, 3),
                "variance_pen": round(ev.variance_penalty, 2),
                "bust_pen": round(ev.bust_penalty, 2),
                "uncertainty_pen": round(ev.uncertainty_penalty, 2),
                "blocked": ev.blocked,
                "reasons": ev.reasons,
            })

        self.traces.append(trace)

    def _classify_opponent(self, signals: dict) -> str:
        hands = signals.get("hands", 0)
        if hands < 6:
            return "unknown"
        vpip = signals.get("vpip", 0.30)
        pfr = signals.get("pfr", 0.20)
        if vpip > 0.52 and pfr > 0.40:
            return "maniac"
        if vpip < 0.18 and pfr < 0.10:
            return "nit"
        if pfr >= 0.42:
            return "aggressive"
        if vpip >= 0.48 and pfr <= 0.20:
            return "station"
        return "regular"

    def summary(self) -> dict:
        """Return summary stats for all traced decisions."""
        if not self.traces:
            return {}
        actions = {}
        for t in self.traces:
            a = t.get("selected", {}).get("action", "unknown")
            actions[a] = actions.get(a, 0) + 1
        return {
            "total_decisions": len(self.traces),
            "action_distribution": actions,
        }
