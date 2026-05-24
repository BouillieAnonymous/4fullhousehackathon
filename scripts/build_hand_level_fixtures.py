"""Phase 4.5: Build hand-level regression fixtures from Phase 4.3/4.4 forensics."""
import json, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
MYBOT30_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "regression" / "hand_level_fixtures"

SOURCES = {
    "phase4_3": {
        "C": MYBOT30_DIR / "experiments" / "phase4_3_hand_forensics" / "worst_hands.json",
    },
    "phase4_4": {
        "A": MYBOT30_DIR / "experiments" / "phase4_4_ab_hand_forensics" / "a_worst_hands.json",
        "B": MYBOT30_DIR / "experiments" / "phase4_4_ab_hand_forensics" / "b_worst_hands.json",
    },
}

# These full match log dirs have ALL hands (not just worst), for positive controls
FULL_LOG_DIRS = {
    "phase4_3_C": MYBOT30_DIR / "experiments" / "phase4_3_hand_forensics" / "match_logs",
    "phase4_4_A": MYBOT30_DIR / "experiments" / "phase4_4_ab_hand_forensics" / "match_logs",
    "phase4_4_B": MYBOT30_DIR / "experiments" / "phase4_4_ab_hand_forensics" / "match_logs",
}


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def classify_hand(hand):
    """Standard tags for a hand record."""
    tags = []
    delta = hand.get("hand_delta", 0)
    actions = hand.get("hero_actions", [])
    n = len(actions)
    has_raise = any("raise" in a.get("action", "") for a in actions)
    has_fold = any("fold" in a.get("action", "") for a in actions)
    has_allin = any("all_in" in a.get("action", "") for a in actions)
    showdown = hand.get("showdown", False)
    street = hand.get("street_ended", "?")
    pot = hand.get("pot", 0)
    raise_count = sum(1 for a in actions if "raise" in a.get("action", ""))

    chain = " → ".join(f"{a.get('street','?')}:{a.get('action','?')}" for a in actions)

    if has_raise and has_fold and not showdown and delta <= -700:
        tags.append("raise_fold_disaster")
    if has_allin and delta < 0:
        tags.append("all_in_overcommit")
    if not has_raise and not has_fold and delta <= -1000 and not showdown:
        tags.append("passive_call_down")
    if showdown and delta <= -1000:
        tags.append("large_pot_showdown_loss")
    if not showdown and delta <= -1000:
        tags.append("non_showdown_large_loss")
    if street == "river" and has_fold and delta <= -1000:
        tags.append("river_fold_after_large_investment")
    if raise_count >= 2 and delta <= -1500:
        tags.append("multi_street_commitment")
    if pot >= 5000 and delta <= -2000:
        tags.append("large_pot_loss")
    if "turn" in chain and "raise" in chain and raise_count >= 2 and delta <= -2000:
        tags.append("turn_raise_war")
    if "river" in chain and "raise" in chain and delta <= -2000:
        tags.append("river_raise_overcommit")
    if "flop" in chain and "raise" in chain and "raise" in chain and raise_count >= 2 and "flop" in chain:
        tags.append("flop_raise_war")
    if n >= 4 and delta <= -1500:
        tags.append("late_street_overcommit")
    if not tags:
        tags.append("variance_cooler")

    # expected guard behavior
    if "all_in_overcommit" in tags:
        guard = "block_river_all_in"
    elif "turn_raise_war" in tags or "flop_raise_war" in tags:
        guard = "block_second_large_raise"
    elif "river_raise_overcommit" in tags:
        guard = "cap_raise_size"
    elif "raise_fold_disaster" in tags:
        guard = "downgrade_raise_to_call"
    elif "multi_street_commitment" in tags:
        guard = "cap_raise_size"
    else:
        guard = "insufficient_data"

    return tags, guard


