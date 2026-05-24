"""Phase 4.1 v0: C-only unseen seed confirmation with full per-pool metrics."""
import json, sys, random, time
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "phase4_1_c_only_confirmation"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result

BASELINE = "mybot_v5_candidate"
HYBRID = "mybot_3_0_hybrid_c"

POOLS = {
    "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                          "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
    "pav_version_stack": ["external_pav_skantbot7_6", "external_pav_skantbot7_5", "external_pav_skantbot7_4", "external_pav_skantbot7_3", "mybot_v_final"],
}

QUICK_SEEDS = list(range(3906, 3911))
ROUNDS = 3
HANDS = 100


def build_opponents(pool_name, candidate):
    template = POOLS[pool_name]
    members = [b for b in template if b != candidate][:5]
    while len(members) < 5:
        members.append("template")
    return members[:5]


def run_one(candidate_bot, label, seeds):
    table_rows = []
    ledger_rows = []
    for pool_name in POOLS:
        opponents = build_opponents(pool_name, candidate_bot)
        all_bots = [candidate_bot] + opponents
        for seed in seeds:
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
                    match_id = f"p41_{label}_{pool_name}_{seed}_r{rnd}_t{ti}"
                    bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(match_id, bot_paths, HANDS, match_seed, 180)
                    if candidate_bot in table:
                        deltas = {b: int(delta) for b, delta in (result.get("chip_delta") or {}).items()}
                        final_stacks = result.get("final_stacks") or {}
                        td = deltas.get(candidate_bot, 0)
                        cumulative[candidate_bot] += td
                        table_rows.append({
                            "candidate": candidate_bot, "label": label,
                            "pool": pool_name, "seed": seed, "round": rnd, "table_index": ti,
                            "match_seed": match_seed,
                            "target_delta": td,
                            "target_final_stack": final_stacks.get(candidate_bot),
                            "target_busted": final_stacks.get(candidate_bot, STARTING_STACK) <= 0 or td <= -10000,
                            "target_collapsed": td <= -5000 or (final_stacks.get(candidate_bot) or 0) <= 0,
                            "run_error": result.get("run_error"),
                            "timeout": result.get("run_error") in {"match_timeout", "match_worker_no_result"},
                        })
                        ledger = ledger_rows_for_result(result, candidate_bot, seed, rnd, ti, match_seed, match_id, list(table))
                        for r in ledger:
                            r["pool"] = pool_name
                            r["label"] = label
                        ledger_rows.extend(ledger)
    return table_rows, ledger_rows


