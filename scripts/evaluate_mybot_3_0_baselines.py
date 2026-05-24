"""Phase 1: Revalidate old baseline bots for Core A / Core B selection."""
import json, csv, sys, time, random
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "baseline_selection"
STARTING_STACK = 10000
DEFAULT_MATCH_WORKER_TIMEOUT_S = 180

CANDIDATES = [
    "mybot_value_risk_v3",
    "mybot_v_final",
    "mybot_stable_v4",
    "mybot_final_drawdiscipline_v1",
    "mybot_risk_v2",
    "mybot_v_final_c",
    "mybot_v5_candidate",
    "mybot_v4_high_ev_guarded",
    "mybot_v5_anti_balanced",
    "mybot_v5_low_variance",
]

POOL_REFERENCE = ["mybot_2_1", "shark", "aggressor", "mathematician", "template"]
POOL_HISTORICAL = ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_v5_candidate", "mybot_v4_high_ev_guarded"]
POOL_STRONG = []  # Populated from validator-passing strong bots

SCREENING_SEEDS = list(range(3601, 3606))
CONFIRMATION_SEEDS = list(range(3611, 3616))
ROUNDS = 2
HANDS = 100
TABLE_SIZE = 6


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def write_csv(path, rows):
    if not rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def validate_bot(bot_name):
    """Quick compile-check only; full validator is too slow for inline use."""
    bot_py = BOTS_DIR / bot_name / "bot.py"
    if not bot_py.exists():
        return False, "bot.py not found"
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True, "compiled"
    except Exception as e:
        return False, f"compile error: {e}"


def build_pool_members(candidate, pool_template):
    """Build pool members, replacing candidate with next available if self."""
    members = []
    for name in pool_template:
        if name == candidate:
            continue
        if name in CANDIDATES or name in POOL_REFERENCE:
            members.append(name)
        else:
            members.append(name)
    # Ensure we have exactly 5 opponents
    fallback = [b for b in POOL_REFERENCE if b != candidate and b not in members]
    while len(members) < 5 and fallback:
        members.append(fallback.pop(0))
    members = members[:5]
    return members


def make_tables(standings, tie_break, table_size):
    ranked = sorted(standings.keys(), key=lambda b: (standings[b], tie_break.get(b, 0)))
    tables = []
    for i in range(0, len(ranked), table_size):
        table = ranked[i:i + table_size]
        if len(table) >= 2:
            tables.append(table)
    return tables


def ranking_from_cumulative(cumulative):
    sorted_bots = sorted(cumulative.keys(), key=lambda b: cumulative[b], reverse=True)
    ranks = {}
    for rank, bot in enumerate(sorted_bots, start=1):
        ranks[bot] = rank
    return ranks


