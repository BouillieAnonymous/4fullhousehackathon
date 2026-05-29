"""ActionSelector: selects the final action from scored candidates.

5.0 principle: the selector is a thin layer. It picks the highest
risk-adjusted EV action that isn't blocked. If multiple actions are
close, it applies mixed strategy with frequency sampling.

The selector does NOT read raw state, compute equity, or evaluate risk.
It just picks from the already-evaluated candidates.
"""

import random
from typing import List, Optional

from config import Config
from core.actions import ActionEvaluation


class ActionSelector:
    """Selects the best action from scored candidate evaluations.

    Selection priority:
    1. Highest RiskAdjustedEV among non-blocked candidates
    2. If multiple candidates have close RiskAdjustedEV, sample by frequency
    3. Fallback to lowest-risk legal action (check > fold)
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def select(self, evaluations: List[ActionEvaluation], ctx) -> ActionEvaluation:
        """Choose the best action from evaluated candidates."""

        # Filter out blocked actions
        active = [e for e in evaluations if not e.blocked]

        if not active:
            # All blocked: fall back to safest option
            return self._fallback(ctx)

        # If only one active, use it
        if len(active) == 1:
            return active[0]

        # Mixed strategy: if top 2 are close (< 5% diff), sample
        best = active[0]
        if len(active) >= 2:
            second = active[1]
            gap = abs(best.risk_adjusted_ev - second.risk_adjusted_ev)
            if gap < abs(best.risk_adjusted_ev) * 0.05 and best.risk_adjusted_ev > 0:
                # Close decision: mix
                return self._mix(best, second, ctx)

        return best

    def _mix(self, a: ActionEvaluation, b: ActionEvaluation, ctx) -> ActionEvaluation:
        """Mix between two close EV candidates with weighted random sampling.

        The weighting is proportional to their risk-adjusted EV.
        """
        import zlib

        text = str(ctx.state.get("hand_id", "")) + ":mix:" + str(ctx.state.get("seat_to_act", 0))
        rng = random.Random(zlib.crc32(text.encode("utf-8")))

        # Ensure positive weights
        w_a = max(0.01, a.risk_adjusted_ev)
        w_b = max(0.01, b.risk_adjusted_ev)
        total = w_a + w_b

        if rng.random() < w_a / total:
            return a
        return b

    def _fallback(self, ctx) -> ActionEvaluation:
        """Return safest possible action when all candidates are blocked."""
        if ctx.can_check and ctx.owed == 0:
            return ActionEvaluation(action_type="check", reasons=["selector_fallback"])
        if ctx.owed > 0 and ctx.owed <= ctx.stack * 0.05:
            return ActionEvaluation(action_type="call", reasons=["selector_fallback_small_call"])
        return ActionEvaluation(action_type="fold", reasons=["selector_fallback"])
