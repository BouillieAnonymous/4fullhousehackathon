"""Phase 5.0 Validation Gate: mybot_5_2_6b vs atlas_c + reference pools.

5.2.3 = 5.2.1 (mixed preflop) + 5.2.2 (light risk) merged.
Expected: Aggregate +90-110k, Pav approaching breakeven.

Step 1: Head-to-head match (400 hands, multiple seeds)
Step 2: Swiss screening against mixed pools
Step 3: Hand-level big-loss forensics
"""
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_5_2_6b" / "experiments" / "validation_gate"
STARTING_STACK = 10000
MATCH_TIMEOUT = 180

CANDIDATE = "mybot_5_2_6b_submit"
ATLAS_BOT = "mybot_3_0_atlas_c"

# Pools for Swiss screening
POOL_OFFICIAL = ["mybot_2_1", "shark", "aggressor", "mathematician", "template"]
POOL_STRONG = ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3", "mybot_2_1", "shark"]
POOL_PAV = ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_7", "external_pav_skantbot7_6", "shark"]

# Step 1: Head-to-head config
H2H_SEEDS = [5001, 5002, 5003]
H2H_HANDS = 400

# Step 2: Swiss config
SWISS_SEEDS = [5101, 5102, 5103]
SWISS_ROUNDS = 2
SWISS_HANDS = 150
TABLE_SIZE = 6


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def validate_bot(bot_name):
    bot_py = BOTS_DIR / bot_name / "bot.py"
    if not bot_py.exists():
        return False, "bot.py not found"
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True, "compiled"
    except Exception as e:
        return False, f"compile error: {e}"


def _bot_path(bot_name):
    """Return the path to pass to match runner. Directory bots get dir path."""
    bot_dir = BOTS_DIR / bot_name
    if (bot_dir / "data").exists() or (bot_dir / "__init__.py").exists():
        return str(bot_dir)
    if (bot_dir / "bot.py").exists():
        return str(bot_dir / "bot.py")
    return str(bot_dir)


def run_head_to_head():
    """Step 1: Direct match 5.2.3 vs Atlas C across multiple seeds."""
    print("=" * 60)
    print("STEP 1: Head-to-Head: mybot_5_2_6b vs atlas_c")
    print("=" * 60)

    results = []
    for seed in H2H_SEEDS:
        match_id = f"h2h_5v3_vs_atlas_{seed}"
        bot_paths = {
            CANDIDATE: _bot_path(CANDIDATE),
            ATLAS_BOT: _bot_path(ATLAS_BOT),
        }
        t0 = time.time()
        result = run_match_with_timeout(
            match_id=match_id, bot_paths=bot_paths,
            hands=H2H_HANDS, seed=seed, timeout_s=MATCH_TIMEOUT,
        )
        elapsed = time.time() - t0

        deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
        target_delta = deltas.get(CANDIDATE, 0)
        atlas_delta = deltas.get(ATLAS_BOT, 0)
        errors = result.get("bot_errors") or {}
        target_error = errors.get(CANDIDATE, 0)
        run_error = result.get("run_error")

        row = {
            "seed": seed, "match_id": match_id,
            "target_delta": target_delta,
            "atlas_delta": atlas_delta,
            "target_error": target_error,
            "run_error": run_error,
            "elapsed_s": round(elapsed, 1),
        }
        results.append(row)

        status = "WIN" if target_delta > 0 else "LOSS" if target_delta < 0 else "DRAW"
        print(f"  seed={seed}: 5.2.3={target_delta:+d} atlas={atlas_delta:+d} -> {status} [{elapsed:.0f}s]")
        if run_error:
            print(f"    WARNING: run_error={run_error}")

    # Aggregate
    deltas_5 = [r["target_delta"] for r in results]
    total = sum(deltas_5)
    wins = sum(1 for d in deltas_5 if d > 0)

    print(f"\n  H2H Summary: total={total:+d}, wins={wins}/{len(results)}, "
          f"mean={total/len(results):.0f}, best={max(deltas_5):+d}, worst={min(deltas_5):+d}")

    write_json(OUT_DIR / "step1_head_to_head.json", {
        "candidate": CANDIDATE, "opponent": ATLAS_BOT,
        "seeds": H2H_SEEDS, "hands": H2H_HANDS,
        "results": results,
        "aggregate": {"total_delta": total, "wins": wins, "n_matches": len(results),
                       "mean_delta": total / len(results) if results else 0},
    })
    return results


