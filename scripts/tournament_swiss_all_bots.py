#!/usr/bin/env python
"""Fullhouse Swiss Tournament: all major bot families head-to-head.

24 bots, 6-max tables, 5 seeds × 5 rounds × 200 hands.
Simulates the actual Hackathon Swiss format.

Usage:
  .venv310/Scripts/python.exe scripts/tournament_swiss_all_bots.py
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
REPORT_DIR = ROOT / "docs" / "research-source-docs" / "bot5series_research"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

STARTING_STACK = 10000
TABLE_SIZE = 6
N_SEEDS = 5
N_ROUNDS = 5
N_HANDS = 200

# ── Tournament pool (24 bots, 4 tables) ───────────────────────────
POOL = [
    # MyBot 5.3 series (latest first)
    "mybot_5_3_3_submit",
    "mybot_5_3_2_submit",
    "mybot_5_3_1_submit",
    "mybot_5_3_0_submit",
    # MyBot 5.2 series
    "mybot_5_2_8_submit",
    "mybot_5_2_7_submit",
    "mybot_5_2_6b_submit",
    # Legacy strong mybots
    "mybot_v_final_c",
    "mybot_v5_candidate",
    "mybot_2_1",
    "mybot_3_0_atlas_c",
    # Pav Skantbot
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "external_pav_skantbot7_7",
    # Toby
    "external_toby_master",
    # Logic series
    "logic_balanced",
    "logic_position",
    "logic_exploit",
    "logic_value",
    "logic_bluff",
    "logic_pot_odds",
    "logic_texture",
    "logic_risk",
    # Reference
    "shark",
]

SEEDS = [10001, 10002, 10003, 10004, 10005]


def bot_path(name):
    d = BOTS_DIR / name
    if (d / "data").exists() or (d / "core").exists():
        return str(d)
    return str(d / "bot.py")


def validate_all():
    ok = []
    bad = []
    for b in POOL:
        bp = BOTS_DIR / b / "bot.py"
        if bp.exists():
            try:
                compile(bp.read_text(encoding="utf-8"), str(bp), "exec")
                ok.append(b)
            except Exception as e:
                bad.append((b, str(e)))
        else:
            bad.append((b, "bot.py not found"))
    return ok, bad


def make_tables(standings, tie_break):
    ordered = sorted(standings, key=lambda b: (-standings[b], tie_break[b], b))
    tables = []
    for i in range(0, len(ordered), TABLE_SIZE):
        table = ordered[i:i + TABLE_SIZE]
        if len(table) >= 2:
            tables.append(table)
    return tables


def run_swiss_tournament(pool, seeds, rounds, hands_per_match):
    all_match_deltas = defaultdict(list)
    all_ranks = defaultdict(list)
    all_busts = defaultdict(int)
    total_tables = 0

    for seed in seeds:
        rng = random.Random(seed)
        shuffled = list(pool)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in pool}

        for rnd in range(1, rounds + 1):
            tables = make_tables(cumulative, tie_break)
            for ti, table in enumerate(tables, start=1):
                match_seed = seed + rnd * 1000 + ti
                match_id = f"swiss_all_{seed}_r{rnd}_t{ti}"
                paths = {b: bot_path(b) for b in table}

                result = run_match(match_id, paths, n_hands=hands_per_match,
                                   verbose=False, seed=match_seed)
                deltas = {b: int(d) for b, d in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks", {})

                for b in table:
                    d = deltas.get(b, 0)
                    cumulative[b] += d
                    all_match_deltas[b].append(d)
                    if final_stacks.get(b, STARTING_STACK) <= 0 or d <= -STARTING_STACK:
                        all_busts[b] += 1

                total_tables += 1

        ranks = {b: r + 1 for r, b in enumerate(
            sorted(cumulative.keys(), key=lambda x: cumulative[x], reverse=True))}
        for b in pool:
            all_ranks[b].append(ranks.get(b, len(pool)))

    # Compile results per bot
    results = []
    for b in pool:
        deltas = all_match_deltas[b]
        ranks = all_ranks[b]
        n = len(deltas)
        if n == 0:
            continue
        total_d = sum(deltas)
        sorted_d = sorted(deltas)
        results.append({
            "bot": b,
            "matches": n,
            "total_delta": total_d,
            "mean_delta": total_d / n,
            "median_delta": sorted_d[n // 2],
            "positive_rate": sum(1 for d in deltas if d > 0) / n,
            "busts": all_busts[b],
            "mean_rank": sum(ranks) / len(ranks),
            "best_rank": min(ranks),
            "worst_rank": max(ranks),
            "all_ranks": ranks,
            "all_deltas": deltas,
        })

    results.sort(key=lambda r: (-r["total_delta"], r["mean_rank"]))
    return results, total_tables


def family(bot_name):
    if bot_name.startswith("mybot_5_3"):
        return "5.3 系列"
    if bot_name.startswith("mybot_5_2"):
        return "5.2 系列"
    if bot_name.startswith("external_pav"):
        return "Pav Skantbot"
    if bot_name.startswith("external_toby"):
        return "Toby"
    if bot_name.startswith("logic_"):
        return "Logic 系列"
    if bot_name.startswith("mybot_v_final") or bot_name.startswith("mybot_v5"):
        return "v-final 系列"
    if bot_name.startswith("mybot_2"):
        return "2.x 系列"
    if bot_name.startswith("mybot_3"):
        return "3.0 系列"
    if bot_name == "shark":
        return "官方参考"
    return "其他"


def rank_marker(rank):
    if rank == 1: return "[1]"
    if rank == 2: return "[2]"
    if rank == 3: return "[3]"
    return f" {rank} "


def generate_report(results, total_tables, elapsed_s):
    lines = []
    lines.append("# Fullhouse 全 Bot 瑞士锦标赛 — 综合排名")
    lines.append("")
    lines.append(f"**日期**: {time.strftime('%Y-%m-%d %H:%M')}")
    lines.append(f"**赛制**: {TABLE_SIZE}-max Swiss, {N_SEEDS} seeds × {N_ROUNDS} rounds × {N_HANDS} hands")
    lines.append(f"**参赛**: {len(results)} bots, {total_tables} tables")
    lines.append(f"**耗时**: {elapsed_s/60:.1f} min")
    lines.append("")

    # ── Overall ranking ──
    lines.append("---")
    lines.append("")
    lines.append("## 1. 总排名")
    lines.append("")
    lines.append("| # | Bot | 家族 | 总净胜 | 场均 | 正率 | Bust | 平均排名 |")
    lines.append("|---|-----|------|--------|------|------|------|----------|")
    for i, r in enumerate(results, 1):
        lines.append(f"| {rank_marker(i)} | `{r['bot']}` | {family(r['bot'])} | "
                     f"{r['total_delta']:+,} | {r['mean_delta']:+,.0f} | "
                     f"{r['positive_rate']:.0%} | {r['busts']} | "
                     f"{r['mean_rank']:.1f} |")
    lines.append("")

    # ── By family ──
    lines.append("---")
    lines.append("")
    lines.append("## 2. 按家族汇总")
    lines.append("")
    fam_data = defaultdict(lambda: {"bots": [], "total_d": 0, "matches": 0, "ranks": []})
    for r in results:
        f = family(r["bot"])
        fam_data[f]["bots"].append(r["bot"])
        fam_data[f]["total_d"] += r["total_delta"]
        fam_data[f]["matches"] += r["matches"]
        fam_data[f]["ranks"].append(i for i, x in enumerate(results) if x["bot"] == r["bot"])

    lines.append("| 家族 | Bot 数 | 总净胜 | 场均 | 最佳代表 |")
    lines.append("|------|--------|--------|------|----------|")
    for f, d in sorted(fam_data.items(), key=lambda x: -x[1]["total_d"] / max(1, x[1]["matches"])):
        best = max(d["bots"], key=lambda b: next((r["total_delta"] for r in results if r["bot"] == b), -999999))
        best_d = next((r["total_delta"] for r in results if r["bot"] == best), 0)
        lines.append(f"| {f} | {len(d['bots'])} | {d['total_d']:+,} | "
                     f"{d['total_d']/max(1,d['matches']):+,.0f} | `{best}` ({best_d:+,}) |")
    lines.append("")

    # ── 5.3.x internal ranking ──
    lines.append("---")
    lines.append("")
    lines.append("## 3. MyBot 5.3.x 内部排名")
    lines.append("")
    m53 = [r for r in results if r["bot"].startswith("mybot_5_3")]
    m53.sort(key=lambda r: -r["total_delta"])
    lines.append("| # | Bot | 总净胜 | 场均 | 正率 | 平均排名 |")
    lines.append("|---|-----|--------|------|------|----------|")
    for i, r in enumerate(m53, 1):
        lines.append(f"| {i} | `{r['bot']}` | {r['total_delta']:+,} | "
                     f"{r['mean_delta']:+,.0f} | {r['positive_rate']:.0%} | "
                     f"{r['mean_rank']:.1f} |")
    if m53:
        best_53 = m53[0]
        lines.append("")
        lines.append(f"**5.3.x 冠军**: `{best_53['bot']}` ({best_53['total_delta']:+,})")
    lines.append("")

    # ── 5.2.x vs 5.3.x ──
    lines.append("---")
    lines.append("")
    lines.append("## 4. 5.2 vs 5.3 跨代对比")
    lines.append("")
    m52 = [r for r in results if r["bot"].startswith("mybot_5_2")]
    best_52 = max(m52, key=lambda r: r["total_delta"]) if m52 else None
    best_53 = max(m53, key=lambda r: r["total_delta"]) if m53 else None

    lines.append("| 系列 | 最强版本 | 净胜 | 场均 | 平均排名 |")
    lines.append("|------|----------|------|------|----------|")
    if best_52:
        lines.append(f"| 5.2.x | `{best_52['bot']}` | {best_52['total_delta']:+,} | "
                     f"{best_52['mean_delta']:+,.0f} | {best_52['mean_rank']:.1f} |")
    if best_53:
        lines.append(f"| 5.3.x | `{best_53['bot']}` | {best_53['total_delta']:+,} | "
                     f"{best_53['mean_delta']:+,.0f} | {best_53['mean_rank']:.1f} |")

    if best_52 and best_53:
        diff = best_53["total_delta"] - best_52["total_delta"]
        winner = "5.3.x" if diff > 0 else "5.2.x"
        lines.append("")
        lines.append(f"**跨代差距**: {diff:+,} → **{winner} 领先**")
    lines.append("")

    # ── Pav comparison ──
    lines.append("---")
    lines.append("")
    lines.append("## 5. vs Pav 系列")
    lines.append("")
    pav_bots = [r for r in results if r["bot"].startswith("external_pav")]
    mybots_vs_pav = [r for r in results if r["bot"].startswith("mybot_5_")]

    lines.append("| Bot | 排名 | 净胜 | Pav 7.9 排名 | Pav 7.8 排名 |")
    lines.append("|-----|------|------|-------------|-------------|")
    pav79_rank = next((i+1 for i, r in enumerate(results) if r["bot"] == "external_pav_skantbot7_9"), "?")
    pav78_rank = next((i+1 for i, r in enumerate(results) if r["bot"] == "external_pav_skantbot7_8"), "?")
    for r in mybots_vs_pav:
        rank = next((i+1 for i, x in enumerate(results) if x["bot"] == r["bot"]), "?")
        ahead_of_pav79 = "✅" if isinstance(rank, int) and isinstance(pav79_rank, int) and rank < pav79_rank else "❌"
        ahead_of_pav78 = "✅" if isinstance(rank, int) and isinstance(pav78_rank, int) and rank < pav78_rank else "❌"
        lines.append(f"| `{r['bot']}` | {rank} | {r['total_delta']:+,} | "
                     f"{ahead_of_pav79} | {ahead_of_pav78} |")
    lines.append("")

    # ── Key matchups: vs logic_balanced and logic_position ──
    lines.append("---")
    lines.append("")
    lines.append("## 6. vs Logic 克星")
    lines.append("")
    lb = next((r for r in results if r["bot"] == "logic_balanced"), None)
    lp = next((r for r in results if r["bot"] == "logic_position"), None)
    lines.append(f"- `logic_balanced` 最终排名: **{next((i+1 for i,r in enumerate(results) if r['bot']=='logic_balanced'), '?')}** "
                 f"({lb['total_delta']:+,} / {lb['mean_rank']:.1f} avg rank)" if lb else "")
    lines.append(f"- `logic_position` 最终排名: **{next((i+1 for i,r in enumerate(results) if r['bot']=='logic_position'), '?')}** "
                 f"({lp['total_delta']:+,} / {lp['mean_rank']:.1f} avg rank)" if lp else "")
    lines.append("")

    # ── Conclusions ──
    lines.append("---")
    lines.append("")
    lines.append("## 7. 结论")
    lines.append("")

    best_overall = results[0]
    best_mybot = next((r for r in results if r["bot"].startswith("mybot_5_")), results[0])

    lines.append(f"- **全场冠军**: `{best_overall['bot']}` ({best_overall['total_delta']:+,}, "
                 f"rank {best_overall['mean_rank']:.1f})")
    lines.append(f"- **最强 MyBot**: `{best_mybot['bot']}` ({best_mybot['total_delta']:+,}, "
                 f"rank {best_mybot['mean_rank']:.1f})")

    if best_overall["bot"] != best_mybot["bot"]:
        gap = best_overall["total_delta"] - best_mybot["total_delta"]
        lines.append(f"- **差距**: 最强非 MyBot 领先 {gap:+,} 筹码")
        lines.append(f"- **结论**: 当前 MyBot 仍有提升空间，可通过调参追赶")

    # Can we tune?
    lines.append("")
    lines.append("### 调参可行性")
    lines.append("")
    if len(m53) >= 2:
        best_v = m53[0]
        worst_v = m53[-1]
        spread = best_v["total_delta"] - worst_v["total_delta"]
        lines.append(f"- 5.3.x 系列内部差异: **{spread:+,}** (最强 `{best_v['bot']}` vs 最弱 `{worst_v['bot']}`)")
        if spread > 0:
            lines.append(f"- 说明 5.3.x 参数空间内有 {spread:,} 筹码的调优空间")
            lines.append(f"- 如果最新版 (`{m53[-1]['bot']}` 通常是) 不是最好，可以通过参数回溯接近 `{best_v['bot']}` 的水平")

    lines.append("")
    lines.append("---")
    lines.append(f"*报告由 `scripts/tournament_swiss_all_bots.py` 自动生成*")

    return "\n".join(lines)


def main():
    print("=" * 70)
    print("Fullhouse Swiss Tournament: All Bots")
    print("=" * 70)
    print(f"Pool: {len(POOL)} bots")
    print(f"Format: {TABLE_SIZE}-max, {N_SEEDS} seeds × {N_ROUNDS} rounds × {N_HANDS} hands")

    # Validate
    ok, bad = validate_all()
    print(f"Valid: {len(ok)}, Invalid: {len(bad)}")
    for b, msg in bad:
        print(f"  SKIP {b}: {msg}")

    if len(ok) < 6:
        print("FATAL: not enough valid bots for a Swiss tournament")
        return 1

    pool = ok

    total_start = time.time()
    print(f"\nRunning tournament with {len(pool)} bots...")
    print(f"Total matches: {N_SEEDS} × ~{N_ROUNDS} × ~{len(pool)//TABLE_SIZE} = ~{N_SEEDS * N_ROUNDS * len(pool)//TABLE_SIZE} tables")
    print()

    results, total_tables = run_swiss_tournament(pool, SEEDS, N_ROUNDS, N_HANDS)

    elapsed = time.time() - total_start
    print(f"\nComplete in {elapsed/60:.1f} min, {total_tables} tables")

    # Print quick rankings
    print("\n── Quick Rankings ──")
    for i, r in enumerate(results[:15], 1):
        print(f"  {rank_marker(i)} {r['bot']:<30} {r['total_delta']:>+8,}  "
              f"avg={r['mean_delta']:>+6,.0f}  rank={r['mean_rank']:.1f}  "
              f"pos={r['positive_rate']:.0%}  bust={r['busts']}")

    # Generate and save report
    report = generate_report(results, total_tables, elapsed)
    report_path = REPORT_DIR / "swiss_tournament_all_bots.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"\nReport saved to {report_path}")

    # Also save JSON data
    json_path = REPORT_DIR / "swiss_tournament_all_bots.json"
    json_path.write_text(json.dumps({
        "config": {"table_size": TABLE_SIZE, "seeds": SEEDS, "rounds": N_ROUNDS,
                    "hands": N_HANDS, "pool": pool},
        "results": results,
        "total_tables": total_tables,
        "elapsed_s": elapsed,
    }, ensure_ascii=False, default=str, indent=2), encoding="utf-8")
    print(f"Data saved to {json_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
