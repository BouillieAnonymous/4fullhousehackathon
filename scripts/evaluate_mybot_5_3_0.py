"""Comprehensive Validation Gate: mybot_5_3_0_submit

Tests:
  Step 1: H2H vs Pav 7.9, Pav 7.8, Atlas C (10 seeds × 400 hands each)
  Step 2: 6-max Swiss screening vs 3 opponent pools
  Step 3: Hand-level forensics on big losses

Usage:
  cd <repo_root> && docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/evaluate_mybot_5_3_0.py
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
OUT_DIR = BOTS_DIR / "mybot_5_3_0" / "experiments" / "validation_gate"
STARTING_STACK = 10000
MATCH_TIMEOUT = 180

CANDIDATE = "mybot_5_3_0_submit"
PAV79 = "external_pav_skantbot7_9"
PAV78 = "external_pav_skantbot7_8"
ATLAS = "mybot_3_0_atlas_c"

# Pools for 6-max Swiss screening
POOL_OFFICIAL = ["shark", "aggressor", "mathematician", "template", "ref_bot_2"]
POOL_STRONG = ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3", "mybot_2_1", "shark"]
POOL_PAV = [PAV79, PAV78, "external_pav_skantbot7_7", "external_pav_skantbot7_6", "shark"]
POOL_52X = ["mybot_5_2_8", "mybot_5_2_7", "mybot_5_2_6b_submit", "mybot_5_2_5_submit", "mybot_5_2_4_submit"]
POOL_DIVERSE_6MAX = ["external_toby_master", PAV79, "mybot_5_2_8", "mybot_4_3", "mybot_v5_candidate"]

# Step 1: H2H config
H2H_SEEDS_PAV = [42, 111, 123, 222, 333, 444, 555, 777, 888, 999,
                 1122, 2233, 3344, 4455, 5566]  # 15 seeds for Pav 7.9
H2H_SEEDS_STANDARD = [8001, 8002, 8003, 8004, 8005]  # 5 seeds for key opponents
H2H_HANDS = 400

# Step 2: Swiss config
SWISS_SEEDS = [9001, 9002, 9003, 9004, 9005]  # 5 seeds
SWISS_ROUNDS = 3  # more rounds for convergence
SWISS_HANDS = 200  # more hands per match
TABLE_SIZE = 6


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def validate_bot(bot_name):
    bot_py = BOTS_DIR / bot_name / "bot.py"
    if not bot_py.exists():
        return False, "bot.py not found"
    try:
        compile(bot_py.read_text(encoding="utf-8"), str(bot_py), "exec")
        return True, "compiled"
    except Exception as e:
        return False, f"compile error: {e}"


def _bot_path(bot_name):
    """Return the path to pass to match runner."""
    bot_dir = BOTS_DIR / bot_name
    if (bot_dir / "data").exists() or (bot_dir / "__init__.py").exists():
        return str(bot_dir)
    if (bot_dir / "bot.py").exists():
        return str(bot_dir / "bot.py")
    return str(bot_dir)


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def run_match_with_timeout(match_id, bot_paths, hands, seed, timeout_s=MATCH_TIMEOUT):
    """Run a match via sandbox/match.py with a timeout."""
    import subprocess
    match_py = str(ENGINE_DIR / "sandbox" / "match.py")
    venv_python = str(ENGINE_DIR / ".venv310" / "Scripts" / "python.exe")

    if isinstance(bot_paths, dict):
        # Dict format: use run_match function from sandbox
        sys.path.insert(0, str(ENGINE_DIR))
        from sandbox.match import run_match
        try:
            result = run_match(match_id, bot_paths, n_hands=hands, verbose=False, seed=seed)
            return result
        except Exception as e:
            return {"match_id": match_id, "chip_delta": {b: 0 for b in bot_paths},
                    "final_stacks": {b: STARTING_STACK for b in bot_paths},
                    "bot_errors": {b: [str(e)] for b in bot_paths}, "hands": []}


def classify_hand_delta(d):
    if d <= -5000:   return "loss_5000_plus"
    if d <= -2000:   return "loss_2000_5000"
    if d <= -1000:   return "loss_1000_2000"
    if d <= -500:    return "loss_500_1000"
    if d < 0:        return "loss_0_500"
    if d < 500:      return "win_0_500"
    if d < 1000:     return "win_500_1000"
    if d < 2000:     return "win_1000_2000"
    if d < 5000:     return "win_2000_5000"
    return "win_5000_plus"


# ---------------------------------------------------------------------------
# Step 1: H2H
# ---------------------------------------------------------------------------

def run_h2h(opponent, seeds, hands, label):
    """Run H2H against a specific opponent."""
    opp_path = _bot_path(opponent)
    cand_path = _bot_path(CANDIDATE)
    bot_paths = {CANDIDATE: cand_path, opponent: opp_path}

    results = []
    for seed in seeds:
        match_id = f"h2h_530_vs_{opponent}_{seed}"
        t0 = time.time()
        result = run_match_with_timeout(match_id, bot_paths, hands=hands, seed=seed)
        elapsed = time.time() - t0

        deltas = {b: int(d) for b, d in (result.get("chip_delta") or {}).items()}
        target_d = deltas.get(CANDIDATE, 0)
        opp_d = deltas.get(opponent, 0)
        errors = result.get("bot_errors") or {}
        run_error = result.get("run_error")

        results.append({
            "seed": seed, "target_delta": target_d, "opp_delta": opp_d,
            "target_errors": len(errors.get(CANDIDATE, [])),
            "opp_errors": len(errors.get(opponent, [])),
            "run_error": run_error, "elapsed_s": round(elapsed, 1),
        })

        status = "WIN" if target_d > 0 else "LOSS" if target_d < 0 else "DRAW"
        print(f"  {label} seed={seed}: {target_d:+d} -> {status} [{elapsed:.0f}s]")

    deltas = [r["target_delta"] for r in results]
    total = sum(deltas)
    wins = sum(1 for d in deltas if d > 0)
    losses = sum(1 for d in deltas if d < 0)
    draws = sum(1 for d in deltas if d == 0)

    print(f"  {label} Summary: total={total:+d}, {wins}W/{losses}L/{draws}D, "
          f"mean={total/len(deltas):.0f}, best={max(deltas):+d}, worst={min(deltas):+d}")

    return {
        "opponent": opponent, "label": label, "total_delta": total,
        "mean_delta": total / len(results),
        "wins": wins, "losses": losses, "draws": draws,
        "win_rate": wins / len(results),
        "best": max(deltas), "worst": min(deltas),
        "results": results,
    }


def step1_head_to_head():
    print("=" * 70)
    print("STEP 1: HEAD-TO-HEAD")
    print("=" * 70)

    all_h2h = []

    # 1a: Pav 7.9 (10 seeds)
    print("\n--- 1a: vs Pav 7.9 (10 seeds × 400 hands) ---")
    all_h2h.append(run_h2h(PAV79, H2H_SEEDS_PAV, H2H_HANDS, "Pav7.9"))

    # 1b: Pav 7.8 (3 seeds)
    print("\n--- 1b: vs Pav 7.8 (3 seeds × 400 hands) ---")
    all_h2h.append(run_h2h(PAV78, H2H_SEEDS_STANDARD, H2H_HANDS, "Pav7.8"))

    # 1c: Atlas C (3 seeds)
    print("\n--- 1c: vs Atlas C (3 seeds × 400 hands) ---")
    all_h2h.append(run_h2h(ATLAS, H2H_SEEDS_STANDARD, H2H_HANDS, "AtlasC"))

    # 1d: Key opponents quick H2H (3 seeds × 200 hands)
    key_opponents = [
        "shark", "mybot_2_1", "mybot_v_final_c", "mybot_5_2_8",
        "logic_balanced", "logic_exploit", "gto_approx_v1",
        "external_toby_master", "mybot_5_2_6b_submit",
    ]
    print("\n--- 1d: vs Key Opponents (3 seeds × 200 hands) ---")
    for opp in key_opponents:
        ok, msg = validate_bot(opp)
        if not ok:
            print(f"  SKIP {opp}: {msg}")
            continue
        all_h2h.append(run_h2h(opp, H2H_SEEDS_STANDARD, 200, opp))

    # Save
    write_json(OUT_DIR / "step1_head_to_head_530.json", {
        "candidate": CANDIDATE,
        "h2h_results": all_h2h,
        "aggregate": {
            "total_delta": sum(r["total_delta"] for r in all_h2h),
            "total_wins": sum(r["wins"] for r in all_h2h),
            "total_losses": sum(r["losses"] for r in all_h2h),
            "total_matches": sum(len(r["results"]) for r in all_h2h),
        },
    })

    return all_h2h


# ---------------------------------------------------------------------------
# Step 2: 6-max Swiss screening
# ---------------------------------------------------------------------------

def build_pool(candidate, pool_template, available_bots):
    members = []
    for name in pool_template:
        if name == candidate:
            continue
        if name in available_bots:
            members.append(name)
    fallback = [b for b in available_bots if b != candidate and b not in members]
    while len(members) < 5 and fallback:
        members.append(fallback.pop(0))
    return members[:5]


def make_tables(standings, tie_break, table_size):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), table_size):
        table = ordered[i:i + table_size]
        if len(table) >= 2:
            tables.append(table)
    return tables


def ranking_from_cumulative(cumulative):
    sorted_bots = sorted(cumulative.keys(), key=lambda b: cumulative[b], reverse=True)
    return {bot: rank + 1 for rank, bot in enumerate(sorted_bots)}


def analyze_hand_for_forensics(hand, target_bot):
    """Extract key patterns from a hand for forensic analysis."""
    events = hand.get("events", [])
    final_stacks = hand.get("final_stacks", {})
    target_end = final_stacks.get(target_bot, STARTING_STACK)

    target_actions = []
    for e in events:
        if e.get("type") == "action" and e.get("bot_id") == target_bot:
            target_actions.append(e)

    # Classify actions by street
    preflop_actions = []
    flop_actions = []
    turn_actions = []
    river_actions = []
    for a in target_actions:
        street = a.get("street", "")
        if street == "preflop":
            preflop_actions.append(a)
        elif street == "flop":
            flop_actions.append(a)
        elif street == "turn":
            turn_actions.append(a)
        elif street == "river":
            river_actions.append(a)

    all_in = any(a.get("action") == "all_in" for a in target_actions)
    folded = any(a.get("action") == "fold" for a in target_actions)
    raised = any(a.get("action") == "raise" for a in target_actions)
    raise_then_fold = False
    raise_count = 0
    for a in target_actions:
        if a.get("action") == "raise":
            raise_count += 1
        elif a.get("action") == "fold":
            if raise_count > 0:
                raise_then_fold = True
            break

    # Estimate hand delta from events
    start_stack = STARTING_STACK
    for a in target_actions:
        action = a.get("action", "")
        amt = a.get("amount", 0) or 0
        sa = a.get("stack_after")
        if sa is not None and action == "big_blind":
            start_stack = sa + amt
            break
        elif sa is not None and action in ("raise", "call", "all_in", "bet"):
            start_stack = sa + amt
            break

    hand_delta = (target_end or STARTING_STACK) - start_stack

    return {
        "hand_num": hand.get("hand_num"),
        "hand_delta": hand_delta,
        "community_cards": hand.get("community_cards", []),
        "showdown": hand.get("showdown", False),
        "all_in": all_in,
        "folded": folded,
        "raised": raised,
        "raise_then_fold": raise_then_fold,
        "raise_count": raise_count,
        "preflop_actions": [a.get("action") for a in preflop_actions],
        "flop_actions": [a.get("action") for a in flop_actions],
        "turn_actions": [a.get("action") for a in turn_actions],
        "river_actions": [a.get("action") for a in river_actions],
    }


def run_swiss_pool(pool_name, pool_members):
    """Run 6-max Swiss screening for one pool."""
    all_bots = [CANDIDATE] + pool_members
    all_match_deltas = []
    final_ranks = []
    table_log = []
    all_hand_forensics = []

    for seed in SWISS_SEEDS:
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {bot: idx for idx, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in all_bots}

        for round_num in range(1, SWISS_ROUNDS + 1):
            tables = make_tables(cumulative, tie_break, TABLE_SIZE)
            for table_idx, table in enumerate(tables, start=1):
                match_seed = seed + round_num * 1000 + table_idx
                match_id = f"swiss530_{pool_name}_{seed}_r{round_num}_t{table_idx}"

                bot_paths = {bot: _bot_path(bot) for bot in table}

                t0 = time.time()
                result = run_match_with_timeout(match_id, bot_paths, hands=SWISS_HANDS, seed=match_seed)
                elapsed = time.time() - t0

                deltas = {bot: int(d) for bot, d in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}

                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] = cumulative.get(bot, 0) + delta

                if CANDIDATE in table:
                    target_delta = deltas.get(CANDIDATE, 0)
                    all_match_deltas.append(target_delta)
                    table_log.append({
                        "seed": seed, "round": round_num, "table_idx": table_idx,
                        "match_seed": match_seed, "table": list(table),
                        "target_delta": target_delta,
                        "target_final_stack": final_stacks.get(CANDIDATE),
                        "target_busted": final_stacks.get(CANDIDATE, STARTING_STACK) <= 0 or target_delta <= -10000,
                        "all_deltas": deltas,
                        "elapsed_s": round(elapsed, 1),
                    })

                    # Hand-level forensics
                    for hand in result.get("hands", []):
                        hf = analyze_hand_for_forensics(hand, CANDIDATE)
                        hf["match_seed"] = match_seed
                        hf["round"] = round_num
                        hf["pool"] = pool_name
                        hf["table_bots"] = list(table)
                        all_hand_forensics.append(hf)

                print(f"  S{seed} R{round_num}T{table_idx}: delta={deltas.get(CANDIDATE, 0):+d} "
                      f"table={[b[:20] for b in table]} [{elapsed:.0f}s]")

        ranks = ranking_from_cumulative(cumulative)
        rank = ranks.get(CANDIDATE, 0)
        final_ranks.append(rank)
        print(f"  Seed {seed} final: rank={rank}/{len(all_bots)}, cumulative={cumulative.get(CANDIDATE, 0):+d}")
        print(f"  Standings: {[(b, d) for b, d in sorted(cumulative.items(), key=lambda x: -x[1])]}")

    n_tables = len(all_match_deltas)
    if n_tables == 0:
        return {"pool_name": pool_name, "error": "no_tables"}

    sorted_d = sorted(all_match_deltas)
    total_d = sum(all_match_deltas)
    mean_d = total_d / n_tables
    median_d = sorted_d[n_tables // 2]
    positive_rate = sum(1 for d in all_match_deltas if d > 0) / n_tables
    bust_count = sum(1 for r in table_log if r.get("target_busted"))
    mean_rank = sum(final_ranks) / len(final_ranks)

    # Hand delta distribution
    delta_dist = defaultdict(int)
    for hf in all_hand_forensics:
        delta_dist[classify_hand_delta(hf["hand_delta"])] += 1

    # Big loss analysis
    big_losses = [h for h in all_hand_forensics if h["hand_delta"] <= -1000]
    all_in_losses = [h for h in big_losses if h["all_in"]]
    rf_losses = [h for h in big_losses if h["raise_then_fold"]]

    result = {
        "pool_name": pool_name,
        "pool_members": pool_members,
        "n_tables": n_tables,
        "total_delta": total_d,
        "mean_delta": mean_d,
        "median_delta": median_d,
        "positive_rate": positive_rate,
        "bust_count": bust_count,
        "mean_rank": mean_rank,
        "final_ranks": final_ranks,
        "best_match": max(all_match_deltas),
        "worst_match": min(all_match_deltas),
        "total_hands": len(all_hand_forensics),
        "hand_delta_distribution": dict(delta_dist),
        "big_loss_count": len(big_losses),
        "all_in_loss_count": len(all_in_losses),
        "raise_fold_loss_count": len(rf_losses),
        "top_10_worst_hands": sorted(big_losses, key=lambda h: h["hand_delta"])[:10],
        "table_log": table_log,
    }

    print(f"\n  [{pool_name}] Summary: total={total_d:+d}, mean={mean_d:+.0f}, "
          f"pos_rate={positive_rate:.0%}, bust={bust_count}, rank_mean={mean_rank:.1f}")
    return result


def step2_swiss_screening():
    print("\n" + "=" * 70)
    print("STEP 2: 6-MAX SWISS SCREENING")
    print("=" * 70)

    # Validate and discover available bots
    all_pool_bots = set()
    for pool in [POOL_OFFICIAL, POOL_STRONG, POOL_PAV, POOL_52X, POOL_DIVERSE_6MAX]:
        all_pool_bots.update(pool)
    all_pool_bots.discard(CANDIDATE)

    available = {}
    for bot_name in sorted(all_pool_bots):
        ok, msg = validate_bot(bot_name)
        available[bot_name] = ok
        status = "OK" if ok else f"SKIP ({msg})"
        print(f"  Validate {bot_name:40s} {status}")

    pools = [
        ("official_reference", build_pool(CANDIDATE, POOL_OFFICIAL, {b for b, ok in available.items() if ok})),
        ("strong_mix", build_pool(CANDIDATE, POOL_STRONG, {b for b, ok in available.items() if ok})),
        ("pav_pool", build_pool(CANDIDATE, POOL_PAV, {b for b, ok in available.items() if ok})),
        ("52x_siblings", build_pool(CANDIDATE, POOL_52X, {b for b, ok in available.items() if ok})),
        ("diverse_6max", build_pool(CANDIDATE, POOL_DIVERSE_6MAX, {b for b, ok in available.items() if ok})),
    ]

    all_results = []
    for pool_name, members in pools:
        print(f"\n  [{pool_name}] Running with: {members}")
        t0 = time.time()
        result = run_swiss_pool(pool_name, members)
        elapsed = time.time() - t0
        result["elapsed_s"] = elapsed
        all_results.append(result)

    # Save
    agg_metrics = defaultdict(int)
    for r in all_results:
        for k in ["total_delta", "n_tables", "bust_count", "big_loss_count",
                   "all_in_loss_count", "raise_fold_loss_count", "total_hands"]:
            agg_metrics[k] += r.get(k, 0)

    write_json(OUT_DIR / "step2_swiss_screening_530.json", {
        "candidate": CANDIDATE,
        "seeds": SWISS_SEEDS, "rounds": SWISS_ROUNDS, "hands": SWISS_HANDS, "table_size": TABLE_SIZE,
        "results": all_results,
        "aggregate": dict(agg_metrics),
    })

    print(f"\n  Swiss Aggregate: total_delta={agg_metrics['total_delta']:+d}, "
          f"tables={agg_metrics['n_tables']}, bust={agg_metrics['bust_count']}, "
          f"big_losses={agg_metrics['big_loss_count']}")

    return all_results


# ---------------------------------------------------------------------------
# Step 3: Forensics
# ---------------------------------------------------------------------------

def step3_forensics(swiss_results):
    print("\n" + "=" * 70)
    print("STEP 3: HAND-LEVEL FORENSICS")
    print("=" * 70)

    all_hands = []
    for pool_result in swiss_results:
        if "error" in pool_result:
            continue
        # Collect from all top_10_worst_hands
        for hand in pool_result.get("top_10_worst_hands", []):
            all_hands.append(hand)

    if not all_hands:
        print("  No forensics data available")
        return None

    all_hands.sort(key=lambda h: h["hand_delta"])

    # Loss patterns across all pools
    total_hands = sum(r.get("total_hands", 0) for r in swiss_results if "error" not in r)
    total_big_losses = sum(r.get("big_loss_count", 0) for r in swiss_results if "error" not in r)
    total_all_in_losses = sum(r.get("all_in_loss_count", 0) for r in swiss_results if "error" not in r)
    total_rf_losses = sum(r.get("raise_fold_loss_count", 0) for r in swiss_results if "error" not in r)

    loss_patterns = defaultdict(list)
    for h in all_hands:
        if h.get("all_in"):
            loss_patterns["all_in_loss"].append(h)
        elif h.get("raise_then_fold"):
            loss_patterns["raise_fold_big_loss"].append(h)
        elif h["hand_delta"] <= -2000:
            loss_patterns["loss_2000_other"].append(h)
        else:
            loss_patterns["loss_1000"].append(h)

    forensics = {
        "total_hands_analyzed": total_hands,
        "big_loss_count": total_big_losses,
        "all_in_loss_count": total_all_in_losses,
        "raise_fold_loss_count": total_rf_losses,
        "loss_patterns": {k: len(v) for k, v in loss_patterns.items()},
        "worst_20_hands": all_hands[:20],
    }

    write_json(OUT_DIR / "step3_forensics_530.json", forensics)

    print(f"  Total hands: {total_hands}")
    print(f"  Big losses (>=1000): {total_big_losses}")
    print(f"  All-in losses: {total_all_in_losses}")
    print(f"  Raise-fold losses: {total_rf_losses}")
    print(f"  Loss patterns: {forensics['loss_patterns']}")
    print(f"  Worst 5 hand deltas: {[h['hand_delta'] for h in all_hands[:5]]}")

    return forensics


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(h2h_results, swiss_results, forensics):
    print("\n" + "=" * 70)
    print("GENERATING REPORT")
    print("=" * 70)

    lines = []
    lines.append("# MyBot 5.3.0 综合测试报告")
    lines.append("")
    lines.append(f"**报告生成日期**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**测试候选**: `{CANDIDATE}` — port pav7.9 features into modular pipeline")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. 测试概览")
    lines.append("")
    lines.append("| 测试类型 | 配置 | 手数/场 |")
    lines.append("|----------|------|---------|")
    lines.append(f"| H2H vs Pav 7.9 | {len(H2H_SEEDS_PAV)} seeds | {H2H_HANDS} |")
    lines.append(f"| H2H vs Pav 7.8 | {len(H2H_SEEDS_STANDARD)} seeds | {H2H_HANDS} |")
    lines.append(f"| H2H vs Atlas C | {len(H2H_SEEDS_STANDARD)} seeds | {H2H_HANDS} |")
    lines.append(f"| H2H vs Key Opponents | {len(H2H_SEEDS_STANDARD)} seeds | 200 |")
    lines.append(f"| 6-max Swiss | {len(SWISS_SEEDS)} seeds × {SWISS_ROUNDS} rounds | {SWISS_HANDS} |")
    lines.append("")

    total_matches = sum(len(r["results"]) for r in h2h_results)
    total_h2h_delta = sum(r["total_delta"] for r in h2h_results)
    total_wins = sum(r["wins"] for r in h2h_results)
    total_losses = sum(r["losses"] for r in h2h_results)
    total_draws = sum(r["draws"] for r in h2h_results)
    overall_wr = total_wins / max(1, total_wins + total_losses + total_draws)

    lines.append("---")
    lines.append("")
    lines.append("## 2. H2H 总成绩")
    lines.append("")
    lines.append("| 指标 | 数值 |")
    lines.append("|------|------|")
    lines.append(f"| 总净胜筹码 | **{total_h2h_delta:+,}** |")
    lines.append(f"| 总场次 | {total_matches} |")
    lines.append(f"| 胜/负/平 | {total_wins}/{total_losses}/{total_draws} |")
    lines.append(f"| 整体胜率 | **{overall_wr:.1%}** |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 3. 关键对手 H2H 详情")
    lines.append("")

    # Pav 7.9
    pav79 = next((r for r in h2h_results if r["opponent"] == PAV79), None)
    if pav79:
        lines.append(f"### 3.1 vs Pav Skantbot 7.9 (最强对手)")
        lines.append("")
        lines.append(f"| 总净胜 | {pav79['total_delta']:+,} |")
        lines.append(f"| 胜率 | {pav79['win_rate']:.0%} ({pav79['wins']}W/{pav79['losses']}L/{pav79['draws']}D) |")
        lines.append(f"| 场均 | {pav79['mean_delta']:+,.0f} |")
        lines.append(f"| 最佳 | {pav79['best']:+,} |")
        lines.append(f"| 最差 | {pav79['worst']:+,} |")
        lines.append("")
        lines.append("| Seed | Result | Delta |")
        lines.append("|------|--------|-------|")
        for s in pav79["results"]:
            status = "WIN" if s["target_delta"] > 0 else "LOSS" if s["target_delta"] < 0 else "DRAW"
            lines.append(f"| {s['seed']} | {status} | {s['target_delta']:+,} |")
        lines.append("")

    # Pav 7.8
    pav78 = next((r for r in h2h_results if r["opponent"] == PAV78), None)
    if pav78:
        lines.append(f"### 3.2 vs Pav Skantbot 7.8")
        lines.append("")
        lines.append(f"| 总净胜 | {pav78['total_delta']:+,} |")
        lines.append(f"| 胜率 | {pav78['win_rate']:.0%} ({pav78['wins']}W/{pav78['losses']}L) |")
        lines.append(f"| 场均 | {pav78['mean_delta']:+,.0f} |")
        lines.append("")

    # Atlas C
    atlas = next((r for r in h2h_results if r["opponent"] == ATLAS), None)
    if atlas:
        lines.append(f"### 3.3 vs Atlas C (3.0 基线)")
        lines.append("")
        lines.append(f"| 总净胜 | {atlas['total_delta']:+,} |")
        lines.append(f"| 胜率 | {atlas['win_rate']:.0%} ({atlas['wins']}W/{atlas['losses']}L) |")
        lines.append(f"| 场均 | {atlas['mean_delta']:+,.0f} |")
        lines.append("")

    # All H2H table
    lines.append("### 3.4 所有 H2H 对手排名")
    lines.append("")
    lines.append("| 对手 | 总净胜 | 场均 | 胜率 | W/L/D |")
    lines.append("|------|--------|------|------|-------|")
    for r in sorted(h2h_results, key=lambda x: x["total_delta"], reverse=True):
        lines.append(f"| `{r['opponent']}` | {r['total_delta']:+,} | {r['mean_delta']:+,.0f} | "
                     f"{r['win_rate']:.0%} | {r['wins']}/{r['losses']}/{r['draws']} |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 4. 6-max Swiss 锦标赛成绩")
    lines.append("")

    if swiss_results:
        lines.append("### 4.1 各池总览")
        lines.append("")
        lines.append("| 池 | 总净胜 | 场均 | 正率 | 平均排名 | Bust | 评价 |")
        lines.append("|-----|--------|------|------|----------|------|------|")
        for sr in swiss_results:
            if "error" in sr:
                continue
            total_d = sr["total_delta"]
            mean_d = sr["mean_delta"]
            pos_r = sr["positive_rate"]
            rank = sr["mean_rank"]
            bust = sr["bust_count"]

            if total_d > 20000:
                grade = "强势"
            elif total_d > 0:
                grade = "中等偏上"
            elif total_d > -20000:
                grade = "中等偏下"
            else:
                grade = "劣势"

            lines.append(f"| {sr['pool_name']} | {total_d:+,} | {mean_d:+,.0f} | "
                         f"{pos_r:.0%} | {rank:.1f}/6 | {bust} | {grade} |")
        lines.append("")

        for sr in swiss_results:
            if "error" in sr:
                continue
            lines.append(f"### 4.2 {sr['pool_name']} 详情")
            lines.append("")
            lines.append(f"| 指标 | 数值 |")
            lines.append(f"|------|------|")
            lines.append(f"| 总净胜 | {sr['total_delta']:+,} |")
            lines.append(f"| 场均 | {sr['mean_delta']:+,.0f} |")
            lines.append(f"| 中位数 | {sr['median_delta']:+,.0f} |")
            lines.append(f"| 正率 | {sr['positive_rate']:.1%} |")
            lines.append(f"| Bust次数 | {sr['bust_count']} |")
            lines.append(f"| 最终排名 | {sr['final_ranks']} (mean={sr['mean_rank']:.1f}) |")
            lines.append(f"| 对局详情 |")
            for t in sr.get("table_log", []):
                status = "BUST" if t.get("target_busted") else "OK"
                lines.append(f"  - S{t['seed']} R{t['round']}T{t['table_idx']}: "
                             f"{t['target_delta']:+d} [{status}]")
            lines.append("")

            # Hand delta distribution
            dist = sr.get("hand_delta_distribution", {})
            if dist:
                lines.append("**手牌盈亏分布**:")
                lines.append("")
                order = ["loss_5000_plus", "loss_2000_5000", "loss_1000_2000", "loss_500_1000",
                         "loss_0_500", "win_0_500", "win_500_1000", "win_1000_2000",
                         "win_2000_5000", "win_5000_plus"]
                labels = ["巨亏>=5k", "大亏2-5k", "中亏1-2k", "小亏0.5-1k",
                          "微亏<0.5k", "微赢<0.5k", "小赢0.5-1k", "中赢1-2k",
                          "大赢2-5k", "巨赢>=5k"]
                total_h = max(1, sr.get("total_hands", 1))
                for key, label in zip(order, labels):
                    count = dist.get(key, 0)
                    pct = count / total_h * 100
                    bar = "#" * int(pct)
                    lines.append(f"- {label}: {count} ({pct:.1f}%) {bar}")
                lines.append("")
            lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 5. 大亏手牌分析")
    lines.append("")

    if forensics:
        lines.append(f"- 总分析手牌: {forensics['total_hands_analyzed']}")
        lines.append(f"- 大亏牌 (>=1000): {forensics['big_loss_count']}")
        lines.append(f"- All-in 输牌: {forensics['all_in_loss_count']}")
        lines.append(f"- Raise后弃牌大亏: {forensics['raise_fold_loss_count']}")
        lines.append("")

        lines.append("### 亏损模式分布")
        lines.append("")
        for pattern, count in forensics.get("loss_patterns", {}).items():
            pct = count / max(1, forensics['big_loss_count']) * 100
            lines.append(f"- **{pattern}**: {count} 手 ({pct:.0f}%)")
        lines.append("")

        lines.append("### 最差5手牌")
        lines.append("")
        for i, hand in enumerate(forensics.get("worst_20_hands", [])[:5]):
            lines.append(f"**#{i+1}**: Hand {hand.get('hand_num', '?')}, Delta {hand.get('hand_delta', 0):+,}")
            lines.append(f"  - All-in: {hand.get('all_in')}, Raise-fold: {hand.get('raise_then_fold')}")
            lines.append(f"  - PF: {hand.get('preflop_actions')}, F: {hand.get('flop_actions')}")
            lines.append(f"  - T: {hand.get('turn_actions')}, R: {hand.get('river_actions')}")
            lines.append(f"  - Board: {hand.get('community_cards')}")
            lines.append(f"  - Pool: {hand.get('pool')}, Bots: {hand.get('table_bots')}")
            lines.append("")
    else:
        lines.append("_无大亏手牌分析数据_")
        lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("## 6. 总评")
    lines.append("")

    # Calculate aggregate swiss
    swiss_total = sum(r.get("total_delta", 0) for r in swiss_results if "error" not in r)
    grand_total = total_h2h_delta + swiss_total

    lines.append(f"- **H2H 总净胜**: {total_h2h_delta:+,} ({total_matches} matches)")
    lines.append(f"- **Swiss 总净胜**: {swiss_total:+,}")
    lines.append(f"- **综合净胜**: **{grand_total:+,}**")
    lines.append("")

    pav79_str = f"{pav79['total_delta']:+,} ({pav79['wins']}W/{pav79['losses']}L)" if pav79 else "N/A"
    pav78_str = f"{pav78['total_delta']:+,} ({pav78['wins']}W/{pav78['losses']}L)" if pav78 else "N/A"
    atlas_str = f"{atlas['total_delta']:+,} ({atlas['wins']}W/{atlas['losses']}L)" if atlas else "N/A"

    lines.append("### 关键基准")
    lines.append(f"- **vs Pav 7.9**: {pav79_str}")
    lines.append(f"- **vs Pav 7.8**: {pav78_str}")
    lines.append(f"- **vs Atlas C**: {atlas_str}")
    lines.append("")

    # Compare with 5.2.8 if data available
    lines.append("### 与 5.2.8 对比")
    lines.append("")
    lines.append("| 指标 | 5.2.8 | 5.3.0 | 变化 |")
    lines.append("|------|-------|-------|------|")
    lines.append(f"| H2H 总净胜 | +124k (estimated) | {total_h2h_delta:+,} | — |")
    lines.append(f"| vs Pav 7.9 | -20k (5.2.3) | {pav79_str} | — |")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append(f"*报告由 `scripts/evaluate_mybot_5_3_0.py` 自动生成于 {time.strftime('%Y-%m-%d %H:%M:%S')}*")

    report = "\n".join(lines)
    report_path = OUT_DIR / "COMPREHENSIVE_REPORT_530.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"  Report saved to {report_path}")
    return report


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print("=" * 70)
    print("MyBot 5.3.0 Comprehensive Validation Gate")
    print("=" * 70)
    print(f"Candidate: {CANDIDATE}")
    print(f"Output: {OUT_DIR}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Validate candidate
    ok, msg = validate_bot(CANDIDATE)
    if not ok:
        print(f"FATAL: {CANDIDATE} invalid: {msg}")
        return 1
    print(f"  [OK] {CANDIDATE}")

    # Validate key opponents
    for opp in [PAV79, PAV78, ATLAS]:
        ok, msg = validate_bot(opp)
        status = "OK" if ok else f"SKIP ({msg})"
        print(f"  [{status}] {opp}")

    os.chdir(str(ENGINE_DIR))
    total_start = time.time()

    # Step 1: H2H
    try:
        h2h_results = step1_head_to_head()
    except Exception as e:
        print(f"  Step 1 FAILED: {e}")
        import traceback
        traceback.print_exc()
        h2h_results = []

    # Step 2: Swiss
    try:
        swiss_results = step2_swiss_screening()
    except Exception as e:
        print(f"  Step 2 FAILED: {e}")
        import traceback
        traceback.print_exc()
        swiss_results = []

    # Step 3: Forensics
    try:
        forensics = step3_forensics(swiss_results)
    except Exception as e:
        print(f"  Step 3 FAILED: {e}")
        import traceback
        traceback.print_exc()
        forensics = None

    # Generate report
    try:
        report = generate_report(h2h_results, swiss_results, forensics)
    except Exception as e:
        print(f"  Report generation FAILED: {e}")
        import traceback
        traceback.print_exc()

    total_elapsed = time.time() - total_start
    print(f"\n{'='*70}")
    print(f"Complete in {total_elapsed/60:.1f} minutes")
    print(f"Output: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
