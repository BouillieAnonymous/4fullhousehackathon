#!/usr/bin/env python
"""Comprehensive benchmark: mybot_5_2_7 vs all available bots.

Generates a detailed Chinese report under:
  docs/research-source-docs/bot5series_research/
"""

from __future__ import annotations

import json
import multiprocessing as mp
import os
import random
import sys
import tempfile
import time
import traceback
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
REPORT_DIR = ROOT / "docs" / "research-source-docs" / "bot5series_research"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

CANDIDATE = "mybot_5_2_7_submit"
STARTING_STACK = 10000
MATCH_TIMEOUT = 240  # seconds per match

# Match config
H2H_HANDS = 200
H2H_SEEDS = [7001, 7002]  # 2 seeds × 200 hands = 400 hands per opponent

# Swiss config
SWISS_HANDS = 150
SWISS_SEEDS = [7101, 7102]
SWISS_ROUNDS = 2
TABLE_SIZE = 6

# Key opponents get extra testing
KEY_OPPONENTS = {
    "mybot_3_0_atlas_c",      # Atlas baseline
    "external_pav_skantbot7_9",  # Pav latest
    "external_pav_skantbot7_8",
    "mybot_5_2_6b_submit",    # Direct predecessor
    "mybot_5_2_6a_submit",
    "mybot_5_2_5_submit",
    "mybot_5_2_4_submit",
    "shark",                  # Reference
    "mybot_2_1",              # Classic strong bot
    "mybot_v_final_c",        # Strong v-final
}

KEY_SEEDS = [7001, 7002, 7003]  # 3 seeds for key opponents
KEY_HANDS = 300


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
        return False, "bot.py not found"
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True, "ok"
    except Exception as e:
        return False, f"compile error: {e}"


def _run_match_worker(result_path_str, match_id, bot_paths, hands, seed):
    try:
        result = run_match(match_id, bot_paths, n_hands=hands, verbose=False, seed=seed)
        payload = {"ok": True, "result": {
            "match_id": result["match_id"],
            "seed": result["seed"],
            "n_hands": result["n_hands"],
            "duration_s": result["duration_s"],
            "final_stacks": result["final_stacks"],
            "chip_delta": result["chip_delta"],
            "bot_errors": {b: list(e) for b, e in result["bot_errors"].items()},
            "hands": result["hands"],
        }}
    except Exception as e:
        payload = {"ok": False, "error": str(e)}
    Path(result_path_str).write_text(json.dumps(payload, default=str))


def run_match_with_timeout(match_id, bot_paths, hands, seed, timeout_s=MATCH_TIMEOUT):
    temp_dir = BOTS_DIR / "mybot_5_2_7" / "experiments" / ".worker_results"
    temp_dir.mkdir(parents=True, exist_ok=True)
    handle, temp_name = tempfile.mkstemp(prefix="match_", suffix=".json", dir=str(temp_dir))
    os.close(handle)
    result_path = Path(temp_name)
    process = mp.Process(target=_run_match_worker, args=(str(result_path), match_id, bot_paths, hands, seed))
    try:
        process.start()
        process.join(timeout_s)
        if process.is_alive():
            process.terminate()
            process.join(10)
            return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths},
                    "final_stacks": {bot: STARTING_STACK for bot in bot_paths},
                    "bot_errors": {bot: ["match_timeout"] for bot in bot_paths},
                    "hands": [], "run_error": "match_timeout"}
        payload = json.loads(result_path.read_text(encoding="utf-8")) if result_path.exists() else {}
        if not payload:
            return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths},
                    "final_stacks": {bot: STARTING_STACK for bot in bot_paths},
                    "bot_errors": {bot: ["match_worker_no_result"] for bot in bot_paths},
                    "hands": [], "run_error": "match_worker_no_result"}
        if payload.get("ok"):
            return payload["result"]
        return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths},
                "final_stacks": {bot: STARTING_STACK for bot in bot_paths},
                "bot_errors": {bot: [payload.get("error", "match_error")] for bot in bot_paths},
                "hands": [], "run_error": payload.get("error")}
    finally:
        result_path.unlink(missing_ok=True)


