"""MyBot 5.4.0 Swiss Validation — quick benchmark vs key competitors.

Pool: 5.4.0 + 11 key competitors (12 bots, 2 tables)
Format: 3 seeds x 3 rounds x 200 hands

Usage:
  .venv310/Scripts/python.exe scripts/validate_5_4_0_swiss.py
"""

import json, os, random, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_5_4_0" / "experiments" / "swiss_validation"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

CANDIDATE = "mybot_5_4_0_submit"
POOL = [
    "logic_balanced", "logic_position",
    "external_pav_skantbot7_9", "external_pav_skantbot7_8",
    "mybot_5_3_4_submit", "mybot_5_3_3_submit", "mybot_5_2_7_submit",
    "mybot_v5_candidate", "mybot_v_final_c",
    "mybot_3_0_atlas_c", "external_toby_master", "shark",
]

SEEDS = [20001, 20002, 20003]
TABLE_SIZE, N_ROUNDS, N_HANDS = 6, 3, 200
STARTING_STACK = 10000


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "data").exists() or (d / "core").exists():
        return str(d)
    return str(d / "bot.py")


def validate_bots():
    for name in [CANDIDATE] + POOL:
        path = bot_path(name)
        if not os.path.exists(path):
            print(f"  MISSING: {name}")
            return False
        print(f"  OK: {name}")
    return True


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2:
            tables.append(t)
    return tables


def run_swiss():
    all_bots = [CANDIDATE] + POOL
    print(f"Pool: {len(all_bots)} bots, {len(SEEDS)} seeds x {N_ROUNDS} rounds x {N_HANDS} hands")
    print(f"Candidate: {CANDIDATE}")

    all_deltas, final_cums, final_ranks = [], [], []
    busts, tables_played = 0, 0
    t0 = time.time()

    for seed in SEEDS:
        print(f"\n-- Seed {seed} --")
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"swiss540_s{seed}_r{rd}_t{ti}"
                paths = {b: bot_path(b) for b in table}
                result = run_match(mid, paths, n_hands=N_HANDS, verbose=False, seed=ms)
                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                stacks = result.get("final_stacks", {})
                for bot in table:
                    cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)
                if CANDIDATE in table:
                    td = deltas.get(CANDIDATE, 0)
                    busted = stacks.get(CANDIDATE, STARTING_STACK) <= 0
                    if busted:
                        busts += 1
                    all_deltas.append(td)
                    tables_played += 1
                    bots_str = ", ".join(b[:25] for b in table)
                    bust = " BUST" if busted else ""
                    print(f"  R{rd}T{ti}: {td:+6d}{bust} | {bots_str}")

        ranks = {b: r + 1 for r, b in enumerate(sorted(cumulative, key=lambda b: cumulative[b], reverse=True))}
        rank = ranks.get(CANDIDATE, 0)
        cum = cumulative.get(CANDIDATE, 0)
        final_cums.append(cum)
        final_ranks.append(rank)
        top3 = sorted(cumulative.items(), key=lambda x: -x[1])[:3]
        print(f"  Final: rank={rank}/{len(all_bots)}, cumulative={cum:+d}")
        print(f"  Top 3: {[(b[:25], d) for b, d in top3]}")

    total_delta = sum(all_deltas)
    mean_delta = total_delta / max(1, len(all_deltas))
    pos_rate = sum(1 for d in all_deltas if d > 0) / max(1, len(all_deltas))
    avg_rank = sum(final_ranks) / len(final_ranks)

    print(f"\n{'='*60}")
    print(f"5.4.0 SWISS SUMMARY")
    print(f"{'='*60}")
    print(f"Total delta:     {total_delta:+d}")
    print(f"Mean delta:      {mean_delta:+.0f}")
    print(f"Positive rate:   {pos_rate:.0%}")
    print(f"Busts:           {busts}/{tables_played}")
    print(f"Avg rank:        {avg_rank:.1f}/{len(all_bots)}")
    print(f"Ranks:           {final_ranks}")
    print(f"Cumulatives:     {final_cums}")
    print(f"Time:            {(time.time()-t0)/60:.1f} min")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "results.json").write_text(json.dumps({
        "candidate": CANDIDATE,
        "total_delta": total_delta, "mean_delta": mean_delta,
        "positive_rate": pos_rate, "busts": busts,
        "avg_rank": avg_rank, "ranks": final_ranks,
        "cumulatives": final_cums, "all_deltas": all_deltas,
    }, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if not validate_bots():
        sys.exit(1)
    run_swiss()
