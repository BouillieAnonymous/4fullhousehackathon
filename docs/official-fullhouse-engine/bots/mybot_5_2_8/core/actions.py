"""LegalActionBuilder: constructs engine-legal actions from strategic intent.

5.0 principle: this layer translates strategic decisions into valid engine
actions but does NOT make strategic choices. It ensures legality and handles
edge cases (all-in conversion, stack caps, min-raise clamping).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

# 5.2.1: Preflop mixed-frequency imports (single-line so bundler strips cleanly)
from models.range_preflop import hand_key, lookup_freq, _effective_freq
from models.range_preflop import RFI_FREQS, THREEBET_FREQS, CALL_VS_OPEN
from models.range_preflop import FOURBET_VALUE, FOURBET_BLUFF, FIVEBET_JAM
from models.range_preflop import HU_BTN_OPEN, HU_BB_3BET, HU_BB_CALL_VS_BTN, HU_BTN_4BET, HU_BB_5BET
from models.range_preflop import TIGHT_MONSTERS, PURE_MONSTERS, prefrop_rng
from core.context import _position_label


@dataclass
class ActionEvaluation:
    """Complete evaluation of a candidate action through the full pipeline."""
    action_type: str = "fold"
    amount: int = 0
    equity: float = 0.0
    fold_probability: float = 0.0
    chip_ev: float = 0.0
    strategy_adjustment: float = 0.0
    variance_penalty: float = 0.0
    bust_penalty: float = 0.0
    uncertainty_penalty: float = 0.0
    multiway_penalty: float = 0.0
    situation_adjustment: float = 0.0
    risk_adjusted_ev: float = 0.0
    blocked: bool = False
    reasons: List[str] = field(default_factory=list)

    def action_dict(self) -> dict:
        if self.action_type == "all_in":
            return {"action": "all_in"}
        if self.action_type == "raise" and self.amount > 0:
            return {"action": "raise", "amount": self.amount}
        if self.action_type == "call":
            return {"action": "call"}
        if self.action_type == "check":
            return {"action": "check"}
        return {"action": "fold"}


class Actions:
    """Legal action constructors.

    These methods guarantee the returned action is always legal for the
    given context. They handle edge cases like stack limits and min-raise
    clamping so that strategy code doesn't need to.
    """

    @staticmethod
    def passive(ctx) -> dict:
        return {"action": "check"} if ctx.can_check else {"action": "fold"}

    @staticmethod
    def call_or_passive(ctx) -> dict:
        return {"action": "call"} if ctx.owed > 0 else Actions.passive(ctx)

    @staticmethod
    def raise_to(ctx, target: int) -> dict:
        maximum = ctx.stack + ctx.bet_this_street
        if maximum <= ctx.current_bet:
            return Actions.call_or_passive(ctx)
        if maximum <= ctx.min_raise_to or target >= maximum:
            return {"action": "all_in"}
        legal_target = min(max(int(target), ctx.min_raise_to), maximum)
        if legal_target >= maximum:
            return {"action": "all_in"}
        return {"action": "raise", "amount": legal_target}

    @staticmethod
    def pot_bet(ctx, fraction: float) -> dict:
        return Actions.raise_to(ctx, ctx.current_bet + int(ctx.pot * fraction))


class LegalActionBuilder:
    """Validates and builds the final engine action from a strategic choice.

    This is the LAST step in the pipeline. It receives the selected
    ActionEvaluation and produces a legal engine action dict.
    """

    @staticmethod
    def build(evaluation: ActionEvaluation, ctx) -> dict:
        """Convert an ActionEvaluation into a legal engine action."""
        action_type = evaluation.action_type
        amount = evaluation.amount

        if action_type == "fold":
            return {"action": "fold"}

        if action_type == "check":
            if ctx.can_check:
                return {"action": "check"}
            return {"action": "fold"}

        if action_type == "call":
            if ctx.owed > 0:
                call_amount = min(ctx.owed, ctx.stack)
                if call_amount >= ctx.stack:
                    return {"action": "all_in"}
                return {"action": "call"}
            return {"action": "check"} if ctx.can_check else {"action": "fold"}

        if action_type == "raise":
            if amount <= 0:
                return Actions.call_or_passive(ctx)
            return Actions.raise_to(ctx, amount)

        if action_type == "all_in":
            return {"action": "all_in"}

        # Fallback
        return Actions.passive(ctx)


# ---------------------------------------------------------------------------
# Candidate action generation
# ---------------------------------------------------------------------------

@dataclass
class CandidateAction:
    """A single candidate action with its type and amount."""
    action_type: str   # fold, check, call, raise, all_in
    amount: int = 0    # only meaningful for raise
    label: str = ""    # human-readable label


def _call_widen_pfr_mult(signals, cfg) -> float:
    """5.2.8: Opponent-strength-aware call chart widen.

    PFR alone is not enough — a strong postflop player with high PFR
    (like Pav) opens wide to trap, not because they're weak.
    Gate: if PFR > 0.30 but fold_to_3bet < 0.50 (strong postflop),
    TIGHTEN instead of widen.
    """
    if signals is None:
        return 1.0
    hands = signals.get("hands", 0)
    if hands < cfg.style_min_hands:
        return 1.0
    pfr = signals.get("pfr", 0.20)
    fold_to_3bet = signals.get("fold_to_3bet", 0.60)

    # 5.2.8: Strong wide openers (Pav-like) — don't widen, tighten
    if pfr > 0.30 and fold_to_3bet < 0.50:
        return 0.85

    # Normal widening: PFR 0.20=1.0, PFR 0.35=1.35, PFR 0.10=0.85
    return max(0.70, min(1.50, pfr / 0.20))


class CandidateActionGenerator:
    """Generates the set of candidate actions for the current decision point.

    5.0 principle: we generate a small, meaningful set of candidates at
    each decision point rather than evaluating every possible sizing.
    """

    def __init__(self, cfg):
        self.cfg = cfg

    def generate(self, ctx, situation=None, opponent_signals=None) -> List[CandidateAction]:
        candidates = []

        # Always: fold (or check if free)
        if ctx.can_check and ctx.owed == 0:
            candidates.append(CandidateAction("check", 0, "check"))
        else:
            candidates.append(CandidateAction("fold", 0, "fold"))

        # Call if facing a bet
        # 5.2.4/5.2.7: For preflop face_open with mixed preflop, defer call
        # decision to CALL_VS_OPEN chart gating in _preflop_mixed_freq().
        # 5.2.7: widen factor is opponent-adaptive via opponent_signals.
        if ctx.owed > 0:
            skip_call = (
                ctx.street == "preflop"
                and getattr(self.cfg, 'enable_mixed_preflop', False)
                and ctx.scenario == "face_open"
            )
            if not skip_call:
                candidates.append(CandidateAction("call", 0, "call"))

        # Bet/raise candidates
        if ctx.street == "preflop":
            candidates.extend(self._preflop_raises(ctx, situation, opponent_signals))
        else:
            candidates.extend(self._postflop_raises(ctx, situation))

        return candidates

    def _preflop_raises(self, ctx, situation=None, opponent_signals=None) -> List[CandidateAction]:
        cands = []
        is_short = (situation is not None
                    and situation.risk_mode is not None
                    and situation.risk_mode.value == "short_stack")

        # 5.2.1: Mixed-frequency preflop pipeline
        if getattr(self.cfg, 'enable_mixed_preflop', False):
            return self._preflop_mixed_freq(ctx, situation, is_short, opponent_signals)

        # Legacy fixed-frequency path
        if ctx.scenario == "open":
            if is_short and ctx.stack_bb < 15:
                cands.append(CandidateAction("all_in", 0, "short_open_jam"))
            else:
                target = int(self.cfg.big_blind * self.cfg.open_size_bb)
                cands.append(CandidateAction("raise", target, "open_standard"))
        elif ctx.scenario == "face_open":
            if is_short and ctx.stack_bb < 15:
                cands.append(CandidateAction("all_in", 0, "short_rejam"))
            else:
                mult = self.cfg.threebet_size_ip if ctx.in_position else self.cfg.threebet_size_oop
                target = int(ctx.current_bet * mult)
                cands.append(CandidateAction("raise", target, "threebet"))
        elif ctx.scenario in ("face_3bet", "face_4bet_plus"):
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            cands.append(CandidateAction("raise", target, "fourbet"))
            # Fix 5.1-5: Gate all-in candidate behind stack depth check.
            # Only jam when committed (>25% of stack already in) or short (<20bb).
            commit_pct = ctx.bet_this_street / max(1, ctx.stack + ctx.bet_this_street)
            if commit_pct > self.cfg.fourbet_commit_threshold or ctx.stack_bb < 20:
                cands.append(CandidateAction("all_in", 0, "all_in"))
        return cands

    def _preflop_mixed_freq(self, ctx, situation, is_short: bool,
                            opponent_signals=None) -> List[CandidateAction]:
        """5.2.1/5.2.7: Chart-driven preflop with opponent-adaptive call widen."""
        cands = []
        cfg = self.cfg
        hand = hand_key(ctx.cards)
        position = ctx.position
        scenario = ctx.scenario
        stack_bb = ctx.stack_bb
        n_active = ctx.active_opponents + 1
        hand_id = ctx.state.get("hand_id", "")
        rng_val = prefrop_rng(hand_id, ctx.hero_seat)

        # 5.2.7: Opponent-adaptive call chart widen factor.
        # Higher PFR = wider opening range → call chart needs more widening.
        pfr_mult = _call_widen_pfr_mult(opponent_signals, cfg)

        # --- Heads-up branch ---
        if n_active == 2:
            return self._preflop_mixed_hu(ctx, hand, position, stack_bb, cfg,
                                          hand_id, rng_val, is_short, opponent_signals)

        # --- SCENARIO: Open ---
        if scenario == "open":
            base_freq = lookup_freq(RFI_FREQS.get(position, {}), hand)
            eff_freq = _effective_freq(base_freq, position, "open",
                                       stack_bb, n_active, cfg)

            if is_short and stack_bb < 15:
                if base_freq > 0:
                    cands.append(CandidateAction("all_in", 0, "short_open_jam"))
            elif eff_freq > 0 and rng_val < eff_freq:
                target = int(cfg.big_blind * cfg.open_size_bb)
                cands.append(CandidateAction("raise", target, "open_chart"))
            return cands

        # --- SCENARIO: Facing a single open raise ---
        if scenario == "face_open":
            # Derive opponent position from last aggressor seat
            agg_pos = "LJ"
            if ctx.last_aggressor_seat is not None:
                agg_pos = _position_label(ctx.players, ctx.action_log,
                                          ctx.last_aggressor_seat)

            threebet_chart = THREEBET_FREQS.get((position, agg_pos), {})
            call_chart = CALL_VS_OPEN.get((position, agg_pos), {})

            # 5.2.4: Gate call generation by CALL_VS_OPEN GTO chart.
            # Only generate call if hand is in the chart AND call frequency
            # passes the RNG check. This eliminates blind "always call" in
            # face_open scenarios — hands not in the chart fold by default.
            call_freq = lookup_freq(call_chart, hand)
            # 5.2.7: opponent-adaptive call widen (higher PFR → wider call)
            call_freq = min(1.0, call_freq * cfg.call_chart_widen_factor * pfr_mult)
            eff_call = _effective_freq(call_freq, position, "call",
                                       stack_bb, n_active, cfg)

            threebet_freq = lookup_freq(threebet_chart, hand)
            eff_3bet = _effective_freq(threebet_freq, position, "threebet",
                                       stack_bb, n_active, cfg)

            if is_short and stack_bb < 15:
                if threebet_freq > 0:
                    cands.append(CandidateAction("all_in", 0, "short_rejam_chart"))
                elif call_freq > 0:
                    cands.append(CandidateAction("call", 0, "call_chart"))
            else:
                # Generate call if in chart (regardless of 3bet decision)
                if eff_call > 0 and rng_val < eff_call:
                    cands.append(CandidateAction("call", 0, "call_chart"))
                if eff_3bet > 0 and rng_val < eff_3bet:
                    ip = position in ("CO", "BTN")
                    mult = cfg.threebet_size_ip if ip else cfg.threebet_size_oop
                    target = int(ctx.current_bet * mult)
                    cands.append(CandidateAction("raise", target, "threebet_chart"))
            return cands

        # --- SCENARIO: We opened, opponent 3-bet us ---
        if scenario in ("face_3bet", "face_4bet_plus"):
            risk_pct = ctx.bet_this_street / max(1, ctx.stack + ctx.bet_this_street)

            # Jam-or-fold check
            ip = position in ("CO", "BTN")
            mult = 2.3 if ip else 2.5  # simplified 4bet sizing
            proposed_4bet = int(ctx.current_bet * mult)
            chips_to_4bet = proposed_4bet - ctx.bet_this_street
            fourbet_risk = chips_to_4bet / max(ctx.stack + ctx.bet_this_street, 1)

            if fourbet_risk >= cfg.fourbet_commit_threshold:
                # Committed: jam with value, fold otherwise
                if lookup_freq(FIVEBET_JAM, hand) > 0 or hand in TIGHT_MONSTERS:
                    cands.append(CandidateAction("all_in", 0, "commit_jam"))
                return cands

            if stack_bb < cfg.jam_stack_threshold_bb:
                if lookup_freq(FIVEBET_JAM, hand) > 0 or hand in TIGHT_MONSTERS:
                    cands.append(CandidateAction("all_in", 0, "short_jam"))
                return cands

            # Standard 4bet for value
            value_freq = lookup_freq(FOURBET_VALUE, hand)
            eff_4bet = _effective_freq(value_freq, position, "fourbet",
                                       stack_bb, n_active, cfg)
            if eff_4bet > 0 and rng_val < eff_4bet:
                cands.append(CandidateAction("raise", proposed_4bet, "fourbet_value"))

            # 4bet bluff (IP only, with blocker hands)
            if ip and scenario == "face_3bet":
                bluff_freq = lookup_freq(FOURBET_BLUFF, hand)
                if bluff_freq > 0 and rng_val < cfg.fourbet_bluff_freq:
                    cands.append(CandidateAction("raise", proposed_4bet, "fourbet_bluff"))

            return cands

        return cands

    def _preflop_mixed_hu(self, ctx, hand: str, position: str, stack_bb: float,
                          cfg, hand_id: str, rng_val: float,
                          is_short: bool, opponent_signals=None) -> List[CandidateAction]:
        """Heads-up preflop with separate HU ranges. 5.2.7: adaptive call widen."""
        cands = []
        scenario = ctx.scenario
        n_active = 2
        pfr_mult = _call_widen_pfr_mult(opponent_signals, cfg)

        if scenario == "open":
            if position == "BTN":
                base_freq = lookup_freq(HU_BTN_OPEN, hand)
            else:
                base_freq = lookup_freq(HU_BTN_OPEN, hand)  # both can open in HU
            eff_freq = _effective_freq(base_freq, position, "open",
                                       stack_bb, n_active, cfg)
            if is_short and stack_bb < 15:
                if base_freq > 0:
                    cands.append(CandidateAction("all_in", 0, "hu_open_jam"))
            elif eff_freq > 0 and rng_val < eff_freq:
                target = int(cfg.big_blind * cfg.open_size_bb)
                cands.append(CandidateAction("raise", target, "hu_open"))
            return cands

        if scenario == "face_open":
            # 5.2.4: Gate HU call by BB_CALL_VS_BTN chart
            call_freq = lookup_freq(HU_BB_CALL_VS_BTN, hand)
            # 5.2.7: opponent-adaptive call widen
            call_freq = min(1.0, call_freq * cfg.call_chart_widen_factor * pfr_mult)
            eff_call = _effective_freq(call_freq, position, "call",
                                       stack_bb, n_active, cfg)
            threebet_freq = lookup_freq(HU_BB_3BET, hand)
            eff_3bet = _effective_freq(threebet_freq, position, "threebet",
                                       stack_bb, n_active, cfg)
            if is_short and stack_bb < 15:
                if threebet_freq > 0:
                    cands.append(CandidateAction("all_in", 0, "hu_rejam"))
                elif call_freq > 0:
                    cands.append(CandidateAction("call", 0, "hu_call_chart"))
            else:
                if eff_call > 0 and rng_val < eff_call:
                    cands.append(CandidateAction("call", 0, "hu_call_chart"))
                if eff_3bet > 0 and rng_val < eff_3bet:
                    mult = cfg.threebet_size_ip if position in ("CO", "BTN") else cfg.threebet_size_oop
                    target = int(ctx.current_bet * mult)
                    cands.append(CandidateAction("raise", target, "hu_threebet"))
            return cands

        if scenario in ("face_3bet", "face_4bet_plus"):
            if lookup_freq(HU_BB_5BET, hand) > 0 or hand in PURE_MONSTERS:
                cands.append(CandidateAction("all_in", 0, "hu_5bet_jam"))
            elif lookup_freq(HU_BTN_4BET, hand) > 0:
                mult = 2.3
                target = int(ctx.current_bet * mult)
                cands.append(CandidateAction("raise", target, "hu_4bet"))
            return cands

        return cands

    def _postflop_raises(self, ctx, situation=None) -> List[CandidateAction]:
        cands = []
        is_short = (situation is not None
                    and situation.risk_mode is not None
                    and situation.risk_mode.value == "short_stack")

        if ctx.owed > 0:
            # Facing a bet: raise candidates
            if is_short and ctx.stack_bb < 12:
                cands.append(CandidateAction("all_in", 0, "short_rejam"))
            else:
                # Fix 5.1-4: Expanded facing-bet raise sizing (2.0x, 2.8x, 3.5x)
                for mult in (2.0, 2.8, 3.5):
                    cands.append(CandidateAction("raise",
                                  int(ctx.current_bet * mult), f"raise_{mult}x"))
                cands.append(CandidateAction("all_in", 0, "all_in"))
        else:
            # Initiating: bet candidates
            # P1-7 Fix: short-stack shove candidate
            if is_short and ctx.stack_bb < 12:
                cands.append(CandidateAction("all_in", 0, "short_shove"))
                cands.append(CandidateAction("raise",
                              int(ctx.pot * 0.5), "short_half_pot"))
            elif ctx.street == "flop":
                # 5.2.7: Gate cbet by cbet_frequency when PFA
                do_bet = True
                if ctx.is_preflop_aggressor:
                    from models.range_preflop import prefrop_rng
                    rng_v = prefrop_rng(ctx.state.get("hand_id", ""), ctx.hero_seat)
                    do_bet = rng_v < self.cfg.cbet_frequency
                if do_bet:
                    for frac in (0.33, 0.50, 0.75):
                        target = int(ctx.pot * frac)
                        cands.append(CandidateAction("raise", target, f"bet_{int(frac*100)}pct"))
            elif ctx.street == "turn":
                # 5.2.7: added 1.15x overbet to turn sizing
                for frac in (0.40, 0.60, 0.85, 1.15):
                    target = int(ctx.pot * frac)
                    cands.append(CandidateAction("raise", target, f"bet_{int(frac*100)}pct"))
            else:  # river
                # Fix 5.1-4: River: 4 sizes including overbet
                for frac in (0.45, 0.65, 0.90, 1.25):
                    target = int(ctx.pot * frac)
                    cands.append(CandidateAction("raise", target, f"bet_{int(frac*100)}pct"))
                if ctx.spr < 3.0:
                    cands.append(CandidateAction("all_in", 0, "all_in"))
        return cands
