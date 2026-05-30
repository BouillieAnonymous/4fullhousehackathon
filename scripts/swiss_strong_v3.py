"""Strong-field Swiss v3: 6.0 Alpha/Beta vs Pav7.9 + top performers.

Tests the complete 6.0 evolution against the strongest known opponents.
Includes Pav 7.9 (latest) + all Pav variants + top 101-bot finishers.

Usage:
  .venv310/Scripts/python.exe scripts/swiss_strong_v3.py
"""

import json, os, random, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = ROOT / "docs" / "research-source-docs" / "bot5series_research" / "swiss_strong_v3"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

CANDIDATES = [
    "mybot_6_0_alpha_submit",
    "mybot_6_0_beta_submit",
]

STRONG_POOL = [
    # Pav family (all versions, latest first)
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "external_pav_skantbot7_7",
    "external_pav_skantbot7_6",
    "external_pav_skantbot7_5",
    "external_pav_skantbot7_3",
    "external_pav_skantbot2",
    # Top 5 from 101-bot Swiss
    "mybot_value_risk_v3",
    "mybot_anti_balanced_v1",
    "mybot_5_2_4_submit",
    "mybot",
    "mybot_3_0_hybrid_a",
    # Key references
    "mybot_range_v2",
    "mybot_5_2_7_submit",
    "mybot_v5_candidate",
    "logic_position",
]

TRACKED = CANDIDATES + [
    "mybot_anti_balanced_v1",
    "mybot_5_2_7_submit",
    "mybot_range_v2",
]

TABLE_SIZE = 6
N_SEEDS = 3
N_ROUNDS = 3
N_HANDS = 200
STARTING_STACK = 10000


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "__init__.py").exists() or (d / "data").exists():
        return str(d)
    return str(d / "bot.py")


def classify_family(name):
    nl = name.lower()
    if "pav_skantbot" in nl: return "Pav"
    if name.startswith("mybot_6_"): return "MyBot 6.x"
    if name.startswith("mybot_5_"): return "MyBot 5.x"
    if name.startswith("mybot_v"): return "MyBot v-series"
    if any(name.startswith(p) for p in ["mybot_2_", "mybot_3_", "mybot_4_"]): return "MyBot legacy"
    if any(p in name for p in ["mybot_anti", "mybot_balanced", "mybot_exploit",
        "mybot_range", "mybot_risk", "mybot_stable", "mybot_value"]): return "MyBot other"
    if name in ("mybot", "logic_position"): return "Reference"
    return "Other"


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2: tables.append(t)
    return tables


