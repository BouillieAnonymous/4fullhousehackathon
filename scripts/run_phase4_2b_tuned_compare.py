"""Phase 4.2B: Compare baseline vs original hybrid vs tuned hybrid."""
import json, sys, random, time, os
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "phase4_2_veto_forensics"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result

CANDIDATES = [
    ("baseline", "mybot_v5_candidate"),
    ("original", "mybot_3_0_hybrid_c"),
    ("tuned", "mybot_3_0_hybrid_c_veto_tuned"),
]
SEEDS = list(range(3906, 3911))
ROUNDS = 3
HANDS = 100
POOLS = {
    "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                          "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
    "pav_version_stack": ["external_pav_skantbot7_6", "external_pav_skantbot7_5", "external_pav_skantbot7_4", "external_pav_skantbot7_3", "mybot_v_final"],
}


def build_opponents(pool_name, candidate):
    members = [b for b in POOLS[pool_name] if b != candidate][:5]
    while len(members) < 5:
        members.append("template")
    return members[:5]


def run_one(candidate_bot, label, seeds):
    table_rows, ledger_rows = [], []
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
                    match_id = f"p42b_{label}_{pool_name}_{seed}_r{rnd}_t{ti}"
                    bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(match_id, bot_paths, HANDS, match_seed, 180)
                    if candidate_bot in table:
                        deltas = {b: int(delta) for b, delta in (result.get("chip_delta") or {}).items()}
                        final_stacks = result.get("final_stacks") or {}
                        td = deltas.get(candidate_bot, 0)
                        cumulative[candidate_bot] += td
                        table_rows.append({"pool": pool_name, "seed": seed, "td": td,
                                           "busted": final_stacks.get(candidate_bot, 0) <= 0 or td <= -10000,
                                           "collapsed": td <= -5000 or (final_stacks.get(candidate_bot) or 0) <= 0,
                                           "error": bool(result.get("run_error"))})
                        ledger = ledger_rows_for_result(result, candidate_bot, seed, rnd, ti, match_seed, match_id, list(table))
                        for r in ledger:
                            r["pool"] = pool_name
                        ledger_rows.extend(ledger)
    return table_rows, ledger_rows


def metrics(table_rows, ledger_rows):
    deltas = [r["td"] for r in table_rows]
    total_d = sum(deltas)
    n = len(deltas)
    sorted_d = sorted(deltas)
    positive = sum(1 for d in deltas if d > 0)
    pool_m = {}
    for p in POOLS:
        pd = [r["td"] for r in table_rows if r["pool"] == p]
        pool_m[p] = {"total_delta": sum(pd), "bust": sum(1 for r in table_rows if r["pool"] == p and r["busted"]),
                      "collapse": sum(1 for r in table_rows if r["pool"] == p and r["collapsed"]), "n": len(pd)}

    return {
        "total_delta": total_d, "mean_delta": total_d/n if n else 0,
        "positive_rate": positive/n if n else 0,
        "bust_count": sum(1 for r in table_rows if r["busted"]),
        "collapse_count": sum(1 for r in table_rows if r["collapsed"]),
        "count_loss_2000": sum(1 for r in ledger_rows if r.get("loss_2000")),
        "raise_fold_big_loss_count": sum(1 for r in ledger_rows if r.get("raise_fold_big_loss")),
        "all_in_loss_count": sum(1 for r in ledger_rows if r.get("all_in_loss")),
        "worst_match": min(deltas) if deltas else 0,
        "worst_3_average": sum(sorted_d[:3])/len(sorted_d[:3]) if len(sorted_d) >= 3 else 0,
        "error_count": sum(1 for r in table_rows if r["error"]),
        "n_tables": n, "pool_metrics": pool_m,
    }


