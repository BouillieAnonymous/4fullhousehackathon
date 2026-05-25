"""Build mybot_3_0_guarded_c: baseline C + pot-escalation guard (no safety veto)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"

BASELINE = BOTS_DIR / "mybot_v5_candidate" / "bot.py"
GUARDED_DIR = BOTS_DIR / "mybot_3_0_guarded_c"
GUARDED_DIR.mkdir(parents=True, exist_ok=True)

baseline_code = BASELINE.read_text(encoding="utf-8")

# Rename BOT_NAME
for line in baseline_code.split("\n"):
    if line.strip().startswith("BOT_NAME"):
        baseline_code = baseline_code.replace(line, 'BOT_NAME = "GUARDED_C"')
        break

# Rename decide → _baseline_decide
baseline_code = baseline_code.replace(
    "def decide(game_state: dict) -> dict:",
    "def _baseline_decide(game_state: dict) -> dict:",
)

# Guard module
guard_code = '''
# ===== Pot-Escalation Guard v0 =====
# Phase 4.6-4.7: prevent late-street overcommit
# Only intercepts raise/all-in, NOT calls.

def _pot_escalation_guard(state, action):
    street = state.get("street", "preflop")
    action_type = action.get("action", "fold")
    if action_type in ("check", "fold", "call"):
        return action

    bb = max(1, state.get("big_blind", 50))
    stack = max(1, state.get("your_stack", 10000))
    your_bet_street = state.get("your_bet_this_street", 0)
    your_bet_total = state.get("your_bet_total", 0)
    starting = stack + your_bet_total + your_bet_street
    already_invested = your_bet_total + your_bet_street
    owed = state.get("amount_owed", 0)
    opponents = max(1, state.get("opponents_at_table", 6) - 1)

    inc = 0
    if action_type == "raise":
        inc = max(0, action.get("amount", 0) - your_bet_street)
    elif action_type == "all_in":
        inc = stack

    would_be_invested = already_invested + inc
    would_be_pct = would_be_invested / max(1, starting)
    invested_pct = already_invested / max(1, starting)
    pot = max(1, state.get("pot", 0))

    # Count raises this street
    n_raises = state.get("n_raises_this_street", 0)
    facing_re_raise = owed > your_bet_street and your_bet_street > 0

    # Progressive threshold
    if opponents >= 3:
        threshold = 0.30
    elif opponents >= 2:
        threshold = 0.35
    else:
        threshold = 0.45

    # Exemptions
    if stack < 15 * bb:
        return action
    if pot < 10 * bb:
        return action

    # Cumulative investment cap on turn/river
    if street in ("turn", "river") and would_be_pct > threshold:
        if would_be_pct > 0.55 and action_type == "all_in":
            if owed > 0:
                return {"action": "call"}
            if state.get("can_check", False):
                return {"action": "check"}
            return {"action": "fold"}
        if action_type == "raise":
            max_add = int(starting * threshold - already_invested)
            if max_add > 0:
                capped = your_bet_street + max_add
                min_raise = state.get("min_raise_to", capped)
                if capped >= min_raise:
                    return {"action": "raise", "amount": capped}
            return {"action": "call"}

    # Same-street second raise cap
    if n_raises >= 1 and facing_re_raise and action_type == "raise":
        if would_be_pct > 0.25:
            return {"action": "call"}

    # River all-in block
    if street == "river" and action_type == "all_in" and already_invested > 0 and stack >= 15 * bb:
        if owed > 0:
            return {"action": "call"}
        if state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}

    return action


def decide(game_state: dict) -> dict:
    """MyBot 3.0 Guarded C: baseline + pot-escalation guard (no safety veto)."""
    try:
        action = _baseline_decide(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}

    try:
        action = _pot_escalation_guard(game_state, action)
    except Exception:
        pass
    return action
'''

full_code = baseline_code + guard_code
(GUARDED_DIR / "bot.py").write_text(full_code, encoding="utf-8")
print(f"Created mybot_3_0_guarded_c ({len(full_code)} bytes)")
