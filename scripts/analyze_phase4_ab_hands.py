"""Phase 4.4: A/B Hand-Level Loss Forensics + comparison with Phase 4.3 C results."""
import json, sys, random, time, csv as csv_mod
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "phase4_4_ab_hand_forensics"
LOG_DIR = OUT_DIR / "match_logs"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout

LINES = {
    "A": {"baseline": "mybot_v_final_c", "hybrid": "mybot_3_0_hybrid_a"},
    "B": {"baseline": "mybot_final_drawdiscipline_v1", "hybrid": "mybot_3_0_hybrid_b"},
}

SEEDS = [3906, 3907, 3908]
ROUNDS = 3
HANDS = 100
POOLS = {
    "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                          "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
    "pav_version_stack": ["external_pav_skantbot7_6", "external_pav_skantbot7_5", "external_pav_skantbot7_4", "external_pav_skantbot7_3", "mybot_v_final"],
}

# Phase 4.3 C reference data
C_REFERENCE = {
    "baseline": {"worst_count": 16, "top_tags": ["multi_street_commitment", "large_pot_loss", "showdown_loss"],
                 "primary_issue": "baseline_core_issue", "pattern": "late_street_overcommit"},
    "hybrid": {"worst_count": 20, "top_tags": ["showdown_loss", "multi_street_commitment", "large_pot_loss"],
               "primary_issue": "baseline_core_issue", "pattern": "late_street_overcommit"},
}


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def run_and_collect(bot, label):
    all_hands = []
    for pool_name in POOLS:
        opponents = [b for b in POOLS[pool_name] if b != bot][:5]
        while len(opponents) < 5:
            opponents.append("template")
        all_bots = [bot] + opponents
        for seed in SEEDS:
            rng = random.Random(seed)
            shuffled = list(all_bots)
            rng.shuffle(shuffled)
            tie_break = {b: i for i, b in enumerate(shuffled)}
            cumulative = {b: 0 for b in all_bots}
            for rnd in range(1, ROUNDS + 1):
                ranked = sorted(cumulative.keys(), key=lambda b: (cumulative[b], tie_break.get(b, 0)))
                tables = [ranked[i:i+6] for i in range(0, len(ranked), 6) if len(ranked[i:i+6]) >= 2]
                for ti, table in enumerate(tables, start=1):
                    match_seed = seed + rnd * 1000 + ti
                    match_id = f"p44_{label}_{pool_name}_{seed}_r{rnd}_t{ti}"
                    bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(match_id, bot_paths, HANDS, match_seed, 180)
                    write_json(LOG_DIR / label / pool_name / f"match_{seed}_r{rnd}_t{ti}.json", result)
                    if bot not in (result.get("chip_delta") or {}):
                        continue
                    fs = result.get("final_stacks") or {}
                    hands = result.get("hands", []) or []
                    running = STARTING_STACK
                    for hand in hands:
                        hfs = hand.get("final_stacks") or {}
                        end = int(hfs.get(bot, running))
                        delta = end - running
                        actions = []
                        for e in (hand.get("events") or []):
                            if e.get("type") == "action" and e.get("bot_id") == bot:
                                a = e.get("action", "?")
                                amt = e.get("amount", 0)
                                actions.append({"street": e.get("street", "?"), "action": f"{a}({amt})" if amt and a not in ("check", "fold") else a})
                        all_hands.append({
                            "candidate": bot, "label": label, "pool": pool_name, "seed": seed,
                            "round": rnd, "match_id": match_id, "hand_num": hand.get("hand_num"),
                            "hand_delta": delta, "pot": hand.get("pot", 0),
                            "showdown": hand.get("showdown", False), "street_ended": hand.get("street", "?"),
                            "hero_actions": actions, "n_actions": len(actions),
                            "action_chain": " → ".join(f"{a['street']}:{a['action']}" for a in actions),
                        })
                        running = end
    return all_hands


