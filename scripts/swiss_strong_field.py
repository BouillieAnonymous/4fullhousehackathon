"""Strong-field Swiss: 6.0 Alpha vs top performers + Pav family.

Tests 6.0 Alpha against the toughest possible field to measure
its ceiling and failure modes under maximum pressure.

Usage:
  .venv310/Scripts/python.exe scripts/swiss_strong_field.py
"""

import json, os, random, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_6_0_alpha" / "experiments" / "swiss_strong"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

CANDIDATE = "mybot_6_0_alpha_submit"

# Strong field: top Swiss performers + Pav family + key references
STRONG_POOL = [
    # Top 5 from 103-bot Swiss
    "mybot_value_risk_v3",          # #1 at +135k
    "mybot_anti_balanced_v1",       # #2 at +112k
    "mybot_5_2_4_submit",           # #3 at +111k
    "mybot",                         # #4 at +99k
    "mybot_3_0_hybrid_a",           # #5 at +86k
    # Pav family (strongest external)
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "external_pav_skantbot7_7",
    "external_pav_skantbot7_6",
    "external_pav_skantbot7_5",
    "external_pav_skantbot7_3",
    "external_pav_skantbot2",
    # Other strong references
    "mybot_range_v2",               # #2 reference
    "mybot_5_2_7_submit",           # 5.x reference
    "mybot_v5_candidate",           # simplicity champion
    "mybot_5_3_4_submit",           # tuned 5.3.x
    "logic_position",               # best logic bot
]

TABLE_SIZE = 6
N_SEEDS = 3
N_ROUNDS = 3
N_HANDS = 200
STARTING_STACK = 10000
TRACKED = [CANDIDATE, "mybot_anti_balanced_v1", "mybot_5_2_7_submit", "mybot_range_v2"]


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "__init__.py").exists() or (d / "data").exists(): return str(d)
    return str(d / "bot.py")


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2: tables.append(t)
    return tables


def run_swiss(all_bots):
    print(f"Strong-field Swiss: {len(all_bots)} bots, {N_SEEDS} seeds x {N_ROUNDS} rounds")
    print(f"Pool: {all_bots}")
    print()

    tracked_cums = {v: [] for v in TRACKED}
    tracked_ranks = {v: [] for v in TRACKED}
    tracked_tables = {v: [] for v in TRACKED}
    tracked_busts = {v: 0 for v in TRACKED}
    all_standings = []

    t0 = time.time()
    total_tables = 0

    for seed_idx, seed in enumerate(range(53001, 53001 + N_SEEDS)):
        print(f"-- Seed {seed} ({seed_idx+1}/{N_SEEDS}) --")
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"str_s{seed}_r{rd}_t{ti}"
                paths = {b: bot_path(b) for b in table}
                try:
                    result = run_match(mid, paths, n_hands=N_HANDS, verbose=False, seed=ms)
                except Exception as e:
                    continue
                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                stacks = result.get("final_stacks", {})
                for bot in table:
                    cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)

                for v in TRACKED:
                    if v in table:
                        td = deltas.get(v, 0)
                        busted = stacks.get(v, STARTING_STACK) <= 0
                        tracked_tables[v].append(td)
                        if busted: tracked_busts[v] += 1

                total_tables += 1

                # Print table results with tracked bots
                tracked_in_table = {v: deltas.get(v, 0) for v in TRACKED if v in table}
                if tracked_in_table:
                    bots_str = ", ".join(f"{v.replace('mybot_','').replace('_submit','').replace('_alpha',''):12s} {d:+6d}" for v, d in tracked_in_table.items())
                    all_str = ", ".join(f"{b.replace('mybot_','').replace('_submit','')[:15]:16s} {deltas.get(b,0):+6d}" for b in table)
                    print(f"  R{rd}T{ti}: {bots_str}")
                    print(f"          all: {all_str}")

        standings = sorted(cumulative.items(), key=lambda x: -x[1])
        ranks = {b: i+1 for i, (b, _) in enumerate(standings)}
        all_standings.append({"seed": seed, "standings": [(b, c, ranks[b]) for b, c in standings]})

        for v in TRACKED:
            tracked_cums[v].append(cumulative.get(v, 0))
            tracked_ranks[v].append(ranks.get(v, 0))

        print(f"  Final standings (top 5):")
        for i, (b, c) in enumerate(standings[:5]):
            marker = " ***" if b in TRACKED else ""
            print(f"    {i+1}. {b:45s} {c:+8d}{marker}")
        for v in TRACKED:
            vs = v.replace("mybot_","").replace("_submit","").replace("_alpha","")
            print(f"    {vs:12s}: rank={ranks.get(v,0):2d}/{len(all_bots)}, cum={cumulative.get(v,0):+8d}")
        print()

    elapsed = time.time() - t0

    # Compute aggregate
    agg = defaultdict(lambda: {"total": 0, "ranks": [], "cums": []})
    for sd in all_standings:
        for bot, cum, rank in sd["standings"]:
            a = agg[bot]; a["total"] += cum; a["ranks"].append(rank); a["cums"].append(cum)

    agg_list = []
    for bot, a in agg.items():
        n = len(a["ranks"])
        agg_list.append({"bot": bot, "total": a["total"], "mean": a["total"]/n,
                         "mean_rank": sum(a["ranks"])/n, "cums": a["cums"], "ranks": a["ranks"]})
    agg_list.sort(key=lambda x: -x["total"])

    return {
        "rankings": agg_list, "seed_standings": all_standings,
        "total_tables": total_tables, "elapsed_minutes": elapsed/60,
        "tracked": {v: {"cums": tracked_cums[v], "ranks": tracked_ranks[v],
                         "tables": tracked_tables[v], "busts": tracked_busts[v]} for v in TRACKED},
    }


