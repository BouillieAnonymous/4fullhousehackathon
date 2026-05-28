"""Collect labeled fold-probability training samples from match replays.

Runs Swiss matches with a Fullhouse bot and extracts decision-point features
+ fold outcomes from the engine's action_log. Outputs a JSON file of
labeled samples ready for sklearn training.

Usage:
    python scripts/collect_training_data.py --candidate mybot_5_2 --hands 100 --seeds 3
"""

import json
import os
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

# Opponent pools for diverse data collection
COLLECTION_POOLS = [
    # Name, members
    ("weak", ["mybot_2_1", "shark", "aggressor", "mathematician", "template"]),
    ("strong", ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3", "mybot_2_1", "shark"]),
    ("pav", ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_7", "shark", "aggressor"]),
    ("varied", ["external_toby_tight_aggressive", "external_toby_loose_aggressive", "mybot_2_1", "shark", "template"]),
]

STARTING_STACK = 10000
MATCH_TIMEOUT = 180
TABLE_SIZE = 6


def _bot_path(bot_name):
    bot_dir = BOTS_DIR / bot_name
    if (bot_dir / "data").exists() or (bot_dir / "__init__.py").exists():
        return str(bot_dir)
    if (bot_dir / "bot.py").exists():
        return str(bot_dir / "bot.py")
    return str(bot_dir)


def validate_bot(bot_name):
    bot_py = BOTS_DIR / bot_name / "bot.py"
    if not bot_py.exists():
        return False, "bot.py not found"
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True, "compiled"
    except Exception as e:
        return False, f"compile error: {e}"


def extract_fold_samples(result, hand_num_offset=0):
    """Extract labeled fold samples from a match result's hand logs.

    Scans each hand's action_log for entries with _fp_features (raise/all_in
    decisions by our bot). Determines fold outcome by checking if the next
    non-hero action in the same hand was a fold.

    Returns list of dicts: {features..., predicted_fold_prob, opponent_folded}
    """
    samples = []
    hands = result.get("hands", [])

    for hand in hands:
        action_log = hand.get("action_log", [])
        hero_seat = None

        # Find hero seat from the action log
        for entry in action_log:
            if "_fp_features" in entry:
                # The seat of the entry with _fp_features IS the hero seat
                hero_seat = entry.get("seat")
                break

        if hero_seat is None:
            continue

        for i, entry in enumerate(action_log):
            fp_features = entry.get("_fp_features")
            if not fp_features:
                continue

            fp_predicted = entry.get("_fp_predicted")
            action_type = entry.get("action", "")
            amount = entry.get("amount", 0)

            # Determine outcome: did opponent fold after this action?
            opponent_folded = None
            for j in range(i + 1, len(action_log)):
                next_entry = action_log[j]
                next_seat = next_entry.get("seat")
                next_action = next_entry.get("action", "")
                if next_seat == hero_seat:
                    continue
                if next_action == "fold":
                    opponent_folded = True
                    break
                if next_action in ("raise", "all_in", "bet"):
                    opponent_folded = False
                    break

            if opponent_folded is None:
                # Hand ended without clear resolution (e.g., all-in called)
                opponent_folded = False

            sample = {
                **fp_features,
                "action_type": action_type,
                "amount": amount,
                "predicted_fold_prob": fp_predicted,
                "opponent_folded": opponent_folded,
            }
            samples.append(sample)

    return samples


def make_tables(standings, tie_break, table_size):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), table_size):
        table = ordered[i:i + table_size]
        if len(table) >= 2:
            tables.append(table)
    return tables