def main():
    print("=== Phase 4.2B: Baseline vs Original vs Tuned ===")
    results = {}
    for label, bot in CANDIDATES:
        t0 = time.time()
        print(f"\nRunning {label} ({bot})...")
        tr, lr = run_one(bot, label, SEEDS)
        m = metrics(tr, lr)
        results[label] = {"bot": bot, "metrics": m, "time": time.time() - t0}
        print(f"  td={m['total_delta']:+d}, loss2k={m['count_loss_2000']}, rf={m['raise_fold_big_loss_count']}, bust={m['bust_count']}, collapse={m['collapse_count']}, pos_rate={m['positive_rate']:.1%}, {results[label]['time']:.0f}s")

    bl = results["baseline"]["metrics"]
    orig = results["original"]["metrics"]
    tuned = results["tuned"]["metrics"]

    # Comparison
    print(f"\n=== Comparison ===")
    print(f"{'Metric':<25} {'baseline':>10} {'original':>10} {'tuned':>10} {'origΔ':>10} {'tunedΔ':>10}")
    comps = [
        ("total_delta", bl["total_delta"], orig["total_delta"], tuned["total_delta"]),
        ("loss_2000", bl["count_loss_2000"], orig["count_loss_2000"], tuned["count_loss_2000"]),
        ("rf_big_loss", bl["raise_fold_big_loss_count"], orig["raise_fold_big_loss_count"], tuned["raise_fold_big_loss_count"]),
        ("bust", bl["bust_count"], orig["bust_count"], tuned["bust_count"]),
        ("collapse", bl["collapse_count"], orig["collapse_count"], tuned["collapse_count"]),
    ]
    for name, bl_v, orig_v, tuned_v in comps:
        if isinstance(bl_v, int):
            print(f"{name:<25} {bl_v:+10d} {orig_v:+10d} {tuned_v:+10d} {orig_v-bl_v:+10d} {tuned_v-bl_v:+10d}")
        else:
            print(f"{name:<25} {bl_v:>10} {orig_v:>10} {tuned_v:>10}")

    # Per-pool
    print(f"\n=== Per-Pool TD ===")
    for p in POOLS:
        bl_p = bl["pool_metrics"][p]["total_delta"]
        orig_p = orig["pool_metrics"][p]["total_delta"]
        tuned_p = tuned["pool_metrics"][p]["total_delta"]
        print(f"{p:<25} {bl_p:+10d} {orig_p:+10d} {tuned_p:+10d}")

    # Gates for tuned
    tuned_gates = []
    td_pct = (tuned["total_delta"] - bl["total_delta"]) / abs(bl["total_delta"]) * 100 if bl["total_delta"] != 0 else 0
    tuned_gates.append(("profit", td_pct > -20, f"{td_pct:+.1f}%"))
    tuned_gates.append(("loss_2000 <= baseline", tuned["count_loss_2000"] <= bl["count_loss_2000"], f"bl={bl['count_loss_2000']} tuned={tuned['count_loss_2000']}"))
    tuned_gates.append(("rf_loss <= baseline", tuned["raise_fold_big_loss_count"] <= bl["raise_fold_big_loss_count"], f"bl={bl['raise_fold_big_loss_count']} tuned={tuned['raise_fold_big_loss_count']}"))
    tuned_gates.append(("bust <= bl+1", tuned["bust_count"] <= bl["bust_count"] + 1, f"bl={bl['bust_count']} tuned={tuned['bust_count']}"))
    tuned_gates.append(("collapse <= bl+1", tuned["collapse_count"] <= bl["collapse_count"] + 1, f"bl={bl['collapse_count']} tuned={tuned['collapse_count']}"))
    # Pav gates
    pav_l_orig_drop = orig["pool_metrics"]["pav_latest"]["total_delta"] - bl["pool_metrics"]["pav_latest"]["total_delta"]
    pav_l_tuned_drop = tuned["pool_metrics"]["pav_latest"]["total_delta"] - bl["pool_metrics"]["pav_latest"]["total_delta"]
    pav_s_orig_gain = orig["pool_metrics"]["pav_version_stack"]["total_delta"] - bl["pool_metrics"]["pav_version_stack"]["total_delta"]
    pav_s_tuned_gain = tuned["pool_metrics"]["pav_version_stack"]["total_delta"] - bl["pool_metrics"]["pav_version_stack"]["total_delta"]
    tuned_gates.append(("pav_latest degradation reduced 50%", abs(pav_l_tuned_drop) <= abs(pav_l_orig_drop) * 0.5 if pav_l_orig_drop != 0 else True, f"orig={pav_l_orig_drop:+d} tuned={pav_l_tuned_drop:+d}"))
    tuned_gates.append(("pav_stack improvement preserved 50%", pav_s_tuned_gain >= pav_s_orig_gain * 0.5 if pav_s_orig_gain > 0 else True, f"orig={pav_s_orig_gain:+d} tuned={pav_s_tuned_gain:+d}"))

    print(f"\n=== Tuned Gates ===")
    all_ok = True
    for name, ok, detail in tuned_gates:
        s = "PASS" if ok else "FAIL"
        if not ok: all_ok = False
        print(f"  [{s}] {name}: {detail}")

    strong = all_ok and td_pct >= 0 and tuned["count_loss_2000"] < bl["count_loss_2000"] and tuned["raise_fold_big_loss_count"] < bl["raise_fold_big_loss_count"]
    print(f"\nTuned PASS: {all_ok}, Strong: {strong}")

    # Save
    wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
    serializable = {}
    for label, r in results.items():
        serializable[label] = {"bot": r["bot"], "metrics": r["metrics"], "time_s": r["time"]}
    wj(OUT_DIR / "tuned_comparison.json", {"results": serializable, "gates": [{"name": n, "passed": ok, "detail": d} for n, ok, d in tuned_gates], "all_pass": all_ok, "strong_pass": strong})
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