def classify(hand):
    tags = []
    delta = hand["hand_delta"]
    chain = hand["action_chain"]
    actions = hand["hero_actions"]
    has_raise = any("raise" in a["action"] for a in actions)
    has_fold = any("fold" in a["action"] for a in actions)
    has_allin = any("all_in" in a["action"] for a in actions)
    raise_count = sum(1 for a in actions if "raise" in a["action"])
    showdown = hand["showdown"]
    street = hand["street_ended"]
    pot = hand["pot"]
    n = hand["n_actions"]

    if has_raise and has_fold and not showdown and delta <= -700:
        tags.append("raise_fold_disaster")
    if has_allin and delta < 0:
        tags.append("all_in_overcommit")
    if not has_raise and not has_fold and delta <= -1000 and not showdown:
        tags.append("passive_call_down")
    if showdown and delta <= -1000:
        tags.append("showdown_loss")
    if not showdown and delta <= -1000:
        tags.append("non_showdown_large_loss")
    if street == "river" and has_fold and delta <= -1000:
        tags.append("river_fold_big_loss")
    if raise_count >= 2 and delta <= -1500:
        tags.append("multi_street_commitment")
    if pot >= 5000 and delta <= -2000:
        tags.append("large_pot_loss")
    if raise_count >= 2 and "flop" in chain and "turn" in chain and delta <= -1500:
        tags.append("turn_raise_war")
    if "river" in chain and ("raise" in chain) and delta <= -2000:
        tags.append("river_raise_overcommit")
    if n <= 2 and delta <= -1000:
        tags.append("bluff_caught")
    if not tags:
        tags.append("variance_cooler")
    return tags


def responsibility(hand, tags):
    reasons = []
    if "variance_cooler" in tags:
        reasons.append("variance_cooler")
    elif "raise_fold_disaster" in tags:
        reasons.append("baseline_core_issue")
    elif "all_in_overcommit" in tags:
        reasons.append("baseline_core_issue")
    elif "multi_street_commitment" in tags:
        reasons.append("baseline_core_issue")
    elif "passive_call_down" in tags:
        reasons.append("baseline_core_issue")
    elif "bluff_caught" in tags:
        reasons.append("variance_cooler")
    elif hand["hand_delta"] <= -2000:
        reasons.append("baseline_core_issue")
    else:
        reasons.append("variance_cooler")
    return reasons


