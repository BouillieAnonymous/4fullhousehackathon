"""LegalActionBuilder: constructs engine-legal actions from strategic intent.

5.0 principle: this layer translates strategic decisions into valid engine
actions but does NOT make strategic choices. It ensures legality and handles
edge cases (all-in conversion, stack caps, min-raise clamping).
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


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


class CandidateActionGenerator:
    """Generates the set of candidate actions for the current decision point.

    5.0 principle: we generate a small, meaningful set of candidates at
    each decision point rather than evaluating every possible sizing.
    """

    def __init__(self, cfg):
        self.cfg = cfg

    def generate(self, ctx, situation=None) -> List[CandidateAction]:
        candidates = []

        # Always: fold (or check if free)
        if ctx.can_check and ctx.owed == 0:
            candidates.append(CandidateAction("check", 0, "check"))
        else:
            candidates.append(CandidateAction("fold", 0, "fold"))

        # Call if facing a bet
        if ctx.owed > 0:
            candidates.append(CandidateAction("call", 0, "call"))

        # Bet/raise candidates
        if ctx.street == "preflop":
            candidates.extend(self._preflop_raises(ctx, situation))
        else:
            candidates.extend(self._postflop_raises(ctx, situation))

        return candidates

    def _preflop_raises(self, ctx, situation=None) -> List[CandidateAction]:
        cands = []
        is_short = (situation is not None
                    and situation.risk_mode is not None
                    and situation.risk_mode.value == "short_stack")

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
                # Fix 5.1-4: Expanded sizing menu (3 sizes)
                for frac in (0.33, 0.50, 0.75):
                    target = int(ctx.pot * frac)
                    cands.append(CandidateAction("raise", target, f"bet_{int(frac*100)}pct"))
            elif ctx.street == "turn":
                for frac in (0.40, 0.60, 0.85):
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
