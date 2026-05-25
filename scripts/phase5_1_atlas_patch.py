"""Phase 5.1: Atlas Integrity Patch — min_count, cap_raise fix, wbp fix, telemetry."""
import json, shutil
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
BOTS_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
ATLAS_DIR = MYBOT30_DIR / "experiments" / "phase5_atlas"
BOT_DIR = BOTS_DIR / "mybot_3_0_atlas_c"
DATA_DIR = BOT_DIR / "data"
MIN_COUNT = 15

# ── 1. Rebuild atlas with min_count ──
with open(ATLAS_DIR / "combined_telemetry.json", encoding="utf-8") as f:
    rows = json.load(f)

actions = [r for r in rows if r.get("action_type") in ("raise", "all_in")]


def wbp_bucket(v):
    if v < 0.10: return 0
    if v < 0.20: return 1
    if v < 0.30: return 2
    if v < 0.50: return 3
    return 4


atlas = defaultdict(lambda: {"count": 0, "total_delta": 0, "neg": 0, "pos": 0})
for r in actions:
    street = r.get("street", "?")
    act = r.get("action_type", "?")
    wb = wbp_bucket(r.get("would_be_pct", 0))
    opp = "multi" if r.get("opponents", 2) >= 3 else ("hu" if r.get("opponents", 2) <= 1 else "3way")
    key = f"{street}|{act}|wbp_{wb}|{opp}"
    atlas[key]["count"] += 1
    atlas[key]["total_delta"] += r.get("hand_delta", 0)
    if r.get("hand_delta", 0) > 0: atlas[key]["pos"] += 1
    if r.get("hand_delta", 0) < 0: atlas[key]["neg"] += 1

rules = []
for key, s in sorted(atlas.items()):
    if s["count"] < MIN_COUNT:
        continue
    street, act, wbp_str, opp = key.split("|")
    wb = int(wbp_str.split("_")[1])
    avg = s["total_delta"] / s["count"]
    neg_rate = s["neg"] / s["count"] if s["count"] else 0
    pos_rate = s["pos"] / s["count"] if s["count"] else 0
    if avg < -800 and neg_rate > 0.40:
        decision = "block"
    elif avg < -300 and neg_rate > 0.30:
        decision = "downgrade_to_call"
    elif avg < 0 and street in ("turn", "river") and wb >= 2:
        decision = "downgrade_to_call"
    else:
        decision = "allow"
    rules.append({
        "key": key, "street": street, "action": act, "wbp_bucket": wb, "opp": opp,
        "count": s["count"], "avg_delta": round(avg, 1),
        "neg_rate": round(neg_rate, 2), "pos_rate": round(pos_rate, 2),
        "decision": decision,
    })

non_allow = [r for r in rules if r["decision"] != "allow"]
print(f"Atlas v1: {len(non_allow)} non-allow rules of {len(rules)} (min_count={MIN_COUNT})")
for r in non_allow:
    print(f"  [{r['decision']:20s}] {r['street']:8s} {r['action']:6s} wbp={r['wbp_bucket']} {r['opp']:5s} | n={r['count']:3d} avg={r['avg_delta']:+7.1f} neg={r['neg_rate']:.0%} pos={r['pos_rate']:.0%}")

atlas_data = {
    "version": "atlas_v1", "min_count": MIN_COUNT,
    "num_events": len(actions), "rules": rules,
    "wbp_bucket_names": ["0-10%", "10-20%", "20-30%", "30-50%", "50%+"],
}
ATLAS_DIR.mkdir(parents=True, exist_ok=True)
with open(ATLAS_DIR / "strategy_atlas.json", "w", encoding="utf-8") as f:
    json.dump(atlas_data, f, indent=2, ensure_ascii=False)

# ── 2-4. Fix bot ──
DATA_DIR.mkdir(parents=True, exist_ok=True)
shutil.copy(ATLAS_DIR / "strategy_atlas.json", DATA_DIR / "strategy_atlas.json")

baseline = (BOTS_DIR / "mybot_v5_candidate" / "bot.py").read_text(encoding="utf-8")
for line in baseline.split("\n"):
    if line.strip().startswith("BOT_NAME"):
        baseline = baseline.replace(line, 'BOT_NAME = "ATLAS_C_V1"')
        break
