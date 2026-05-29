"""Quick Swiss tournament saving FULL 101-bot rankings for all seeds."""
import json, os, random, sys, time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = ROOT / "docs" / "research-source-docs" / "bot5series_research" / "cross_version_comparison"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

STARTING_STACK = 10000
TABLE_SIZE = 6
N_SEEDS = 3
N_ROUNDS = 3
N_HANDS = 200

TRACKED = [
    "mybot_5_2_7_submit", "mybot_5_3_3_submit",
    "mybot_5_3_4_submit", "mybot_5_4_0_submit",
]


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "__init__.py").exists() or (d / "data").exists():
        return str(d)
    return str(d / "bot.py")


def discover_usable():
    working = []
    for d in sorted(BOTS_DIR.iterdir()):
        if not d.is_dir():
            continue
        bot_py = d / "bot.py"
        if not bot_py.exists():
            continue
        try:
            compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        except Exception:
            continue
        name = d.name
        has_init = (d / "__init__.py").exists()
        has_data = (d / "data").exists()
        has_core = (d / "core").exists()
        if has_init or has_data or has_core:
            if name.endswith("_submit"):
                working.append(name)
            else:
                submit = BOTS_DIR / (name + "_submit")
                if submit.exists() and (submit / "bot.py").exists():
                    working.append(name + "_submit")
        else:
            working.append(name)
    return sorted(set(working))


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2:
            tables.append(t)
    return tables


def classify_family(name):
    name_lower = name.lower()
    if "pav_skantbot" in name_lower:
        return "Pav"
    if "external_toby" in name_lower:
        return "Toby"
    if name.startswith("logic_"):
        return "Logic"
    if name.startswith("mybot_5_"):
        return "MyBot 5.x"
    if name.startswith("mybot_v"):
        return "MyBot v-series"
    if any(name.startswith(p) for p in ["mybot_2_", "mybot_3_", "mybot_4_"]):
        return "MyBot legacy"
    if any(p in name for p in ["mybot_anti", "mybot_balanced", "mybot_exploit",
                                "mybot_final", "mybot_range", "mybot_risk",
                                "mybot_stable", "mybot_value"]):
        return "MyBot other"
    return "Other"


def run_swiss(usable):
    print(f"Bots: {len(usable)}, Seeds: {N_SEEDS}, Rounds: {N_ROUNDS}")
    print(f"Tables: {len(usable)//TABLE_SIZE * N_ROUNDS * N_SEEDS}")

    all_seed_standings = []
    tracked_cumulatives = {v: [] for v in TRACKED}
    tracked_ranks = {v: [] for v in TRACKED}

    t0 = time.time()
    total_tables = 0

    for seed_idx, seed in enumerate(range(51001, 51001 + N_SEEDS)):
        print(f"\n-- Seed {seed} ({seed_idx+1}/{N_SEEDS}) --")
        rng = random.Random(seed)
        shuffled = list(usable)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in usable}

        for rd in range(1, N_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"rk_s{seed}_r{rd}_t{ti}"
                paths = {b: bot_path(b) for b in table}
                try:
                    result = run_match(mid, paths, n_hands=N_HANDS, verbose=False, seed=ms)
                except Exception as e:
                    print(f"  ERR R{rd}T{ti}: {e}")
                    continue
                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                for bot in table:
                    cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)
                total_tables += 1

            if total_tables % 30 == 0:
                elapsed = time.time() - t0
                print(f"  [{total_tables} tables, {elapsed/60:.1f} min]")

        # Save FULL standings for this seed
        standings = sorted(cumulative.items(), key=lambda x: -x[1])
        ranks = {bot: i + 1 for i, (bot, _) in enumerate(standings)}

        all_seed_standings.append({
            "seed": seed,
            "standings": [(bot, cum, ranks[bot], classify_family(bot)) for bot, cum in standings],
        })

        for v in TRACKED:
            tracked_cumulatives[v].append(cumulative.get(v, 0))
            tracked_ranks[v].append(ranks.get(v, 0))

        # Print top 10 + tracked
        print(f"  Top 5:")
        for i, (bot, cum) in enumerate(standings[:5]):
            print(f"    {i+1}. {bot:45s} {cum:+8d}")
        for v in TRACKED:
            vs = v.replace("mybot_", "").replace("_submit", "")
            print(f"    {vs:12s}: rank={ranks.get(v, 0):3d}/{len(usable)}, cum={cumulative.get(v, 0):+8d}")

    elapsed = time.time() - t0

    # Compute aggregate across all seeds
    aggregate = defaultdict(lambda: {"total": 0, "best_rank": 999, "worst_rank": 0, "ranks": [], "cums": [], "family": ""})
    for seed_data in all_seed_standings:
        for bot, cum, rank, family in seed_data["standings"]:
            agg = aggregate[bot]
            agg["total"] += cum
            agg["best_rank"] = min(agg["best_rank"], rank)
            agg["worst_rank"] = max(agg["worst_rank"], rank)
            agg["ranks"].append(rank)
            agg["cums"].append(cum)
            agg["family"] = family

    # Compute aggregate metrics
    agg_list = []
    for bot, agg in aggregate.items():
        n = len(agg["ranks"])
        agg_list.append({
            "bot": bot,
            "family": agg["family"],
            "total_cumulative": agg["total"],
            "mean_cumulative": agg["total"] / n,
            "mean_rank": sum(agg["ranks"]) / n,
            "best_rank": agg["best_rank"],
            "worst_rank": agg["worst_rank"],
            "seeds_played": n,
            "cums": agg["cums"],
            "ranks": agg["ranks"],
        })

    agg_list.sort(key=lambda x: -x["total_cumulative"])

    return {
        "aggregate_rankings": agg_list,
        "seed_standings": all_seed_standings,
        "total_tables": total_tables,
        "elapsed_minutes": elapsed / 60,
        "tracked": {v: {"cums": tracked_cumulatives[v], "ranks": tracked_ranks[v]} for v in TRACKED},
    }