def extract_negative_fixtures():
    fixtures = []
    fixture_id_counter = 0

    for phase, lines in SOURCES.items():
        for line_name, path in lines.items():
            if not path.exists():
                print(f"  SKIP {phase}/{line_name}: file not found")
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            for role in ["baseline", "hybrid"]:
                hands = data.get(role, [])
                if not hands:
                    role2 = role + "_top20"
                    hands = data.get(role2, data.get("baseline_top20", data.get("original_top20", [])))
                if not hands:
                    continue
                for h in hands[:10]:  # Top 10 per line-role
                    tags, guard = classify_hand(h)
                    if "variance_cooler" in tags and len(tags) == 1:
                        continue  # skip pure variance
                    fixture_id_counter += 1
                    actions = h.get("hero_actions", [])
                    # Parse action strings like "raise(1023)" into structured
                    parsed = []
                    for a in actions:
                        act = a.get("action", "") if isinstance(a, dict) else str(a)
                        street = a.get("street", "") if isinstance(a, dict) else ""
                        amt = 0
                        if "(" in act:
                            try:
                                parts = act.split("(")
                                act_name = parts[0]
                                amt = int(parts[1].rstrip(")"))
                            except:
                                act_name = act
                        else:
                            act_name = act
                        parsed.append({"street": street, "action": act_name, "amount": amt})

                    fixture = {
                        "fixture_id": f"neg_{phase}_{line_name}_{role}_{fixture_id_counter:03d}",
                        "source_phase": phase,
                        "line": line_name,
                        "candidate": h.get("candidate", f"{line_name}_{role}"),
                        "baseline_or_hybrid": "baseline" if "baseline" in role else "hybrid",
                        "pool": h.get("pool", "?"),
                        "seed": h.get("seed", 0),
                        "round": h.get("round", 0),
                        "hand_num": h.get("hand_num"),
                        "match_id": h.get("match_id", ""),
                        "hand_delta": h.get("hand_delta", 0),
                        "pot": h.get("pot", 0),
                        "showdown": h.get("showdown", False),
                        "street_ended": h.get("street_ended", "?"),
                        "hero_actions": parsed,
                        "action_chain": " → ".join(f"{a['street']}:{a['action']}({a['amount']})" if a['amount'] else f"{a['street']}:{a['action']}" for a in parsed),
                        "tags": tags,
                        "responsibility": "baseline_core_issue",
                        "diagnosis": f"{', '.join(tags)} — late-street overcommit pattern on {h.get('pool','?')} pool",
                        "expected_guard_behavior": guard,
                        "must_not_regress": True,
                        "negative": True,
                        "data_quality": {
                            "has_action_chain": True,
                            "has_cards": False,
                            "has_board": False,
                            "state_level_replayable": False,
                        },
                    }
                    fixtures.append(fixture)

    return fixtures


def extract_positive_controls():
    """Extract positive control hands from full match logs."""
    positives = []
    counter = 0

    for source_name, log_dir in FULL_LOG_DIRS.items():
        if not log_dir.exists():
            continue
        # Walk through all match JSONs
        for candidate_dir in log_dir.iterdir():
            if not candidate_dir.is_dir():
                continue
            for pool_dir in candidate_dir.iterdir():
                if not pool_dir.is_dir():
                    continue
                for match_file in sorted(pool_dir.glob("match_*.json")):
                    try:
                        match = json.loads(match_file.read_text(encoding="utf-8"))
                    except:
                        continue
                    # Find the target bot (starts with mybot_)
                    target = None
                    for bot in (match.get("chip_delta") or {}).keys():
                        if "mybot" in bot.lower():
                            target = bot
                            break
                    if not target:
                        continue
                    hands = match.get("hands", []) or []
                    running = 10000
                    for hand in hands:
                        fs = hand.get("final_stacks") or {}
                        end = int(fs.get(target, running))
                        delta = end - running
                        running = end
                        if delta >= 1500 and not hand.get("showdown", False):
                            # Non-showdown big win = profitable aggression
                            events = hand.get("events", []) or []
                            actions = []
                            has_raise = False
                            for e in events:
                                if e.get("type") == "action" and e.get("bot_id") == target:
                                    a = e.get("action", "?")
                                    amt = e.get("amount", 0)
                                    actions.append({"street": e.get("street", "?"), "action": f"{a}({amt})" if amt and a not in ("check","fold") else a})
                                    if a == "raise":
                                        has_raise = True
                            if has_raise and counter < 20:
                                counter += 1
                                positives.append({
                                    "fixture_id": f"pos_{source_name}_{counter:03d}",
                                    "source_phase": "phase4_3" if "C" in source_name else "phase4_4",
                                    "line": source_name.split("_")[-1],
                                    "source": source_name,
                                    "pool": match_file.parent.parent.name if match_file.parent.parent else "?",
                                    "hand_delta": delta,
                                    "pot": hand.get("pot", 0),
                                    "showdown": False,
                                    "street_ended": hand.get("street", "?"),
                                    "hero_actions": actions,
                                    "action_chain": " → ".join(f"{a['street']}:{a['action']}" for a in actions),
                                    "tags": ["positive_value_raise", "positive_pressure_raise"],
                                    "responsibility": "positive_control",
                                    "expected_guard_behavior": "allow_positive_value_raise",
                                    "must_not_regress": True,
                                    "negative": False,
                                    "data_quality": {
                                        "has_action_chain": True,
                                        "has_cards": False,
                                        "has_board": False,
                                        "state_level_replayable": False,
                                    },
                                })
    return positives


