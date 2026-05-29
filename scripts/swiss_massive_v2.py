"""Full-Scale Swiss Tournament v2.0 — ALL available bots, multi-metric analysis.

Tests the 4 key versions (5.2.7, 5.3.3, 5.3.4, 5.4.0) in a realistic large-scale
Swiss tournament with ALL working bots in the repository.

Design:
  - Discover & validate all bots with usable bot.py
  - 6-max tables, 5 seeds x 5 rounds x 200 hands
  - Multi-metric: total delta, median, positive rate, busts, worst-3, best-3,
    avg rank, consistency score, per-family analysis
  - Generates v2.0 report appended to cross_version_comparison_report.md

Usage:
  .venv310/Scripts/python.exe scripts/swiss_massive_v2.py
"""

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
N_SEEDS = 5
N_ROUNDS = 5
N_HANDS = 200

# The 4 key versions we're tracking
TRACKED = [
    "mybot_5_2_7_submit",
    "mybot_5_3_3_submit",
    "mybot_5_3_4_submit",
    "mybot_5_4_0_submit",
]

# Bot families for post-hoc analysis
FAMILIES = {
    "Pav Skantbot": ["external_pav_skantbot"],
    "Toby": ["external_toby_"],
    "Logic": ["logic_"],
    "MyBot 5.x": ["mybot_5_"],
    "MyBot v-series": ["mybot_v"],
    "MyBot legacy": ["mybot_2_", "mybot_3_", "mybot_4_"],
    "MyBot other": ["mybot_anti_", "mybot_balanced", "mybot_exploit", "mybot_final_",
                    "mybot_range_", "mybot_risk_", "mybot_stable_", "mybot_value_"],
    "Reference": ["shark", "aggressor", "mathematician", "ref_bot_2", "template",
                  "sunzhengkaibot", "gto_approx_v1"],
    "External other": ["external_other_placeholder"],  # placeholder
}


def discover_bots():
    """Find all bots with working bot.py files."""
    working = []
    broken = []

    for d in sorted(BOTS_DIR.iterdir()):
        if not d.is_dir():
            continue
        name = d.name
        bot_py = d / "bot.py"
        if not bot_py.exists():
            continue

        # Quick validation: try to compile the bot.py
        try:
            compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
            working.append(name)
        except Exception as e:
            broken.append((name, str(e)[:80]))

    return working, broken


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "__init__.py").exists() or (d / "data").exists():
        return str(d)
    return str(d / "bot.py")


def classify_family(name):
    for family, prefixes in FAMILIES.items():
        for prefix in prefixes:
            if name.startswith(prefix) or prefix in name:
                return family
    return "Other"


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2:
            tables.append(t)
    return tables