def generate_report(results, usable):
    """Generate the full rankings report and append to existing report."""
    agg = results["aggregate_rankings"]
    tracked_data = results["tracked"]

    L = []
    def add(s=""):
        L.append(s)

    add()
    add("---")
    add()
    add("# v2.1: Full Tournament Rankings (All 101 Bots)")
    add()
    add(f"**Seeds**: 3 | **Rounds**: 3 | **Tables**: {results['total_tables']} | **Hands**: {results['total_tables'] * 200:,}")
    add(f"**Runtime**: {results['elapsed_minutes']:.1f} min")
    add()

    # 1. Full 101-bot rankings
    add("## Full Aggregate Rankings (3-Seed Total)")
    add()
    add("| Rank | Bot | Family | Total Cumul | Mean Cumul | Mean Rank | Best | Worst | Seeds |")
    add("|------|-----|--------|------------|------------|-----------|------|-------|-------|")

    for i, a in enumerate(agg, 1):
        bot_short = a["bot"][:45]
        fam = a["family"]
        marker = " **<<<**" if a["bot"] in TRACKED else ""
        add(f"| {i} | `{bot_short}` | {fam} | {a['total_cumulative']:+,} | {a['mean_cumulative']:+,.0f} | {a['mean_rank']:.1f} | {a['best_rank']} | {a['worst_rank']} | {a['seeds_played']} |{marker}")

    add()

    # 2. Tracked versions summary
    add("## Tracked Versions Detail")
    add()
    add("| Version | Total | Mean | Mean Rank | Best | Worst | Per-Seed Cums | Per-Seed Ranks |")
    add("|---------|-------|------|-----------|------|-------|---------------|----------------|")

    for v in TRACKED:
        td = tracked_data[v]
        vs = v.replace("mybot_", "").replace("_submit", "")
        total = sum(td["cums"])
        mean = total / len(td["cums"])
        mean_r = sum(td["ranks"]) / len(td["ranks"])
        best_r = min(td["ranks"])
        worst_r = max(td["ranks"])
        cums_str = ", ".join(f"{c:+,}" for c in td["cums"])
        ranks_str = ", ".join(str(r) for r in td["ranks"])
        add(f"| `{vs}` | {total:+,} | {mean:+,.0f} | {mean_r:.1f} | {best_r} | {worst_r} | {cums_str} | {ranks_str} |")
    add()

    # 3. Per-family summary
    add("## Performance by Bot Family")
    add()
    families = defaultdict(lambda: {"total": 0, "count": 0, "bots": []})
    for a in agg:
        fam = a["family"]
        families[fam]["total"] += a["total_cumulative"]
        families[fam]["count"] += 1
        families[fam]["bots"].append((a["bot"], a["total_cumulative"]))

    add("| Family | Bots | Total Cumul | Avg/Bot | Best Bot | Best Cumul |")
    add("|--------|------|------------|---------|----------|------------|")
    for fam in sorted(families.keys()):
        f = families[fam]
        best_bot, best_cum = max(f["bots"], key=lambda x: x[1])
        best_short = best_bot[:30]
        add(f"| {fam} | {f['count']} | {f['total']:+,} | {f['total']/f['count']:+,.0f} | `{best_short}` | {best_cum:+,} |")
    add()

    # 4. Top 20 overall
    add("## Top 20 Bots (Aggregate)")
    add()
    add("| Rank | Bot | Family | Total Cumul | Mean Rank |")
    add("|------|-----|--------|------------|-----------|")
    for i, a in enumerate(agg[:20], 1):
        bot_short = a["bot"][:40]
        add(f"| {i} | `{bot_short}` | {a['family']} | {a['total_cumulative']:+,} | {a['mean_rank']:.1f} |")
    add()

    # 5. Bottom 10
    add("## Bottom 10 Bots")
    add()
    add("| Rank | Bot | Total Cumul | Mean Rank |")
    add("|------|-----|------------|-----------|")
    for i, a in enumerate(agg[-10:], len(agg) - 9):
        bot_short = a["bot"][:40]
        add(f"| {i} | `{bot_short}` | {a['total_cumulative']:+,} | {a['mean_rank']:.1f} |")
    add()

    # Save rankings JSON
    rankings_path = OUT_DIR / "full_rankings_v2_1.json"
    rankings_path.write_text(json.dumps({
        "aggregate_rankings": [{k: str(v) if isinstance(v, (list, dict)) else v for k, v in a.items()} for a in agg],
    }, indent=2, default=str), encoding="utf-8")

    # Append to report
    report_path = OUT_DIR / "cross_version_comparison_report.md"
    with open(report_path, "a", encoding="utf-8") as f:
        f.write("\n".join(L))

    print(f"\nReport appended to {report_path}")
    print(f"Rankings saved to {rankings_path}")


def main():
    print("=" * 70)
    print("FULL RANKINGS SWISS TOURNAMENT")
    print("=" * 70)

    usable = discover_usable()
    print(f"Usable bots: {len(usable)}")
    for v in TRACKED:
        if v not in usable:
            usable.append(v)
    usable = sorted(set(usable))
    print(f"Final pool: {len(usable)}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = run_swiss(usable)
    generate_report(results, usable)
    print(f"\nDone in {results['elapsed_minutes']:.1f} min")


if __name__ == "__main__":
    raise SystemExit(main())
