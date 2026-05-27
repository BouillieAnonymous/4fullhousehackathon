"""ActionEVEngine: computes ChipEV for each candidate action.

5.0 principle: ChipEV is the foundation — every action is first evaluated
for its expected chip return. Risk adjustment happens AFTER EV computation,
not instead of it.

EV formulas (all relative to current decision point):
  EV(fold) = 0
  EV(check) = equity * pot  (simplified showdown model)
  EV(call) = equity * pot - (1 - equity) * call_cost
  EV(bet) = fold_pct * pot + (1 - fold_pct) * EV_when_called
"""

import math
from typing import List, Optional

from core.actions import ActionEvaluation, CandidateAction
from models.equity import EquityModel


class ActionEVEngine:
    """Computes ChipEV for each candidate action.

    The model is deliberately conservative where data is missing:
    - fold_probability is only adjusted with reliable evidence
    - reraise risk is preserved in large bluff calculations
    - postflop fold equity is NOT inflated by missing data
    """

    def __init__(self, equity_model: EquityModel):
        self.equity_model = equity_model

    def evaluate(self, ctx, candidates: List[CandidateAction], equity: float,
                 villain_range, signals: dict, hero_features=None) -> List[ActionEvaluation]:
        """Compute ChipEV for all candidates. Returns ranked list."""
        results = []
        for cand in candidates:
            ev = self._compute_ev(ctx, cand, equity, villain_range, signals, hero_features)
            results.append(ev)
        results.sort(key=lambda x: x.risk_adjusted_ev if x.risk_adjusted_ev != 0 else x.chip_ev, reverse=True)
        return results

    def _compute_ev(self, ctx, cand: CandidateAction, equity: float,
                    villain_range, signals: dict, hero_features=None) -> ActionEvaluation:
        action_type = cand.action_type
        amount = cand.amount
        fold_prob = self._estimate_fold_probability(ctx, action_type, amount, signals, hero_features)

        if action_type == "fold":
            chip_ev = 0.0
        elif action_type == "check":
            chip_ev = equity * ctx.pot  # simplified: showdown value of free card
        elif action_type == "call":
            # P1-4 Fix: incremental EV at decision point.
            # pot already contains opponent's bet. We risk 'cost' to win 'pot'.
            # EV = equity * pot - (1-equity) * cost
            cost = ctx.effective_owed
            chip_ev = equity * ctx.pot - (1.0 - equity) * cost
        elif action_type == "raise":
            chip_ev = self._ev_bet_or_raise(ctx, amount, equity, fold_prob, signals)
        elif action_type == "all_in":
            chip_ev = self._ev_bet_or_raise(ctx, ctx.stack, equity, fold_prob, signals)
        else:
            chip_ev = 0.0

        return ActionEvaluation(
            action_type=action_type,
            amount=amount,
            equity=equity,
            fold_probability=fold_prob,
            chip_ev=chip_ev,
        )

    def _ev_bet_or_raise(self, ctx, bet_amount: int, equity: float,
                          fold_prob: float, signals: dict) -> float:
        """EV of a bet or raise action (incremental at decision point).

        EV(bet) = fold_pct * pot + call_pct * EV_when_called
        EV_when_called = equity * pot - (1-equity) * bet_cost
        """
        actual_bet = min(bet_amount, ctx.stack)
        call_prob = 1.0 - fold_prob

        # When called: we risk actual_bet additional to win pot
        ev_when_called = equity * ctx.pot - (1.0 - equity) * actual_bet

        # Risk of being reraised (conservative: reduce EV for large bets)
        reraise_penalty = 0.0
        if ctx.street in ("flop", "turn") and actual_bet > ctx.pot * 0.5:
            reraise_penalty = 0.05 * actual_bet

        return fold_prob * ctx.pot + call_prob * ev_when_called - reraise_penalty

    def _estimate_fold_probability(self, ctx, action_type: str, amount: int,
                                    signals: dict, hero_features=None) -> float:
        """Estimate how often opponent folds to this action.

        Conservative defaults. Fold equity estimates only deviate from
        baseline when reliable evidence exists.

        Blocker-aware: if hero holds key blockers (e.g., As on 3-spade board),
        opponent is less likely to have the nut flush → fold equity increases.
        """
        if action_type in ("fold", "check", "call"):
            return 0.0

        if action_type == "all_in":
            base = 0.40 if ctx.street == "flop" else 0.30 if ctx.street == "turn" else 0.20
        elif action_type == "raise":
            if ctx.owed > 0:
                multiplier = min(3.0, amount / max(1, ctx.current_bet))
                base = 0.25 + 0.05 * multiplier
            else:
                pot_pct = amount / max(1, ctx.pot)
                if pot_pct < 0.4:
                    base = 0.20
                elif pot_pct < 0.7:
                    base = 0.30
                else:
                    base = 0.38
        else:
            base = 0.25

        # Adjust by street
        if ctx.street == "turn":
            base *= 0.85
        elif ctx.street == "river":
            base *= 0.70

        # Adjust by board texture (wet boards = harder to fold)
        wetness = ctx.board_texture.get("wetness", 0)
        base -= 0.03 * wetness

        # Blocker-aware: tiered blocker effects on fold equity
        if hero_features is not None and ctx.street in ("turn", "river"):
            blockers = getattr(hero_features, 'blocker_features', []) or []
            is_monotone = ctx.board_texture.get("monotone", False)
            # nut_flush_blocker (Ace of flush suit): strongest effect
            if "nut_flush_blocker" in blockers and is_monotone:
                base += 0.10
            elif "high_flush_blocker" in blockers and is_monotone:
                base += 0.06
            elif "nut_flush_blocker" in blockers and wetness >= 2:
                base += 0.06
            elif "high_flush_blocker" in blockers and wetness >= 2:
                base += 0.04
            # weak_flush_blocker: no fold equity adjustment
            if "straight_blocker" in blockers and ctx.board_texture.get("connected", False):
                base += 0.05

        # Adjust by opponent signals (high confidence only)
        if signals.get("hands", 0) >= 6:
            pfr = signals.get("pfr", 0.20)
            if pfr > 0.40:
                base *= 0.80
            elif pfr < 0.12:
                base *= 1.30

        # Multiway: much lower fold equity
        if ctx.active_opponents > 1:
            base *= 0.30 ** (ctx.active_opponents - 1)

        return max(0.03, min(0.65, base))
