"""Black-box optimize range action multipliers via Swiss benchmark.

Uses scipy's differential evolution (available in the Docker image) to
optimize the ~80 multiplier values in range_current_hand.py against
aggregate Swiss tournament performance.

Each evaluation:
  1. Writes trial multipliers to data/action_multipliers.npz
  2. Runs N Swiss matches
  3. Returns aggregate score (total_delta - bust_penalty)

Usage:
    python scripts/optimize_range_multipliers.py --iterations 200 --matches-per-eval 3
"""

import json
import math
import os
import random
import sys
import time
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
CANDIDATE = "mybot_5_1"
DATA_DIR = BOTS_DIR / CANDIDATE / "data"

MATCH_TIMEOUT = 180
TABLE_SIZE = 6
STARTING_STACK = 10000

# Categories in order (must match range_current_hand.py:HAND_CATEGORIES)
CATEGORIES = [
    "nuts", "flush", "premium", "strong_made", "made_hands", "one_pair",
    "nut_flush_draw", "strong_draws", "weak_draws", "air",
]

# Tables to optimize and their default values
TABLE_DEFAULTS = {
    "check": {
        "nuts": 0.5, "premium": 0.7, "flush": 0.8,
        "strong_made": 0.75, "made_hands": 0.85, "one_pair": 0.9,
    },
    "bet": {
        "air": 0.5, "weak_draws": 0.8, "one_pair": 1.0,
        "made_hands": 1.1, "strong_draws": 1.15,
        "nut_flush_draw": 1.2, "strong_made": 1.2,
        "premium": 1.05, "flush": 1.0, "nuts": 0.9,
    },
    "bet_limp": {
        "air": 0.25, "weak_draws": 0.5, "one_pair": 1.0,
        "made_hands": 1.15, "strong_draws": 1.2,
        "nut_flush_draw": 1.25, "strong_made": 1.3,
        "premium": 1.1, "flush": 1.05, "nuts": 0.9,
    },
    "raise": {
        "air": 0.2, "weak_draws": 0.4, "one_pair": 0.8,
        "made_hands": 1.2, "strong_draws": 1.3,
        "nut_flush_draw": 1.35, "strong_made": 1.35,
        "premium": 1.4, "flush": 1.5, "nuts": 1.6,
    },
    "raise_limp": {
        "air": 0.08, "weak_draws": 0.2, "one_pair": 0.5,
        "made_hands": 1.3, "strong_draws": 1.4,
        "nut_flush_draw": 1.45, "strong_made": 1.5,
        "premium": 1.6, "flush": 1.7, "nuts": 1.8,
    },
    "all_in_turn": {
        "air": 0.05, "weak_draws": 0.15, "one_pair": 0.5,
        "made_hands": 1.3, "strong_draws": 1.4,
        "nut_flush_draw": 1.45, "strong_made": 1.4,
        "premium": 1.5, "flush": 1.6, "nuts": 1.7,
    },
    "all_in_default": {
        "air": 0.02, "weak_draws": 0.1, "one_pair": 0.4,
        "made_hands": 1.3, "nut_flush_draw": 1.35,
        "strong_made": 1.4, "premium": 1.5,
        "flush": 1.6, "nuts": 1.7,
    },
    "all_in_limp": {
        "air": 0.01, "weak_draws": 0.05, "one_pair": 0.3,
        "made_hands": 1.5, "strong_draws": 1.5,
        "nut_flush_draw": 1.6, "strong_made": 1.6,
        "premium": 1.8, "flush": 2.0, "nuts": 2.2,
    },
    "post_raise": {
        "air": 0.03, "weak_draws": 0.06, "one_pair": 0.15,
        "made_hands": 1.0, "strong_draws": 1.1,
        "nut_flush_draw": 1.2, "strong_made": 1.5,
        "premium": 2.0, "flush": 2.2, "nuts": 2.5,
    },
    "post_raise_limp": {
        "air": 0.02, "weak_draws": 0.04, "one_pair": 0.12,
        "made_hands": 1.1, "strong_draws": 1.2,
        "nut_flush_draw": 1.3, "strong_made": 1.7,
        "premium": 2.5, "flush": 2.8, "nuts": 3.0,
    },
}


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
        return False
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True
    except Exception:
        return False


def tables_to_vector(tables):
    """Flatten multiplier tables into a 1D numpy array."""
    vec = []
    for table_name in TABLE_DEFAULTS:
        for cat in CATEGORIES:
            if cat in TABLE_DEFAULTS[table_name]:
                vec.append(tables[table_name].get(cat, TABLE_DEFAULTS[table_name][cat]))
    return np.array(vec, dtype=np.float64)


