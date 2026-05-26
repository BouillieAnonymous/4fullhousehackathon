"""Screening evaluation: mybot_4_0_framework vs official bots + Pav strong reference."""
import json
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
OUT_DIR = BOTS_DIR / "mybot_4_0_framework" / "experiments" / "screening"
STARTING_STACK = 10000
MATCH_TIMEOUT = 180

TARGET_BOT = "mybot_4_0_framework"
SEEDS = list(range(3906, 3909))  # 3 seeds
ROUNDS = 2
HANDS = 100
TABLE_SIZE = 6

# Pool definitions
POOL_OFFICIAL = ["mybot_2_1", "shark", "aggressor", "mathematician", "template"]
POOL_STRONG = ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3", "mybot_2_1", "shark"]
POOL_PAV_LATEST = ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_7", "external_pav_skantbot7_6", "shark"]
POOL_PAV_STACK = ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_6", "external_pav_skantbot7_5", "mybot_v_final_c"]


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


def build_pool(candidate, pool_template, all_bots):
    """Build 5 opponents, substituting if candidate overlaps."""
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


def run_pool(candidate, pool_name, pool_members, seeds, rounds, hands):
    all_bots = [candidate] + pool_members
    all_match_deltas = []
    final_ranks = []
    bot_errors = 0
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
                match_id = f"m40_{candidate}_{pool_name}_{seed}_r{round_num}_t{table_idx}"

                bot_paths = {}
                for bot in table:
                    bot_dir = BOTS_DIR / bot
                    if (bot_dir / "data" / "strategy_atlas.json").exists() or (bot_dir / "__init__.py").exists():
                        bot_paths[bot] = str(bot_dir)  # directory path for atlas bots
                    else:
                        bot_paths[bot] = str(bot_dir / "bot.py")

                result = run_match_with_timeout(
                    match_id=match_id, bot_paths=bot_paths,
                    hands=hands, seed=match_seed, timeout_s=MATCH_TIMEOUT,
                )

                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}
                errors = result.get("bot_errors") or {}

                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + delta
                    if bot == candidate:
                        all_match_deltas.append(delta)
                    if errors.get(bot):
                        if bot == candidate:
                            bot_errors += 1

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

    # Metrics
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
    worst_3 = sorted_deltas[:3]
    worst_3_avg = sum(worst_3) / len(worst_3) if worst_3 else 0

    hand_deltas = [r["hand_delta"] for r in target_ledger]
    min_hand = min(hand_deltas) if hand_deltas else 0
    count_loss_1000 = sum(1 for r in target_ledger if r.get("loss_1000"))
    count_loss_2000 = sum(1 for r in target_ledger if r.get("loss_2000"))
    raise_fold_big_loss = sum(1 for r in target_ledger if r.get("raise_fold_big_loss"))
    all_in_loss = sum(1 for r in target_ledger if r.get("all_in_loss"))
    timeout_count = sum(1 for r in table_rows if r.get("timeout"))

    seed_totals = defaultdict(int)
    for r in table_rows:
        seed_totals[str(r["seed"])] += r.get("target_delta", 0)

    metrics = {
        "total_delta": total_d,
        "mean_delta": mean_d,
        "median_delta": median_d,
        "positive_rate": positive_rate,
        "bust_count": bust_count,
        "collapse_count": collapse_count,
        "worst_match": worst_match,
        "worst_3_average": worst_3_avg,
        "min_hand_delta": min_hand,
        "count_loss_1000": count_loss_1000,
        "count_loss_2000": count_loss_2000,
        "raise_fold_big_loss_count": raise_fold_big_loss,
        "all_in_loss_count": all_in_loss,
        "error_count": bot_errors,
        "timeout_count": timeout_count,
        "hands_played": len(target_ledger),
        "final_rank_mean": sum(final_ranks) / len(final_ranks) if final_ranks else 0,
        "seed_totals": dict(seed_totals),
    }
    return {"candidate": candidate, "pool": pool_name, "metrics": metrics, "n_tables": n_tables,
            "table_rows": table_rows, "target_ledger": target_ledger}