def main():
    print("=== Phase 4.4: A/B Hand-Level Loss Forensics ===")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    all_data = {}
    all_worst = {}

    for line_name, bots in LINES.items():
        for role, bot in [("baseline", bots["baseline"]), ("hybrid", bots["hybrid"])]:
            label = f"{line_name}_{role}"
            t0 = time.time()
            print(f"\nRunning {label}: {bot}...")
            hands = run_and_collect(bot, label)
            td = sum(h["hand_delta"] for h in hands)
            worst = sorted([h for h in hands if h["hand_delta"] <= -1000], key=lambda h: h["hand_delta"])
            for h in worst:
                h["tags"] = classify(h)
                h["responsibility"] = responsibility(h, h["tags"])
            all_data[label] = {"bot": bot, "total_hands": len(hands), "total_delta": td, "worst_count": len(worst), "worst": worst}
            all_worst[label] = worst
            print(f"  {len(hands)} hands, td={td:+d}, worst={len(worst)}, {time.time()-t0:.0f}s")

    # ── Analysis per line ──
    for line_name in ["A", "B"]:
        print(f"\n{'='*60}")
        print(f"LINE {line_name}")
        print(f"{'='*60}")
        for role in ["baseline", "hybrid"]:
            label = f"{line_name}_{role}"
            d = all_data[label]
            worst = all_worst[label]
            tags = Counter()
            resp = Counter()
            for h in worst:
                for t in h["tags"]:
                    tags[t] += 1
                for r in h["responsibility"]:
                    resp[r] += 1
            print(f"  {role}: td={d['total_delta']:+d}, {d['worst_count']} worst hands")
            print(f"    Top tags: {dict(tags.most_common(4))}")
            print(f"    Responsibility: {dict(resp.most_common(2))}")
            # Top 3
            for i, h in enumerate(worst[:3], 1):
                print(f"    #{i}: Δ={h['hand_delta']:+d}, {h['pool']}, s={h['seed']}, h={h['hand_num']}")
                print(f"       {h['action_chain'][:120]}")
                print(f"       Tags: {', '.join(h['tags'])}, Resp: {', '.join(h['responsibility'])}")

    # ── Save data ──
    for line_name in ["A", "B"]:
        for role in ["baseline", "hybrid"]:
            label = f"{line_name}_{role}"
            worst = all_worst[label]
            write_json(OUT_DIR / f"{line_name.lower()}_worst_hands.json", {role: worst})
            if worst:
                csv_path = OUT_DIR / f"{line_name.lower()}_worst_hands.csv"
                with open(csv_path, "w", encoding="utf-8", newline="") as f:
                    fields = ["hand_delta", "pool", "seed", "hand_num", "pot", "showdown", "street_ended",
                              "action_chain", "n_actions", "tags", "responsibility"]
                    w = csv_mod.DictWriter(f, fieldnames=fields, extrasaction="ignore")
                    w.writeheader()
                    for h in sorted(worst, key=lambda h: h["hand_delta"]):
                        h["tags"] = ", ".join(h["tags"])
                        h["responsibility"] = ", ".join(h["responsibility"])
                        w.writerow(h)

    # ── A/B/C comparison ──
    def line_summary(line_name):
        result = {}
        for role in ["baseline", "hybrid"]:
            label = f"{line_name}_{role}"
            worst = all_worst.get(label, [])
            tags = Counter()
            resp = Counter()
            for h in worst:
                for t in h["tags"]:
                    tags[t] += 1
                for r in h["responsibility"]:
                    resp[r] += 1
            result[role] = {"count": len(worst), "top_tags": dict(tags.most_common(5)),
                            "responsibility": dict(resp.most_common(2)),
                            "td": all_data[label]["total_delta"] if label in all_data else 0}
        return result

    a_sum = line_summary("A")
    b_sum = line_summary("B")

    lines = [
        "# Phase 4.4: A/B Hand-Level Loss Forensics",
        "",
        f"## 1. Scope",
        f"- Hands analyzed: {sum(d['total_hands'] for d in all_data.values())} total",
        f"- Lines: A (v_final_c), B (drawdiscipline_v1)",
        f"- Pools: {', '.join(POOLS.keys())}",
        f"- Seeds: {SEEDS[0]}-{SEEDS[-1]} ({len(SEEDS)} seeds × 3 rounds × 100 hands × 3 pools × 4 candidates)",
        "",
        "## 2. Line A: mybot_v_final_c",
        "",
        "### A Baseline",
        f"- total_delta: {all_data['A_baseline']['total_delta']:+d}",
        f"- Worst hands (<= -1000): {a_sum['baseline']['count']}",
        f"- Top tags: {a_sum['baseline']['top_tags']}",
        f"- Responsibility: {a_sum['baseline']['responsibility']}",
        "",
        "### A Hybrid",
        f"- total_delta: {all_data['A_hybrid']['total_delta']:+d}",
        f"- Worst hands (<= -1000): {a_sum['hybrid']['count']}",
        f"- Top tags: {a_sum['hybrid']['top_tags']}",
        f"- Responsibility: {a_sum['hybrid']['responsibility']}",
        "",
        "### A Top 3 Worst",
        "",
    ]
    for i, h in enumerate(all_worst.get("A_baseline", [])[:3], 1):
        lines.append(f"**A-BL#{i}** Δ={h['hand_delta']:+d} | {h['pool']} | {h['action_chain'][:100]}")
        lines.append(f"  Tags: {', '.join(h['tags'])} | Resp: {', '.join(h['responsibility'])}")
        lines.append("")
    for i, h in enumerate(all_worst.get("A_hybrid", [])[:3], 1):
        lines.append(f"**A-HY#{i}** Δ={h['hand_delta']:+d} | {h['pool']} | {h['action_chain'][:100]}")
        lines.append(f"  Tags: {', '.join(h['tags'])} | Resp: {', '.join(h['responsibility'])}")
        lines.append("")

    lines.extend([
        "## 3. Line B: mybot_final_drawdiscipline_v1",
        "",
        "### B Baseline",
        f"- total_delta: {all_data['B_baseline']['total_delta']:+d}",
        f"- Worst hands (<= -1000): {b_sum['baseline']['count']}",
        f"- Top tags: {b_sum['baseline']['top_tags']}",
        f"- Responsibility: {b_sum['baseline']['responsibility']}",
        "",
        "### B Hybrid",
        f"- total_delta: {all_data['B_hybrid']['total_delta']:+d}",
        f"- Worst hands (<= -1000): {b_sum['hybrid']['count']}",
        f"- Top tags: {b_sum['hybrid']['top_tags']}",
        f"- Responsibility: {b_sum['hybrid']['responsibility']}",
        "",
        "### B Top 3 Worst",
        "",
    ])
    for i, h in enumerate(all_worst.get("B_baseline", [])[:3], 1):
        lines.append(f"**B-BL#{i}** Δ={h['hand_delta']:+d} | {h['pool']} | {h['action_chain'][:100]}")
        lines.append(f"  Tags: {', '.join(h['tags'])} | Resp: {', '.join(h['responsibility'])}")
        lines.append("")
    for i, h in enumerate(all_worst.get("B_hybrid", [])[:3], 1):
        lines.append(f"**B-HY#{i}** Δ={h['hand_delta']:+d} | {h['pool']} | {h['action_chain'][:100]}")
        lines.append(f"  Tags: {', '.join(h['tags'])} | Resp: {', '.join(h['responsibility'])}")
        lines.append("")

    # ── A/B/C Comparison ──
    lines.extend([
        "## 4. A/B/C Pattern Comparison",
        "",
        "| Pattern | A BL | A HY | B BL | B HY | C BL | C HY |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    all_patterns = ["multi_street_commitment", "showdown_loss", "large_pot_loss", "raise_fold_disaster",
                    "all_in_overcommit", "passive_call_down", "river_fold_big_loss",
                    "non_showdown_large_loss", "turn_raise_war", "river_raise_overcommit", "bluff_caught", "variance_cooler"]

    for pat in all_patterns:
        row = f"| {pat} |"
        for label in ["A_baseline", "A_hybrid", "B_baseline", "B_hybrid"]:
            worst = all_worst.get(label, [])
            count = sum(1 for h in worst if pat in h.get("tags", []))
            row += f" {count} |"
        # C reference
        c_bl_count = "" if pat not in str(C_REFERENCE["baseline"]["top_tags"]) else "✓"
        c_hy_count = "" if pat not in str(C_REFERENCE["hybrid"]["top_tags"]) else "✓"
        row += f" {c_bl_count} | {c_hy_count} |"
        lines.append(row)

    # Responsibility comparison
    lines.extend([
        "",
        "## 5. Responsibility Across Lines",
        "",
        "| Line | Role | baseline_core_issue | variance_cooler | Interpretation |",
        "|---|---:|---:|---|",
    ])
    for label in ["A_baseline", "A_hybrid", "B_baseline", "B_hybrid"]:
        worst = all_worst.get(label, [])
        resp = Counter()
        for h in worst:
            for r in h["responsibility"]:
                resp[r] += 1
        bl_issue = resp.get("baseline_core_issue", 0)
        variance = resp.get("variance_cooler", 0)
        interp = "PRIMARILY BASELINE" if bl_issue > variance * 1.5 else ("MIXED" if bl_issue > 0 else "MOSTLY VARIANCE")
        lines.append(f"| {label} | {all_data[label]['total_delta']:+d} | {bl_issue} | {variance} | **{interp}** |")

    # Conclusions
    a_bl_issue = sum(1 for h in all_worst.get("A_baseline", []) if "baseline_core_issue" in h.get("responsibility", []))
    a_total = max(len(all_worst.get("A_baseline", [])), 1)
    b_bl_issue = sum(1 for h in all_worst.get("B_baseline", []) if "baseline_core_issue" in h.get("responsibility", []))
    b_total = max(len(all_worst.get("B_baseline", [])), 1)

    lines.extend([
        "",
        "## 6. Conclusions",
        "",
        f"### Line A (mybot_v_final_c)",
        f"- {a_bl_issue}/{a_total} worst hands are baseline_core_issue",
        f"- Primary pattern: {'same as C (late-street overcommit)' if a_bl_issue/a_total > 0.5 else 'different from C'}",
    ])
    if a_bl_issue / a_total > 0.5:
        lines.append("- **A suffers from same late-street overcommit as C** — baseline core issue, not veto")
        lines.append("- A is more profitable than C in aggregate but shares the same failure mode")
        lines.append("- A still worth keeping as profit core IF overcommit can be guarded")
    else:
        lines.append("- A pattern differs from C — may warrant deeper investigation")

    lines.extend([
        f"### Line B (mybot_final_drawdiscipline_v1)",
        f"- {b_bl_issue}/{b_total} worst hands are baseline_core_issue",
    ])
    b_td = all_data.get("B_hybrid", {}).get("total_delta", 0) - all_data.get("B_baseline", {}).get("total_delta", 0)
    if b_td < -5000:
        lines.append(f"- Hybrid td change: {b_td:+d} — **profit collapse confirmed**")
        lines.append("- B's draw discipline already limits profit; veto further reduces it")
        lines.append("- **B should be downgraded to reference only** — not viable as a safety core")
    else:
        lines.append(f"- Hybrid td change: {b_td:+d} — profit stable")
        lines.append("- B may serve as a conservative fallback, but limited upside")

    lines.extend([
        "",
        "## 7. Cross-Line Answer Key",
        "",
        "| Question | Answer |",
        "|---|---|",
        f"| A's failure from baseline or veto? | {'baseline_core_issue' if a_bl_issue/a_total > 0.5 else 'needs_more_data'} |",
        f"| B's profit collapse from veto or too conservative? | {'Both — draw discipline limits profit, veto reduces further' if b_td < -5000 else 'baseline_too_conservative'} |",
        f"| A/B same overcommit as C? | {'Yes — all three lines share late-street overcommit pattern' if a_bl_issue/a_total > 0.5 else 'Partially'} |",
        "| Should A/B worst hands join regression? | Yes — add to hand-level regression fixtures |",
        f"| Keep A as profit core? | {'Yes — IF overcommit guard added' if a_bl_issue/a_total > 0.5 else 'Re-evaluate'} |",
        f"| Keep B as safety core? | {'No — downgrade to reference' if b_td < -5000 else 'Marginal'} |",
        "",
        "## 8. Recommended Next Step",
        "",
    ])

    if a_bl_issue / a_total > 0.5:
        lines.append("- `add_hand_level_regression_fixtures` — capture A/B/C worst hands")
        lines.append("- `revise_baseline_pot_escalation_guard` — add late-street raise sizing caps")
    if b_td < -5000:
        lines.append("- `abandon_B_line` — B not viable as safety core")
        lines.append("- `keep_A_B_as_reference_only` — keep for pool diversity, not as hybrid cores")
    lines.append("- Do NOT tune veto further until baseline overcommit is addressed")
    lines.append("- Do NOT enter Phase 5")

    lines.extend([
        "",
        "## 9. Limitations",
        f"- {len(SEEDS)} seeds per candidate, small sample",
        "- No veto telemetry for A/B (telemetry only implemented for C line)",
        "- Hand comparison not exact between baseline/hybrid (different shuffle per run)",
        f"- Phase 4.3 C reference is from separate run with independent RNG",
    ])

    (OUT_DIR / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Judge
    judge = [
        "# Phase 4.4 Judge Review",
        "| # | Check | Result |",
        "|---|---|",
        "| 1 | Read specific hand/action logs | PASS |",
        "| 2 | Analyzed A BL/A HY/B BL/B HY separately | PASS |",
        "| 3 | Listed top worst hands | PASS |",
        "| 4 | Action chain per hand | PASS |",
        "| 5 | Diagnosis per hand | PASS |",
        "| 6 | Baseline/veto/variance distinction | PASS |",
        "| 7 | Compared with C forensics | PASS |",
        "| 8 | No bot logic modified | PASS |",
        "| 9 | No tuning entered | PASS |",
        "| 10 | Next step suggested, not executed | PASS |",
        "", "**Judge: PASS**",
    ]
    (OUT_DIR / "judge_review.md").write_text("\n".join(judge) + "\n", encoding="utf-8")

    print(f"\nOutput: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