def main():
    all_bots = [CANDIDATE] + [b for b in STRONG_POOL if b != CANDIDATE]
    print(f"Strong-field Swiss: {len(all_bots)} bots")
    for b in all_bots:
        bp = bot_path(b)
        ok = "OK" if Path(bp).exists() else "MISSING"
        print(f"  {ok}: {b}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = run_swiss(all_bots)

    # Summary
    print("=" * 70)
    print("STRONG-FIELD SWISS RESULTS")
    print("=" * 70)
    header = f"{'Version':20s} {'Total':>8s} {'Mean':>7s} {'Rank':>6s} {'Pos':>5s} {'Busts':>6s} {'Cumulatives'}"
    print(f"\n{header}")
    print("-" * 80)

    td = results["tracked"]
    for v in TRACKED:
        vs = v.replace("mybot_","").replace("_submit","").replace("_alpha","")
        cums = td[v]["cums"]
        total = sum(cums)
        mean = total / len(cums)
        mean_r = sum(td[v]["ranks"]) / len(td[v]["ranks"])
        pos = sum(1 for d in td[v]["tables"] if d > 0) / max(1, len(td[v]["tables"]))
        busts = td[v]["busts"]
        nt = len(td[v]["tables"])
        print(f"{vs:20s} {total:+8d} {mean:+7.0f} {mean_r:5.1f}  {pos:4.0%} {busts:3d}/{nt:<3d} {cums}")

    print(f"\nFull rankings:")
    for i, a in enumerate(results["rankings"], 1):
        marker = " ***" if a["bot"] in TRACKED else ""
        print(f"  {i:2d}. {a['bot']:45s} {a['total']:+8d} (r={a['mean_rank']:.1f}){marker}")

    # Save
    (OUT_DIR / "strong_swiss_results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved to {OUT_DIR}")
    print(f"Time: {results['elapsed_minutes']:.1f} min")


if __name__ == "__main__":
    raise SystemExit(main())