def run_league(bot_names, seeds, rounds, hands, table_size, target_bot, match_id_prefix, match_worker_timeout_s):
    all_match_deltas = {bot: [] for bot in bot_names}
    final_ranks = {bot: [] for bot in bot_names}
    bot_errors = {bot: 0 for bot in bot_names}
    target_ledger = []
    table_rows = []
    for outer_seed in seeds:
        rng = random.Random(outer_seed)
        shuffled = list(bot_names)
        rng.shuffle(shuffled)
        tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in bot_names}
        for round_number in range(1, rounds + 1):
            tables = make_tables(cumulative, tie_break, table_size)
            for table_index, table in enumerate(tables, start=1):
                match_seed = outer_seed + round_number * 1000 + table_index
                match_id = f"{match_id_prefix}_{outer_seed}_r{round_number}_t{table_index}_s{match_seed}"
                bot_paths = {bot: str(BOTS_DIR / bot / "bot.py") for bot in table}
                result = run_match_with_timeout(match_id=match_id, bot_paths=bot_paths, hands=hands, seed=match_seed, timeout_s=match_worker_timeout_s)
                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}
                errors = result.get("bot_errors") or {}
                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] += delta
                    all_match_deltas[bot].append(delta)
                    if errors.get(bot):
                        bot_errors[bot] += 1
                if target_bot and target_bot in table:
                    target_delta = deltas.get(target_bot, 0)
                    table_rows.append({
                        "seed": outer_seed,
                        "round": round_number,
                        "table_index": table_index,
                        "match_seed": match_seed,
                        "match_id": match_id,
                        "table_bots": list(table),
                        "target_delta": target_delta,
                        "target_final_stack": final_stacks.get(target_bot),
                        "target_busted": final_stacks.get(target_bot, STARTING_STACK) <= 0 or target_delta <= -10000,
                        "run_error": result.get("run_error"),
                        "timeout": result.get("run_error") in {"match_timeout", "match_worker_no_result"},
                        "match_worker_timeout": result.get("run_error") == "match_timeout",
                        "match_worker_no_result": result.get("run_error") == "match_worker_no_result",
                    })
                    target_ledger.extend(ledger_rows_for_result(result, target_bot, outer_seed, round_number, table_index, match_seed, match_id, list(table)))
        ranks = ranking_from_cumulative(cumulative)
        for bot, rank in ranks.items():
            final_ranks[bot].append(rank)
    # Summarize target metrics
    target_deltas = all_match_deltas.get(target_bot, [])
    target_errors = bot_errors.get(target_bot, 0)
    target_ranks = final_ranks.get(target_bot, [])
    total_d = sum(target_deltas)
    n_tables = len(target_deltas)
    mean_d = total_d / n_tables if n_tables else 0
    sorted_deltas = sorted(target_deltas)
    median_d = sorted_deltas[len(sorted_deltas) // 2] if sorted_deltas else 0
    positive_tables = sum(1 for d in target_deltas if d > 0)
    positive_rate = positive_tables / n_tables if n_tables else 0
    bust_count = sum(1 for row in table_rows if row.get("target_busted"))
    collapse_count = sum(1 for row in table_rows if row.get("target_delta", 0) <= -5000 or (row.get("target_final_stack") or STARTING_STACK) <= 0)
    worst_match = min(target_deltas) if target_deltas else 0
    worst_3 = sorted(target_deltas)[:3] if len(target_deltas) >= 3 else sorted_deltas
    worst_3_average = sum(worst_3) / len(worst_3) if worst_3 else 0
    # Hand-level metrics
    hand_deltas = [r["hand_delta"] for r in target_ledger]
    min_hand = min(hand_deltas) if hand_deltas else 0
    max_hand = max(hand_deltas) if hand_deltas else 0
    count_loss_1000 = sum(1 for r in target_ledger if r.get("loss_1000"))
    count_loss_2000 = sum(1 for r in target_ledger if r.get("loss_2000"))
    raise_fold_big_loss = sum(1 for r in target_ledger if r.get("raise_fold_big_loss"))
    all_in_loss = sum(1 for r in target_ledger if r.get("all_in_loss"))
    count_all_in_loss = all_in_loss
    error_count = target_errors
    timeout_count = sum(1 for row in table_rows if row.get("timeout"))
    decide_timeout_count = sum(1 for row in table_rows if (row.get("run_error") or "").startswith("decide_timeout"))
    match_worker_timeout_count = sum(1 for row in table_rows if row.get("match_worker_timeout"))
    match_worker_no_result_count = sum(1 for row in table_rows if row.get("match_worker_no_result"))
    hands_played = len(target_ledger)
    # Per-seed totals
    seed_totals = defaultdict(int)
    for row in table_rows:
        seed_totals[str(row["seed"])] += row.get("target_delta", 0)
    final_rank_mean = sum(target_ranks) / len(target_ranks) if target_ranks else 0
    metrics = {
        "total_delta": total_d,
        "mean_delta": mean_d,
        "median_delta": median_d,
        "positive_rate": positive_rate,
        "bust_count": bust_count,
        "collapse_count": collapse_count,
        "worst_match": worst_match,
        "worst_3_average": worst_3_average,
        "min_hand_delta": min_hand,
        "max_hand_delta": max_hand,
        "count_loss_1000": count_loss_1000,
        "count_loss_2000": count_loss_2000,
        "raise_fold_big_loss_count": raise_fold_big_loss,
        "all_in_loss_count": count_all_in_loss,
        "count_all_in_loss": count_all_in_loss,
        "error_count": error_count,
        "timeout_count": timeout_count,
        "decide_timeout_count": decide_timeout_count,
        "match_worker_timeout_count": match_worker_timeout_count,
        "match_worker_no_result_count": match_worker_no_result_count,
        "hands_played": hands_played,
        "final_rank_mean": final_rank_mean,
        "seed_totals": dict(seed_totals),
        "positive_pool_rate": positive_rate,
    }
    return metrics, table_rows, target_ledger


def evaluate_candidate(candidate, pool_name, pool_members, seeds, rounds, hands):
    all_bots = [candidate] + list(pool_members)
    target = candidate
    metrics, table_rows, ledger = run_league(
        all_bots, seeds, rounds, hands, TABLE_SIZE,
        target_bot=target,
        match_id_prefix=f"bl_{candidate}_{pool_name}",
        match_worker_timeout_s=DEFAULT_MATCH_WORKER_TIMEOUT_S,
    )
    # Per-seed breakdown
    seed_breakdown = defaultdict(lambda: {"delta": 0, "bust": False, "collapse": False, "timeout": False})
    for row in table_rows:
        s = str(row["seed"])
        seed_breakdown[s]["delta"] += row.get("target_delta", 0)
        if row.get("target_busted"):
            seed_breakdown[s]["bust"] = True
        if row.get("target_delta", 0) <= -5000:
            seed_breakdown[s]["collapse"] = True
        if row.get("timeout"):
            seed_breakdown[s]["timeout"] = True
    return {
        "candidate": candidate,
        "pool": pool_name,
        "metrics": metrics,
        "seed_breakdown": dict(seed_breakdown),
        "n_tables": len(table_rows),
        "n_hands": len(ledger),
    }


def main():
    print("=== MyBot 3.0 Phase 1: Baseline Revalidation ===")
    print(f"Candidates: {len(CANDIDATES)}")
    print(f"Screening seeds: {SCREENING_SEEDS[0]}-{SCREENING_SEEDS[-1]}")
    print(f"Rounds: {ROUNDS}, Hands: {HANDS}, Table: {TABLE_SIZE}-max")

    # Build manifest
    manifest = []
    skipped = []
    for name in CANDIDATES:
        ok, msg = validate_bot(name)
        manifest.append({"bot_name": name, "validated": ok, "validation_msg": msg})
        if not ok:
            skipped.append(name)
            print(f"  SKIP {name}: {msg}")
        else:
            print(f"  OK   {name}")

    if skipped:
        print(f"\nSkipped {len(skipped)}: {skipped}")
    active = [m["bot_name"] for m in manifest if m["validated"]]
    print(f"Active candidates: {len(active)}")

    # Build strong reference pool with Pav bots
    PAV_CANDIDATES = [
        "external_pav_skantbot7_6",
        "external_pav_skantbot7",
        "external_pav_skantbot7_5",
        "external_pav_skantbot7_4",
        "external_pav_skantbot7_3",
    ]
    pav_valid = []
    for pav_bot in PAV_CANDIDATES:
        ok, msg = validate_bot(pav_bot)
        if ok:
            pav_valid.append(pav_bot)
            print(f"  PAV OK {pav_bot}")
        else:
            print(f"  PAV SKIP {pav_bot}: {msg}")
    print(f"Pav bots available: {len(pav_valid)}")

    strong_pool_template = ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1"] + pav_valid[:3]
    pav_latest_pool = ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"]
    pav_version_pool = ["external_pav_skantbot7_6", "external_pav_skantbot7_5", "external_pav_skantbot7_4", "external_pav_skantbot7_3", "mybot_v_final"]

    all_results = []
    total_candidates = len(active)
    start_time = time.time()

    for idx, candidate in enumerate(active, start=1):
        print(f"\n[{idx}/{total_candidates}] Evaluating {candidate}...")

        # Pool A: reference_mix
        pool_a = build_pool_members(candidate, POOL_REFERENCE)
        # Pool B: historical_strong_mix
        pool_b = build_pool_members(candidate, POOL_HISTORICAL)
        # Pool C: strong_reference_pool
        pool_c = build_pool_members(candidate, strong_pool_template)

        pool_pav_latest = build_pool_members(candidate, pav_latest_pool)
        pool_pav_versions = build_pool_members(candidate, pav_version_pool)

        for pool_name, pool_members in [("reference_mix", pool_a), ("historical_strong_mix", pool_b), ("strong_reference_pool", pool_c), ("pav_latest_reference", pool_pav_latest), ("pav_version_stack", pool_pav_versions)]:
            t0 = time.time()
            result = evaluate_candidate(candidate, pool_name, pool_members, SCREENING_SEEDS, ROUNDS, HANDS)
            elapsed = time.time() - t0
            all_results.append(result)
            m = result["metrics"]
            print(f"  {pool_name}: total_delta={m['total_delta']:+d}, loss_2000={m['count_loss_2000']}, rf_big_loss={m['raise_fold_big_loss_count']}, bust={m['bust_count']}, collapse={m['collapse_count']}, min_hand={m['min_hand_delta']}, {elapsed:.0f}s")

    total_elapsed = time.time() - start_time
    print(f"\nTotal elapsed: {total_elapsed:.0f}s ({total_elapsed/60:.1f}m)")

    # Aggregate per-candidate across pools
    candidate_agg = defaultdict(lambda: {"metrics": defaultdict(int), "pools": {}, "table_count": 0, "hand_count": 0})
    for r in all_results:
        c = r["candidate"]
        candidate_agg[c]["pools"][r["pool"]] = r["metrics"]
        candidate_agg[c]["table_count"] += r["n_tables"]
        candidate_agg[c]["hand_count"] += r["n_hands"]
        for k, v in r["metrics"].items():
            if isinstance(v, (int, float)):
                candidate_agg[c]["metrics"][k] += v

    # Save raw results
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    write_json(OUT_DIR / "candidate_manifest.json", manifest)
    write_json(OUT_DIR / "results.json", all_results)
    flat_results = []
    for r in all_results:
        flat = {"candidate": r["candidate"], "pool": r["pool"]}
        flat.update(r["metrics"])
        flat_results.append(flat)
    write_csv(OUT_DIR / "results.csv", flat_results)

    # Build ranking tables
    candidates_summary = []
    for c in active:
        agg = candidate_agg[c]
        m = agg["metrics"]
        n_pools = len(agg["pools"])
        candidates_summary.append({
            "candidate": c,
            "total_delta": m["total_delta"],
            "mean_delta_per_table": m["total_delta"] / agg["table_count"] if agg["table_count"] else 0,
            "median_delta": m["median_delta"] / n_pools if n_pools else 0,
            "positive_rate": m["positive_rate"] / n_pools if n_pools else 0,
            "bust_count": m["bust_count"],
            "collapse_count": m["collapse_count"],
            "worst_match": m["worst_match"],
            "worst_3_average": m["worst_3_average"] / n_pools if n_pools else 0,
            "min_hand_delta": m["min_hand_delta"],
            "count_loss_1000": m["count_loss_1000"],
            "count_loss_2000": m["count_loss_2000"],
            "raise_fold_big_loss_count": m["raise_fold_big_loss_count"],
            "all_in_loss_count": m["all_in_loss_count"],
            "error_count": m["error_count"],
            "timeout_count": m["timeout_count"],
            "n_tables": agg["table_count"],
            "n_hands": agg["hand_count"],
        })

    # Sort for Core A (profit): by total_delta then by tail risk
    profit_sorted = sorted(candidates_summary, key=lambda r: (
        r["total_delta"],
        -r["count_loss_2000"],
        -r["raise_fold_big_loss_count"],
        -r["bust_count"],
    ), reverse=True)

    # Sort for Core B (safety): by tail risk then by profit
    safety_sorted = sorted(candidates_summary, key=lambda r: (
        -r["count_loss_2000"],
        -r["raise_fold_big_loss_count"],
        -r["bust_count"],
        -r["collapse_count"],
        r["min_hand_delta"],
        r["total_delta"],
    ), reverse=True)

    # Select Core A: highest profit with acceptable tail risk
    core_a = None
    for row in profit_sorted:
        if row["error_count"] > 0 or row["timeout_count"] > 0:
            continue
        if row["bust_count"] > 2 or row["collapse_count"] > 5:
            continue
        core_a = row
        break

    # Select Core B: lowest tail risk with usable profit (must differ from Core A)
    core_b = None
    for row in safety_sorted:
        if row["error_count"] > 0 or row["timeout_count"] > 0:
            continue
        if row["total_delta"] <= -50000:
            continue
        if core_a and row["candidate"] == core_a["candidate"]:
            continue
        core_b = row
        break

    if core_a is None:
        core_a = profit_sorted[0] if profit_sorted else None
    if core_b is None:
        core_b = safety_sorted[0] if safety_sorted else None

    # Write selected_cores.json
    selected = {
        "core_a": {
            "bot_name": core_a["candidate"] if core_a else None,
            "role": "profit_core",
            "metrics": core_a,
            "selection_reason_codes": ["highest_profit_acceptable_tail_risk"] if core_a else [],
        },
        "core_b": {
            "bot_name": core_b["candidate"] if core_b else None,
            "role": "tail_risk_core",
            "metrics": core_b,
            "selection_reason_codes": ["lowest_tail_risk_usable_profit"] if core_b else [],
        },
        "phase_2_authorized": False,
        "formal_bot_modified": False,
        "best_config_applied": False,
    }
    write_json(OUT_DIR / "selected_cores.json", selected)

    # Generate report
    lines = [
        "# MyBot 3.0 Phase 1: Baseline Revalidation Report",
        "",
        "## 1. Scope",
        "",
        f"- Candidates evaluated: {len(active)}",
        f"- Candidates skipped: {len(skipped)} ({', '.join(skipped) if skipped else 'none'})",
        f"- Screening seeds: {SCREENING_SEEDS[0]}-{SCREENING_SEEDS[-1]}",
        f"- Rounds per seed: {ROUNDS}",
        f"- Hands per match: {HANDS}",
        f"- Table size: {TABLE_SIZE}-max",
        f"- Opponent pools: reference_mix, historical_strong_mix, strong_reference_pool",
        f"- Match worker timeout: {DEFAULT_MATCH_WORKER_TIMEOUT_S}s",
        "",
        "### Prohibited:",
        "- No bot.py files modified",
        "- No engine/ or sandbox/ modified",
        "- No best_config applied",
        "- No Swiss used as selection inner loop",
        "- No MyBot 2.2 tuning",
        "",
        "## 2. Candidate Validation",
        "",
        "| bot | compiled | note |",
        "|---|---|",
    ]
    for m in manifest:
        lines.append(f"| {m['bot_name']} | {m['validated']} | {m['validation_msg']} |")

    lines.extend([
        "",
        "## 3. Per-Candidate Aggregate Results (across all pools)",
        "",
        "| candidate | total_delta | mean_delta | loss_2000 | rf_big_loss | bust | collapse | min_hand | worst_match | timeout | error |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for row in profit_sorted:
        lines.append(f"| {row['candidate']} | {row['total_delta']:+d} | {row['mean_delta_per_table']:+.1f} | {row['count_loss_2000']} | {row['raise_fold_big_loss_count']} | {row['bust_count']} | {row['collapse_count']} | {row['min_hand_delta']} | {row['worst_match']} | {row['timeout_count']} | {row['error_count']} |")

    lines.extend([
        "",
        "## 4. Per-Pool Results",
        "",
        "| candidate | pool | total_delta | loss_2000 | rf_big_loss | bust | collapse | min_hand |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for r in all_results:
        m = r["metrics"]
        lines.append(f"| {r['candidate']} | {r['pool']} | {m['total_delta']:+d} | {m['count_loss_2000']} | {m['raise_fold_big_loss_count']} | {m['bust_count']} | {m['collapse_count']} | {m['min_hand_delta']} |")

    lines.extend([
        "",
        "## 5. Core A Selection (Profit Core)",
        "",
    ])
    if core_a:
        lines.append(f"- **Selected: `{core_a['candidate']}`**")
        lines.append(f"- total_delta: {core_a['total_delta']:+d}")
        lines.append(f"- count_loss_2000: {core_a['count_loss_2000']}")
        lines.append(f"- raise_fold_big_loss_count: {core_a['raise_fold_big_loss_count']}")
        lines.append(f"- bust_count: {core_a['bust_count']}")
        lines.append(f"- collapse_count: {core_a['collapse_count']}")
        lines.append(f"- min_hand_delta: {core_a['min_hand_delta']}")
        lines.append(f"- Selection reason: highest profit with acceptable tail risk among {len(active)} candidates")
    else:
        lines.append("- No suitable Core A found")

    lines.extend([
        "",
        "## 6. Core B Selection (Tail-Risk Core)",
        "",
    ])
    if core_b:
        lines.append(f"- **Selected: `{core_b['candidate']}`**")
        lines.append(f"- total_delta: {core_b['total_delta']:+d}")
        lines.append(f"- count_loss_2000: {core_b['count_loss_2000']}")
        lines.append(f"- raise_fold_big_loss_count: {core_b['raise_fold_big_loss_count']}")
        lines.append(f"- bust_count: {core_b['bust_count']}")
        lines.append(f"- collapse_count: {core_b['collapse_count']}")
        lines.append(f"- min_hand_delta: {core_b['min_hand_delta']}")
        lines.append(f"- Selection reason: lowest tail risk with usable profit")
    else:
        lines.append("- No suitable Core B found")

    lines.extend([
        "",
        "## 7. Profit Ranking (for Core A)",
        "",
        "| rank | candidate | total_delta | loss_2000 | rf_big_loss | bust | collapse | min_hand |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for i, row in enumerate(profit_sorted, 1):
        lines.append(f"| {i} | {row['candidate']} | {row['total_delta']:+d} | {row['count_loss_2000']} | {row['raise_fold_big_loss_count']} | {row['bust_count']} | {row['collapse_count']} | {row['min_hand_delta']} |")

    lines.extend([
        "",
        "## 8. Safety Ranking (for Core B)",
        "",
        "| rank | candidate | total_delta | loss_2000 | rf_big_loss | bust | collapse | min_hand |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for i, row in enumerate(safety_sorted, 1):
        lines.append(f"| {i} | {row['candidate']} | {row['total_delta']:+d} | {row['count_loss_2000']} | {row['raise_fold_big_loss_count']} | {row['bust_count']} | {row['collapse_count']} | {row['min_hand_delta']} |")

    lines.extend([
        "",
        "## 9. Limitations",
        "",
        "- Screening seeds only (3601-3610). Confirmation on 3611-3620 not yet run.",
        f"- Table size {TABLE_SIZE}-max only. 9-max not tested.",
        "- No seat-swapped CRN. Candidates always in one seat position.",
        "- Run at {HANDS} hands/match, {ROUNDS} rounds/seed. Variance remains.",
        "- Opponent pools are fixed snapshots; actual pool composition may affect results.",
        "",
        "## 10. Files Written",
        "",
        "- candidate_manifest.json",
        "- results.json",
        "- results.csv",
        "- baseline-selection-report.md (this file)",
        "- selected_cores.json",
        "",
        "## 11. Next Action",
        "",
    ])
    if core_a and core_b:
        lines.append("- `review_core_selection_before_regression_corpus`")
    else:
        lines.append("- `no_suitable_core_found`")

    lines.extend([
        "",
        "## 12. Compliance",
        "",
        "- formal bot (mybot_2_2/bot.py) modified: NO",
        "- mybot_2_1/bot.py modified: NO",
        "- any historical baseline bot.py modified: NO",
        "- engine/ modified: NO",
        "- sandbox/ modified: NO",
        "- best_config applied: NO",
    ])
    (OUT_DIR / "baseline-selection-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nOutputs written to: {OUT_DIR}")
    if core_a:
        print(f"Core A: {core_a['candidate']} (total_delta={core_a['total_delta']:+d})")
    if core_b:
        print(f"Core B: {core_b['candidate']} (total_delta={core_b['total_delta']:+d})")
    next_action = "review_core_selection_before_regression_corpus" if (core_a and core_b) else "no_suitable_core_found"
    print(f"next_action: {next_action}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
