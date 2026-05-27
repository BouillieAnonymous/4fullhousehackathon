"""RiskAssessor: risk-adjusted EV scoring and hard intercepts.

5.0 principle: the risk layer sits AFTER EV and strategy adaptation.
It can reduce or block high-risk candidates but CANNOT initiate new
strategies that bypass EV evaluation.

The full risk adjustment formula:
  RiskAdjustedEV = ChipEV
    - VariancePenalty
    - BustPenalty
    - UncertaintyPenalty
    - MultiwayPenalty
    - LeadProtectionPenalty
    + RecoveryBonus

Hard intercepts are applied after scoring, only in clearly defined
situations where the risk/reward ratio is structurally unsound.
"""

from dataclasses import dataclass
from typing import List, Optional

from config import Config
from core.actions import ActionEvaluation
from core.situation import MatchSituation, RiskMode


@dataclass
class RiskDecision:
    """The output of risk assessment on an action."""
    evaluation: ActionEvaluation
    blocked: bool = False
    block_reason: str = ""


class RiskAssessor:
    """Evaluates and scores each candidate action through the risk lens.

    The assessor computes risk_adjusted_ev for each action and can
    hard-block actions that violate structural safety constraints.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def assess(self, evaluations: List[ActionEvaluation], situation: MatchSituation,
               opponent_signals: dict, range_confidence: str, ctx) -> List[ActionEvaluation]:
        """Apply risk assessment to all evaluations. Returns scored list."""

        for ev in evaluations:
            # Skip fold/check — they have no risk
            if ev.action_type in ("fold", "check"):
                ev.risk_adjusted_ev = ev.chip_ev
                continue

            # Compute each penalty/bonus component
            variance_pen = self._variance_penalty(ev, situation)
            bust_pen = self._bust_penalty(ev, situation)
            uncertainty_pen = self._uncertainty_penalty(ev, opponent_signals, range_confidence)
            multiway_pen = self._multiway_penalty(ev, situation)
            lead_prot_pen = self._lead_protection_penalty(ev, situation)
            recovery_bonus = self._recovery_bonus(ev, situation)

            # Record components
            ev.variance_penalty = variance_pen
            ev.bust_penalty = bust_pen
            ev.uncertainty_penalty = uncertainty_pen
            ev.multiway_penalty = multiway_pen
            ev.situation_adjustment = lead_prot_pen + recovery_bonus

            # Compute risk-adjusted EV
            ev.risk_adjusted_ev = (
                ev.chip_ev
                - variance_pen
                - bust_pen
                - uncertainty_pen
                - multiway_pen
                - lead_prot_pen
                + recovery_bonus
            )

        # Apply hard intercepts (can block actions)
        evaluations = self._apply_hard_intercepts(evaluations, situation,
                                                   opponent_signals, range_confidence, ctx)

        # Re-sort by risk_adjusted_ev
        evaluations.sort(key=lambda x: x.risk_adjusted_ev, reverse=True)

        return evaluations

    def _variance_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Penalize large-pot, deep-stack, low-certainty commitments."""
        if ev.action_type in ("fold", "check"):
            return 0.0

        risk_fraction = self._risk_fraction(ev, sit)
        penalty = self.cfg.variance_penalty_factor * risk_fraction * sit.pot_bb

        # Deep stack: more to lose from variance
        if sit.effective_stack_bb > 60:
            penalty *= 1.3

        # Low equity: higher variance
        if ev.equity < 0.40:
            penalty *= 1.2

        return penalty

    def _bust_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Penalize actions that could lead to elimination or loss of fold equity."""
        if ev.action_type not in ("raise", "all_in"):
            return 0.0

        risk_fraction = self._risk_fraction(ev, sit)
        penalty = self.cfg.bust_penalty_factor * risk_fraction * sit.effective_stack_bb * sit.elimination_pressure

        # All-in: much higher bust risk
        if ev.action_type == "all_in":
            penalty *= 2.0

        return penalty

    def _uncertainty_penalty(self, ev: ActionEvaluation, signals: dict,
                              range_confidence: str) -> float:
        """Penalize large actions when opponent range/profile confidence is low."""
        hands = signals.get("hands", 0)
        if hands >= self.cfg.low_confidence_threshold and range_confidence in ("medium", "high"):
            return 0.0

        risk_fraction = 0.0
        if ev.action_type == "all_in":
            risk_fraction = 1.0
        elif ev.action_type == "raise" and ev.amount > 0:
            risk_fraction = 0.4

        penalty = self.cfg.uncertainty_penalty_factor * risk_fraction * 20.0  # scaled to BB

        # Extra penalty for low confidence + large bet sizing
        if hands < 3:
            penalty *= 1.5

        return penalty

    def _multiway_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Increase threshold for marginal actions in multiway pots."""
        if sit.active_opponents <= 1:
            return 0.0

        if ev.action_type in ("raise", "all_in"):
            extra_opps = sit.active_opponents - 1
            return self.cfg.multiway_penalty_per_opponent * extra_opps * sit.pot_bb

        return 0.0

    def _lead_protection_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Reduce marginal high-variance actions when comfortably ahead."""
        if sit.risk_mode != RiskMode.PROTECT_LEAD:
            return 0.0

        if ev.action_type in ("raise", "all_in") and ev.equity < 0.55:
            return self.cfg.lead_protection_penalty * sit.pot_bb

        return 0.0

    def _recovery_bonus(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Small bonus when trailing and taking +EV action."""
        if sit.risk_mode != RiskMode.RECOVERY:
            return 0.0

        if ev.chip_ev > 0 and ev.equity > 0.40:
            return self.cfg.recovery_bonus * sit.pot_bb

        return 0.0

    def _risk_fraction(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """What fraction of effective stack is at risk?"""
        if ev.action_type == "all_in":
            return 1.0
        if ev.action_type == "raise" and ev.amount > 0:
            return min(1.0, ev.amount / max(1, sit.effective_stack_bb * 100))
        if ev.action_type == "call":
            return 0.2
        return 0.0

    def _apply_hard_intercepts(self, evaluations: List[ActionEvaluation],
                                situation: MatchSituation,
                                signals: dict, range_confidence: str, ctx) -> List[ActionEvaluation]:
        """Apply hard blocks to structurally unsound actions.

        Per plan section 13.3:
        - Deep-stack river low-equity large raise/bluff without blockers → block
        - Multiway below-equity-threshold large raise → block
        - Low-confidence profile-driven large exploit → block
        - Clear lead-protection edge bust-risk → block
        """
        for ev in evaluations:
            if ev.action_type in ("fold", "check", "call"):
                continue

            # Intercept 1: Deep stack river bluff with low equity and no fold indicators
            if (ctx.street == "river" and ev.action_type in ("raise", "all_in")
                    and situation.effective_stack_bb > 50
                    and ev.equity < 0.25
                    and ev.fold_probability < 0.25):
                ev.blocked = True
                ev.reasons.append("RISK_BLOCK:deep_river_bluff")
                ev.risk_adjusted_ev = -999.0
                continue

            # Intercept 2: Multiway raise below equity threshold
            if (ev.action_type == "raise" and situation.active_opponents >= 2
                    and ev.equity < self.cfg.multiway_raise_min_equity
                    and ev.amount > ctx.pot * 0.3):
                ev.blocked = True
                ev.reasons.append("RISK_BLOCK:multiway_raise")
                ev.risk_adjusted_ev = -999.0
                continue

            # Intercept 3: Low confidence + large exploit
            hands = signals.get("hands", 0)
            if (hands < self.cfg.style_min_hands
                    and ev.action_type in ("raise", "all_in")
                    and ev.amount > ctx.pot * 0.5
                    and ev.equity < 0.40):
                ev.blocked = True
                ev.reasons.append("RISK_BLOCK:low_confidence_exploit")
                ev.risk_adjusted_ev = -999.0
                continue

            # Intercept 4: Lead protection — block marginal large bets
            if (situation.risk_mode == RiskMode.PROTECT_LEAD
                    and ev.action_type in ("raise", "all_in")
                    and ev.equity < 0.50
                    and self._risk_fraction(ev, situation) > self.cfg.lead_protect_max_bluff_risk):
                ev.blocked = True
                ev.reasons.append("RISK_BLOCK:lead_protect")
                ev.risk_adjusted_ev = -999.0
                continue

            # Ensure short-stack strong hands are NEVER blocked
            if (situation.risk_mode == RiskMode.SHORT_STACK
                    and ev.equity > 0.55
                    and ev.chip_ev > 0):
                ev.blocked = False
                if ev.reasons:
                    ev.reasons = [r for r in ev.reasons if not r.startswith("RISK_BLOCK")]

        return evaluations