def run_collection_swiss(pool_name, pool_members, candidate, seeds, rounds, hands_per_match):
    """Run a Swiss tournament for data collection, extracting labeled samples."""
    all_bots = [candidate] + pool_members
    all_samples = []
    table_count = 0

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
                match_id = f"collect_{pool_name}_{seed}_r{round_num}_t{table_idx}"

                bot_paths = {bot: _bot_path(bot) for bot in table}

                t0 = time.time()
                result = run_match_with_timeout(
                    match_id=match_id, bot_paths=bot_paths,
                    hands=hands_per_match, seed=match_seed, timeout_s=MATCH_TIMEOUT,
                )
                elapsed = time.time() - t0

                # Extract fold samples from this match
                samples = extract_fold_samples(result)
                all_samples.extend(samples)
                table_count += 1

                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                target_delta = deltas.get(candidate, 0)
                n_folds = sum(1 for s in samples if s["opponent_folded"])
                n_no_fold = sum(1 for s in samples if not s["opponent_folded"])
                print(f"  [{pool_name}] seed={seed} r={round_num} t={table_idx}: "
                      f"delta={target_delta:+d}, samples={len(samples)} "
                      f"(fold={n_folds}, no_fold={n_no_fold}), {elapsed:.0f}s")

                # Update cumulative scores
                for bot in table:
                    cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)

    return all_samples


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Collect fold probability training data")
    parser.add_argument("--candidate", type=str, default="mybot_5_2", help="Bot name to collect data from")
    parser.add_argument("--hands", type=int, default=100, help="Hands per match")
    parser.add_argument("--seeds", type=int, default=3, help="Number of seeds per pool")
    parser.add_argument("--rounds", type=int, default=2, help="Swiss rounds per seed")
    parser.add_argument("--pools", type=str, default="all", help="Comma-separated pool names or 'all'")
    parser.add_argument("--output", type=str, default=None, help="Output JSON path")
    args = parser.parse_args()

    candidate = args.candidate

    if args.output:
        output_path = Path(args.output)
    else:
        output_path = BOTS_DIR / candidate / "data" / "training" / "fold_samples.json"

    # Validate candidate (use submit version for running)
    candidate_submit = candidate + "_submit"
    ok, msg = validate_bot(candidate_submit)
    if not ok:
        print(f"FATAL: {candidate_submit} validation failed: {msg}")
        return 1
    print(f"OK {candidate_submit}")

    # Validate all opponent bots
    all_opponents = set()
    for _, members in COLLECTION_POOLS:
        all_opponents.update(members)
    available = {}
    for bot_name in sorted(all_opponents):
        ok, msg = validate_bot(bot_name)
        available[bot_name] = ok
        if not ok:
            print(f"  SKIP {bot_name}: {msg}")

    # Select pools
    if args.pools == "all":
        selected_pools = COLLECTION_POOLS
    else:
        pool_names = set(args.pools.split(","))
        selected_pools = [(n, m) for n, m in COLLECTION_POOLS if n in pool_names]

    all_samples = []
    total_start = time.time()

    for pool_name, pool_template in selected_pools:
        # Build pool from available bots
        members = []
        for name in pool_template:
            if name == candidate_submit:
                continue
            if available.get(name):
                members.append(name)
        fallback = [b for b, ok in available.items() if ok and b != candidate_submit and b not in members]
        while len(members) < 5 and fallback:
            members.append(fallback.pop(0))
        members = members[:5]

        print(f"\n{'='*60}")
        print(f"Pool: {pool_name} ({len(members)} opponents)")
        print(f"{'='*60}")

        samples = run_collection_swiss(
            pool_name, members, candidate_submit,
            seeds=list(range(5001, 5001 + args.seeds)),
            rounds=args.rounds,
            hands_per_match=args.hands,
        )
        all_samples.extend(samples)

    total_elapsed = time.time() - total_start

    # Statistics
    n_folded = sum(1 for s in all_samples if s["opponent_folded"])
    n_not = sum(1 for s in all_samples if not s["opponent_folded"])
    n_total = len(all_samples)

    print(f"\n{'='*60}")
    print(f"Collection complete in {total_elapsed:.0f}s ({total_elapsed/60:.1f}m)")
    print(f"Total samples: {n_total}")
    print(f"  Opponent folded:    {n_folded} ({100*n_folded/max(1,n_total):.1f}%)")
    print(f"  Opponent didn't fold: {n_not} ({100*n_not/max(1,n_total):.1f}%)")
    print(f"Output: {output_path}")

    # Save
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps({
        "config": {
            "candidate": candidate_submit,
            "hands_per_match": args.hands,
            "seeds": args.seeds,
            "rounds": args.rounds,
            "pools": [name for name, _ in selected_pools],
        },
        "statistics": {
            "total_samples": n_total,
            "opponent_folded": n_folded,
            "opponent_didnt_fold": n_not,
            "fold_rate": n_folded / max(1, n_total),
        },
        "samples": all_samples,
    }, ensure_ascii=False, default=str, indent=2), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
