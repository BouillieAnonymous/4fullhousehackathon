"""MyBot 6.0 Alpha: GTO-first baseline with confidence-gated exploitation.

Architecture (3-phase pipeline):
  Phase 1: GTO Baseline — chart-driven preflop + formula-driven postflop
  Phase 2: Silent Collection — full-stat opponent tracking from match_action_log
  Phase 3: Exploit Overlay — discrete flags activate after >= 8 hands

Design principles:
  - No EV calculation, no range modeling, no risk penalties
  - GTO charts (5.2.7 proven) for preflop precision
  - anti_balanced_v1 (#1 at +155k) for postflop formula + exploit logic
  - Modular for future extensions
"""

from config import Config
from core.context import DecisionContext
from core.situation import evaluate as situation_evaluate
from core.actions import safe_passive

from models.opponent import OpponentModel

from decision.gto_preflop import decide as gto_preflop
from decision.gto_postflop import decide as gto_postflop
from decision.exploit import apply as exploit_apply


CFG = Config()
OPPONENT_MODEL = OpponentModel(CFG)


def decide(state: dict) -> dict:
    """Engine entry point. Called once per decision point."""
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}

        # Phase 1: Parse state
        ctx = DecisionContext.from_state(state, CFG)

        # Phase 2: Silent stat collection
        OPPONENT_MODEL.refresh(ctx)
        opponent = OPPONENT_MODEL.get_primary_profile(ctx)

        # Phase 3: GTO baseline decision
        if ctx.street == "preflop":
            action = gto_preflop(ctx, opponent, CFG)
        else:
            action = gto_postflop(ctx, CFG)

        # Phase 4: Exploit overlay
        action = exploit_apply(action, ctx, opponent, CFG)

        # Phase 5: Legalize
        return _legalize(action, ctx)

    except Exception:
        if state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}


def _legalize(action, ctx):
    """Ensure the action is legal for the current context."""
    act = action.get("action", "fold")

    if act == "fold":
        return {"action": "fold"}

    if act == "check":
        if ctx.can_check:
            return {"action": "check"}
        return {"action": "fold"}

    if act == "call":
        if ctx.owed > 0:
            if ctx.owed >= ctx.stack:
                return {"action": "all_in"}
            return {"action": "call"}
        return {"action": "check"} if ctx.can_check else {"action": "fold"}

    if act == "raise":
        amount = action.get("amount", 0)
        if amount <= 0:
            return _legalize({"action": "call"}, ctx) if ctx.owed > 0 else _legalize({"action": "check"}, ctx)
        max_total = ctx.stack + ctx.bet_this_street
        if amount >= max_total:
            return {"action": "all_in"}
        return {"action": "raise", "amount": amount}

    if act == "all_in":
        return {"action": "all_in"}

    return safe_passive(ctx)
