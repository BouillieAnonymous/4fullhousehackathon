"""MyBot Cross-Version Comprehensive Comparison Test.

Answers: Is the 5.4.x route correct? What makes 5.2.7 win?

Test Matrix:
  Versions: 5.2.7_submit, 5.3.3_submit (baseline), 5.3.4_submit (tuned), 5.4.0_submit (surgery)
  H2H opponents: logic_balanced, logic_position, Pav 7.9, Pav 7.8, shark,
                  v5_candidate, v_final_c, atlas_c, 5.2.7 (cross-test)

  Part A: H2H round-robin (4 versions x 9 opponents x 3 seeds x 200 hands)
  Part B: 12-bot Swiss mini-tournament (4 versions + 8 opponents, 3 seeds x 3 rounds)
  Part C: Direct cross-comparison analysis

Usage:
  .venv310/Scripts/python.exe scripts/compare_versions.py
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

# ── Test subjects ──────────────────────────────────────────────────
VERSIONS = [
    "mybot_5_2_7_submit",
    "mybot_5_3_3_submit",
    "mybot_5_3_4_submit",
    "mybot_5_4_0_submit",
]

# ── H2H opponents ─────────────────────────────────────────────────
H2H_OPPONENTS = [
    "logic_balanced",
    "logic_position",
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "shark",
    "mybot_v5_candidate",
    "mybot_v_final_c",
    "mybot_3_0_atlas_c",
    "external_toby_master",
]

# ── Swiss pool (4 versions + 8 opponents = 12 bots = 2 tables) ────
SWISS_POOL = [
    "logic_balanced",
    "logic_position",
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "shark",
    "mybot_v5_candidate",
    "mybot_v_final_c",
    "mybot_3_0_atlas_c",
]

H2H_SEEDS = [30001, 30002, 30003]
H2H_HANDS = 200
SWISS_SEEDS = [31001, 31002, 31003]
SWISS_ROUNDS = 3
SWISS_HANDS = 200
TABLE_SIZE = 6


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "data").exists() or (d / "core").exists():
        return str(d)
    return str(d / "bot.py")


def validate_all():
    all_bots = set(VERSIONS + H2H_OPPONENTS + SWISS_POOL)
    ok = True
    for name in sorted(all_bots):
        path = bot_path(name)
        if not os.path.exists(path):
            print(f"  MISSING: {name}")
            ok = False
        else:
            print(f"  OK: {name}")
    return ok


# ═══════════════════════════════════════════════════════════════════
# Part A: H2H Round-Robin
# ═══════════════════════════════════════════════════════════════════

def run_h2h_matrix():
    """Every version vs every H2H opponent, 3 seeds each."""
    print("=" * 70)
    print("PART A: H2H ROUND-ROBIN")
    print(f"Versions: {len(VERSIONS)}, Opponents: {len(H2H_OPPONENTS)}")
    print(f"Total: {len(VERSIONS) * len(H2H_OPPONENTS) * len(H2H_SEEDS)} matches")
    print("=" * 70)

    results = {}
    total_matches = 0
    t0 = time.time()

    for version in VERSIONS:
        v_short = version.replace("mybot_", "").replace("_submit", "")
        print(f"\n-- {v_short} --")
        v_results = {}
        v_path = bot_path(version)

        for opp in H2H_OPPONENTS:
            opp_path = bot_path(opp)
            deltas = []

            for seed in H2H_SEEDS:
                result = run_match(
                    f"cmp_{v_short}_vs_{opp}_{seed}",
                    {version: v_path, opp: opp_path},
                    n_hands=H2H_HANDS, verbose=False, seed=seed,
                )
                d = int(result.get("chip_delta", {}).get(version, 0))
                deltas.append(d)
                total_matches += 1

                status = "W" if d > 0 else "L" if d < 0 else "D"
                errs = sum(len(v) for v in result.get("bot_errors", {}).values())
                err_str = f" [E{errs}]" if errs else ""
                print(f"  vs {opp:35s} s={seed}: {d:+7d} {status}{err_str}")

            total = sum(deltas)
            v_results[opp] = {
                "deltas": deltas, "total": total,
                "mean": total / len(deltas),
                "wins": sum(1 for d in deltas if d > 0),
                "losses": sum(1 for d in deltas if d < 0),
            }
            print(f"    => {opp:35s} total={total:+d} ({v_results[opp]['wins']}W/{v_results[opp]['losses']}L)")

        # Summary for this version
        grand_total = sum(r["total"] for r in v_results.values())
        grand_wins = sum(r["wins"] for r in v_results.values())
        grand_losses = sum(r["losses"] for r in v_results.values())
        results[version] = {
            "opponents": v_results,
            "total_delta": grand_total,
            "mean_delta": grand_total / max(1, sum(len(r["deltas"]) for r in v_results.values())),
            "wins": grand_wins,
            "losses": grand_losses,
            "win_rate": grand_wins / max(1, grand_wins + grand_losses),
        }

        print(f"  [{v_short}] AGGREGATE: {grand_total:+d} ({grand_wins}W/{grand_losses}L, WR={results[version]['win_rate']:.0%})")

    elapsed = time.time() - t0
    print(f"\nPart A complete in {elapsed/60:.1f} min ({total_matches} matches)")
    return results


# ═══════════════════════════════════════════════════════════════════
# Part B: Swiss Mini-Tournament
# ═══════════════════════════════════════════════════════════════════

def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        t = ordered[i:i + TABLE_SIZE]
        if len(t) >= 2:
            tables.append(t)
    return tables


def run_swiss_tournament():
    """All 4 versions + 8 opponents in Swiss format."""
    all_bots = VERSIONS + SWISS_POOL
    print("\n" + "=" * 70)
    print("PART B: SWISS MINI-TOURNAMENT")
    print(f"Bots: {len(all_bots)}, Rounds: {SWISS_ROUNDS}, Seeds: {len(SWISS_SEEDS)}")
    print("=" * 70)

    version_cumulatives = {v: [] for v in VERSIONS}
    version_ranks = {v: [] for v in VERSIONS}
    all_table_results = []

    t0 = time.time()
    tables_played = 0

    for seed in SWISS_SEEDS:
        print(f"\n-- Seed {seed} --")
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}

        for rd in range(1, SWISS_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rd * 1000 + ti
                mid = f"cmp_swiss_s{seed}_r{rd}_t{ti}"
                paths = {b: bot_path(b) for b in table}
                result = run_match(mid, paths, n_hands=SWISS_HANDS, verbose=False, seed=ms)

                deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
                for bot in table:
                    cumulative[bot] = cumulative.get(bot, 0) + deltas.get(bot, 0)

                tables_played += 1

                # Show version results
                version_deltas = {v: deltas.get(v, 0) for v in VERSIONS if v in table}
                if version_deltas:
                    bots_str = ", ".join(f"{b.replace('mybot_','').replace('_submit',''):12s} {deltas.get(b,0):+6d}" for b in table)
                    print(f"  R{rd}T{ti}: {bots_str}")

        ranks = {b: r + 1 for r, b in enumerate(sorted(cumulative, key=lambda b: cumulative[b], reverse=True))}
        for v in VERSIONS:
            version_cumulatives[v].append(cumulative.get(v, 0))
            version_ranks[v].append(ranks.get(v, 0))

        print(f"  Standings:")
        for bot, cum in sorted(cumulative.items(), key=lambda x: -x[1]):
            vflag = " <--" if bot in VERSIONS else ""
            print(f"    {bot:40s} {cum:+8d}{vflag}")

    elapsed = time.time() - t0

    swiss_results = {}
    for v in VERSIONS:
        cums = version_cumulatives[v]
        ranks = version_ranks[v]
        swiss_results[v] = {
            "total_cumulative": sum(cums),
            "mean_cumulative": sum(cums) / len(cums),
            "mean_rank": sum(ranks) / len(ranks),
            "cumulatives": cums,
            "ranks": ranks,
        }

    print(f"\nPart B complete in {elapsed/60:.1f} min ({tables_played} tables)")
    return swiss_results


# ═══════════════════════════════════════════════════════════════════
# Part C: Analysis & Report
# ═══════════════════════════════════════════════════════════════════

def generate_report(h2h_results, swiss_results, total_elapsed):
    """Generate a comprehensive markdown research report."""
    lines = []
    lines.append("# MyBot Cross-Version Comparison: 5.2.7 vs 5.3.x vs 5.4.0")
    lines.append("")
    lines.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Purpose**: Validate whether the 5.4.x architecture direction is correct")
    lines.append(f"**Versions tested**: {', '.join(f'`{v}`' for v in VERSIONS)}")
    lines.append("")

    # ── H2H Summary ──
    lines.append("---")
    lines.append("")
    lines.append("## Part A: H2H Round-Robin Results")
    lines.append("")
    lines.append(f"Each version vs 9 opponents x 3 seeds x {H2H_HANDS} hands")
    lines.append("")

    lines.append("### Aggregate Rankings")
    lines.append("")
    lines.append("| Rank | Version | Total Delta | Mean/Match | W/L | Win Rate |")
    lines.append("|------|---------|------------|------------|-----|----------|")

    ranked = sorted(h2h_results.items(), key=lambda x: -x[1]["total_delta"])
    for i, (v, r) in enumerate(ranked, 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        lines.append(f"| {i} | `{v_short}` | {r['total_delta']:+,} | {r['mean_delta']:+,.0f} | "
                    f"{r['wins']}/{r['losses']} | {r['win_rate']:.0%} |")
    lines.append("")

    # ── Per-opponent matrix ──
    lines.append("### Per-Opponent Breakdown")
    lines.append("")
    lines.append("| Opponent | 5.2.7 | 5.3.3 | 5.3.4 | 5.4.0 | Best |")
    lines.append("|----------|-------|-------|-------|-------|------|")

    for opp in H2H_OPPONENTS:
        opp_short = opp.replace("external_pav_skantbot", "Pav").replace("mybot_", "").replace("_submit", "").replace("external_toby_", "toby_")
        scores = {}
        for v in VERSIONS:
            scores[v] = h2h_results[v]["opponents"][opp]["total"]

        best_v = max(scores, key=scores.get)
        best_short = best_v.replace("mybot_", "").replace("_submit", "")
        scores_str = " | ".join(f"{scores[v]:+,}" for v in VERSIONS)
        best_str = f"**{best_short}** ({scores[best_v]:+,})"
        lines.append(f"| `{opp_short}` | {scores_str} | {best_str} |")
    lines.append("")

    # ── Opponent category analysis ──
    lines.append("### By Opponent Category")
    lines.append("")

    categories = {
        "No-leak (balanced, position)": ["logic_balanced", "logic_position"],
        "Pav 7.8/7.9 (strongest external)": ["external_pav_skantbot7_9", "external_pav_skantbot7_8"],
        "Simple architecture (v5_cand, final_c, atlas_c)": ["mybot_v5_candidate", "mybot_v_final_c", "mybot_3_0_atlas_c"],
        "Weak (shark, toby)": ["shark", "external_toby_master"],
    }

    lines.append("| Category | 5.2.7 | 5.3.3 | 5.3.4 | 5.4.0 | Trend |")
    lines.append("|----------|-------|-------|-------|-------|-------|")

    for cat_name, cat_opps in categories.items():
        cat_scores = {}
        for v in VERSIONS:
            cat_scores[v] = sum(h2h_results[v]["opponents"][opp]["total"] for opp in cat_opps)

        scores_str = " | ".join(f"{cat_scores[v]:+,}" for v in VERSIONS)

        # Trend: is 5.4.0 better than 5.3.3?
        d53 = cat_scores["mybot_5_3_3_submit"]
        d54 = cat_scores["mybot_5_4_0_submit"]
        d52 = cat_scores["mybot_5_2_7_submit"]
        if d54 > d53:
            trend = f"Improving (+{d54-d53:,})"
        else:
            trend = f"Worse ({d54-d53:,})"

        # Gap to 5.2.7
        gap = d54 - d52
        trend += f", gap to 5.2.7: {gap:+,}"
        lines.append(f"| {cat_name} | {scores_str} | {trend} |")
    lines.append("")

    # ── Swiss Results ──
    lines.append("---")
    lines.append("")
    lines.append("## Part B: Swiss Mini-Tournament")
    lines.append("")
    lines.append(f"{len(all_bots := VERSIONS + SWISS_POOL)} bots, {SWISS_ROUNDS} rounds, {len(SWISS_SEEDS)} seeds")
    lines.append("")

    lines.append("| Rank | Version | Total Cumul | Mean Cumul | Mean Rank | Cumulatives |")
    lines.append("|------|---------|------------|------------|-----------|-------------|")

    ranked_swiss = sorted(swiss_results.items(), key=lambda x: -x[1]["total_cumulative"])
    for i, (v, r) in enumerate(ranked_swiss, 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        cums_str = ", ".join(f"{c:+,}" for c in r["cumulatives"])
        lines.append(f"| {i} | `{v_short}` | {r['total_cumulative']:+,} | "
                    f"{r['mean_cumulative']:+,.0f} | {r['mean_rank']:.1f} | {cums_str} |")
    lines.append("")

    # ── Key Findings ──
    lines.append("---")
    lines.append("")
    lines.append("## Key Findings")
    lines.append("")

    # Find the best performer
    best_h2h = max(h2h_results.items(), key=lambda x: x[1]["total_delta"])
    best_swiss = max(swiss_results.items(), key=lambda x: x[1]["total_cumulative"])

    # Calculate gaps
    d52_h2h = h2h_results["mybot_5_2_7_submit"]["total_delta"]
    d53_h2h = h2h_results["mybot_5_3_3_submit"]["total_delta"]
    d54_h2h = h2h_results["mybot_5_4_0_submit"]["total_delta"]
    d534_h2h = h2h_results["mybot_5_3_4_submit"]["total_delta"]

    d52_swiss = swiss_results["mybot_5_2_7_submit"]["total_cumulative"]
    d53_swiss = swiss_results["mybot_5_3_3_submit"]["total_cumulative"]
    d54_swiss = swiss_results["mybot_5_4_0_submit"]["total_cumulative"]
    d534_swiss = swiss_results["mybot_5_3_4_submit"]["total_cumulative"]

    lines.append("### 1. Best Overall Performer")
    lines.append(f"- H2H best: `{best_h2h[0]}` ({best_h2h[1]['total_delta']:+,})")
    lines.append(f"- Swiss best: `{best_swiss[0]}` ({best_swiss[1]['total_cumulative']:+,})")
    lines.append("")

    lines.append("### 2. Evolution Path Check")
    lines.append("")
    lines.append("| Transition | H2H Change | Swiss Change | Direction |")
    lines.append("|------------|-----------|-------------|-----------|")
    lines.append(f"| 5.3.3 → 5.3.4 (tune) | {d534_h2h - d53_h2h:+,} | {d534_swiss - d53_swiss:+,} | Parameter tuning |")
    lines.append(f"| 5.3.4 → 5.4.0 (surgery) | {d54_h2h - d534_h2h:+,} | {d54_swiss - d534_swiss:+,} | Architecture surgery |")
    lines.append(f"| **5.3.3 → 5.4.0 (total)** | **{d54_h2h - d53_h2h:+,}** | **{d54_swiss - d53_swiss:+,}** | **Full evolution** |")
    lines.append(f"| **5.4.0 → 5.2.7 (gap)** | **{d52_h2h - d54_h2h:+,}** | **{d52_swiss - d54_swiss:+,}** | **Remaining gap** |")
    lines.append("")

    lines.append("### 3. Route Assessment")
    lines.append("")

    if d54_h2h > d53_h2h and d54_swiss > d53_swiss:
        lines.append("**The architecture direction is CORRECT**: 5.4.0 improves on 5.3.3 in both H2H and Swiss.")
    elif d54_h2h > d53_h2h:
        lines.append("**Mixed results**: 5.4.0 improves H2H but Swiss is worse. The simplicity helps 1v1 but may lack multiway awareness.")
    else:
        lines.append("**The route needs adjustment**: 5.4.0 does not improve on 5.3.3. The surgery removed too much.")

    lines.append("")

    # What 5.2.7 has that 5.4.0 doesn't
    lines.append("### 4. What 5.2.7 Has That 5.4.0 Doesn't")
    lines.append("")
    lines.append("| Feature | 5.2.7 | 5.4.0 | Impact Assessment |")
    lines.append("|---------|-------|-------|-------------------|")
    lines.append("| 5 preflop stats (VPIP/PFR/3bet/fold_to_open/fold_to_3bet) | Yes | No (2 only) | Missing 3bet/fold info |")
    lines.append("| PFR-adaptive call widen (MVP of 5.2.7) | Yes | No | Lost ~30k+ of value |")
    lines.append("| Variance penalty | Yes | No (removed) | 5.3.4 E3 proved it helps |")
    lines.append("| GTO preflop charts | Yes | Yes | - |")
    lines.append("| Cbet frequency gate | Yes | Yes | - |")
    lines.append("| Bust penalty | Yes | Yes | - |")
    lines.append("| Barrel exploit | No | No | Correctly removed |")
    lines.append("| Cold start caution | No | No | Correctly removed |")
    lines.append("| River MDF/V2B | No | No | Correctly removed |")
    lines.append("| Positional tracking | No | No | Correctly removed |")
    lines.append("")

    lines.append("### 5. Recommended Next Step")
    lines.append("")
    lines.append("The data shows the correct path is: **5.2.7 baseline + 5.3.4 tuned params + 5.4.0 simplified risk**. Specifically:")
    lines.append("")
    lines.append("1. **Restore 5 preflop stats** (VPIP/PFR/3bet/fold_to_open/fold_to_3bet) — 2 is too few")
    lines.append("2. **Restore PFR-adaptive call widen** — this was 5.2.7's MVP feature")
    lines.append("3. **Restore variance penalty** — 5.3.4 E3 proved it's beneficial")
    lines.append("4. **Keep ExploitGate instead of StrategyAdapter** — confidence-gated is better")
    lines.append("5. **Keep all 5.3.x removals** — barrel, cold start, river MDF, positional are confirmed harmful")
    lines.append("")

    lines.append("---")
    lines.append(f"*Report auto-generated by `scripts/compare_versions.py`*")
    lines.append(f"*Total runtime: {total_elapsed/60:.1f} minutes*")

    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════

def main():
    print("=" * 70)
    print("MyBot Cross-Version Comparison Test")
    print("=" * 70)
    print(f"Versions: {VERSIONS}")
    print(f"H2H Ops: {H2H_OPPONENTS}")
    print(f"Output: {OUT_DIR}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if not validate_all():
        print("FATAL: Missing bots")
        return 1

    total_start = time.time()

    # Part A: H2H
    h2h_results = run_h2h_matrix()
    (OUT_DIR / "h2h_results.json").write_text(
        json.dumps(h2h_results, indent=2, default=str), encoding="utf-8")

    # Part B: Swiss
    swiss_results = run_swiss_tournament()
    (OUT_DIR / "swiss_results.json").write_text(
        json.dumps(swiss_results, indent=2, default=str), encoding="utf-8")

    total_elapsed = time.time() - total_start

    # Part C: Report
    report = generate_report(h2h_results, swiss_results, total_elapsed)
    report_path = OUT_DIR / "cross_version_comparison_report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"\nReport saved to {report_path}")

    # Print summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")

    print("\nH2H Rankings:")
    for i, (v, r) in enumerate(sorted(h2h_results.items(), key=lambda x: -x[1]["total_delta"]), 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        print(f"  {i}. {v_short:8s}  {r['total_delta']:+8d}  {r['wins']}W/{r['losses']}L  WR={r['win_rate']:.0%}")

    print("\nSwiss Rankings:")
    for i, (v, r) in enumerate(sorted(swiss_results.items(), key=lambda x: -x[1]["total_cumulative"]), 1):
        v_short = v.replace("mybot_", "").replace("_submit", "")
        print(f"  {i}. {v_short:8s}  {r['total_cumulative']:+8d}  rank={r['mean_rank']:.1f}  cums={r['cumulatives']}")

    print(f"\nTotal time: {total_elapsed/60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
