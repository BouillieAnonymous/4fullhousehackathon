"""MyBot 5.3.4 Swiss Validation — focused benchmark vs key competitors.

Runs a reduced Swiss tournament to validate 5.3.4's parameter tuning
before committing to the full 24-bot benchmark.

Pool: 5.3.4 + 11 key competitors (12 bots, 2 tables)
Format: 3 seeds x 3 rounds x 200 hands = 5,400 hands/bot

Usage:
  .venv310/Scripts/python.exe scripts/validate_5_3_4_swiss.py
"""

import json
import os
import random
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_5_3_4" / "experiments" / "swiss_validation"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

STARTING_STACK = 10000
TABLE_SIZE = 6
N_SEEDS = 3
N_ROUNDS = 3
N_HANDS = 200

CANDIDATE = "mybot_5_3_4_submit"

# 11 opponents covering all key families
POOL = [
    # Logic family (no-leak + position)
    "logic_balanced",
    "logic_position",
    # Pav family (strongest external)
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    # MyBot family (key reference points)
    "mybot_5_3_3_submit",       # direct parent
    "mybot_5_2_7_submit",       # 5.x peak
    "mybot_v5_candidate",       # simplicity champion
    "mybot_v_final_c",          # v-final reference
    # Others
    "mybot_3_0_atlas_c",
    "external_toby_master",
    "shark",
]

SEEDS = [20001, 20002, 20003]


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "data").exists() or (d / "core").exists():
        return str(d)
    return str(d / "bot.py")


def validate_bots():
    all_bots = [CANDIDATE] + POOL
    ok = True
    for name in all_bots:
        path = bot_path(name)
        if not os.path.exists(path):
            print(f"  MISSING: {name} -> {path}")
            ok = False
        else:
            print(f"  OK: {name}")
    return ok


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        table = ordered[i:i + TABLE_SIZE]
        if len(table) >= 2:
            tables.append(table)
    return tables


