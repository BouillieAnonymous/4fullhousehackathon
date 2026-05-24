"""Phase 4.7: Dry-run pot-escalation guard against 60 fixtures."""
import json, sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_3_0" / "regression" / "hand_level_fixtures" / "fixtures.json"
OUT_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_3_0" / "experiments" / "phase4_7_guard_dryrun"


def pot_escalation_guard(state, action):
    street = state.get("street", "preflop")
    action_type = action.get("action", "fold")
    # v0 scope: only intercept raise / all-in (NOT calls)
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
    can_check = state.get("can_check", False)
    hero_raised_this_street = state.get("_hero_raised_this_street", False)
    hero_raise_count_street = state.get("_hero_raise_count_street", 0)

    # Incremental cost of this action
    inc = 0
    if action_type == "call":
        inc = max(0, owed - your_bet_street)
    elif action_type == "raise":
        inc = max(0, action.get("amount", 0) - your_bet_street)
    elif action_type == "all_in":
        inc = stack

    would_be_invested = already_invested + inc
    would_be_pct = would_be_invested / max(1, starting)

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
    pot = max(1, state.get("pot", 0))
    if pot < 10 * bb:
        return action

    facing_re_raise = owed > your_bet_street and your_bet_street > 0

    # Guard: cumulative investment cap on turn/river
    if street in ("turn", "river") and would_be_pct > threshold:
        if would_be_pct > 0.55:
            if action_type == "all_in":
                return {"action": "call"} if owed > 0 else ({"action": "check"} if can_check else {"action": "fold"})
            return {"action": "fold"}
        if action_type == "raise":
            max_add = int(starting * threshold - already_invested)
            if max_add > 0:
                return {"action": "raise", "amount": your_bet_street + max_add}
            return {"action": "call"}
        if action_type == "call" and inc > starting * 0.12:
            return {"action": "fold"}
        # allow small calls, fold large ones

    # Same-street second raise cap
    if hero_raised_this_street and facing_re_raise and action_type == "raise":
        if would_be_pct > 0.25:
            return {"action": "call"}

    # River all-in block
    if street == "river" and action_type == "all_in" and already_invested > 0 and stack >= 15 * bb:
        return {"action": "call"} if owed > 0 else ({"action": "check"} if can_check else {"action": "fold"})

    # Flop third-raise block
    if street == "flop" and hero_raise_count_street >= 2 and facing_re_raise:
        return {"action": "call"} if owed > 0 else ({"action": "check"} if can_check else {"action": "fold"})

    return action


def simulate_fixture(fixture):
    actions = fixture.get("hero_actions", [])
    if not actions:
        return {"hit": False, "triggers": []}

    state = {
        "street": "preflop", "your_bet_this_street": 0, "your_bet_total": 0,
        "your_stack": 10000, "pot": fixture.get("pot", 200), "amount_owed": 0,
        "big_blind": 50, "opponents_at_table": 6, "can_check": True,
        "_hero_raised_this_street": False, "_hero_raise_count_street": 0,
    }

    triggers = []
    hr = False; hrc = 0

    for i, a in enumerate(actions):
        act = a.get("action", "fold"); amt = a.get("amount", 0) or 0; st = a.get("street", "preflop")

        if st != state["street"]:
            state["street"] = st; state["your_bet_this_street"] = 0; state["amount_owed"] = 0
            hr = False; hrc = 0

        # Infer opponent action between hero actions
        if hr and act in ("raise", "all_in"):
            state["amount_owed"] = state["your_bet_this_street"] * 3
        elif state["your_bet_this_street"] > 0 and act in ("call", "raise", "all_in"):
            state["amount_owed"] = state["your_bet_this_street"] * 2

        state["_hero_raised_this_street"] = hr
        state["_hero_raise_count_street"] = hrc

        # Apply action to state
        inc = max(1, amt - state["your_bet_this_street"]) if act in ("call", "raise") else (state["your_stack"] if act == "all_in" else 0)
        if act == "call":
            state["your_bet_this_street"] = amt; state["your_bet_total"] += inc; state["your_stack"] -= inc; state["pot"] += inc * 2; state["amount_owed"] = 0
        elif act == "raise":
            hr = True; hrc += 1; state["your_bet_this_street"] = amt; state["your_bet_total"] += inc; state["your_stack"] -= inc; state["pot"] += inc; state["amount_owed"] = 0
        elif act == "all_in":
            hr = True; hrc += 1; state["your_bet_this_street"] += state["your_stack"]; state["your_bet_total"] += state["your_stack"]; state["pot"] += state["your_stack"]; state["your_stack"] = 0
        elif act == "fold":
            break

        proposed = {"action": act, "amount": amt}
        modified = pot_escalation_guard(state, proposed)
        if modified != proposed:
            triggers.append({
                "step": i, "street": st, "original": act, "original_amount": amt,
                "modified": modified.get("action"), "modified_amount": modified.get("amount"),
                "would_be_pct": state["your_bet_total"] / max(1, state["your_stack"] + state["your_bet_total"] + state["your_bet_this_street"]),
            })

    return {"hit": len(triggers) > 0, "trigger_count": len(triggers), "triggers": triggers, "action_count": len(actions)}