def main():
    print("=== Phase 4.5: Build Hand-Level Regression Fixtures ===")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    negatives = extract_negative_fixtures()
    positives = extract_positive_controls()

    print(f"Negative fixtures: {len(negatives)}")
    print(f"Positive controls: {len(positives)}")

    # Coverage
    lines_covered = set(f["line"] for f in negatives)
    pools_covered = set(f["pool"] for f in negatives)
    patterns = Counter()
    for f in negatives:
        for t in f["tags"]:
            patterns[t] += 1

    print(f"Lines covered: {lines_covered}")
    print(f"Pools covered: {pools_covered}")
    print(f"Top patterns: {dict(patterns.most_common(6))}")

    all_fixtures = negatives + positives

    # Validate
    ids = [f["fixture_id"] for f in all_fixtures]
    if len(ids) != len(set(ids)):
        print("ERROR: duplicate fixture IDs")
        return 1

    for f in negatives:
        if f["hand_delta"] >= 0:
            print(f"ERROR: negative fixture {f['fixture_id']} has non-negative delta {f['hand_delta']}")
            return 1
        if not f["tags"]:
            print(f"ERROR: {f['fixture_id']} has no tags")
            return 1

    for f in positives:
        if f["hand_delta"] <= 0:
            print(f"ERROR: positive fixture {f['fixture_id']} has non-positive delta {f['hand_delta']}")
            return 1

    # Save
    write_json(OUT_DIR / "fixtures.json", all_fixtures)
    write_json(OUT_DIR / "negative_fixtures.json", negatives)
    write_json(OUT_DIR / "positive_controls.json", positives)

    # Manifest
    manifest = {
        "total_fixtures": len(all_fixtures),
        "negative_fixtures": len(negatives),
        "positive_controls": len(positives),
        "lines_covered": sorted(lines_covered),
        "pools_covered": sorted(pools_covered),
        "pattern_coverage": dict(patterns.most_common()),
        "line_coverage": {
            "A": sum(1 for f in negatives if f["line"] == "A"),
            "B": sum(1 for f in negatives if f["line"] == "B"),
            "C": sum(1 for f in negatives if f["line"] == "C"),
        },
        "pool_coverage": {p: sum(1 for f in negatives if f["pool"] == p) for p in pools_covered},
        "positive_controls_note": "Extracted from non-showdown big wins with aggressive actions. Board/cards not logged.",
        "data_level": "ledger-level",
        "state_level_replayable": False,
    }
    write_json(OUT_DIR / "manifest.json", manifest)

    # Report
    lines = [
        "# Phase 4.5 Hand-Level Regression Fixtures",
        "",
        "## 1. Executive Summary",
        f"- Negative fixtures: {len(negatives)}",
        f"- Positive controls: {len(positives)}",
        f"- Lines covered: {', '.join(sorted(lines_covered))}",
        f"- Pools covered: {', '.join(sorted(pools_covered))}",
        f"- State-level replayable: **NO** (ledger-level only, no board/cards)",
        "",
        "## 2. Pattern Coverage",
        "| Pattern | Count |",
        "|---|---|",
    ]
    for pat, count in patterns.most_common():
        lines.append(f"| {pat} | {count} |")

    lines.extend([
        "",
        "## 3. Line Coverage",
        "| Line | Negative Fixtures |",
        "|---|---|",
    ])
    for ln in ["A", "B", "C"]:
        lines.append(f"| {ln} | {manifest['line_coverage'][ln]} |")

    lines.extend([
        "",
        "## 4. Pool Coverage",
        "| Pool | Count |",
        "|---|---|",
    ])
    for pool, count in sorted(manifest["pool_coverage"].items()):
        lines.append(f"| {pool} | {count} |")

    lines.extend([
        "",
        "## 5. Top 10 Representative Fixtures",
        "",
        "| # | ID | Line | Pool | Δ | Action Chain | Guard |",
        "|---|---|---|---:|---|",
    ])
    worst = sorted(negatives, key=lambda f: f["hand_delta"])[:10]
    for i, f in enumerate(worst, 1):
        chain = f["action_chain"][:80]
        lines.append(f"| {i} | {f['fixture_id']} | {f['line']} | {f['pool']} | {f['hand_delta']:+d} | {chain} | {f['expected_guard_behavior']} |")

    lines.extend([
        "",
        "## 6. Positive Controls",
        f"- Count: {len(positives)}",
        "- All from non-showdown profitable aggressive actions (delta >= 1500)",
        "- Expected guard behavior: `allow_positive_value_raise`",
        "- Purpose: prevent future overcommit guard from killing ALL turn/river raises",
    ])
    if len(positives) < 8:
        lines.append("- **WARNING: Positive controls insufficient.** Recommend dedicated extraction run.")
    for i, f in enumerate(positives[:5], 1):
        lines.append(f"  {i}. {f['fixture_id']}: Δ=+{f['hand_delta']}, {f['pool']}, {f['action_chain'][:80]}")

    lines.extend([
        "",
        "## 7. Limitations",
        "- **Ledger-level only.** Fixtures have action chains but no board cards, hero cards, or full game state.",
        "- Cannot deterministically replay bot decisions from these fixtures.",
        "- Positive controls are sparse because existing logs focused on worst hands, not best hands.",
        "- These fixtures are for guard design and regression labeling, not final proof.",
        "- Board texture, hand strength, and equity context are MISSING from all fixtures.",
        "",
        "## 8. Next Step",
        "",
        "Recommendation: **Phase 4.6 Pot-Escalation Guard Design**",
        "- Use these fixtures as test cases for a late-street raise sizing / re-raise guard",
        "- Do NOT implement guard in this phase",
        "- First design the guard in a spec document, then implement",
    ])

    (OUT_DIR / "fixture_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # README
    readme = [
        "# Hand-Level Regression Fixtures (Ledger-Level)",
        "",
        "These fixtures are extracted from Phase 4.3 and 4.4 hand-level forensics.",
        "They capture the worst hands from A/B/C baseline and hybrid candidates.",
        "",
        "**IMPORTANT: These are ledger-level fixtures.** They contain action chains and deltas",
        "but do NOT contain board cards, hero cards, or full game state. They cannot be used",
        "for deterministic state-level replay.",
        "",
        "## Files",
        "- `fixtures.json` — all fixtures (negative + positive)",
        "- `negative_fixtures.json` — negative fixtures only (hand_delta < 0)",
        "- `positive_controls.json` — positive controls (hand_delta > 0, must allow)",
        "- `manifest.json` — coverage summary",
        "- `fixture_report.md` — full report",
        "",
        "## Usage",
        "Future pot-escalation guard design should:",
        "1. Pass all negative fixtures (i.e., same action patterns should NOT recur)",
        "2. Pass all positive controls (i.e., profitable raises should NOT be blocked)",
        "3. Be validated at ledger-level (same seeds/pools, compare hand deltas)",
    ]
    (OUT_DIR / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    print(f"\nOutput: {OUT_DIR}")
    print("Validate: python scripts/validate_hand_level_fixtures.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