def build_pool(candidate, pool_template, all_bots):
    members = []
    for name in pool_template:
        if name == candidate:
            continue
        if name in all_bots:
            members.append(name)
    fallback = [b for b in all_bots if b != candidate and b not in members]
    while len(members) < 5 and fallback:
        members.append(fallback.pop(0))
    return members[:5]


def make_tables(standings, tie_break, table_size):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), table_size):
        table = ordered[i:i + table_size]
        if len(table) >= 2:
            tables.append(table)
    return tables


def ranking_from_cumulative(cumulative):
    sorted_bots = sorted(cumulative.keys(), key=lambda b: cumulative[b], reverse=True)
    return {bot: rank + 1 for rank, bot in enumerate(sorted_bots)}


def run_swiss_pool(candidate, pool_name, pool_members, seeds, rounds, hands):
    """Step 2: Swiss screening for a pool."""
    all_bots = [candidate] + pool_members
    all_match_deltas = []
    final_ranks = []
    table_rows = []
    target_ledger = []

    for seed in seeds:
        import random
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in all_bots}

        for round_num in range(1, rounds + 1):
            tables = make_tables(cumulative, tie_break, TABLE_SIZE)
            for table_idx, table in enumerate(tables, start=1):
                match_seed = seed + round_num * 1000 + table_idx
                match_id = f"v5_{candidate}_{pool_name}_{seed}_r{round_num}_t{table_idx}"

                bot_paths = {bot: _bot_path(bot) for bot in table}

                result = run_match_with_timeout(
                    match_id=match_id, bot_paths=bot_paths,
                    hands=hands, seed=match_seed, timeout_s=MATCH_TIMEOUT,
                )

                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}

                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + delta
                    if bot == candidate:
                        all_match_deltas.append(delta)

                if candidate in table:
                    target_delta = deltas.get(candidate, 0)
                    table_rows.append({
                        "seed": seed, "round": round_num, "table_idx": table_idx,
                        "match_seed": match_seed, "match_id": match_id,
                        "table_bots": list(table),
                        "target_delta": target_delta,
                        "target_final_stack": final_stacks.get(candidate),
                        "target_busted": final_stacks.get(candidate, STARTING_STACK) <= 0 or target_delta <= -10000,
                        "run_error": result.get("run_error"),
                        "timeout": result.get("run_error") in ("match_timeout", "match_worker_no_result"),
                    })
                    target_ledger.extend(ledger_rows_for_result(
                        result, candidate, seed, round_num, table_idx, match_seed, match_id, list(table),
                    ))

        ranks = ranking_from_cumulative(cumulative)
        if candidate in ranks:
            final_ranks.append(ranks[candidate])

    n_tables = len(all_match_deltas)
    if n_tables == 0:
        return {"candidate": candidate, "pool": pool_name, "metrics": {"total_delta": 0, "error": "no_tables"}, "n_tables": 0}

    sorted_deltas = sorted(all_match_deltas)
    total_d = sum(all_match_deltas)
    mean_d = total_d / n_tables
    median_d = sorted_deltas[n_tables // 2]
    positive_rate = sum(1 for d in all_match_deltas if d > 0) / n_tables
    bust_count = sum(1 for r in table_rows if r.get("target_busted"))
    collapse_count = sum(1 for r in table_rows if r.get("target_delta", 0) <= -5000)
    worst_match = min(all_match_deltas)

    hand_deltas = [r.get("hand_delta", 0) for r in target_ledger]
    min_hand = min(hand_deltas) if hand_deltas else 0
    count_loss_1000 = sum(1 for r in target_ledger if r.get("loss_1000"))
    count_loss_2000 = sum(1 for r in target_ledger if r.get("loss_2000"))
    raise_fold_big_loss = sum(1 for r in target_ledger if r.get("raise_fold_big_loss"))
    all_in_loss = sum(1 for r in target_ledger if r.get("all_in_loss"))

    metrics = {
        "total_delta": total_d,
        "mean_delta": mean_d,
        "median_delta": median_d,
        "positive_rate": positive_rate,
        "bust_count": bust_count,
        "collapse_count": collapse_count,
        "worst_match": worst_match,
        "min_hand_delta": min_hand,
        "count_loss_1000": count_loss_1000,
        "count_loss_2000": count_loss_2000,
        "raise_fold_big_loss_count": raise_fold_big_loss,
        "all_in_loss_count": all_in_loss,
        "hands_played": len(target_ledger),
        "final_rank_mean": sum(final_ranks) / len(final_ranks) if final_ranks else 0,
        "n_tables": n_tables,
    }
    return {"candidate": candidate, "pool": pool_name, "metrics": metrics, "n_tables": n_tables,
            "table_rows": table_rows, "target_ledger": target_ledger}


def run_swiss_screening():
    """Step 2: Swiss screening against 3 pools."""
    print("\n" + "=" * 60)
    print("STEP 2: Swiss Screening")
    print("=" * 60)

    all_pool_bots = set()
    for pool in [POOL_OFFICIAL, POOL_STRONG, POOL_PAV]:
        all_pool_bots.update(pool)
    all_pool_bots.discard(CANDIDATE)

    available = {}
    for bot_name in sorted(all_pool_bots):
        ok, msg = validate_bot(bot_name)
        available[bot_name] = ok
        status = "OK" if ok else f"SKIP ({msg})"
        print(f"  {bot_name:40s} {status}")

    pools = [
        ("official_reference", build_pool(CANDIDATE, POOL_OFFICIAL, set(b for b, ok in available.items() if ok))),
        ("strong_mix", build_pool(CANDIDATE, POOL_STRONG, set(b for b, ok in available.items() if ok))),
        ("pav_latest", build_pool(CANDIDATE, POOL_PAV, set(b for b, ok in available.items() if ok))),
    ]

    all_results = []
    for pool_name, pool_members in pools:
        print(f"\n  [{pool_name}] members: {pool_members}")
        t0 = time.time()
        result = run_swiss_pool(CANDIDATE, pool_name, pool_members, SWISS_SEEDS, SWISS_ROUNDS, SWISS_HANDS)
        elapsed = time.time() - t0
        m = result["metrics"]
        all_results.append(result)
        print(f"    delta={m['total_delta']:+d}, loss_2000={m['count_loss_2000']}, "
              f"rf_big_loss={m['raise_fold_big_loss_count']}, bust={m['bust_count']}, "
              f"collapse={m['collapse_count']}, min_hand={m['min_hand_delta']:+d}, "
              f"rank_mean={m['final_rank_mean']:.1f}, tables={result['n_tables']}, {elapsed:.0f}s")

    # Save
    agg_metrics = defaultdict(int)
    for r in all_results:
        for k, v in r["metrics"].items():
            if isinstance(v, (int, float)):
                agg_metrics[k] += v

    write_json(OUT_DIR / "step2_swiss_screening.json", {
        "candidate": CANDIDATE,
        "seeds": SWISS_SEEDS, "rounds": SWISS_ROUNDS, "hands": SWISS_HANDS, "table_size": TABLE_SIZE,
        "results": all_results,
        "aggregate": dict(agg_metrics),
    })

    print(f"\n  Swiss Aggregate: total_delta={agg_metrics['total_delta']:+d}, "
          f"loss_2000={agg_metrics['count_loss_2000']}, bust={agg_metrics['bust_count']}, "
          f"collapse={agg_metrics['collapse_count']}")
    return all_results


def run_forensics():
    """Step 3: Extract hand-level forensics from big losses."""
    print("\n" + "=" * 60)
    print("STEP 3: Hand-Level Big-Loss Forensics")
    print("=" * 60)

    # Load Step 2 ledger data
    swiss_file = OUT_DIR / "step2_swiss_screening.json"
    if not swiss_file.exists():
        print("  SKIP: step2_swiss_screening.json not found (run Step 2 first)")
        return None

    swiss_data = json.loads(swiss_file.read_text(encoding="utf-8"))
    all_ledger = []
    for pool_result in swiss_data.get("results", []):
        all_ledger.extend(pool_result.get("target_ledger", []))

    if not all_ledger:
        print("  No ledger data found")
        return None

    # Sort by hand_delta (worst first)
    all_ledger.sort(key=lambda r: r.get("hand_delta", 0))

    # Extract big loss hands (loss >= 1000)
    big_losses = [r for r in all_ledger if r.get("loss_1000")]
    very_big_losses = [r for r in all_ledger if r.get("loss_2000")]
    raise_fold_losses = [r for r in all_ledger if r.get("raise_fold_big_loss")]
    all_in_losses = [r for r in all_ledger if r.get("all_in_loss")]

    # Extract 20 worst hands
    worst_20 = all_ledger[:20]

    # Categorize loss patterns
    loss_patterns = defaultdict(list)
    for r in big_losses:
        if r.get("all_in_loss"):
            loss_patterns["all_in_loss"].append(r)
        elif r.get("raise_fold_big_loss"):
            loss_patterns["raise_fold_big_loss"].append(r)
        elif r.get("loss_2000"):
            loss_patterns["loss_2000_other"].append(r)
        else:
            loss_patterns["loss_1000"].append(r)

    forensics = {
        "total_hands": len(all_ledger),
        "big_loss_1000": len(big_losses),
        "big_loss_2000": len(very_big_losses),
        "raise_fold_big_loss": len(raise_fold_losses),
        "all_in_loss": len(all_in_losses),
        "loss_patterns": {k: len(v) for k, v in loss_patterns.items()},
        "worst_20_hands": worst_20,
        "hand_delta_distribution": _delta_distribution(all_ledger),
    }

    write_json(OUT_DIR / "step3_forensics.json", forensics)

    print(f"  Total hands analyzed: {forensics['total_hands']}")
    print(f"  Big losses (>=1000):  {forensics['big_loss_1000']} ({100*forensics['big_loss_1000']/max(1,forensics['total_hands']):.1f}%)")
    print(f"  Very big (>=2000):    {forensics['big_loss_2000']}")
    print(f"  Raise-fold big loss:  {forensics['raise_fold_big_loss']}")
    print(f"  All-in loss:          {forensics['all_in_loss']}")
    print(f"  Loss patterns:        {forensics['loss_patterns']}")
    print(f"  Worst 5 hand deltas:  {[r.get('hand_delta') for r in worst_20[:5]]}")

    return forensics


def _delta_distribution(ledger):
    """Bucket hand deltas for distribution analysis."""
    buckets = {
        "loss_5000_plus": 0,
        "loss_2000_5000": 0,
        "loss_1000_2000": 0,
        "loss_500_1000": 0,
        "loss_0_500": 0,
        "win_0_500": 0,
        "win_500_1000": 0,
        "win_1000_2000": 0,
        "win_2000_5000": 0,
        "win_5000_plus": 0,
    }
    for r in ledger:
        d = r.get("hand_delta", 0)
        if d <= -5000:
            buckets["loss_5000_plus"] += 1
        elif d <= -2000:
            buckets["loss_2000_5000"] += 1
        elif d <= -1000:
            buckets["loss_1000_2000"] += 1
        elif d <= -500:
            buckets["loss_500_1000"] += 1
        elif d < 0:
            buckets["loss_0_500"] += 1
        elif d < 500:
            buckets["win_0_500"] += 1
        elif d < 1000:
            buckets["win_500_1000"] += 1
        elif d < 2000:
            buckets["win_1000_2000"] += 1
        elif d < 5000:
            buckets["win_2000_5000"] += 1
        else:
            buckets["win_5000_plus"] += 1
    return buckets


def main():
    print("=" * 60)
    print("MyBot 5.2.3 Phase 5.0 Validation Gate")
    print("=" * 60)
    print(f"Candidate: {CANDIDATE}")
    print(f"Atlas baseline: {ATLAS_BOT}")
    print(f"Output: {OUT_DIR}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Validate candidate
    ok, msg = validate_bot(CANDIDATE)
    if not ok:
        print(f"FATAL: {CANDIDATE} validation failed: {msg}")
        return 1
    print(f"  OK {CANDIDATE}")

    ok2, msg2 = validate_bot(ATLAS_BOT)
    if not ok2:
        print(f"FATAL: {ATLAS_BOT} validation failed: {msg2}")
        return 1
    print(f"  OK {ATLAS_BOT}")

    total_start = time.time()

    # Step 1
    try:
        h2h_results = run_head_to_head()
    except Exception as e:
        print(f"  Step 1 FAILED: {e}")
        h2h_results = None

    # Step 2
    try:
        swiss_results = run_swiss_screening()
    except Exception as e:
        print(f"  Step 2 FAILED: {e}")
        import traceback
        traceback.print_exc()
        swiss_results = None

    # Step 3
    try:
        forensics = run_forensics()
    except Exception as e:
        print(f"  Step 3 FAILED: {e}")
        import traceback
        traceback.print_exc()
        forensics = None

    total_elapsed = time.time() - total_start
    print(f"\n{'='*60}")
    print(f"Validation Gate Complete in {total_elapsed:.0f}s ({total_elapsed/60:.1f}m)")
    print(f"Output: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