def run_massive_swiss(all_bots):
    """Run full-scale Swiss tournament."""
    print(f"\n{'='*70}")
    print(f"FULL-SCALE SWISS TOURNAMENT")
    print(f"Bots: {len(all_bots)}, Table size: {TABLE_SIZE}")
    print(f"Seeds: {N_SEEDS}, Rounds: {N_ROUNDS}, Hands: {N_HANDS}")
    print(f"Total matches: {len(all_bots) // TABLE_SIZE * N_ROUNDS * N_SEEDS}")
    print(f"{'='*70}")

    # Tracking structures
    tracked_cumulatives = {v: [] for v in TRACKED}
    tracked_ranks = {v: [] for v in TRACKED}
    tracked_deltas = {v: [] for v in TRACKED}
    tracked_busts = {v: 0 for v in TRACKED}
    tracked_tables = {v: 0 for v in TRACKED}

    # Per-family tracking
    family_deltas = defaultdict(list)

    all_final_standings = []
    total_tables = 0
    t0 = time.time()

    for seed_idx, seed in enumerate(range(50001, 50001 + N_SEEDS)):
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
                mid = f"mass_s{seed}_r{rd}_t{ti}"
                paths = {b: bot_path(b) for b in table}

                try:
                    result = run_match(mid, paths, n_hands=N_HANDS, verbose=False, seed=ms)
                except Exception as e:
                    print(f"  ERROR R{rd}T{ti}: {e}")
                    continue

                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                stacks = result.get("final_stacks", {})

                for bot in table:
                    d = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + d

                # Track our 4 key versions
                for v in TRACKED:
                    if v in table:
                        td = deltas.get(v, 0)
                        busted = stacks.get(v, STARTING_STACK) <= 0 or td <= -STARTING_STACK
                        tracked_deltas[v].append(td)
                        tracked_tables[v] += 1
                        if busted:
                            tracked_busts[v] += 1

                total_tables += 1

                # Progress indicator
                if total_tables % 20 == 0:
                    elapsed = time.time() - t0
                    parts = []
                    for v in TRACKED:
                        vs = v.replace("mybot_", "").replace("_submit", "")
                        parts.append(f"{vs}:{cumulative.get(v,0):+d}")
                    print(f"  [{total_tables} tables, {elapsed/60:.1f} min] {' | '.join(parts)}")

        # End of seed: record final standings
        ranks = {b: r + 1 for r, b in enumerate(sorted(cumulative, key=lambda b: cumulative[b], reverse=True))}
        for v in TRACKED:
            tracked_cumulatives[v].append(cumulative.get(v, 0))
            tracked_ranks[v].append(ranks.get(v, 0))

        all_final_standings.append({"seed": seed, "standings": dict(sorted(cumulative.items(), key=lambda x: -x[1])[:20])})

        # Print top 5 and tracked positions
        top5 = sorted(cumulative.items(), key=lambda x: -x[1])[:5]
        print(f"  Top 5: {[(b[:30], d) for b, d in top5]}")
        for v in TRACKED:
            print(f"  {v.replace('mybot_','').replace('_submit',''):12s}: rank={ranks.get(v,0):3d}/{len(all_bots)}, cum={cumulative.get(v,0):+8d}")

    elapsed = time.time() - t0

    return {
        "cumulatives": tracked_cumulatives,
        "ranks": tracked_ranks,
        "deltas": tracked_deltas,
        "busts": tracked_busts,
        "tables": tracked_tables,
        "all_standings": all_final_standings,
        "total_tables": total_tables,
        "elapsed_minutes": elapsed / 60,
    }


