"""MyBot 6.0 Gamma: anti_balanced_v1 exploit engine + GTO preflop charts.

6.0 Gamma vs Beta:
  - Opponent stats: match_action_log scanning (anti_balanced_v1 style)
    instead of persistent OpponentModel — no dedup bugs, always fresh
  - Intensity: exploit deltas × intensity (Step 1: intensity=1.0, Step 2: f(confidence))
  - Same GTO charts (5.2.7) + same postflop formula (anti_balanced_v1)

Architecture:
  Phase 1: Scan match_action_log → OpponentProfile (raw counts)
  Phase 2: GTO Baseline — chart preflop + formula postflop
  Phase 3: Inline Exploit — discrete flags modify thresholds
"""

from config import Config
from core.context import DecisionContext
from core.actions import safe_passive

from models.opponent import scan_primary

from decision.gto_preflop import decide as gto_preflop
from decision.gto_postflop import decide as gto_postflop


CFG = Config()


def decide(state: dict) -> dict:
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}

        ctx = DecisionContext.from_state(state, CFG)

        # Phase 1: Scan opponent (anti_balanced_v1 style — no persistence)
        opponent_id, opponent = scan_primary(state, ctx.hero_seat, ctx.hero_id)

        # Phase 2: GTO baseline
        if ctx.street == "preflop":
            action = gto_preflop(ctx, opponent, CFG)
        else:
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
