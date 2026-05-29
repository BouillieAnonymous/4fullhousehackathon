"""MyBot 6.0 Alpha Swiss Validation — 101-bot full-scale tournament.

Tests 6.0 Alpha against all bots + key reference versions.
Saves full rankings, per-family analysis, and detailed metrics.

Usage:
  .venv310/Scripts/python.exe scripts/validate_6_0_alpha.py
"""

import json, os, random, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_6_0_alpha" / "experiments" / "swiss_validation"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

CANDIDATE = "mybot_6_0_alpha_submit"
TRACKED = [
    CANDIDATE,
    "mybot_anti_balanced_v1",   # #1 reference
    "mybot_range_v2",           # #2 reference
    "mybot_5_2_7_submit",        # 5.x best reference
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


def discover_usable():
    working = []
    for d in sorted(BOTS_DIR.iterdir()):
        if not d.is_dir(): continue
        bot_py = d / "bot.py"
        if not bot_py.exists(): continue
        try:
            compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        except Exception:
            continue
        name = d.name
        has_init = (d / "__init__.py").exists()
        has_data = (d / "data").exists()
        if has_init or has_data:
            if name.endswith("_submit"): working.append(name)
            else:
                submit = BOTS_DIR / (name + "_submit")
                if submit.exists() and (submit / "bot.py").exists():
                    working.append(name + "_submit")
        else:
            working.append(name)
    return sorted(set(working))


def classify_family(name):
    nl = name.lower()
    if "pav_skantbot" in nl: return "Pav"
    if "external_toby" in nl: return "Toby"
    if name.startswith("logic_"): return "Logic"
    if name.startswith("mybot_6_"): return "MyBot 6.x"
    if name.startswith("mybot_5_"): return "MyBot 5.x"
    if name.startswith("mybot_v"): return "MyBot v-series"
    if any(name.startswith(p) for p in ["mybot_2_", "mybot_3_", "mybot_4_"]): return "MyBot legacy"
    if any(p in name for p in ["mybot_anti", "mybot_balanced", "mybot_exploit",
        "mybot_final", "mybot_range", "mybot_risk", "mybot_stable", "mybot_value"]): return "MyBot other"
    if name in ("mybot", "shark", "aggressor", "mathematician", "ref_bot_2", "template",
                "sunzhengkaibot", "gto_approx_v1"): return "Reference"
    return "Other"


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2: tables.append(t)
    return tables


def run_swiss(usable):
    all_bots = list(usable)
    print(f"Bots: {len(all_bots)}, Seeds: {N_SEEDS}, Rounds: {N_ROUNDS}")
    print(f"Tables: {len(all_bots)//TABLE_SIZE * N_ROUNDS * N_SEEDS}")

    # Tracking
    tracked_cums = {v: [] for v in TRACKED}
    tracked_ranks = {v: [] for v in TRACKED}
    tracked_tables = {v: [] for v in TRACKED}
    tracked_busts = {v: 0 for v in TRACKED}
    all_standings = []

    t0 = time.time()
    total_tables = 0

    for seed_idx, seed in enumerate(range(52001, 52001 + N_SEEDS)):
        print(f"\n-- Seed {seed} ({seed_idx+1}/{N_SEEDS}) --")
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"v6a_s{seed}_r{rd}_t{ti}"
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
                if total_tables % 30 == 0:
                    elapsed = time.time() - t0
                    parts = [f"{v.replace('mybot_','').replace('_submit','').replace('_alpha',''):12s}:{cumulative.get(v,0):+d}" for v in TRACKED]
                    print(f"  [{total_tables}t, {elapsed/60:.1f}m] {' | '.join(parts)}")

        # End of seed
        standings = sorted(cumulative.items(), key=lambda x: -x[1])
        ranks = {b: i+1 for i, (b, _) in enumerate(standings)}
        all_standings.append({"seed": seed, "standings": [(b, c, ranks[b], classify_family(b)) for b, c in standings]})

        for v in TRACKED:
            tracked_cums[v].append(cumulative.get(v, 0))
            tracked_ranks[v].append(ranks.get(v, 0))

        vs = CANDIDATE.replace("mybot_","").replace("_submit","").replace("_alpha","")
        print(f"  {vs:12s}: rank={ranks.get(CANDIDATE,0):3d}/{len(all_bots)}, cum={cumulative.get(CANDIDATE,0):+8d}")
        for v in TRACKED[1:]:
            vs2 = v.replace("mybot_","").replace("_submit","").replace("_alpha","")
            print(f"  {vs2:12s}: rank={ranks.get(v,0):3d}/{len(all_bots)}, cum={cumulative.get(v,0):+8d}")

    elapsed = time.time() - t0

    # Compute aggregate rankings
    agg = defaultdict(lambda: {"total": 0, "ranks": [], "cums": [], "family": ""})
    for sd in all_standings:
        for bot, cum, rank, family in sd["standings"]:
            a = agg[bot]
            a["total"] += cum
            a["ranks"].append(rank)
            a["cums"].append(cum)
            a["family"] = family

    agg_list = []
    for bot, a in agg.items():
        n = len(a["ranks"])
        agg_list.append({
            "bot": bot, "family": a["family"],
            "total_cumulative": a["total"],
            "mean_cumulative": a["total"] / n,
            "mean_rank": sum(a["ranks"]) / n,
            "best_rank": min(a["ranks"]),
            "worst_rank": max(a["worst_ranks"]) if "worst_ranks" in a else max(a["ranks"]),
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
    print("=" * 70)
    print("MyBot 6.0 Alpha — 101-Bot Swiss Validation")
    print("=" * 70)

    usable = discover_usable()
    for v in TRACKED:
        if v not in usable: usable.append(v)
    usable = sorted(set(usable))
    print(f"Pool: {len(usable)} bots")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = run_swiss(usable)

    # Save raw data
    (OUT_DIR / "swiss_results.json").write_text(
        json.dumps(results, indent=2, default=str), encoding="utf-8")

    # Quick summary
    agg = results["aggregate_rankings"]
    tracked_data = results["tracked"]
    print(f"\n{'='*70}")
    print("SWISS RESULTS — Tracked Versions")
    print(f"{'='*70}")

    for v in TRACKED:
        td = tracked_data[v]
        vs = v.replace("mybot_","").replace("_submit","").replace("_alpha","")
        total = sum(td["cums"])
        mean = total / len(td["cums"])
        mean_r = sum(td["ranks"]) / len(td["ranks"])
        pos = sum(1 for d in td["tables"] if d > 0) / max(1, len(td["tables"]))
        print(f"  {vs:16s}: cum={total:+8d}  mean_r={mean_r:.1f}  pos={pos:.0%}  "
              f"busts={td['busts']}/{len(td['tables'])}  cums={td['cums']}")

    # Find 6.0 alpha's overall rank
    for i, a in enumerate(agg, 1):
        if a["bot"] == CANDIDATE:
            print(f"\n  6.0 Alpha overall rank: {i}/{len(usable)} (total={a['total_cumulative']:+d})")
            break

    # Top 5 overall
    print(f"\n  Top 5 overall:")
    for i, a in enumerate(agg[:5], 1):
        print(f"    {i}. {a['bot']:45s} {a['total_cumulative']:+8d}")

    print(f"\nResults saved to {OUT_DIR}")
    print(f"Time: {results['elapsed_minutes']:.1f} min")


if __name__ == "__main__":
    raise SystemExit(main())