def compute_metrics(results):
    """Compute comprehensive multi-dimensional metrics for each tracked version."""
    metrics = {}

    for v in TRACKED:
        cums = results["cumulatives"][v]
        ranks = results["ranks"][v]
        deltas = results["deltas"][v]
        busts = results["busts"][v]
        tables = results["tables"][v]

        if not cums:
            continue

        sorted_deltas = sorted(deltas)
        n = len(sorted_deltas)
        sorted_cums = sorted(cums)

        metrics[v] = {
            # Core
            "total_cumulative": sum(cums),
            "mean_cumulative": sum(cums) / len(cums),
            "median_cumulative": sorted_cums[len(cums) // 2],
            # Ranks
            "mean_rank": sum(ranks) / len(ranks),
            "best_rank": min(ranks),
            "worst_rank": max(ranks),
            # Per-table
            "total_table_delta": sum(deltas),
            "mean_table_delta": sum(deltas) / max(1, len(deltas)),
            "median_table_delta": sorted_deltas[n // 2] if n > 0 else 0,
            # Consistency
            "positive_table_rate": sum(1 for d in deltas if d > 0) / max(1, len(deltas)),
            "bust_rate": busts / max(1, tables),
            "bust_count": busts,
            # Tail risk
            "worst_3_avg": sum(sorted_deltas[:3]) / 3 if n >= 3 else sum(sorted_deltas) / max(1, n),
            "best_3_avg": sum(sorted_deltas[-3:]) / 3 if n >= 3 else sum(sorted_deltas) / max(1, n),
            # Stability (std dev of cumulative across seeds)
            "cumulative_std": (sum((c - sum(cums)/len(cums))**2 for c in cums) / len(cums)) ** 0.5 if cums else 0,
            # Per-seed detail
            "per_seed_cumulatives": cums,
            "per_seed_ranks": ranks,
            "tables_played": tables,
        }

    return metrics


def generate_v2_report(all_bots, working_count, broken_count, results, metrics, total_elapsed):
    """Generate v2.0 comprehensive analysis report."""
    lines = []
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("# v2.0: Full-Scale Swiss Tournament (All Bots)")
    lines.append("")
    lines.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Total runtime**: {total_elapsed/60:.1f} minutes")
    lines.append("")
    lines.append(f"## Tournament Configuration")
    lines.append("")
    lines.append(f"| Parameter | Value |")
    lines.append(f"|-----------|-------|")
    broken_n = len(broken_count) if isinstance(broken_count, list) else broken_count
    lines.append(f"| Total bots discovered | {working_count + broken_n} |")
    lines.append(f"| Working bots | {working_count} |")
    lines.append(f"| Broken bots | {broken_n} |")
    lines.append(f"| Table size | {TABLE_SIZE}-max |")
    lines.append(f"| Seeds | {N_SEEDS} |")
    lines.append(f"| Rounds per seed | {N_ROUNDS} |")
    lines.append(f"| Hands per match | {N_HANDS} |")
    lines.append(f"| Total tables played | {results['total_tables']} |")
    lines.append(f"| Total hands | {results['total_tables'] * N_HANDS:,} |")
    lines.append("")

    # ── Broken bots ──
    if broken_count and len(broken_count) > 0:
        lines.append(f"### Broken Bots ({len(broken_count)})")
        lines.append("")
        for item in broken_count[:10]:
            if isinstance(item, tuple):
                lines.append(f"- `{item[0]}`: {item[1]}")
            else:
                lines.append(f"- `{item}`")
        lines.append("")

    # ── Main Results Table ──
    lines.append("## Main Results: Tracked Versions")
    lines.append("")
    lines.append(f"Among {working_count} competing bots:")

    # Sort by total cumulative
    ranked = sorted(metrics.items(), key=lambda x: -x[1]["total_cumulative"])

    lines.append("")
    lines.append("### Overall Rankings")
    lines.append("")
    lines.append("| Rank | Version | Total Cumul | Mean Cumul | Median Cumul | Mean Rank | Best Rank | Worst Rank | Cumul StdDev |")
    lines.append("|------|---------|------------|------------|-------------|-----------|-----------|------------|-------------|")

    for i, (v, m) in enumerate(ranked, 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        lines.append(f"| {i} | **`{v_short}`** | {m['total_cumulative']:+,} | {m['mean_cumulative']:+,.0f} | "
                    f"{m['median_cumulative']:+,.0f} | {m['mean_rank']:.1f} | {m['best_rank']} | {m['worst_rank']} | "
                    f"{m['cumulative_std']:,.0f} |")
    lines.append("")

    # ── Per-Table Performance ──
    lines.append("### Per-Table Performance")
    lines.append("")
    lines.append("| Version | Total Delta | Mean/Table | Median/Table | Positive Rate | Bust Rate | Best-3 Avg | Worst-3 Avg |")
    lines.append("|---------|------------|------------|-------------|--------------|-----------|------------|-------------|")

    for v, m in ranked:
        v_short = v.replace("mybot_", "").replace("_submit", "")
        lines.append(f"| `{v_short}` | {m['total_table_delta']:+,} | {m['mean_table_delta']:+,.0f} | "
                    f"{m['median_table_delta']:+,.0f} | {m['positive_table_rate']:.0%} | "
                    f"{m['bust_rate']:.0%} ({m['bust_count']}/{m['tables_played']}) | "
                    f"{m['best_3_avg']:+,.0f} | {m['worst_3_avg']:+,.0f} |")
    lines.append("")

    # ── Per-Seed Detail ──
    lines.append("### Per-Seed Breakdown")
    lines.append("")
    lines.append("| Version | Seed 1 | Seed 2 | Seed 3 | Seed 4 | Seed 5 | Trend |")
    lines.append("|---------|--------|--------|--------|--------|--------|-------|")

    for v, m in ranked:
        v_short = v.replace("mybot_", "").replace("_submit", "")
        cums = m["per_seed_cumulatives"]
        cums_str = " | ".join(f"{c:+,}" for c in cums)
        # Trend: improving or declining across seeds?
        if len(cums) >= 2:
            first_half = sum(cums[:len(cums)//2])
            second_half = sum(cums[len(cums)//2:])
            diff = second_half - first_half
            trend = "Improving" if diff > 0 else "Declining" if diff < 0 else "Stable"
            trend += f" ({diff:+,})"
        else:
            trend = "N/A"
        lines.append(f"| `{v_short}` | {cums_str} | {trend} |")
    lines.append("")

    # ── Cross-Reference with v1.0 ──
    lines.append("## Cross-Reference: v1.0 (12-bot) vs v2.0 (full-scale)")
    lines.append("")
    lines.append("| Version | v1.0 H2H Rank | v1.0 Swiss Rank | v2.0 Swiss Rank | Consistency |")
    lines.append("|---------|--------------|-----------------|-----------------|-------------|")

    v1_h2h_ranks = {"mybot_5_3_3_submit": 1, "mybot_5_2_7_submit": 2, "mybot_5_3_4_submit": 3, "mybot_5_4_0_submit": 4}
    v1_swiss_ranks = {"mybot_5_3_4_submit": 1, "mybot_5_4_0_submit": 2, "mybot_5_3_3_submit": 3, "mybot_5_2_7_submit": 4}

    for v, m in ranked:
        v_short = v.replace("mybot_", "").replace("_submit", "")
        h2h_r = v1_h2h_ranks.get(v, "?")
        swiss_r_v1 = v1_swiss_ranks.get(v, "?")
        swiss_r_v2 = i_v2 = [x[0] for x in ranked].index(v) + 1

        # Is rank stable across v1 and v2?
        if isinstance(swiss_r_v1, int) and isinstance(swiss_r_v2, int):
            diff = abs(swiss_r_v1 - swiss_r_v2)
            consistency = "Stable" if diff <= 1 else "Volatile" if diff <= 2 else "Highly volatile"
        else:
            consistency = "N/A"

        lines.append(f"| `{v_short}` | {h2h_r} | {swiss_r_v1} | {swiss_r_v2} | {consistency} |")
    lines.append("")

    # ── Key Insights ──
    lines.append("## Key Insights from Full-Scale Tournament")
    lines.append("")

    best_v = ranked[0][0]
    best_short = best_v.replace("mybot_", "").replace("_submit", "")
    worst_v = ranked[-1][0]
    worst_short = worst_v.replace("mybot_", "").replace("_submit", "")

    # Best/Worst
    lines.append(f"### 1. Best Overall: `{best_short}`")
    best_m = metrics[best_v]
    lines.append(f"- Total cumulative: {best_m['total_cumulative']:+,} across {N_SEEDS} seeds")
    lines.append(f"- Mean rank: {best_m['mean_rank']:.1f} out of {working_count} bots")
    lines.append(f"- Positive table rate: {best_m['positive_table_rate']:.0%}")
    lines.append(f"- Bust rate: {best_m['bust_rate']:.0%}")
    lines.append("")

    lines.append(f"### 2. Worst Overall: `{worst_short}`")
    worst_m = metrics[worst_v]
    lines.append(f"- Total cumulative: {worst_m['total_cumulative']:+,}")
    lines.append(f"- Mean rank: {worst_m['mean_rank']:.1f}")
    lines.append(f"- Bust rate: {worst_m['bust_rate']:.0%}")
    lines.append("")

    # Evolution check
    lines.append("### 3. Evolution Path Validation")
    d533 = metrics["mybot_5_3_3_submit"]["total_cumulative"]
    d534 = metrics["mybot_5_3_4_submit"]["total_cumulative"]
    d540 = metrics["mybot_5_4_0_submit"]["total_cumulative"]
    d527 = metrics["mybot_5_2_7_submit"]["total_cumulative"]
    lines.append("")
    lines.append("| Step | Change | Delta |")
    lines.append("|------|--------|-------|")
    lines.append(f"| 5.3.3 → 5.3.4 (parameter tuning) | {d534:+,} → {d533:+,} | **{d534 - d533:+,}** |")
    lines.append(f"| 5.3.4 → 5.4.0 (architecture surgery) | {d540:+,} → {d534:+,} | **{d540 - d534:+,}** |")
    lines.append(f"| 5.3.3 → 5.4.0 (total evolution) | {d540:+,} → {d533:+,} | **{d540 - d533:+,}** |")
    lines.append(f"| Best vs 5.2.7 (reference) | {best_m['total_cumulative']:+,} → {d527:+,} | **{best_m['total_cumulative'] - d527:+,}** |")
    lines.append("")

    if d540 > d533:
        lines.append("**Verdict: Architecture direction is CORRECT.** 5.4.0 outperforms 5.3.3 in full-scale Swiss.")
    else:
        lines.append("**Verdict: Architecture surgery REGRESSED.** 5.4.0 performs worse than 5.3.3 baseline in full-scale Swiss.")
    lines.append("")

    # Final recommendation
    lines.append("### 4. Final Recommendation")
    lines.append("")
    if best_v == "mybot_5_4_0_submit":
        lines.append("5.4.0 is the strongest version. Continue refining ExploitGate parameters.")
    elif best_v == "mybot_5_3_4_submit":
        lines.append("5.3.4 (parameter-tuned 5.3.3) is strongest. The architecture surgery in 5.4.0 needs revision before it can surpass pure parameter tuning.")
    elif best_v == "mybot_5_3_3_submit":
        lines.append("5.3.3 (original baseline) is strongest. Both tuning and surgery have been net-negative. Return to 5.3.3 and try a different approach.")
    else:
        lines.append(f"{best_short} is strongest. Re-evaluate the architecture direction.")

    lines.append("")
    lines.append("---")
    lines.append(f"*v2.0 report generated by `scripts/swiss_massive_v2.py`*")
    lines.append(f"*{working_count} bots, {results['total_tables']} tables, {results['total_tables'] * N_HANDS:,} hands, {results['elapsed_minutes']:.1f} minutes*")

    return "\n".join(lines)


def main():
    print("=" * 70)
    print("FULL-SCALE SWISS TOURNAMENT v2.0")
    print("=" * 70)

    # Step 1: Discover bots
    print("\nDiscovering bots...")
    working, broken = discover_bots()
    print(f"  Working: {len(working)}, Broken: {len(broken)}")

    # Filter: only include bots that are NOT source-only (have working sandbox paths)
    # For source directories (with __init__.py), the sandbox can't use them.
    # Only single-file bots and submit versions work.
    usable = []
    skipped_source = []
    for name in working:
        d = BOTS_DIR / name
        has_init = (d / "__init__.py").exists()
        has_data = (d / "data").exists()
        has_core = (d / "core").exists()
        if has_init or has_data or has_core:
            # This is a source directory - check if it has a _submit counterpart
            submit_name = name + "_submit" if not name.endswith("_submit") else name
            submit_dir = BOTS_DIR / submit_name
            if submit_dir.exists() and (submit_dir / "bot.py").exists():
                usable.append(submit_name)
            elif name.endswith("_submit"):
                usable.append(name)
            else:
                skipped_source.append(name)
        else:
            usable.append(name)

    # Deduplicate
    usable = sorted(set(usable))

    print(f"  Usable in sandbox: {len(usable)}")
    print(f"  Skipped (source-only, no submit): {len(skipped_source)}")

    # Verify tracked versions are in usable
    for v in TRACKED:
        if v not in usable:
            print(f"  WARNING: {v} not in usable bots! Adding...")
            usable.append(v)

    usable = sorted(set(usable))
    print(f"  Final pool size: {len(usable)}")

    # Calculate tournament size
    n_tables_per_round = len(usable) // TABLE_SIZE
    total_tables = n_tables_per_round * N_ROUNDS * N_SEEDS
    total_hands = total_tables * N_HANDS * TABLE_SIZE
    est_minutes = total_tables * 2 / 60  # ~2 sec per table

    print(f"\nTournament scale:")
    print(f"  Tables per round: {n_tables_per_round}")
    print(f"  Total tables: {total_tables}")
    print(f"  Total hands: {total_hands:,}")
    print(f"  Estimated time: {est_minutes:.0f} min")

    # Step 2: Run tournament
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_start = time.time()
    results = run_massive_swiss(usable)
    total_elapsed = time.time() - total_start

    # Step 3: Compute metrics
    metrics = compute_metrics(results)

    # Save raw data
    (OUT_DIR / "massive_swiss_v2_results.json").write_text(
        json.dumps({"results": results, "metrics": metrics}, indent=2, default=str), encoding="utf-8")

    # Step 4: Generate report
    broken_list = [(name, "compile error") for name in broken[:10]]
    v2_report = generate_v2_report(usable, len(working), broken_list, results, metrics, total_elapsed)

    # Append to existing v1.0 report
    report_path = OUT_DIR / "cross_version_comparison_report.md"
    with open(report_path, "a", encoding="utf-8") as f:
        f.write(v2_report)

    print(f"\n{'='*70}")
    print("TOURNAMENT COMPLETE")
    print(f"{'='*70}")
    print(f"\nFinal Rankings:")
    for i, (v, m) in enumerate(sorted(metrics.items(), key=lambda x: -x[1]["total_cumulative"]), 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        print(f"  {i}. {v_short:8s}  cum={m['total_cumulative']:+8d}  rank={m['mean_rank']:.1f}  "
              f"pos={m['positive_table_rate']:.0%}  bust={m['bust_rate']:.0%}")

    print(f"\nReport appended to {report_path}")
    print(f"Total time: {total_elapsed/60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