def main():
    print("=== Phase 4.7: Guard Dry-Run on Fixtures ===")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(FIXTURES_PATH, encoding="utf-8") as f:
        fixtures = json.load(f)

    negs = [f for f in fixtures if f.get("negative")]
    pos = [f for f in fixtures if not f.get("negative")]
    neg_results = []; pos_results = []

    for f in negs:
        r = simulate_fixture(f)
        r.update({"fixture_id": f["fixture_id"], "tags": f.get("tags", []), "pool": f.get("pool", ""), "line": f.get("line", "")})
        neg_results.append(r)
    for f in pos:
        r = simulate_fixture(f)
        r.update({"fixture_id": f["fixture_id"], "pool": f.get("pool", "")})
        pos_results.append(r)

    neg_hit = sum(1 for r in neg_results if r["hit"])
    pos_hit = sum(1 for r in pos_results if r["hit"])
    neg_total_triggers = sum(r["trigger_count"] for r in neg_results)

    print(f"Negatives: {neg_hit}/{len(negs)} hit ({neg_total_triggers} total triggers)")
    print(f"Positives: {pos_hit}/{len(pos)} hit (should be 0)")

    tag_hits = Counter()
    for r in neg_results:
        if r["hit"]:
            for t in r["tags"]:
                tag_hits[t] += 1
    print(f"Tag coverage: {dict(tag_hits.most_common(8))}")

    missed = [r for r in neg_results if not r["hit"]]
    if missed:
        print(f"\nMissed ({len(missed)}):")
        for r in missed:
            print(f"  {r['fixture_id']}: tags={r['tags'][:3]}, pool={r['pool']}, actions={r['action_count']}")

    fp = [r for r in pos_results if r["hit"]]
    if fp:
        print(f"\nFalse positive: {len(fp)}")
        for r in fp:
            print(f"  {r['fixture_id']}: {r['triggers']}")

    pool_hits = Counter(); pool_total = Counter()
    for r in neg_results:
        pool_total[r["pool"]] += 1
        if r["hit"]: pool_hits[r["pool"]] += 1
    print(f"\nPer-pool: {', '.join(f'{p}: {pool_hits[p]}/{pool_total[p]}' for p in sorted(pool_total))}")

    # Save
    wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
    wj(OUT_DIR / "dryrun_results.json", {
        "negatives": neg_results, "positives": pos_results,
        "summary": {"neg_total": len(negs), "neg_hit": neg_hit, "neg_trigger_count": neg_total_triggers,
                    "pos_total": len(pos), "pos_hit": pos_hit, "missed": len(missed),
                    "tag_coverage": dict(tag_hits), "per_pool": {p: f"{pool_hits[p]}/{pool_total[p]}" for p in pool_total}},
    })

    safe = pos_hit == 0
    neg_rate = neg_hit / len(negs) * 100 if negs else 0
    print(f"\n=== Verdict ===")
    if neg_rate >= 60 and safe:
        print(f"PASS: {neg_hit}/{len(negs)} ({neg_rate:.0f}%) hit, 0 false positives")
    elif safe:
        print(f"PARTIAL: {neg_hit}/{len(negs)} ({neg_rate:.0f}%) hit, 0 false positives. Missed {len(missed)}.")
    else:
        print(f"FAIL: {pos_hit} positive controls falsely blocked")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
