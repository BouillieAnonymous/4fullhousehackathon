"""RiskAssessor: minimal risk adjustment — bust penalty only for short stacks.

5.4.0: Removed 7 of 8 penalty types. Only bust_penalty remains, and only when
stack_bb < 15. Rationale:
  - 5.3.4 ablation E2/E3 showed variance_penalty and balanced_risk_factor at
    defaults are optimal, but all other penalties were either dead code
    (uncertainty, multiway, lead_protection, recovery_bonus) or net-negative
    (hard_intercept_river_bluff).
  - Simplification: risk_adjusted_ev = chip_ev (+ strategy_bonus) in 95% of cases.
  - The only time we intervene: short-stack survival (ICM pressure is real).

5.0 principle: risk layer sits AFTER EV and strategy adaptation. It can
reduce or block high-risk candidates but CANNOT initiate new strategies.
"""

from typing import List

from config import Config
from core.actions import ActionEvaluation
from core.situation import MatchSituation, RiskMode

BIG_BLIND = 100


class RiskAssessor:

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def assess(self, evaluations: List[ActionEvaluation], situation: MatchSituation,
               opponent_signals: dict, range_confidence: str,
               profile_confidence: str, ctx, hero_features=None) -> List[ActionEvaluation]:
        """Apply minimal risk assessment.

        Strategy bonus (from ExploitGate) is wired in via strategy_adjustment.
        Bust penalty only activates when stack_bb < 15 (short stack survival).
        """

        for ev in evaluations:
            if ev.action_type in ("fold", "check"):
                ev.risk_adjusted_ev = ev.chip_ev
                continue

            # 5.3.4 tuned: strategy_adjustment at 0.50 scale
            strategy_bonus = getattr(ev, 'strategy_adjustment', 0.0) * (ctx.pot or 0) * self.cfg.ablation_strategy_adjustment_scale

            # Bust penalty: only when critically short
            bust_pen = 0.0
            if ctx.stack_bb < 15 and ev.action_type in ("raise", "all_in"):
                risk_fraction = 1.0 if ev.action_type == "all_in" else min(1.0, ev.amount / max(1, ctx.stack + ctx.bet_this_street))
                bust_pen = self.cfg.bust_penalty_factor * risk_fraction * ctx.stack_bb * BIG_BLIND

            ev.bust_penalty = bust_pen
            ev.variance_penalty = 0.0
            ev.uncertainty_penalty = 0.0
            ev.multiway_penalty = 0.0
            ev.situation_adjustment = 0.0

            ev.risk_adjusted_ev = ev.chip_ev + strategy_bonus - bust_pen

        # Sort by risk_adjusted_ev descending
        evaluations.sort(key=lambda x: x.risk_adjusted_ev, reverse=True)
        return evaluations