def categorize_bot(name):
    """Categorize a bot for reporting."""
    if name.startswith("mybot_5_2_7"):
        return "5.2.7 (self)"
    if name.startswith("mybot_5_2_6"):
        return "5.2.6 系列"
    if name.startswith("mybot_5_2_5"):
        return "5.2.5"
    if name.startswith("mybot_5_2_4"):
        return "5.2.4"
    if name.startswith("mybot_5_2_3"):
        return "5.2.3"
    if name.startswith("mybot_5_2_2"):
        return "5.2.2"
    if name.startswith("mybot_5_2_1"):
        return "5.2.1"
    if name.startswith("mybot_5_2"):
        return "5.2.0"
    if name.startswith("mybot_5_1"):
        return "5.1 系列"
    if name.startswith("mybot_5_0"):
        return "5.0 系列"
    if name.startswith("mybot_4_"):
        return "4.x 系列"
    if name.startswith("mybot_3_0"):
        return "3.0 系列"
    if name.startswith("mybot_2_"):
        return "2.x 系列"
    if name.startswith("mybot_v5") or name.startswith("mybot_v_final"):
        return "v-final 系列"
    if name.startswith("mybot_v"):
        return "早期 v-series"
    if name.startswith("mybot_anti") or name.startswith("mybot_balanced") or name.startswith("mybot_exploit"):
        return "早期实验"
    if name.startswith("mybot_final"):
        return "早期 final"
    if name.startswith("mybot_range") or name.startswith("mybot_risk") or name.startswith("mybot_value") or name.startswith("mybot_stable"):
        return "早期 variant"
    if name.startswith("mybot"):
        return "其他 mybot"
    if name.startswith("external_pav_skantbot"):
        return "Pav Skantbot 系列"
    if name.startswith("external_toby"):
        return "Toby 系列"
    if name in ("shark", "aggressor", "mathematician", "template", "ref_bot_2"):
        return "官方参考"
    if name.startswith("logic_"):
        return "Logic 实验"
    if name == "gto_approx_v1":
        return "GTO"
    if name == "sunzhengkaibot":
        return "Sun Zhengkai"
    return "其他"


def run_head_to_head_all():
    """Run head-to-head matches against all valid bots."""
    print("=" * 70)
    print("COMPREHENSIVE HEAD-TO-HEAD: 5.2.7 vs ALL BOTS")
    print("=" * 70)

    # Discover all bots
    all_bots = []
    for d in sorted(BOTS_DIR.iterdir()):
        if d.is_dir() and not d.name.startswith("_") and not d.name.startswith("."):
            bot_py = d / "bot.py"
            if bot_py.exists():
                all_bots.append(d.name)

    print(f"\nFound {len(all_bots)} bot directories")

    # Validate
    valid_bots = []
    invalid_bots = []
    for bot in all_bots:
        if bot == CANDIDATE:
            continue
        ok, msg = validate_bot(bot)
        if ok:
            valid_bots.append(bot)
        else:
            invalid_bots.append((bot, msg))

    print(f"Valid: {len(valid_bots)}, Invalid: {len(invalid_bots)}")
    if invalid_bots:
        for b, m in invalid_bots[:10]:
            print(f"  SKIP {b}: {m}")
        if len(invalid_bots) > 10:
            print(f"  ... and {len(invalid_bots) - 10} more")

    # Validate candidate
    ok, msg = validate_bot(CANDIDATE)
    if not ok:
        print(f"FATAL: {CANDIDATE} invalid: {msg}")
        return None
    print(f"Candidate {CANDIDATE}: OK")

    # Sort: key opponents first, then the rest
    key_bots = [b for b in valid_bots if b in KEY_OPPONENTS]
    other_bots = [b for b in valid_bots if b not in KEY_OPPONENTS]
    # Sort by category for better progress visibility
    other_bots.sort(key=lambda b: (categorize_bot(b), b))

    all_opponents = key_bots + other_bots
    print(f"\nKey opponents: {len(key_bots)}")
    print(f"Other opponents: {len(other_bots)}")
    print(f"Total head-to-head matches: {len(key_bots) * len(KEY_SEEDS) + len(other_bots) * len(H2H_SEEDS)}")

    results = []
    total_matches = len(key_bots) * len(KEY_SEEDS) + len(other_bots) * len(H2H_SEEDS)
    match_count = 0
    start_time = time.time()

    for opponent in all_opponents:
        is_key = opponent in KEY_OPPONENTS
        seeds = KEY_SEEDS if is_key else H2H_SEEDS
        hands = KEY_HANDS if is_key else H2H_HANDS
        category = categorize_bot(opponent)

        opp_deltas = []
        opp_results = []
        for seed in seeds:
            match_count += 1
            match_id = f"h2h_5_2_7_vs_{opponent}_{seed}"
            bot_paths = {CANDIDATE: _bot_path(CANDIDATE), opponent: _bot_path(opponent)}

            t0 = time.time()
            result = run_match_with_timeout(match_id, bot_paths, hands=hands, seed=seed)
            elapsed = time.time() - t0

            deltas = {b: int(d) for b, d in (result.get("chip_delta") or {}).items()}
            target_delta = deltas.get(CANDIDATE, 0)
            opp_delta = deltas.get(opponent, 0)
            errors = result.get("bot_errors") or {}
            target_errors = len(errors.get(CANDIDATE, []))
            opp_errors = len(errors.get(opponent, []))
            run_error = result.get("run_error")

            opp_deltas.append(target_delta)
            opp_results.append({
                "seed": seed, "target_delta": target_delta, "opp_delta": opp_delta,
                "target_errors": target_errors, "opp_errors": opp_errors,
                "run_error": run_error, "elapsed_s": round(elapsed, 1),
            })

            status = "WIN" if target_delta > 0 else "LOSS" if target_delta < 0 else "DRAW"
            eta = (time.time() - start_time) / match_count * (total_matches - match_count)
            print(f"  [{match_count}/{total_matches}] {opponent} seed={seed}: "
                  f"{target_delta:+d} -> {status} [{elapsed:.0f}s, ETA {eta/60:.0f}m]")
            if run_error:
                print(f"    WARN: {run_error}")

        total_d = sum(opp_deltas)
        wins = sum(1 for d in opp_deltas if d > 0)
        losses = sum(1 for d in opp_deltas if d < 0)
        draws = sum(1 for d in opp_deltas if d == 0)

        results.append({
            "opponent": opponent,
            "category": category,
            "is_key": is_key,
            "total_delta": total_d,
            "mean_delta": total_d / len(opp_deltas),
            "wins": wins,
            "losses": losses,
            "draws": draws,
            "win_rate": wins / len(opp_deltas),
            "best": max(opp_deltas),
            "worst": min(opp_deltas),
            "seeds": opp_results,
        })

    total_time = time.time() - start_time
    print(f"\nHead-to-head complete in {total_time/60:.1f}m")
    return results