def run_swiss(all_bots):
    print(f"Bots: {len(all_bots)}, Seeds: {N_SEEDS}, Rounds: {N_ROUNDS}")
    n_tables = len(all_bots) // TABLE_SIZE
    print(f"Tables: {n_tables * N_ROUNDS * N_SEEDS}")
    print(f"Pool: {sorted(all_bots)}")

    tracked_cums = {v: [] for v in TRACKED}
    tracked_ranks = {v: [] for v in TRACKED}
    tracked_tables = {v: [] for v in TRACKED}
    tracked_busts = {v: 0 for v in TRACKED}
    all_standings = []

    t0 = time.time()
    total_tables = 0

    for seed_idx, seed in enumerate(range(55001, 55001 + N_SEEDS)):
        print(f"\n-- Seed {seed} ({seed_idx+1}/{N_SEEDS}) --")
        rng = random.Random(seed)
        shuffled = list(all_bots); rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"sv3_s{seed}_r{rd}_t{ti}"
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
                        busted = stacks.get(v, STARTING_STACK) <= 0 or td <= -STARTING_STACK
                        tracked_tables[v].append(td)
                        if busted: tracked_busts[v] += 1

                total_tables += 1
                if total_tables % 10 == 0:
                    elapsed = time.time() - t0
                    parts = [f"{v.replace('mybot_','').replace('_submit','').replace('_alpha','a').replace('_beta','b'):10s}:{cumulative.get(v,0):+d}" for v in TRACKED]
                    print(f"  [{total_tables}t/{elapsed:.0f}s] {' | '.join(parts)}")

        standings = sorted(cumulative.items(), key=lambda x: -x[1])
        ranks = {b: i+1 for i, (b, _) in enumerate(standings)}
        all_standings.append({"seed": seed, "standings": [(b, c, ranks[b], classify_family(b)) for b, c in standings]})

        for v in TRACKED:
            tracked_cums[v].append(cumulative.get(v, 0))
            tracked_ranks[v].append(ranks.get(v, 0))

        top5 = standings[:5]
        print(f"  Top 5: {[(b[:30], c) for b, c in top5]}")
        for v in TRACKED:
            vs = v.replace("mybot_","").replace("_submit","").replace("_alpha","a").replace("_beta","b")
            print(f"  {vs:12s}: r={ranks.get(v,0):2d}/{len(all_bots)} c={cumulative.get(v,0):+7d}")

    elapsed = time.time() - t0

    # Compute aggregate rankings
    agg = defaultdict(lambda: {"total": 0, "ranks": [], "cums": [], "family": ""})
    for sd in all_standings:
        for bot, cum, rank, family in sd["standings"]:
            a = agg[bot]; a["total"] += cum; a["ranks"].append(rank)
            a["cums"].append(cum); a["family"] = family

    agg_list = []
    for bot, a in agg.items():
        n = len(a["ranks"])
        agg_list.append({
            "bot": bot, "family": a["family"],
            "total_cumulative": a["total"],
            "mean_cumulative": a["total"] / n,
            "mean_rank": sum(a["ranks"]) / n,
            "best_rank": min(a["ranks"]),
            "worst_rank": max(a["ranks"]),
            "cums": a["cums"], "ranks": a["ranks"],
        })
    agg_list.sort(key=lambda x: -x["total_cumulative"])

    return {
        "aggregate_rankings": agg_list,
        "seed_standings": all_standings,
        "total_tables": total_tables,
        "elapsed_minutes": elapsed / 60,
        "tracked": {v: {"cums": tracked_cums[v], "ranks": tracked_ranks[v],
                         "tables": tracked_tables[v], "busts": tracked_busts[v]} for v in TRACKED},
    }


def main():
    all_bots = list(set(CANDIDATES + STRONG_POOL))
    print("=" * 70)
    print(f"Strong-Field Swiss v3: {len(all_bots)} bots")
    print("=" * 70)
    for b in sorted(all_bots):
        ok = "OK" if Path(bot_path(b)).exists() else "MISSING!"
        print(f"  {ok}: {b}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = run_swiss(all_bots)

    # Print summary
    print("\n" + "=" * 70)
    print("STRONG-FIELD v3 RESULTS")
    print("=" * 70)

    td = results["tracked"]
    for v in TRACKED:
        vs = v.replace("mybot_","").replace("_submit","").replace("_alpha","a").replace("_beta","b")
        t = td[v]
        total = sum(t["cums"]); mean = total / len(t["cums"])
        mean_r = sum(t["ranks"]) / len(t["ranks"])
        pos = sum(1 for d in t["tables"] if d>0) / max(1, len(t["tables"]))
        print(f"{vs:15s} total={total:+8d}  avg_r={mean_r:.1f}  pos={pos:.0%}  busts={t['busts']}/{len(t['tables'])}  cums={t['cums']}")
        print(f"         per-table deltas: {t['tables']}")

    print("\nFull Rankings:")
    for i, a in enumerate(results["aggregate_rankings"], 1):
        marker = " ***" if a["bot"] in TRACKED else ""
        print(f"  {i:2d}. {a['bot']:45s} {a['total_cumulative']:+8d}  r={a['mean_rank']:.1f}  fam={a['family']}{marker}")

    # Save results
    (OUT_DIR / "swiss_results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    print(f"\nResults saved to {OUT_DIR}")
    print(f"Time: {results['elapsed_minutes']:.1f} min")


if __name__ == "__main__":
    raise SystemExit(main())