def vector_to_tables(vec):
    """Reconstruct multiplier tables from a 1D numpy array."""
    tables = {}
    idx = 0
    for table_name in TABLE_DEFAULTS:
        tables[table_name] = {}
        for cat in CATEGORIES:
            if cat in TABLE_DEFAULTS[table_name]:
                tables[table_name][cat] = float(vec[idx])
                idx += 1
    return tables


def write_multipliers(tables, path):
    """Write multiplier tables as .npz for the bot to load."""
    data = {}
    for table_name, table in tables.items():
        for cat, val in table.items():
            data[f"{table_name}_{cat}"] = np.float32(val)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(str(path), **data)


def tables_from_defaults():
    return deepcopy(TABLE_DEFAULTS)


def get_bounds():
    """Get bounds for each parameter. Different tables have different ranges."""
    lb = []
    ub = []
    for table_name in TABLE_DEFAULTS:
        for cat in CATEGORIES:
            if cat not in TABLE_DEFAULTS[table_name]:
                continue
            default = TABLE_DEFAULTS[table_name][cat]
            if default < 0.1:
                # Very small values: keep them small
                lb.append(0.0)
                ub.append(0.3)
            elif default < 0.5:
                # Small values (air/weak multipliers)
                lb.append(0.0)
                ub.append(1.0)
            elif default < 1.0:
                # Medium values
                lb.append(0.1)
                ub.append(2.0)
            elif default < 2.0:
                # Strong values (premium multipliers)
                lb.append(0.2)
                ub.append(3.5)
            else:
                # Very strong (nuts in post_raise)
                lb.append(0.5)
                ub.append(5.0)
    return list(zip(lb, ub))


def evaluate_multipliers(tables, pool_bots, hands_per_match, seed):
    """Run a Swiss tournament with these multipliers and return aggregate score.

    Score = total_delta - bust_count * 5000
    """
    write_multipliers(tables, DATA_DIR / "action_multipliers.npz")

    all_bots = [CANDIDATE] + list(pool_bots)
    rng = random.Random(seed)
    shuffled = list(all_bots)
    rng.shuffle(shuffled)
    tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
    cumulative = {bot: 0 for bot in all_bots}

    total_delta = 0
    bust_count = 0
    tables_played = 0

    for round_num in range(2):
        ordered = sorted(cumulative, key=lambda b: (cumulative.get(b, 0),
                          tie_break.get(b, 0)), reverse=True)
        tables = []
        for i in range(0, len(ordered), TABLE_SIZE):
            t = ordered[i:i + TABLE_SIZE]
            if len(t) >= 2:
                tables.append(t)

        for table_idx, table in enumerate(tables, start=1):
            match_seed = seed + round_num * 1000 + table_idx
            match_id = f"opt_{seed}_r{round_num}_t{table_idx}"

            bot_paths = {bot: _bot_path(bot) for bot in table}

            result = run_match_with_timeout(
                match_id=match_id, bot_paths=bot_paths,
                hands=hands_per_match, seed=match_seed, timeout_s=MATCH_TIMEOUT,
            )

            deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
            final_stacks = result.get("final_stacks") or {}

            for bot in table:
                cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)

            if CANDIDATE in table:
                target_delta = deltas.get(CANDIDATE, 0)
                target_stack = final_stacks.get(CANDIDATE, STARTING_STACK)
                total_delta += target_delta
                if target_stack <= 0:
                    bust_count += 1
                tables_played += 1

    if tables_played == 0:
        return -1e9

    score = total_delta - bust_count * 5000
    return score


def random_search(n_iterations, pool_bots, hands_per_match, base_seed=8000):
    """Simple random search with best-so-far tracking."""
    bounds = get_bounds()
    n_params = len(bounds)

    best_tables = tables_from_defaults()
    best_score = evaluate_multipliers(best_tables, pool_bots, hands_per_match, base_seed)
    print(f"Baseline (default multipliers): score={best_score:.0f}")

    history = [{"iter": 0, "score": best_score}]

    for i in range(1, n_iterations + 1):
        # Random perturbation around current best
        if random.random() < 0.3:
            # Exploration: random sample from full space
            vec = np.array([random.uniform(lo, hi) for lo, hi in bounds])
        else:
            # Exploitation: perturb best
            best_vec = tables_to_vector(best_tables)
            noise = np.random.normal(0, 0.1, n_params)
            vec = best_vec + noise
            # Clip to bounds
            for j, (lo, hi) in enumerate(bounds):
                vec[j] = max(lo, min(hi, vec[j]))

        tables = vector_to_tables(vec)
        score = evaluate_multipliers(tables, pool_bots, hands_per_match, base_seed + i)

        history.append({"iter": i, "score": score})

        if score > best_score:
            best_score = score
            best_tables = tables
            print(f"  [{i}/{n_iterations}] NEW BEST: score={score:.0f} "
                  f"(+{score - history[0]['score']:.0f} vs baseline)")
        elif i % 5 == 0:
            print(f"  [{i}/{n_iterations}] score={score:.0f}, best={best_score:.0f}")

    return best_tables, best_score, history