def main():
    print("=== MyBot 4.0 Framework Screening ===")
    print(f"Target: {TARGET_BOT}")
    print(f"Seeds: {SEEDS[0]}-{SEEDS[-1]}, Rounds: {ROUNDS}, Hands: {HANDS}, Table: {TABLE_SIZE}-max")
    print()

    # Validate target
    ok, msg = validate_bot(TARGET_BOT)
    if not ok:
        print(f"FATAL: {TARGET_BOT} validation failed: {msg}")
        return 1
    print(f"  OK {TARGET_BOT}")

    # Validate available bots
    all_pool_bots = set()
    for pool in [POOL_OFFICIAL, POOL_STRONG, POOL_PAV_LATEST, POOL_PAV_STACK]:
        all_pool_bots.update(pool)
    all_pool_bots.discard(TARGET_BOT)

    available = {}
    for bot_name in sorted(all_pool_bots):
        ok_b, msg_b = validate_bot(bot_name)
        if ok_b:
            available[bot_name] = True
            print(f"  OK {bot_name}")
        else:
            available[bot_name] = False
            print(f"  SKIP {bot_name}: {msg_b}")

    # Build pools
    pools = [
        ("official_reference", build_pool(TARGET_BOT, POOL_OFFICIAL, set(available.keys()))),
        ("strong_mix", build_pool(TARGET_BOT, POOL_STRONG, set(available.keys()))),
        ("pav_latest", build_pool(TARGET_BOT, POOL_PAV_LATEST, set(available.keys()))),
        ("pav_version_stack", build_pool(TARGET_BOT, POOL_PAV_STACK, set(available.keys()))),
    ]

    all_results = []
    total_start = time.time()

    for pool_name, pool_members in pools:
        t0 = time.time()
        print(f"\n[{pool_name}] members: {pool_members}")
        result = run_pool(TARGET_BOT, pool_name, pool_members, SEEDS, ROUNDS, HANDS)
        elapsed = time.time() - t0
        m = result["metrics"]
        all_results.append(result)
        print(f"  total_delta={m['total_delta']:+d}, loss_2000={m['count_loss_2000']}, rf_big_loss={m['raise_fold_big_loss_count']}, bust={m['bust_count']}, collapse={m['collapse_count']}, min_hand={m['min_hand_delta']}, rank_mean={m['final_rank_mean']:.1f}, n_tables={result['n_tables']}, {elapsed:.0f}s")

    total_elapsed = time.time() - total_start
    print(f"\nTotal elapsed: {total_elapsed:.0f}s ({total_elapsed/60:.1f}m)")

    # Aggregate
    agg = {"metrics": defaultdict(int), "pools": {}}
    for r in all_results:
        agg["pools"][r["pool"]] = r["metrics"]
        for k, v in r["metrics"].items():
            if isinstance(v, (int, float)):
                agg["metrics"][k] += v

    # Save results
    write_json(OUT_DIR / "results.json", {
        "candidate": TARGET_BOT,
        "seeds": SEEDS, "rounds": ROUNDS, "hands": HANDS, "table_size": TABLE_SIZE,
        "results": all_results,
        "aggregate": {k: v for k, v in agg["metrics"].items()},
    })

    # Summary
    am = agg["metrics"]
    n_pools = len(all_results)
    print(f"\n{'='*60}")
    print(f"Aggregate across {n_pools} pools:")
    print(f"  total_delta:      {am['total_delta']:+d}")
    print(f"  loss_2000:        {am['count_loss_2000']}")
    print(f"  rf_big_loss:      {am['raise_fold_big_loss_count']}")
    print(f"  all_in_loss:      {am['all_in_loss_count']}")
    print(f"  bust:             {am['bust_count']}")
    print(f"  collapse:         {am['collapse_count']}")
    print(f"  min_hand_delta:   {am['min_hand_delta']}")
    print(f"  error_count:      {am['error_count']}")
    print(f"  timeout_count:    {am['timeout_count']}")
    print(f"  hands_played:     {am['hands_played']}")
    print(f"\nPer-pool:")
    for r in all_results:
        m = r["metrics"]
        print(f"  {r['pool']:25s} | {m['total_delta']:+8d} | loss2k={m['count_loss_2000']:2d} | bust={m['bust_count']} | collapse={m['collapse_count']} | min_hand={m['min_hand_delta']:+d}")
    print(f"\nOutput: {OUT_DIR / 'results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
