"""MatchSituation: situational awareness for risk budgeting.

6.0: Minimal — only stack depth classification. No risk penalties.
"""

from dataclasses import dataclass
from enum import Enum


BIG_BLIND = 100


class RiskMode(Enum):
    NORMAL = "normal"
    SHORT_STACK = "short_stack"


@dataclass
class MatchSituation:
    stack_bb: float = 100.0
    effective_stack_bb: float = 100.0
    pot_bb: float = 0.0
    spr: float = 999.0
    active_opponents: int = 1
    risk_mode: RiskMode = RiskMode.NORMAL


def evaluate(ctx, opponent_stacks=None):
    """Compute MatchSituation from DecisionContext."""
    stack_bb = ctx.stack_bb
    effective_stack_bb = ctx.effective_stack / float(BIG_BLIND)
    pot_bb = ctx.pot / float(BIG_BLIND)

    if effective_stack_bb < 15:
        risk_mode = RiskMode.SHORT_STACK
    else:
        risk_mode = RiskMode.NORMAL

    return MatchSituation(
        stack_bb=stack_bb,
        effective_stack_bb=effective_stack_bb,
        pot_bb=pot_bb,
        spr=ctx.spr,
        active_opponents=ctx.active_opponents,
        risk_mode=risk_mode,
    )