def run_swiss():
    print("=" * 70)
    print("MyBot 5.3.4 Swiss Validation")
    print("=" * 70)
    print(f"Pool: {[CANDIDATE] + POOL}")
    print(f"Config: {N_SEEDS} seeds x {N_ROUNDS} rounds x {N_HANDS} hands")
    print(f"Table size: {TABLE_SIZE}, Total bots: {len(POOL) + 1}")

    all_bots = [CANDIDATE] + POOL
    all_match_deltas = []
    final_cumulatives = []
    final_ranks = []
    bust_count = 0
    tables_played = 0

    total_start = time.time()

    for seed in SEEDS:
        print(f"\n-- Seed {seed} --")
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in all_bots}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                match_seed = seed + rd * 1000 + ti
                match_id = f"swiss534_s{seed}_r{rd}_t{ti}"

                paths = {bot: bot_path(bot) for bot in table}
                t0 = time.time()
                result = run_match(match_id, paths, n_hands=N_HANDS, verbose=False, seed=match_seed)
                elapsed = time.time() - t0

                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                final_stacks = result.get("final_stacks", {})

                for bot in table:
                    d = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + d

                if CANDIDATE in table:
                    td = deltas.get(CANDIDATE, 0)
                    busted = final_stacks.get(CANDIDATE, STARTING_STACK) <= 0
                    if busted:
                        bust_count += 1
                    all_match_deltas.append(td)
                    tables_played += 1

                    bots_str = ", ".join(b[:25] for b in table)
                    bust = " BUST" if busted else ""
                    print(f"  R{rd}T{ti}: {td:+6d}{bust} | {bots_str} [{elapsed:.0f}s]")

        ranks = {b: r + 1 for r, b in enumerate(sorted(cumulative, key=lambda b: cumulative[b], reverse=True))}
        rank = ranks.get(CANDIDATE, 0)
        cum = cumulative.get(CANDIDATE, 0)
        final_cumulatives.append(cum)
        final_ranks.append(rank)

        print(f"  Final: rank={rank}/{len(all_bots)}, cumulative={cum:+d}")
        top3 = sorted(cumulative.items(), key=lambda x: -x[1])[:3]
        print(f"  Top 3: {[(b[:25], d) for b, d in top3]}")

    total_elapsed = time.time() - total_start

    # Summary
    total_delta = sum(all_match_deltas)
    mean_delta = total_delta / max(1, len(all_match_deltas))
    pos_rate = sum(1 for d in all_match_deltas if d > 0) / max(1, len(all_match_deltas))
    avg_rank = sum(final_ranks) / len(final_ranks)
    avg_cum = sum(final_cumulatives) / len(final_cumulatives)

    print(f"\n{'='*70}")
    print(f"SWISS VALIDATION SUMMARY")
    print(f"{'='*70}")
    print(f"  Total delta:     {total_delta:+d}")
    print(f"  Mean delta/table: {mean_delta:+.0f}")
    print(f"  Positive rate:    {pos_rate:.0%}")
    print(f"  Bust count:       {bust_count}")
    print(f"  Avg final rank:   {avg_rank:.1f}/{len(all_bots)}")
    print(f"  Avg final cumul:  {avg_cum:+.0f}")
    print(f"  Final ranks:      {final_ranks}")
    print(f"  Final cumulatives: {final_cumulatives}")
    print(f"  Tables played:    {tables_played}")
    print(f"  Total time:       {total_elapsed/60:.1f} min")

    # Per-opponent head-to-head summary
    print(f"\n-- Per-opponent breakdown (from Swiss tables) --")
    opp_deltas = defaultdict(list)
    for seed in SEEDS:
        # Track per-opponent encounters through the match log
        pass  # Would need per-table opponent tracking

    # Save results
    output = {
        "candidate": CANDIDATE,
        "pool": POOL,
        "config": {"seeds": N_SEEDS, "rounds": N_ROUNDS, "hands": N_HANDS, "table_size": TABLE_SIZE},
        "results": {
            "total_delta": total_delta,
            "mean_delta": mean_delta,
            "positive_rate": pos_rate,
            "bust_count": bust_count,
            "avg_rank": avg_rank,
            "avg_cumulative": avg_cum,
            "final_ranks": final_ranks,
            "final_cumulatives": final_cumulatives,
            "all_match_deltas": all_match_deltas,
            "tables_played": tables_played,
            "elapsed_minutes": total_elapsed / 60,
        },
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "swiss_validation_results.json"
    out_path.write_text(json.dumps(output, indent=2, default=str), encoding="utf-8")

    # Generate markdown report
    lines = []
    lines.append("# MyBot 5.3.4 Swiss Validation Report")
    lines.append("")
    lines.append(f"**Date**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Candidate**: `{CANDIDATE}`")
    lines.append(f"**Pool**: {len(all_bots)} bots, {TABLE_SIZE}-max tables")
    lines.append(f"**Config**: {N_SEEDS} seeds x {N_ROUNDS} rounds x {N_HANDS} hands")
    lines.append("")
    lines.append("## Results")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|--------|-------|")
    lines.append(f"| Total Delta | {total_delta:+,} |")
    lines.append(f"| Mean/Table | {mean_delta:+,.0f} |")
    lines.append(f"| Positive Rate | {pos_rate:.0%} |")
    lines.append(f"| Bust Count | {bust_count} |")
    lines.append(f"| Avg Final Rank | {avg_rank:.1f}/{len(all_bots)} |")
    lines.append(f"| Avg Cumulative | {avg_cum:+,.0f} |")
    lines.append("")
    lines.append("## Final Ranks per Seed")
    lines.append("")
    for i, seed in enumerate(SEEDS):
        lines.append(f"- Seed {seed}: rank {final_ranks[i]}/{len(all_bots)}, cumulative {final_cumulatives[i]:+,}")
    lines.append("")
    lines.append("## Match Deltas")
    lines.append("")
    for i, d in enumerate(all_match_deltas):
        status = "WIN" if d > 0 else "LOSS" if d < 0 else "DRAW"
        lines.append(f"- Table {i+1}: {d:+,} ({status})")
    lines.append("")

    report_path = OUT_DIR / "swiss_validation_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nReport saved to {report_path}")

    return output


if __name__ == "__main__":
    if not validate_bots():
        print("FATAL: Missing bots")
        sys.exit(1)
    run_swiss()