baseline = baseline.replace(
    "def decide(game_state: dict) -> dict:",
    "def _baseline_decide(game_state: dict) -> dict:",
)

guard_code = '''# ===== Strategy Atlas Guard v1 =====
import os as _os, json as _json

_ATLAS_DIR = _os.environ.get("BOT_DATA_DIR", _os.path.join(_os.path.dirname(__file__), "data"))
with open(_os.path.join(_ATLAS_DIR, "strategy_atlas.json"), encoding="utf-8") as _f:
    _ATLAS = _json.load(_f)
_NON_ALLOW = [r for r in _ATLAS["rules"] if r["decision"] != "allow"]
_ATLAS_TELEMETRY = []

def _wbp_bucket(would_be_pct):
    if would_be_pct < 0.10: return 0
    if would_be_pct < 0.20: return 1
    if would_be_pct < 0.30: return 2
    if would_be_pct < 0.50: return 3
    return 4

def _atlas_guard(state, action):
    action_type = action.get("action", "fold")
    if action_type not in ("raise", "all_in"):
        return action

    street = state.get("street", "preflop")
    stack = state.get("your_stack", 10000)
    cur_bet = state.get("current_bet", 0)
    amount = action.get("amount", 0) or 0

    # Fix 3: better wbp — parse action_log for hero contributions
    total_invested = 0
    action_log = state.get("action_log", []) or []
    for entry in action_log:
        if isinstance(entry, dict) and entry.get("player") == "hero":
            amt = entry.get("amount", 0) or 0
            act = entry.get("action", "")
            if act in ("call", "raise", "bet", "all_in", "post", "small_blind", "big_blind"):
                total_invested += amt
    if total_invested == 0:
        total_invested = max(0, 10000 - stack - cur_bet)

    inc = max(0, amount - cur_bet) if action_type == "raise" else (stack if action_type == "all_in" else 0)
    wbp = (total_invested + inc) / max(1, total_invested + inc + stack)
    wb = _wbp_bucket(wbp)
    opp_count = max(1, state.get("opponents_at_table", 6) - 1)
    opp = "multi" if opp_count >= 3 else ("hu" if opp_count <= 1 else "3way")

    for rule in _NON_ALLOW:
        if (rule["street"] == street and rule["action"] == action_type and
            rule["wbp_bucket"] == wb and rule["opp"] == opp):
            decision = rule["decision"]
            # Fix 4: telemetry
            _ATLAS_TELEMETRY.append({
                "hand_id": state.get("hand_id", ""),
                "street": street, "action_type": action_type, "amount": amount,
                "wbp": round(wbp, 3), "wbp_bucket": wb, "rule_key": rule["key"],
                "original": action_type, "decision": decision,
                "total_invested": total_invested, "inc": inc, "stack": stack,
            })
            if decision == "block":
                if state.get("amount_owed", 0) > 0:
                    return {"action": "call"}
                if state.get("can_check", False):
                    return {"action": "check"}
                return {"action": "fold"}
            elif decision == "downgrade_to_call":
                if state.get("amount_owed", 0) > 0:
                    return {"action": "call"}
                return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}
            elif decision == "cap_raise":
                # Fix 2: use local vars cur_bet, total_invested
                capped = cur_bet + max(0, int(total_invested * 0.4))
                min_r = state.get("min_raise_to", capped)
                if capped >= min_r:
                    return {"action": "raise", "amount": capped}
                return {"action": "call"}
    return action

def decide(game_state: dict) -> dict:
    try:
        action = _baseline_decide(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}
    try:
        action = _atlas_guard(game_state, action)
    except Exception:
        pass
    return action
'''

(BOT_DIR / "bot.py").write_text(baseline + guard_code, encoding="utf-8")
print("Atlas-C v1 bot rebuilt")

# ── Validate ──
try:
    compile(baseline + guard_code, str(BOT_DIR / "bot.py"), "exec")
    print("compile: OK")
except Exception as e:
    print(f"compile FAIL: {e}")
