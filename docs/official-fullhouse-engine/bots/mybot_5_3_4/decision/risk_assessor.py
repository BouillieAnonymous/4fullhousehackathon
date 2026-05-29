"""RiskAssessor: risk-adjusted EV scoring and hard intercepts.

5.0 principle: the risk layer sits AFTER EV and strategy adaptation.
It can reduce or block high-risk candidates but CANNOT initiate new
strategies that bypass EV evaluation.

The full risk adjustment formula (all units in CHIPS):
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

BIG_BLIND = 100


class RiskAssessor:
    """Evaluates and scores each candidate action through the risk lens.

    The assessor computes risk_adjusted_ev for each action and can
    hard-block actions that violate structural safety constraints.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def assess(self, evaluations: List[ActionEvaluation], situation: MatchSituation,
               opponent_signals: dict, range_confidence: str,
               profile_confidence: str, ctx, hero_features=None) -> List[ActionEvaluation]:
        """Apply risk assessment to all evaluations. Returns scored list.

        hero_features, when provided, enables blocker-aware risk assessment:
        - flush_blocker on monotone board → reduced uncertainty penalty for bluffs
        - strong draws → lower bust penalty (semi-bluff has backup equity)
        """

        for ev in evaluations:
            if ev.action_type in ("fold", "check"):
                ev.risk_adjusted_ev = ev.chip_ev
                continue

            cfg = self.cfg

            # 5.3.2: Detect balanced/regular opponents (no clear leak) and
            # reduce risk penalties. Over-folding against opponents who don't
            # bluff enough to punish it is purely -EV.
            is_balanced = self._is_balanced_opponent(opponent_signals)
            risk_scale = cfg.balanced_risk_factor if is_balanced else 1.0

            # Compute penalty/bonus components (gated by ablation switches)
            variance_pen = (self._variance_penalty(ev, situation, hero_features) * risk_scale) if cfg.enable_variance_penalty else 0.0
            bust_pen = (self._bust_penalty(ev, situation) * risk_scale) if cfg.enable_bust_penalty else 0.0
            uncertainty_pen = self._uncertainty_penalty(ev, opponent_signals,
                                                         range_confidence, profile_confidence,
                                                         hero_features) if cfg.enable_uncertainty_penalty else 0.0
            multiway_pen = self._multiway_penalty(ev, situation) if cfg.enable_multiway_penalty else 0.0
            lead_prot_pen = self._lead_protection_penalty(ev, situation) if cfg.enable_lead_protection else 0.0
            recovery_bonus = self._recovery_bonus(ev, situation) if cfg.enable_recovery_bonus else 0.0

            # Record components
            ev.variance_penalty = variance_pen
            ev.bust_penalty = bust_pen
            ev.uncertainty_penalty = uncertainty_pen
            ev.multiway_penalty = multiway_pen
            ev.situation_adjustment = lead_prot_pen + recovery_bonus

            # Compute risk-adjusted EV
            # 5.3.1: Wire strategy_adjustment (cold-start, river MDF/V2B,
            # aggression call widen, match standing) into final score.
            # Convert equity-space (0.01-0.38) → chip-space via * pot.
            strategy_bonus = getattr(ev, 'strategy_adjustment', 0.0) * (ctx.pot or 0) * cfg.ablation_strategy_adjustment_scale
            ev.risk_adjusted_ev = (
                ev.chip_ev
                + strategy_bonus
                - variance_pen
                - bust_pen
                - uncertainty_pen
                - multiway_pen
                - lead_prot_pen
                + recovery_bonus
            )

        # P2-9 Fix: unblock short-stack strong hands BEFORE hard intercepts
        evaluations = self._unblock_short_stack_strong(evaluations, situation)

        # Apply hard intercepts
        evaluations = self._apply_hard_intercepts(evaluations, situation,
                                                   opponent_signals, range_confidence,
                                                   profile_confidence, ctx, hero_features)

        evaluations.sort(key=lambda x: x.risk_adjusted_ev, reverse=True)
        return evaluations

    def _variance_penalty(self, ev: ActionEvaluation, sit: MatchSituation,
                           hero_features=None) -> float:
        """Penalize large-pot, deep-stack, low-certainty commitments. Returns chips."""
        if ev.action_type in ("fold", "check"):
            return 0.0

        risk_fraction = self._risk_fraction(ev, sit)
        penalty = self.cfg.variance_penalty_factor * risk_fraction * sit.pot_bb * BIG_BLIND

        if sit.effective_stack_bb > 60:
            penalty *= 1.3
        if ev.equity < 0.40:
            # Strong draws reduce variance penalty (semi-bluff has backup equity)
            draw_strength = getattr(hero_features, 'draw_strength', 0.0) if hero_features else 0.0
            if draw_strength > 0.4:
                penalty *= 0.7  # strong draw: less variance-sensitive
            else:
                penalty *= 1.2

        return penalty

    def _bust_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Penalize actions that could lead to elimination. Returns chips."""
        if ev.action_type not in ("raise", "all_in"):
            return 0.0

        risk_fraction = self._risk_fraction(ev, sit)
        penalty = (self.cfg.bust_penalty_factor * risk_fraction
                   * sit.effective_stack_bb * sit.elimination_pressure * BIG_BLIND)

        if ev.action_type == "all_in":
            penalty *= 2.0

        return penalty

    def _uncertainty_penalty(self, ev: ActionEvaluation, signals: dict,
                              range_confidence: str, profile_confidence: str,
                              hero_features=None) -> float:
        """Penalize large actions when range/profile confidence is low. Returns chips.

        Blocker-aware: if hero holds the nut flush blocker, uncertainty about
        opponent's flush holdings is reduced → lower penalty for bluffs.
        """
        hands = signals.get("hands", 0)

        if hands >= self.cfg.low_confidence_threshold and range_confidence in ("medium", "high"):
            if profile_confidence in ("medium", "high"):
                return 0.0

        risk_fraction = 0.0
        if ev.action_type == "all_in":
            risk_fraction = 1.0
        elif ev.action_type == "raise" and ev.amount > 0:
            risk_fraction = 0.4

        penalty = self.cfg.uncertainty_penalty_factor * risk_fraction * 20.0 * BIG_BLIND

        if hands < 3:
            penalty *= 1.5

        # Blocker-aware: nut/high flush blocker reduces uncertainty
        if hero_features is not None and ev.equity < 0.40:
            blockers = getattr(hero_features, 'blocker_features', []) or []
            if "nut_flush_blocker" in blockers:
                penalty *= 0.4  # Ace blocker: strong certainty
            elif "high_flush_blocker" in blockers:
                penalty *= 0.65  # K-T blocker: moderate certainty
            # weak_flush_blocker: no reduction

        return penalty

    def _multiway_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Increase threshold for marginal actions in multiway pots. Returns chips."""
        if sit.active_opponents <= 1:
            return 0.0

        if ev.action_type in ("raise", "all_in"):
            extra_opps = sit.active_opponents - 1
            # P1-5 Fix: convert BB to chips
            return self.cfg.multiway_penalty_per_opponent * extra_opps * sit.pot_bb * BIG_BLIND

        return 0.0

    def _lead_protection_penalty(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Reduce marginal high-variance actions when comfortably ahead. Returns chips."""
        if sit.risk_mode != RiskMode.PROTECT_LEAD:
            return 0.0

        if ev.action_type in ("raise", "all_in") and ev.equity < 0.55:
            # P1-5 Fix: convert BB to chips
            return self.cfg.lead_protection_penalty * sit.pot_bb * BIG_BLIND

        return 0.0

    def _recovery_bonus(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """Small bonus when trailing and taking +EV action. Returns chips."""
        if sit.risk_mode != RiskMode.RECOVERY:
            return 0.0

        if ev.chip_ev > 0 and ev.equity > 0.40:
            # P1-5 Fix: convert BB to chips
            return self.cfg.recovery_bonus * sit.pot_bb * BIG_BLIND

        return 0.0

    @staticmethod
    def _is_balanced_opponent(signals: dict) -> bool:
        """5.3.2: Detect opponents with no clear exploitable profile.

        An opponent is "balanced" if their stats fall within normal ranges
        (VPIP 0.18-0.38, PFR 0.10-0.30, moderate aggression). These
        opponents have no obvious leak — exploitative adjustments add
        noise without edge, so we reduce risk penalties against them.
        """
        vpip = signals.get("vpip", 0.30)
        pfr = signals.get("pfr", 0.20)
        aggr = signals.get("postflop_aggression", 1.0)

        # Within normal ranges → balanced
        vpip_normal = 0.18 <= vpip <= 0.38
        pfr_normal = 0.10 <= pfr <= 0.30
        aggr_normal = 0.6 <= aggr <= 1.6

        # Not an extreme type
        is_extreme = (
            (vpip > 0.52 and pfr > 0.40)  # maniac
            or (vpip < 0.18 and pfr < 0.10)  # nit
            or (pfr >= 0.42)  # aggressive
            or (vpip >= 0.48 and pfr <= 0.20)  # station
        )

        return vpip_normal and pfr_normal and aggr_normal and not is_extreme

    def _risk_fraction(self, ev: ActionEvaluation, sit: MatchSituation) -> float:
        """What fraction of effective stack is at risk?"""
        if ev.action_type == "all_in":
            return 1.0
        if ev.action_type == "raise" and ev.amount > 0:
            return min(1.0, ev.amount / max(1, sit.effective_stack_bb * BIG_BLIND))
        if ev.action_type == "call":
            return 0.2
        return 0.0

    def _unblock_short_stack_strong(self, evaluations: List[ActionEvaluation],
                                     situation: MatchSituation) -> List[ActionEvaluation]:
        """P2-9 Fix: ensure short-stack strong hands are never blocked.
        Must run BEFORE hard intercepts so blocked flags can be cleared.
        """
        if situation.risk_mode != RiskMode.SHORT_STACK:
            return evaluations

        for ev in evaluations:
            if ev.equity > 0.55 and ev.chip_ev > 0:
                ev.blocked = False
                ev.reasons = [r for r in ev.reasons if not r.startswith("RISK_BLOCK")]
                if ev.risk_adjusted_ev < 0:
                    ev.risk_adjusted_ev = max(ev.risk_adjusted_ev, ev.chip_ev * 0.5)
        return evaluations

    def _apply_hard_intercepts(self, evaluations: List[ActionEvaluation],
                                situation: MatchSituation,
                                signals: dict, range_confidence: str,
                                profile_confidence: str, ctx,
                                hero_features=None) -> List[ActionEvaluation]:
        """Apply hard blocks to structurally unsound actions.

        Per plan section 13.3:
        - Deep-stack river low-equity large raise/bluff without blockers → block
        - Multiway below-equity-threshold large raise → block
        - Low-confidence profile-driven large exploit → block
        - Clear lead-protection edge bust-risk → block

        Blocker-aware: hero holding nut flush blocker allows river bluffs
        that would otherwise be blocked on monotone boards.
        """
        hero_blockers = getattr(hero_features, 'blocker_features', []) if hero_features else []

        for ev in evaluations:
            if ev.action_type in ("fold", "check", "call"):
                continue

            # Intercept 0: All-in size-to-pot cap (Fix 5.1-1)
            # Block massive overbet shoves (>5x pot) that are mathematically irrational.
            if not self.cfg.enable_hard_intercept_shove_cap:
                pass
            elif ev.action_type == "all_in" and ctx.pot > 0:
                shove_ratio = ev.amount / ctx.pot if ev.amount > 0 else (ctx.stack / ctx.pot)
                if shove_ratio > self.cfg.max_shove_pot_multiplier and ev.equity < 0.70:
                    ev.blocked = True
                    ev.risk_adjusted_ev = -999.0
                    ev.reasons.append(f"blocked_overbet_shove_{shove_ratio:.0f}x_pot")
                    continue

            # Intercept 1: Deep stack river bluff
            if not self.cfg.enable_hard_intercept_river_bluff:
                pass
            elif (ctx.street == "river" and ev.action_type in ("raise", "all_in")
                    and situation.effective_stack_bb > 50
                    and ev.equity < 0.25
                    and ev.fold_probability < 0.25):
                has_blocker = (
                    "nut_flush_blocker" in hero_blockers
                    or "high_flush_blocker" in hero_blockers
                ) and ctx.board_texture.get("monotone", False)
                if not has_blocker:
                    if not ev.blocked:
                        ev.blocked = True
                        ev.reasons.append("RISK_BLOCK:deep_river_bluff")
                        ev.risk_adjusted_ev = -999.0

            # Intercept 2: Multiway raise below equity threshold
            if not self.cfg.enable_hard_intercept_multiway_raise:
                pass
            elif (ev.action_type == "raise" and situation.active_opponents >= 2
                    and ev.equity < self.cfg.multiway_raise_min_equity
                    and ev.amount > ctx.pot * 0.3):
                if not ev.blocked:
                    ev.blocked = True
                    ev.reasons.append("RISK_BLOCK:multiway_raise")
                    ev.risk_adjusted_ev = -999.0

            # Intercept 3: Low confidence + large exploit
            if self.cfg.enable_hard_intercept_low_confidence:
                hands = signals.get("hands", 0)
                is_large_action = (
                    ev.action_type == "all_in"
                    or (ev.action_type == "raise" and ev.amount > ctx.pot * 0.5)
                )
                if (hands < self.cfg.style_min_hands
                        and is_large_action
                        and ev.equity < 0.40
                        and profile_confidence in ("unknown", "low")):
                    if not ev.blocked:
                        ev.blocked = True
                        ev.reasons.append("RISK_BLOCK:low_confidence_exploit")
                        ev.risk_adjusted_ev = -999.0

            # Intercept 4: Lead protection — block marginal large bets
            if self.cfg.enable_hard_intercept_lead_protect and (situation.risk_mode == RiskMode.PROTECT_LEAD
                    and ev.action_type in ("raise", "all_in")
                    and ev.equity < 0.50
                    and self._risk_fraction(ev, situation) > self.cfg.lead_protect_max_bluff_risk):
                if not ev.blocked:
                    ev.blocked = True
                    ev.reasons.append("RISK_BLOCK:lead_protect")
                    ev.risk_adjusted_ev = -999.0

        return evaluations
