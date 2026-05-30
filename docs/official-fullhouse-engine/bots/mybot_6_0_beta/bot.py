"""MyBot 6.0 Beta: GTO-first + aggressive inline exploitation.

6.0 Beta vs Alpha:
  - Removed confidence gate (exploitation from hand 1)
  - Increased exploit magnitudes to anti_balanced_v1 levels (+5-10% pot)
  - Exploitation inlined into postflop thresholds (not post-processing)
  - No separate exploit.py — adjustments modify decisions directly

Architecture:
  Phase 1: GTO Baseline — chart preflop + formula postflop
  Phase 2: Silent Collection — full-stat opponent tracking
  Phase 3: Inline Exploit — opponent flags modify thresholds during decision
"""

from config import Config
from core.context import DecisionContext
from core.actions import safe_passive

from models.opponent import OpponentModel

from decision.gto_preflop import decide as gto_preflop
from decision.gto_postflop import decide as gto_postflop


CFG = Config()
OPPONENT_MODEL = OpponentModel(CFG)


def decide(state: dict) -> dict:
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}

        ctx = DecisionContext.from_state(state, CFG)
        OPPONENT_MODEL.refresh(ctx)
        opponent = OPPONENT_MODEL.get_primary_profile(ctx)

        if ctx.street == "preflop":
            action = gto_preflop(ctx, opponent, CFG)
        else:
            # 6.0 Beta: opponent passed directly into postflop for inline exploit
            action = gto_postflop(ctx, opponent, CFG)

        return _legalize(action, ctx)

    except Exception:
        if state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}


def _legalize(action, ctx):
    act = action.get("action", "fold")
    if act == "fold":
        return {"action": "fold"}
    if act == "check":
        return {"action": "check"} if ctx.can_check else {"action": "fold"}
    if act == "call":
        if ctx.owed > 0:
            return {"action": "all_in"} if ctx.owed >= ctx.stack else {"action": "call"}
        return {"action": "check"} if ctx.can_check else {"action": "fold"}
    if act == "raise":
        amount = action.get("amount", 0)
        if amount <= 0:
            return _legalize({"action": "call"}, ctx) if ctx.owed > 0 else _legalize({"action": "check"}, ctx)
        if amount >= ctx.stack + ctx.bet_this_street:
            return {"action": "all_in"}
        return {"action": "raise", "amount": amount}
    if act == "all_in":
        return {"action": "all_in"}
    return safe_passive(ctx)