def run_swiss_pool(pool_name, pool_members):
    """Run Swiss tournament among 5.2.7 and pool members."""
    all_bots = [CANDIDATE] + pool_members
    all_match_deltas = []
    final_ranks = []

    for seed in SWISS_SEEDS:
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in all_bots}

        for round_num in range(1, SWISS_ROUNDS + 1):
            ordered = sorted(cumulative, key=lambda b: (cumulative.get(b, 0), tie_break.get(b, 0)), reverse=True)
            tables = []
            for i in range(0, len(ordered), TABLE_SIZE):
                table = ordered[i:i + TABLE_SIZE]
                if len(table) >= 2:
                    tables.append(table)

            for table_idx, table in enumerate(tables, start=1):
                match_seed = seed + round_num * 1000 + table_idx
                match_id = f"swiss_{pool_name}_{seed}_r{round_num}_t{table_idx}"
                bot_paths = {bot: _bot_path(bot) for bot in table}

                result = run_match_with_timeout(match_id, bot_paths, hands=SWISS_HANDS, seed=match_seed)
                deltas = {bot: int(d) for bot, d in (result.get("chip_delta") or {}).items()}

                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + delta
                    if bot == CANDIDATE:
                        all_match_deltas.append(delta)

        ranks = {bot: rank + 1 for rank, bot in enumerate(
            sorted(cumulative.keys(), key=lambda b: cumulative[b], reverse=True))}
        if CANDIDATE in ranks:
            final_ranks.append(ranks[CANDIDATE])
            print(f"  seed={seed}: rank={ranks[CANDIDATE]}/{len(all_bots)}, cumulative={cumulative.get(CANDIDATE, 0):+d}")

    if not all_match_deltas:
        return {"pool": pool_name, "error": "no_tables"}

    total_d = sum(all_match_deltas)
    n = len(all_match_deltas)
    sorted_d = sorted(all_match_deltas)

    return {
        "pool": pool_name,
        "members": pool_members,
        "total_delta": total_d,
        "mean_delta": total_d / n,
        "median_delta": sorted_d[n // 2],
        "positive_rate": sum(1 for d in all_match_deltas if d > 0) / n,
        "best_match": max(all_match_deltas),
        "worst_match": min(all_match_deltas),
        "final_ranks": final_ranks,
        "mean_rank": sum(final_ranks) / len(final_ranks) if final_ranks else 0,
    }


def run_swiss_tournaments():
    """Run Swiss tournaments against mixed pools."""
    print("\n" + "=" * 70)
    print("SWISS TOURNAMENTS: 5.2.7 in Mixed Pools")
    print("=" * 70)

    # Build pools from valid bots
    valid_set = set()
    for d in BOTS_DIR.iterdir():
        if d.is_dir() and not d.name.startswith("_") and not d.name.startswith("."):
            if (d / "bot.py").exists() and d.name != CANDIDATE:
                ok, _ = validate_bot(d.name)
                if ok:
                    valid_set.add(d.name)

    # Pool 1: Official reference bots
    pool_ref = [b for b in ["shark", "aggressor", "mathematician", "template", "ref_bot_2"] if b in valid_set]
    # Pool 2: Strong bots mix
    pool_strong = [b for b in ["mybot_v_final_c", "mybot_v5_candidate", "mybot_2_1", "mybot_3_0_atlas_c",
                                "mybot_5_2_6b_submit", "mybot_5_2_5_submit"] if b in valid_set]
    # Pool 3: Pav latest
    pool_pav = [b for b in ["external_pav_skantbot7_9", "external_pav_skantbot7_8",
                             "external_pav_skantbot7_7", "external_pav_skantbot7_6",
                             "external_pav_skantbot7_5"] if b in valid_set]
    # Pool 4: Toby mix
    pool_toby = [b for b in valid_set if b.startswith("external_toby")][:5]
    # Pool 5: 5.2.x siblings
    pool_52x = [b for b in valid_set if b.startswith("mybot_5_2_") and b != CANDIDATE][:5]

    pools = [
        ("官方参考池", pool_ref),
        ("强手混合池", pool_strong),
        ("Pav Skantbot 池", pool_pav),
        ("Toby 池", pool_toby),
        ("5.2.x 兄弟池", pool_52x),
    ]

    all_results = []
    for pool_name, members in pools:
        if len(members) < 2:
            print(f"\n  [{pool_name}] SKIP: insufficient members ({len(members)})")
            continue
        # Ensure we have at most 5 members + candidate = 6 for TABLE_SIZE
        members = members[:5]
        print(f"\n  [{pool_name}] members: {members}")
        t0 = time.time()
        result = run_swiss_pool(pool_name, members)
        elapsed = time.time() - t0
        result["elapsed_s"] = elapsed
        all_results.append(result)
        if "error" not in result:
            print(f"    total_delta={result['total_delta']:+d}, mean={result['mean_delta']:+.0f}, "
                  f"positive_rate={result['positive_rate']:.1%}, mean_rank={result['mean_rank']:.1f}, "
                  f"[{elapsed:.0f}s]")

    return all_results


def generate_report(h2h_results, swiss_results):
    """Generate a comprehensive Chinese report."""
    if not h2h_results:
        return "ERROR: No head-to-head results available."

    # --- Aggregate statistics ---
    total_delta = sum(r["total_delta"] for r in h2h_results)
    total_matches = sum(len(r["seeds"]) for r in h2h_results)
    total_wins = sum(r["wins"] for r in h2h_results)
    total_losses = sum(r["losses"] for r in h2h_results)
    total_draws = sum(r["draws"] for r in h2h_results)
    overall_win_rate = total_wins / max(1, total_wins + total_losses + total_draws)

    # By category
    by_category = defaultdict(lambda: {"deltas": [], "wins": 0, "losses": 0, "draws": 0, "bots": []})
    for r in h2h_results:
        cat = r["category"]
        by_category[cat]["deltas"].append(r["total_delta"])
        by_category[cat]["wins"] += r["wins"]
        by_category[cat]["losses"] += r["losses"]
        by_category[cat]["draws"] += r["draws"]
        by_category[cat]["bots"].append(r)

    # Top 10 best matchups
    sorted_by_mean = sorted(h2h_results, key=lambda r: r["mean_delta"], reverse=True)
    top_10 = sorted_by_mean[:10]
    bottom_10 = sorted_by_mean[-10:]

    # --- Generate Markdown Report ---
    lines = []
    lines.append("# MyBot 5.2.7 综合性能测试报告")
    lines.append("")
    lines.append(f"**报告生成日期**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**测试候选**: `mybot_5_2_7_submit` (adaptive call widen + cbet wiring + turn overbet)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. 测试方法")
    lines.append("")
    lines.append("### 1.1 测试架构")
    lines.append("")
    lines.append("| 测试类型 | 手数/场 | 种子数 | 总手数/对手 |")
    lines.append("|----------|---------|--------|-------------|")
    lines.append(f"| 关键对手 (Head-to-Head) | {KEY_HANDS} | {len(KEY_SEEDS)} | {KEY_HANDS * len(KEY_SEEDS)} |")
    lines.append(f"| 普通对手 (Head-to-Head) | {H2H_HANDS} | {len(H2H_SEEDS)} | {H2H_HANDS * len(H2H_SEEDS)} |")
    lines.append(f"| Swiss 混合池 | {SWISS_HANDS} | {len(SWISS_SEEDS)} seeds × {SWISS_ROUNDS} rounds | - |")
    lines.append("")
    lines.append("### 1.2 对手范围")
    lines.append("")
    lines.append(f"- **总对手数**: {len(h2h_results)} 个 Bot")
    lines.append(f"- **总比赛场次**: {total_matches} 场 (不含 Swiss)")
    lines.append(f"- **每场初始筹码**: {STARTING_STACK:,}")
    lines.append("")
    lines.append("### 1.3 关键对手")
    lines.append("")
    for opp in KEY_OPPONENTS:
        found = [r for r in h2h_results if r["opponent"] == opp]
        if found:
            lines.append(f"- `{opp}`")
        else:
            lines.append(f"- `{opp}` (跳过: 不可用)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. 总体成绩")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|------|------|")
    lines.append(f"| 总净胜筹码 | **{total_delta:+,}** |")
    lines.append(f"| 场均净胜 | **{total_delta / max(1, total_matches):+,.0f}** |")
    lines.append(f"| 胜场 / 负场 / 平场 | {total_wins} / {total_losses} / {total_draws} |")
    lines.append(f"| 整体胜率 | **{overall_win_rate:.1%}** |")
    lines.append(f"| 最佳单场 | {max(r['best'] for r in h2h_results):+,} |")
    lines.append(f"| 最差单场 | {min(r['worst'] for r in h2h_results):+,} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. 分类对手表现")
    lines.append("")
    lines.append("| 对手类别 | Bot 数 | 总净胜 | 胜率 | 评价 |")
    lines.append("|----------|--------|--------|------|------|")
    cats = sorted(by_category.items(), key=lambda x: sum(x[1]["deltas"]), reverse=True)
    for cat, data in cats:
        d_total = sum(data["deltas"])
        w = data["wins"]
        l = data["losses"]
        d = data["draws"]
        wr = w / max(1, w + l + d)
        n_bots = len(data["bots"])
        if d_total > 5000:
            grade = "🟢 碾压"
        elif d_total > 0:
            grade = "🟡 优势"
        elif d_total > -5000:
            grade = "🟠 劣势"
        else:
            grade = "🔴 严重劣势"
        lines.append(f"| {cat} | {n_bots} | {d_total:+,} | {wr:.0%} | {grade} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. 最佳对手 (Top 10)")
    lines.append("")
    lines.append("| 排名 | 对手 | 类别 | 总净胜 | 场均 | 胜率 |")
    lines.append("|------|------|------|--------|------|------|")
    for i, r in enumerate(top_10, 1):
        lines.append(f"| {i} | `{r['opponent']}` | {r['category']} | {r['total_delta']:+,} | {r['mean_delta']:+,.0f} | {r['win_rate']:.0%} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. 最差对手 (Bottom 10)")
    lines.append("")
    lines.append("| 排名 | 对手 | 类别 | 总净胜 | 场均 | 胜率 |")
    lines.append("|------|------|------|--------|------|------|")
    for i, r in enumerate(bottom_10, 1):
        lines.append(f"| {i} | `{r['opponent']}` | {r['category']} | {r['total_delta']:+,} | {r['mean_delta']:+,.0f} | {r['win_rate']:.0%} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 6. 关键对手详细数据")
    lines.append("")
    key_results = [r for r in h2h_results if r["is_key"]]
    for r in sorted(key_results, key=lambda x: x["total_delta"], reverse=True):
        lines.append(f"### 6.{key_results.index(r)+1} vs `{r['opponent']}` ({r['category']})")
        lines.append("")
        lines.append(f"| 种子 | 净胜筹码 | 结果 |")
        lines.append(f"|------|----------|------|")
        for s in r["seeds"]:
            status = "WIN" if s["target_delta"] > 0 else "LOSS" if s["target_delta"] < 0 else "DRAW"
            lines.append(f"| {s['seed']} | {s['target_delta']:+,} | {status} |")
        lines.append(f"| **合计** | **{r['total_delta']:+,}** | **{r['wins']}W/{r['losses']}L/{r['draws']}D** |")
        lines.append("")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 7. Swiss 混合池成绩")
    lines.append("")
    if swiss_results:
        for sr in swiss_results:
            if "error" in sr:
                lines.append(f"### {sr['pool']}: 数据不可用 ({sr['error']})")
                lines.append("")
                continue
            lines.append(f"### 7.{swiss_results.index(sr)+1} {sr['pool']}")
            lines.append("")
            lines.append("| 指标 | 数值 |")
            lines.append("|------|------|")
            lines.append(f"| 总净胜 | {sr['total_delta']:+,} |")
            lines.append(f"| 场均净胜 | {sr['mean_delta']:+,.0f} |")
            lines.append(f"| 中位数净胜 | {sr['median_delta']:+,.0f} |")
            lines.append(f"| 正收益比例 | {sr['positive_rate']:.1%} |")
            lines.append(f"| 平均排名 | {sr['mean_rank']:.1f} |")
            lines.append(f"| 排名历史 | {sr['final_ranks']} |")
            lines.append("")
    else:
        lines.append("_Swiss 测试未执行或无数据_")
        lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 8. 完整对阵表")
    lines.append("")
    lines.append("| 对手 | 类别 | 总净胜 | 场均 | W/L/D | 胜率 |")
    lines.append("|------|------|--------|------|-------|------|")
    for r in sorted(h2h_results, key=lambda x: x["total_delta"], reverse=True):
        lines.append(f"| `{r['opponent']}` | {r['category']} | {r['total_delta']:+,} | {r['mean_delta']:+,.0f} | {r['wins']}/{r['losses']}/{r['draws']} | {r['win_rate']:.0%} |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 9. 分析与结论")
    lines.append("")

    # Analysis
    strong_wins = sum(1 for r in h2h_results if r["win_rate"] >= 0.8)
    positive = sum(1 for r in h2h_results if r["total_delta"] > 0)
    negative = sum(1 for r in h2h_results if r["total_delta"] < 0)
    even = sum(1 for r in h2h_results if r["total_delta"] == 0)

    lines.append(f"### 9.1 整体评估")
    lines.append("")
    if overall_win_rate > 0.6:
        lines.append(f"5.2.7 在本次综合测试中表现**非常强劲**，整体胜率 {overall_win_rate:.1%}，"
                     f"总净胜 {total_delta:+,} 筹码。")
    elif overall_win_rate > 0.5:
        lines.append(f"5.2.7 整体表现**稳定偏优**，胜率 {overall_win_rate:.1%}，"
                     f"总净胜 {total_delta:+,} 筹码。")
    else:
        lines.append(f"5.2.7 整体表现**有待改进**，胜率 {overall_win_rate:.1%}，"
                     f"总净胜 {total_delta:+,} 筹码。")
    lines.append("")

    lines.append(f"- **{positive}** 个对手净胜为正")
    lines.append(f"- **{negative}** 个对手净胜为负")
    lines.append(f"- **{even}** 个对手平局")
    lines.append(f"- **{strong_wins}** 个对手胜率 >= 80%")
    lines.append("")

    # Category analysis
    lines.append(f"### 9.2 分类表现分析")
    lines.append("")
    for cat, data in cats:
        d_total = sum(data["deltas"])
        n_bots = len(data["bots"])
        if n_bots == 0:
            continue
        if d_total > 0:
            lines.append(f"- **{cat}** ({n_bots}个): 净胜 {d_total:+,}，**占优**")
        else:
            lines.append(f"- **{cat}** ({n_bots}个): 净胜 {d_total:+,}，**劣势**")
    lines.append("")

    # Key benchmarks
    lines.append(f"### 9.3 关键基准测试")
    lines.append("")
    atlas = next((r for r in h2h_results if r["opponent"] == "mybot_3_0_atlas_c"), None)
    pav79 = next((r for r in h2h_results if r["opponent"] == "external_pav_skantbot7_9"), None)
    shark = next((r for r in h2h_results if r["opponent"] == "shark"), None)
    predecessor = next((r for r in h2h_results if r["opponent"] == "mybot_5_2_6b_submit"), None)

    if atlas:
        lines.append(f"- **vs Atlas C (3.0 基线)**: {atlas['total_delta']:+,} ({atlas['wins']}W/{atlas['losses']}L)")
    if pav79:
        lines.append(f"- **vs Pav Skantbot 7.9 (最新 Pav)**: {pav79['total_delta']:+,} ({pav79['wins']}W/{pav79['losses']}L)")
    if shark:
        lines.append(f"- **vs Shark (官方参考)**: {shark['total_delta']:+,} ({shark['wins']}W/{shark['losses']}L)")
    if predecessor:
        lines.append(f"- **vs 5.2.6b (前代)**: {predecessor['total_delta']:+,} ({predecessor['wins']}W/{predecessor['losses']}L)")
    lines.append("")

    # Swiss
    lines.append(f"### 9.4 Swiss 混合池表现")
    lines.append("")
    if swiss_results:
        for sr in swiss_results:
            if "error" not in sr:
                lines.append(f"- **{sr['pool']}**: 平均排名 {sr['mean_rank']:.1f}, 总净胜 {sr['total_delta']:+,}")
    lines.append("")

    lines.append(f"### 9.5 建议与后续方向")
    lines.append("")
    worst_categories = sorted(by_category.items(), key=lambda x: sum(x[1]["deltas"]))[:3]
    lines.append("基于以上数据分析，建议关注以下方向：")
    lines.append("")
    idx = 1
    for cat, data in worst_categories:
        if sum(data["deltas"]) < 0:
            lines.append(f"{idx}. **针对 {cat} 优化**: 该类对手造成净亏损 {sum(data['deltas']):+,}，"
                         f"需分析具体输牌模式。")
            idx += 1
    if idx == 1:
        lines.append("1. 当前版本在所有对手类别上均表现良好，可考虑微调参数进一步提升稳定性。")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*报告由自动化测试脚本生成 | comprehensive_5_2_7_test.py*")

    return "\n".join(lines)


def main():
    global MATCH_TIMEOUT
    # Unbuffer stdout for real-time progress visibility
    sys.stdout.reconfigure(line_buffering=True)
    print("=" * 70)
    print("MyBot 5.2.7 Comprehensive Benchmark")
    print("=" * 70)
    print(f"Candidate: {CANDIDATE}")
    print(f"Report dir: {REPORT_DIR}")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Set multiprocessing start method for spawn on Windows
    try:
        mp.set_start_method("spawn", force=True)
    except RuntimeError:
        pass

    total_start = time.time()

    # Step 1: Head-to-head vs all bots
    print("\n" + "=" * 70)
    print("PHASE 1: Head-to-Head vs All Bots")
    print("=" * 70)
    h2h_results = run_head_to_head_all()

    # Save intermediate results
    if h2h_results:
        h2h_file = REPORT_DIR / "5.2.7_h2h_results.json"
        h2h_file.write_text(json.dumps(h2h_results, ensure_ascii=False, default=str, indent=2), encoding="utf-8")
        print(f"H2H results saved to {h2h_file}")

    # Step 2: Swiss tournaments
    print("\n" + "=" * 70)
    print("PHASE 2: Swiss Mixed Pools")
    print("=" * 70)
    try:
        swiss_results = run_swiss_tournaments()
    except Exception as e:
        print(f"Swiss phase FAILED: {e}")
        traceback.print_exc()
        swiss_results = []

    if swiss_results:
        swiss_file = REPORT_DIR / "5.2.7_swiss_results.json"
        swiss_file.write_text(json.dumps(swiss_results, ensure_ascii=False, default=str, indent=2), encoding="utf-8")
        print(f"Swiss results saved to {swiss_file}")

    # Step 3: Generate report
    print("\n" + "=" * 70)
    print("PHASE 3: Generating Report")
    print("=" * 70)
    report = generate_report(h2h_results or [], swiss_results)

    report_path = REPORT_DIR / "5.2.7_comprehensive_benchmark_report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Report written to {report_path}")

    total_elapsed = time.time() - total_start
    print(f"\n{'='*70}")
    print(f"Comprehensive benchmark complete in {total_elapsed/60:.1f} minutes")
    print(f"Report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