def scipy_optimize(pool_bots, hands_per_match, base_seed=8000, maxiter=100):
    """Use scipy's differential evolution for sample-efficient optimization."""
    try:
        from scipy.optimize import differential_evolution
    except ImportError:
        print("scipy not available, falling back to random search")
        return random_search(maxiter, pool_bots, hands_per_match, base_seed)

    bounds = get_bounds()
    eval_count = [0]
    best_score = [-1e9]
    best_tables = [tables_from_defaults()]

    def objective(vec):
        eval_count[0] += 1
        tables = vector_to_tables(vec)
        score = evaluate_multipliers(tables, pool_bots, hands_per_match,
                                     base_seed + eval_count[0])
        if score > best_score[0]:
            best_score[0] = score
            best_tables[0] = tables
            print(f"  [Eval {eval_count[0]}] NEW BEST: score={score:.0f}")
        elif eval_count[0] % 5 == 0:
            print(f"  [Eval {eval_count[0]}] score={score:.0f}, best={best_score[0]:.0f}")
        return -score  # Minimize negative score

    baseline = evaluate_multipliers(tables_from_defaults(), pool_bots,
                                    hands_per_match, base_seed - 1)
    print(f"Baseline (default multipliers): score={baseline:.0f}")

    result = differential_evolution(
        objective, bounds, maxiter=maxiter, popsize=8,
        seed=base_seed, polish=False, workers=1,
    )

    print(f"\nOptimization complete: {eval_count[0]} evaluations")
    print(f"Best score: {best_score[0]:.0f} (baseline: {baseline:.0f})")

    return best_tables[0], best_score[0], []


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Optimize range action multipliers")
    parser.add_argument("--iterations", type=int, default=200, help="Max iterations")
    parser.add_argument("--matches-per-eval", type=int, default=3,
                        help="Seeds per evaluation (higher = less noise)")
    parser.add_argument("--method", type=str, default="scipy",
                        choices=["scipy", "random"], help="Optimization method")
    parser.add_argument("--pool", type=str, default="strong_mix",
                        choices=["strong_mix", "pav", "mixed", "official"],
                        help="Opponent pool to optimize against")
    parser.add_argument("--hands", type=int, default=100, help="Hands per match")
    args = parser.parse_args()

    # Build opponent pool
    POOLS = {
        "strong_mix": ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3",
                       "mybot_2_1", "shark"],
        "pav": ["external_pav_skantbot7_9", "external_pav_skantbot7_8",
                "external_pav_skantbot7_7", "shark", "aggressor"],
        "mixed": ["mybot_v_final_c", "external_pav_skantbot7_9", "mybot_2_1",
                  "shark", "aggressor"],
        "official": ["mybot_2_1", "shark", "aggressor", "mathematician", "template"],
    }
    pool_bots = POOLS.get(args.pool, POOLS["strong_mix"])

    # Validate bots
    for bot_name in [CANDIDATE] + pool_bots:
        if not validate_bot(bot_name):
            print(f"SKIP {bot_name}: not valid")
    print(f"Candidate: {CANDIDATE}")
    print(f"Pool ({args.pool}): {pool_bots}")
    print(f"Method: {args.method}, Iterations: {args.iterations}")
    print(f"Seeds per eval: {args.matches_per_eval}")
    print()

    t0 = time.time()

    if args.method == "scipy":
        best_tables, best_score, _ = scipy_optimize(
            pool_bots, args.hands, maxiter=args.iterations)
    else:
        best_tables, best_score, history = random_search(
            args.iterations, pool_bots, args.hands)

    elapsed = time.time() - t0
    print(f"\nOptimization finished in {elapsed:.0f}s ({elapsed/60:.1f}m)")

    # Save best multipliers
    out_path = DATA_DIR / "action_multipliers.npz"
    write_multipliers(best_tables, out_path)
    print(f"Best multipliers saved to {out_path}")

    # Also save as JSON for human inspection
    json_path = DATA_DIR / "action_multipliers.json"
    json_path.write_text(json.dumps(best_tables, indent=2), encoding="utf-8")
    print(f"Human-readable copy: {json_path}")

    # Print changes from defaults
    print(f"\nChanges from defaults:")
    defaults = TABLE_DEFAULTS
    n_changed = 0
    for table_name in best_tables:
        for cat in best_tables[table_name]:
            old = defaults[table_name].get(cat, 0)
            new = best_tables[table_name][cat]
            if abs(new - old) > 0.01:
                n_changed += 1
                direction = "+" if new > old else ""
                print(f"  {table_name}.{cat}: {old:.2f} → {new:.2f} ({direction}{new-old:.2f})")
    print(f"  {n_changed} parameters changed significantly")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