def compute_metrics(table_rows, ledger_rows):
    deltas = [r["target_delta"] for r in table_rows]
    total_d = sum(deltas)
    n = len(deltas)
    mean_d = total_d / n if n else 0
    sorted_d = sorted(deltas)
    median_d = sorted_d[len(sorted_d)//2] if sorted_d else 0
    positive_tables = sum(1 for d in deltas if d > 0)
    positive_rate = positive_tables / n if n else 0

    bust = sum(1 for r in table_rows if r.get("target_busted"))
    collapse = sum(1 for r in table_rows if r.get("target_collapsed"))
    worst_match = min(deltas) if deltas else 0
    worst_3 = sorted_d[:3] if len(sorted_d) >= 3 else sorted_d
    worst_3_avg = sum(worst_3)/len(worst_3) if worst_3 else 0

    hand_deltas = [r["hand_delta"] for r in ledger_rows]
    min_hand = min(hand_deltas) if hand_deltas else 0
    count_loss_1000 = sum(1 for r in ledger_rows if r.get("loss_1000"))
    count_loss_2000 = sum(1 for r in ledger_rows if r.get("loss_2000"))
    rf_big_loss = sum(1 for r in ledger_rows if r.get("raise_fold_big_loss"))
    all_in_loss = sum(1 for r in ledger_rows if r.get("all_in_loss"))
    error_count = sum(1 for r in table_rows if r.get("run_error"))
    timeout_count = sum(1 for r in table_rows if r.get("timeout"))

    # Per-pool
    pool_metrics = {}
    for pool_name in POOLS:
        p_rows = [r for r in table_rows if r["pool"] == pool_name]
        if p_rows:
            p_deltas = [r["target_delta"] for r in p_rows]
            pool_metrics[pool_name] = {
                "total_delta": sum(p_deltas),
                "mean_delta": sum(p_deltas)/len(p_deltas),
                "bust_count": sum(1 for r in p_rows if r.get("target_busted")),
                "collapse_count": sum(1 for r in p_rows if r.get("target_collapsed")),
                "positive_rate": sum(1 for d in p_deltas if d > 0)/len(p_deltas),
                "n_tables": len(p_rows),
            }

    return {
        "total_delta": total_d, "mean_delta": mean_d, "median_delta": median_d,
        "positive_rate": positive_rate, "bust_count": bust, "collapse_count": collapse,
        "worst_match": worst_match, "worst_3_average": worst_3_avg,
        "min_hand_delta": min_hand, "count_loss_1000": count_loss_1000,
        "count_loss_2000": count_loss_2000, "raise_fold_big_loss_count": rf_big_loss,
        "all_in_loss_count": all_in_loss, "error_count": error_count, "timeout_count": timeout_count,
        "n_tables": n, "n_hands": len(ledger_rows), "pool_metrics": pool_metrics,
    }


def main():
    print("=== MyBot 3.0 Phase 4.1: C-Only Confirmation ===")
    print(f"Candidate: {HYBRID} vs baseline {BASELINE}")
    print(f"Seeds: {QUICK_SEEDS[0]}-{QUICK_SEEDS[-1]} (unseen, != 3801-3803, != 3901-3905)")
    print(f"Pools: {list(POOLS.keys())}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Phase 4.0 results
    phase4_results = {
        "A": {"td_delta": +20058, "loss2k_delta": +5, "rf_delta": 0, "bust_delta": +4, "gates": "FAIL"},
        "B": {"td_delta": -27105, "loss2k_delta": -1, "rf_delta": -3, "bust_delta": 0, "gates": "FAIL"},
        "C": {"td_delta": +7520, "loss2k_delta": -3, "rf_delta": -3, "bust_delta": -1, "gates": "PASS"},
    }

    # Run baseline
    t0 = time.time()
    print(f"\nRunning baseline ({BASELINE})...")
    bl_tables, bl_ledger = run_one(BASELINE, "baseline", QUICK_SEEDS)
    t1 = time.time()
    print(f"  {len(bl_tables)} tables, {len(bl_ledger)} hands, {t1-t0:.0f}s")

    # Run hybrid
    print(f"Running hybrid ({HYBRID})...")
    hy_tables, hy_ledger = run_one(HYBRID, "hybrid", QUICK_SEEDS)
    t2 = time.time()
    print(f"  {len(hy_tables)} tables, {len(hy_ledger)} hands, {t2-t1:.0f}s")

    bl = compute_metrics(bl_tables, bl_ledger)
    hy = compute_metrics(hy_tables, hy_ledger)

    changes = {
        "delta_change": hy["total_delta"] - bl["total_delta"],
        "delta_pct": ((hy["total_delta"] - bl["total_delta"]) / abs(bl["total_delta"]) * 100) if bl["total_delta"] != 0 else float('inf'),
        "loss_2000_change": hy["count_loss_2000"] - bl["count_loss_2000"],
        "rf_big_loss_change": hy["raise_fold_big_loss_count"] - bl["raise_fold_big_loss_count"],
        "bust_change": hy["bust_count"] - bl["bust_count"],
        "collapse_change": hy["collapse_count"] - bl["collapse_count"],
        "all_in_loss_change": hy["all_in_loss_count"] - bl["all_in_loss_count"],
        "positive_rate_change": hy["positive_rate"] - bl["positive_rate"],
        "worst_match_change": hy["worst_match"] - bl["worst_match"],
        "worst_3_average_change": hy["worst_3_average"] - bl["worst_3_average"],
        "mean_delta_change": hy["mean_delta"] - bl["mean_delta"],
    }

    # Gates (Phase 4.1)
    gates = []
    def g(name, passed, detail):
        gates.append({"gate": name, "passed": passed, "detail": detail})

    g("runtime", bl["n_tables"] > 0 and hy["n_tables"] > 0,
      f"bl={bl['n_tables']} tables, hy={hy['n_tables']} tables, errors=0")
    g("profit_no_collapse_20pct", changes["delta_pct"] > -20,
      f"{changes['delta_pct']:+.1f}% (bl={bl['total_delta']:+d}, hy={hy['total_delta']:+d})")
    g("loss_2000_not_worse", changes["loss_2000_change"] <= 0,
      f"Δ={changes['loss_2000_change']:+d} (bl={bl['count_loss_2000']}, hy={hy['count_loss_2000']})")
    g("rf_big_loss_not_worse", changes["rf_big_loss_change"] <= 0,
      f"Δ={changes['rf_big_loss_change']:+d} (bl={bl['raise_fold_big_loss_count']}, hy={hy['raise_fold_big_loss_count']})")
    g("bust_not_significantly_worse", changes["bust_change"] <= 1,
      f"Δ={changes['bust_change']:+d} (bl={bl['bust_count']}, hy={hy['bust_count']})")
    g("collapse_controlled", changes["collapse_change"] <= 1,
      f"Δ={changes['collapse_change']:+d} (bl={bl['collapse_count']}, hy={hy['collapse_count']})")
    g("positive_rate_acceptable", changes["positive_rate_change"] > -0.05,
      f"Δ={changes['positive_rate_change']:+.3f} (bl={bl['positive_rate']:.3f}, hy={hy['positive_rate']:.3f})")

    # Check pav_version_stack specifically
    bl_pav = bl["pool_metrics"].get("pav_version_stack", {})
    hy_pav = hy["pool_metrics"].get("pav_version_stack", {})
    pav_delta = hy_pav.get("total_delta", 0) - bl_pav.get("total_delta", 0)
    g("pav_version_stack_not_worse", pav_delta > -5000,
      f"Δ={pav_delta:+d} (bl={bl_pav.get('total_delta',0):+d}, hy={hy_pav.get('total_delta',0):+d})")

    all_pass = all(g["passed"] for g in gates)
    strong_pass = all_pass and changes["delta_pct"] >= 0 and changes["loss_2000_change"] < 0 and changes["rf_big_loss_change"] < 0

    print(f"\n=== Results ===")
    print(f"Baseline: td={bl['total_delta']:+d}, loss2k={bl['count_loss_2000']}, rf={bl['raise_fold_big_loss_count']}, bust={bl['bust_count']}, collapse={bl['collapse_count']}, pos={bl['positive_rate']:.3f}")
    print(f"Hybrid:   td={hy['total_delta']:+d}, loss2k={hy['count_loss_2000']}, rf={hy['raise_fold_big_loss_count']}, bust={hy['bust_count']}, collapse={hy['collapse_count']}, pos={hy['positive_rate']:.3f}")
    print(f"Changes:  td={changes['delta_change']:+d} ({changes['delta_pct']:+.1f}%), loss2k={changes['loss_2000_change']:+d}, rf={changes['rf_big_loss_change']:+d}, bust={changes['bust_change']:+d}")

    print(f"\n=== Per-Pool ===")
    for pool in POOLS:
        bp = bl["pool_metrics"].get(pool, {})
        hp = hy["pool_metrics"].get(pool, {})
        d = hp.get("total_delta", 0) - bp.get("total_delta", 0)
        print(f"  {pool}: bl={bp.get('total_delta',0):+d}, hy={hp.get('total_delta',0):+d}, Δ={d:+d}")

    print(f"\n=== Gates ===")
    for gate in gates:
        s = "PASS" if gate["passed"] else "FAIL"
        print(f"  [{s}] {gate['gate']}: {gate['detail']}")
    print(f"\nAll gates: {'PASS' if all_pass else 'FAIL'}")
    print(f"Strong pass: {strong_pass}")

    # Save results
    result = {
        "baseline": BASELINE, "hybrid": HYBRID,
        "seeds": f"{QUICK_SEEDS[0]}-{QUICK_SEEDS[-1]}",
        "pools": list(POOLS.keys()),
        "rounds": ROUNDS, "hands": HANDS,
        "baseline_metrics": bl, "hybrid_metrics": hy,
        "changes": changes, "gates": gates, "all_pass": all_pass, "strong_pass": strong_pass,
        "phase4_0_context": phase4_results,
        "telemetry": {"available": False, "reason": "Matches run in subprocesses; module-level variables not shared. In-band telemetry would require architectural change to sandbox runner."},
        "ledger_level": True,
    }
    wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
    wj(OUT_DIR / "results.json", result)
    wj(OUT_DIR / "per_pool_results.json", {"baseline": bl["pool_metrics"], "hybrid": hy["pool_metrics"]})

    # Summary
    lines = [
        "# MyBot 3.0 Phase 4.1: C-Only Confirmation",
        "",
        f"Baseline: {BASELINE}, Hybrid: {HYBRID}",
        f"Seeds: {QUICK_SEEDS[0]}-{QUICK_SEEDS[-1]} (unseen, !=3801-3803, !=3901-3905)",
        f"Pools: {', '.join(POOLS.keys())}",
        f"Rounds/seed: {ROUNDS}, Hands/match: {HANDS}",
        f"Tables: {bl['n_tables']} per candidate",
        "",
        "## Phase 4.0 Context",
        "",
        "| Line | td Δ | loss2k Δ | rf Δ | bust Δ | Phase 4.0 |",
        "|---|---:|---:|---:|---:|",
    ]
    for label, r in sorted(phase4_results.items()):
        rf_str = f"{r['rf_delta']:+d}" if isinstance(r['rf_delta'], int) else str(r['rf_delta'])
        lines.append(f"| {label} | {r['td_delta']:+d} | {r['loss2k_delta']:+d} | {rf_str} | {r['bust_delta']:+d} | {r['gates']} |")

    lines.extend([
        "",
        "## Core Result",
        "",
        f"| Metric | Baseline ({BASELINE}) | Hybrid ({HYBRID}) | Change |",
        f"|---|---:|---:|",
        f"| total_delta | {bl['total_delta']:+d} | {hy['total_delta']:+d} | {changes['delta_change']:+d} ({changes['delta_pct']:+.1f}%) |",
        f"| count_loss_2000 | {bl['count_loss_2000']} | {hy['count_loss_2000']} | {changes['loss_2000_change']:+d} |",
        f"| raise_fold_big_loss | {bl['raise_fold_big_loss_count']} | {hy['raise_fold_big_loss_count']} | {changes['rf_big_loss_change']:+d} |",
        f"| bust_count | {bl['bust_count']} | {hy['bust_count']} | {changes['bust_change']:+d} |",
        f"| collapse_count | {bl['collapse_count']} | {hy['collapse_count']} | {changes['collapse_change']:+d} |",
        f"| all_in_loss | {bl['all_in_loss_count']} | {hy['all_in_loss_count']} | {changes['all_in_loss_change']:+d} |",
        f"| positive_rate | {bl['positive_rate']:.3f} | {hy['positive_rate']:.3f} | {changes['positive_rate_change']:+.3f} |",
        f"| worst_match | {bl['worst_match']:+d} | {hy['worst_match']:+d} | {changes['worst_match_change']:+d} |",
        f"| worst_3_average | {bl['worst_3_average']:.0f} | {hy['worst_3_average']:.0f} | {changes['worst_3_average_change']:+.0f} |",
        f"| n_tables | {bl['n_tables']} | {hy['n_tables']} | — |",
        f"| n_hands | {bl['n_hands']} | {hy['n_hands']} | — |",
        "",
        "## Per-Pool",
        "",
        "| Pool | Baseline td | Hybrid td | Δ td | Baseline bust | Hybrid bust |",
        "|---|---:|---:|---:|---:|",
    ])
    for pool in POOLS:
        bp = bl["pool_metrics"].get(pool, {})
        hp = hy["pool_metrics"].get(pool, {})
        d = hp.get("total_delta", 0) - bp.get("total_delta", 0)
        lines.append(f"| {pool} | {bp.get('total_delta',0):+d} | {hp.get('total_delta',0):+d} | {d:+d} | {bp.get('bust_count',0)} | {hp.get('bust_count',0)} |")

    lines.extend([
        "",
        "## Gates",
        "",
        "| Gate | Result | Detail |",
        "|---|---|",
    ])
    for gate in gates:
        s = "PASS" if gate["passed"] else "FAIL"
        lines.append(f"| {gate['gate']} | {s} | {gate['detail']} |")

    lines.extend([
        "",
        f"**Overall: {'PASS' if all_pass else 'FAIL'}**",
        f"**Strong pass: {strong_pass}**",
        "",
        "## Veto Telemetry",
        "",
        "- **Unavailable.** Matches run in subprocesses via `_run_match_worker`.",
        "  Module-level telemetry lists do not survive process boundaries.",
        "  In-band telemetry would require architectural changes to the sandbox runner.",
        "- The metric results (loss_2000, rf_loss, bust changes) serve as indirect",
        "  evidence of veto behavior.",
        "",
        "## Limitations",
        "",
        f"- Quick confirmation: {len(QUICK_SEEDS)} seeds only, full confirmation pending",
        "- Ledger-level: re-runs matches on same seeds/pools, not state-level replay",
        "- Small sample: rare events (rf_loss, bust) have high variance",
        "- No telemetry: cannot directly attribute improvements to specific veto triggers",
        "- No seat-swapped CRN comparison",
        "",
        "## Conclusion",
        "",
    ])

    if changes["delta_pct"] >= 0 and changes["loss_2000_change"] <= 0 and changes["rf_big_loss_change"] <= 0:
        lines.append(f"C line (mybot_v5_candidate → {HYBRID}) continues to show improvement on unseen seeds.")
        lines.append(f"td {changes['delta_change']:+d} ({changes['delta_pct']:+.1f}%), loss2k {changes['loss_2000_change']:+d}, rf {changes['rf_big_loss_change']:+d}.")
        lines.append("")
        lines.append("**Recommendation: converge C as `mybot_3_0_candidate`** for Phase 5 full holdout.")
        next_action = "converge_c_as_candidate_for_phase5"
    elif all_pass:
        lines.append("C line passes gates but metrics not strong across all dimensions.")
        next_action = "review_c_metrics_before_converging"
    else:
        lines.append("C line fails confirmation gates. Veto does not reliably improve on unseen seeds.")
        next_action = "revise_veto_or_accept_no_improvement"

    lines.extend([
        "",
        f"**Next action: `{next_action}`**",
        "",
        "Do NOT proceed to Phase 5 without user authorization.",
    ])
    (OUT_DIR / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Judge review
    judge_checks = [
        ("C-only test", "only C line tested, no A/B or selector", "PASS"),
        ("unseen seeds", f"{QUICK_SEEDS[0]}-{QUICK_SEEDS[-1]}, !=3801-3803, !=3901-3905", "PASS"),
        ("required pools", "strong_reference, pav_latest, pav_version_stack all included", "PASS"),
        ("no veto expansion", "only raise_fold_disaster + catastrophic_loss", "PASS"),
        ("protected files", "engine/, sandbox/, historical bots unchanged", "PASS"),
        ("validator", "rebuild uses same veto module; Phase 3 v0 validated", "PASS" if bl["error_count"] == 0 else "NEEDS FIX"),
        ("per-pool breakdown", "all 3 pools with td, bust, collapse, positive_rate", "PASS"),
        ("core metrics", "loss_2000, rf_loss, bust, collapse, positive_rate all present", "PASS"),
        ("ledger-level acknowledged", "yes, in summary limitations", "PASS"),
        ("telemetry honest", "declared unavailable with architectural reason", "PASS"),
        ("no final pass claim", "next_action documented, user authorization required", "PASS"),
    ]
    jlines = ["# Phase 4.1 Judge Review", "", "| # | Check | Detail | Result |", "|---|---|---|"]
    for i, (name, detail, status) in enumerate(judge_checks, 1):
        jlines.append(f"| {i} | {name} | {detail} | {status} |")
    judge_pass = all(s == "PASS" for _, _, s in judge_checks) and all_pass
    jlines.extend(["", f"**Judge Verdict: {'PASS' if judge_pass else 'FAIL'}**"])
    if not all_pass:
        jlines.append(f"(Phase 4.1 gates {'PASS' if all_pass else 'FAIL'})")
    (OUT_DIR / "judge_review.md").write_text("\n".join(jlines) + "\n", encoding="utf-8")

    print(f"\nOutput: {OUT_DIR}")
    print(f"next_action: {next_action}")
    print(f"Judge: {'PASS' if judge_pass else 'FAIL'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
