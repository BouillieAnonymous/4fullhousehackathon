"""Postflop parameter calibration via TexasSolver.

Runs 13 representative board scenarios, extracts GTO strategy frequencies,
and outputs calibrated parameters for gto_postflop.py.

Usage:
  .venv310/Scripts/python.exe solver_external/calibrate_postflop.py
  (takes ~35 minutes, writes solver_external/calibrated_params.json)

Architecture: solver results are INDEPENDENT of preflop charts.
Changing preflop charts later does not invalidate these calibrations.
"""

import json, os, subprocess, time, sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
SOLVER_DIR = ROOT / "solver_external" / "TexasSolver-v0.2.0-Windows"
SOLVER_EXE = SOLVER_DIR / "console_solver.exe"
OUT_DIR = SOLVER_DIR / "calibration_runs"
PARAMS_OUT = ROOT / "solver_external" / "calibrated_params.json"

# ── 13 representative scenarios ──
# Format: (label, board, wetness_category)
SCENARIOS = [
    # Dry flops (3)
    ("dry_K72r",    "Kd,7h,2s", "dry"),
    ("dry_Q53r",    "Qd,5h,3s", "dry"),
    ("dry_J84r",    "Jd,8h,4s", "dry"),
    # Medium flops (3)
    ("med_T84r",    "Td,8h,4s", "medium"),
    ("med_963r",    "9d,6h,3s", "medium"),
    ("med_Q75r",    "Qd,7h,5s", "medium"),
    # Wet flops (3)
    ("wet_JT9ss",   "Jd,Td,9s", "wet"),
    ("wet_QJ8ss",   "Qd,Jd,8s", "wet"),
    ("wet_T98ss",   "Td,9d,8s", "wet"),
    # Paired flops (2)
    ("paired_QQ5r", "Qd,Qh,5s", "paired"),
    ("paired_T44r", "Td,4h,4s", "paired"),
    # Monotone flops (2)
    ("mono_As8s3s", "As,8s,3s", "monotone"),
    ("mono_KsJs2s", "Ks,Js,2s", "monotone"),
]

# BTN opening range (~25% of hands, frequency-weighted)
IP_RANGE = (
    "AA:1.0,KK:1.0,QQ:1.0,JJ:1.0,TT:1.0,99:0.8,88:0.5,77:0.3,66:0.2,55:0.15,"
    "AKs:1.0,AQs:1.0,AJs:1.0,ATs:0.8,A9s:0.4,A8s:0.2,A5s:0.6,A4s:0.3,"
    "KQs:1.0,KJs:0.8,KTs:0.6,QJs:0.7,QTs:0.4,JTs:0.7,T9s:0.4,98s:0.3,87s:0.2,"
    "AKo:1.0,AQo:0.9,AJo:0.6,ATo:0.3,KQo:0.8,KJo:0.5,QJo:0.2"
)

# BB defense range — keep it tight for solver speed
OOP_RANGE = (
    "AA:0.6,KK:0.4,QQ:1.0,JJ:0.8,TT:0.6,99:0.4,88:0.3,77:0.2,"
    "AKs:1.0,AQs:0.8,AJs:0.6,ATs:0.4,A9s:0.2,A5s:0.4,"
    "KQs:0.8,KJs:0.6,KTs:0.4,QJs:0.5,JTs:0.5,T9s:0.3,98s:0.2,"
    "AKo:0.8,AQo:0.5,AJo:0.3,KQo:0.5"
)

# Solver config template
CONFIG_TEMPLATE = """set_pot 100
set_effective_stack 1000
set_board {board}
set_range_oop {oop_range}
set_range_ip {ip_range}
set_bet_sizes oop,flop,bet,50,75
set_bet_sizes oop,flop,allin
set_bet_sizes ip,flop,bet,50,75
set_bet_sizes ip,flop,raise,60
set_bet_sizes ip,flop,allin
set_bet_sizes oop,turn,bet,50,75
set_bet_sizes oop,turn,allin
set_bet_sizes ip,turn,bet,50,75
set_bet_sizes ip,turn,raise,60
set_bet_sizes ip,turn,allin
set_bet_sizes oop,river,bet,50,75,150
set_bet_sizes oop,river,allin
set_bet_sizes ip,river,bet,50,75,150
set_bet_sizes ip,river,raise,60
set_bet_sizes ip,river,allin
set_allin_threshold 0.67
set_raise_limit 3
build_tree
set_thread_num 8
set_accuracy 0.5
set_max_iteration 200
set_print_interval 20
set_use_isomorphism 1
start_solve
set_dump_rounds 2
dump_result output_result.json
"""


def run_scenario(label, board):
    """Run one solver scenario via shell pipe (Windows-compatible)."""
    config = CONFIG_TEMPLATE.format(board=board, oop_range=OOP_RANGE, ip_range=IP_RANGE)
    config_path = OUT_DIR / f"{label}.txt"
    config_path.write_text(config)

    t0 = time.time()
    try:
        # Windows: use shell pipe instead of subprocess input=
        with open(config_path) as f:
            proc = subprocess.run(
                [str(SOLVER_EXE)],
                stdin=f,
                capture_output=True, text=True,
                timeout=300,
                cwd=str(SOLVER_DIR),
            )
        elapsed = time.time() - t0

        # Move output to labeled file
        result_json = SOLVER_DIR / "output_result.json"
        if result_json.exists():
            dest = OUT_DIR / f"{label}_result.json"
            if dest.exists():
                dest.unlink()
            result_json.rename(dest)
            return label, elapsed, True
        else:
            return label, elapsed, False

    except subprocess.TimeoutExpired:
        return label, time.time() - t0, False
    except Exception as e:
        print(f"ERR: {e}")
        return label, time.time() - t0, False


def extract_params(label, board, wetness_cat):
    """Extract calibrated parameters from solver output."""
    result_path = OUT_DIR / f"{label}_result.json"
    if not result_path.exists():
        return None

    try:
        with open(result_path) as f:
            data = json.load(f)
    except Exception:
        return None

    strat = data.get("strategy", {})
    inner = strat.get("strategy", {})
    actions = strat.get("actions", [])

    if not inner or not actions:
        return None

    # ── Extract OOP flop strategy ──
    agg = [0.0] * len(actions)
    total = 0.0
    for probs in inner.values():
        for i, p in enumerate(probs):
            agg[i] += p
        total += sum(probs)
    if total == 0:
        return None

    check_pct = agg[0] / total * 100
    bet_pct = sum(agg[1:]) / total * 100

    # Find the dominant bet size
    bet_sizes = []
    for i, a in enumerate(actions):
        if "BET" in a and agg[i] > 0:
            size = float(a.replace("BET ", ""))
            bet_sizes.append((size, agg[i] / total * 100))
    avg_bet = sum(s * f for s, f in bet_sizes) / max(1, sum(f for _, f in bet_sizes))

    # ── Extract IP response after OOP check ──
    ip_bet_pct = 0.0
    check_node = data.get("childrens", {}).get("CHECK", {})
    if check_node:
        ip_strat = check_node.get("strategy", {}).get("strategy", {})
        ip_actions = check_node.get("strategy", {}).get("actions", [])
        if ip_strat and ip_actions:
            ip_agg = [0.0] * len(ip_actions)
            ip_total = 0.0
            for probs in ip_strat.values():
                for i, p in enumerate(probs):
                    ip_agg[i] += p
                ip_total += sum(probs)
            if ip_total > 0:
                ip_check = ip_agg[0] / ip_total * 100 if "CHECK" in ip_actions[0] else 0
                ip_bet_pct = 100 - ip_check

    # ── Extract OOP call% when facing IP 50% bet ──
    call_pct_50 = 0.0
    fold_pct_50 = 0.0
    if check_node:
        bet50_node = check_node.get("childrens", {}).get("BET 50.000000", {})
        if not bet50_node:
            bet50_node = check_node.get("childrens", {}).get("BET 75.000000", {})
        if bet50_node:
            resp_strat = bet50_node.get("strategy", {}).get("strategy", {})
            resp_actions = bet50_node.get("strategy", {}).get("actions", [])
            if resp_strat and resp_actions:
                resp_agg = [0.0] * len(resp_actions)
                resp_total = 0.0
                for probs in resp_strat.values():
                    for i, p in enumerate(probs):
                        resp_agg[i] += p
                    resp_total += sum(probs)
                if resp_total > 0:
                    for i, a in enumerate(resp_actions):
                        if "CALL" in a:
                            call_pct_50 = resp_agg[i] / resp_total * 100
                        elif "FOLD" in a:
                            fold_pct_50 = resp_agg[i] / resp_total * 100

    # Compute implied call_margin from per-hand solver strategy
    implied_margin = compute_call_margin_from_result(result_path, board)

    return {
        "label": label,
        "wetness_cat": wetness_cat,
        "board": board,
        "oop_check_pct": round(check_pct, 1),
        "oop_bet_pct": round(bet_pct, 1),
        "oop_avg_bet_pot_pct": round(avg_bet, 1),
        "ip_bet_after_check_pct": round(ip_bet_pct, 1),
        "oop_call_vs_50pct_bet": round(call_pct_50, 1),
        "oop_fold_vs_50pct_bet": round(fold_pct_50, 1),
        "implied_call_margin": implied_margin,  # solver-implied equity threshold
    }


def compute_call_margin_from_result(result_path, board_str):
    """Reverse-engineer call_margin from solver per-hand strategy.

    The solver tells us which hands call/fold vs a bet. We compute the
    equity of each hand vs IP's betting range on this board, then find
    the equity threshold where call% matches the solver frequency.

    Returns: implied_call_margin (float), or None if computation fails.
    """
    try:
        import eval7
    except ImportError:
        return None

    with open(result_path) as f:
        data = json.load(f)

    # Parse board
    board_cards = [eval7.Card(c.strip()) for c in board_str.split(",")]

    # Navigate to "OOP facing IP 50% bet" node
    check_node = data.get("childrens", {}).get("CHECK", {})
    if not check_node:
        return None
    bet_node = check_node.get("childrens", {}).get("BET 50.000000", {})
    if not bet_node:
        return None

    strategy = bet_node.get("strategy", {}).get("strategy", {})
    actions = bet_node.get("strategy", {}).get("actions", [])
    if not strategy or not actions:
        return None

    # Build deck excluding board
    RANKS = "23456789TJQKA"
    SUITS = "shdc"
    full_deck = [eval7.Card(r + s) for r in RANKS for s in SUITS]
    deck = [c for c in full_deck if c not in board_cards]

    # For each hand combo, determine if solver says CALL or FOLD
    call_hands = []
    fold_hands = []
    call_idx = next((i for i, a in enumerate(actions) if "CALL" in a), 0)
    fold_idx = next((i for i, a in enumerate(actions) if "FOLD" in a), 1)

    for hand_str, probs in strategy.items():
        if len(hand_str) != 4:
            continue
        try:
            c1 = eval7.Card(hand_str[:2])
            c2 = eval7.Card(hand_str[2:])
        except Exception:
            continue
        if c1 in board_cards or c2 in board_cards:
            continue
        call_prob = probs[call_idx] if call_idx < len(probs) else 0
        fold_prob = probs[fold_idx] if fold_idx < len(probs) else 0
        if call_prob > 0.5:
            call_hands.append((c1, c2))
        elif fold_prob > 0.5:
            fold_hands.append((c1, c2))

    if not call_hands or not fold_hands:
        return None

    # Compute equity of each hand vs random opponent on this board
    # This is a rough estimate; ideally we'd equity vs IP's betting range
    call_equities = []
    for h1, h2 in call_hands:
        hero = [h1, h2]
        # Monte Carlo vs random opponent hand + random runout
        wins = 0
        n = 50  # quick estimate
        available = [c for c in deck if c not in hero]
        for _ in range(n):
            # Random opponent hand
            idx = hash(str(hero) + str(_)) % len(available)
            opp = [available[idx], available[(idx + 1) % len(available)]]
            # Complete board
            used = set(board_cards + hero + opp)
            remaining = [c for c in deck if c not in used]
            runout = remaining[:5 - len(board_cards)] if len(board_cards) < 5 else []
            hero_score = eval7.evaluate(hero + board_cards + runout)
            opp_score = eval7.evaluate(opp + board_cards + runout)
            if hero_score > opp_score:
                wins += 1
            elif hero_score == opp_score:
                wins += 0.5
        call_equities.append(wins / n)

    fold_equities = []
    for h1, h2 in fold_hands:
        hero = [h1, h2]
        wins = 0
        n = 50
        available = [c for c in deck if c not in hero]
        for i in range(n):
            idx = hash(str(hero) + str(i)) % len(available)
            opp = [available[idx], available[(idx + 1) % len(available)]]
            used = set(board_cards + hero + opp)
            remaining = [c for c in deck if c not in used]
            runout = remaining[:5 - len(board_cards)] if len(board_cards) < 5 else []
            hero_score = eval7.evaluate(hero + board_cards + runout)
            opp_score = eval7.evaluate(opp + board_cards + runout)
            if hero_score > opp_score:
                wins += 1
            elif hero_score == opp_score:
                wins += 0.5
        fold_equities.append(wins / n)

    if not call_equities or not fold_equities:
        return None

    # The call_margin is the gap between call/fold equity threshold
    # GTO divides hands at a specific equity level
    avg_call_eq = sum(call_equities) / len(call_equities)
    avg_fold_eq = sum(fold_equities) / len(fold_equities)

    # The threshold is roughly (min_call_eq + max_fold_eq) / 2
    min_call = min(call_equities)
    max_fold = max(fold_equities)
    threshold = (min_call + max_fold) / 2

    # pot_odds for half-pot bet: bet/(pot+bet+bet) = 50/(100+50+50) = 0.25
    pot_odds = 0.25
    # call_margin = how much extra equity beyond pot_odds is needed
    call_margin = threshold - pot_odds

    return round(call_margin, 3)


def aggregate_by_wetness(params_list):
    """Average parameters by wetness category."""
    cats = {}
    for p in params_list:
        if p is None:
            continue
        cat = p["wetness_cat"]
        if cat not in cats:
            cats[cat] = {k: [] for k in p if k not in ("label", "wetness_cat", "board")}
        for k in cats[cat]:
            cats[cat][k].append(p[k])

    result = {}
    for cat, vals in cats.items():
        result[cat] = {}
        for k, vs in vals.items():
            result[cat][k] = round(sum(vs) / len(vs), 1)
    return result


def main():
    print("=" * 60)
    print("Postflop Parameter Calibration via TexasSolver")
    print(f"Scenarios: {len(SCENARIOS)}, Est. time: ~{len(SCENARIOS) * 2.5} min")
    print("=" * 60)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    total_start = time.time()
    results = []

    for i, (label, board, wetness_cat) in enumerate(SCENARIOS):
        print(f"\n[{i+1}/{len(SCENARIOS)}] {label} ({wetness_cat})...", end=" ", flush=True)
        _, elapsed, ok = run_scenario(label, board)
        if ok:
            params = extract_params(label, board, wetness_cat)
            if params:
                results.append(params)
                print(f"OK ({elapsed:.0f}s) check={params['oop_check_pct']:.0f}% bet={params['oop_bet_pct']:.0f}%")
            else:
                print(f"PARSE FAIL ({elapsed:.0f}s)")
        else:
            print(f"FAIL ({elapsed:.0f}s)")

    total_elapsed = time.time() - total_start

    if not results:
        print("\nNo results to aggregate. Check solver output.")
        return 1

    # Aggregate
    by_wetness = aggregate_by_wetness(results)

    # Generate calibrated config snippet
    print("\n" + "=" * 60)
    print("CALIBRATED PARAMETERS")
    print("=" * 60)

    output = {
        "generated": datetime.now().isoformat(),
        "scenarios_run": len(SCENARIOS),
        "scenarios_successful": len(results),
        "total_elapsed_minutes": round(total_elapsed / 60, 1),
        "per_scenario": results,
        "aggregated_by_wetness": by_wetness,
    }

    for cat, params in by_wetness.items():
        print(f"\n--- {cat} boards ---")
        for k, v in params.items():
            print(f"  {k}: {v}")

    # Print code snippet
    print("\n" + "=" * 60)
    print("SUGGESTED gto_postflop.py PARAMETERS")
    print("=" * 60)
    print("""
# Solver-calibrated board-dependent parameters
# Generated {date}
CBET_FREQ = {{
    "dry": {dry_bet},      # was: 54 (fixed)
    "medium": {med_bet},
    "wet": {wet_bet},
    "paired": {paired_bet},
    "monotone": {mono_bet},
}}
CALL_MARGIN = {{
    "dry": {dry_call},     # was: 0.035 (fixed)
    "medium": {med_call},
    "wet": {wet_call},
}}
IP_BET_AFTER_CHECK = {{
    "dry": {dry_ip},       # new: IP aggression bonus
    "medium": {med_ip},
    "wet": {wet_ip},
}}
""".format(
        date=datetime.now().strftime("%Y-%m-%d"),
        dry_bet=by_wetness.get("dry", {}).get("oop_bet_pct", 54),
        med_bet=by_wetness.get("medium", {}).get("oop_bet_pct", 54),
        wet_bet=by_wetness.get("wet", {}).get("oop_bet_pct", 54),
        paired_bet=by_wetness.get("paired", {}).get("oop_bet_pct", 54),
        mono_bet=by_wetness.get("monotone", {}).get("oop_bet_pct", 54),
        dry_call=by_wetness.get("dry", {}).get("oop_call_vs_50pct_bet", 50),
        med_call=by_wetness.get("medium", {}).get("oop_call_vs_50pct_bet", 50),
        wet_call=by_wetness.get("wet", {}).get("oop_call_vs_50pct_bet", 50),
        dry_ip=by_wetness.get("dry", {}).get("ip_bet_after_check_pct", 80),
        med_ip=by_wetness.get("medium", {}).get("ip_bet_after_check_pct", 80),
        wet_ip=by_wetness.get("wet", {}).get("ip_bet_after_check_pct", 80),
    ))

    # Save
    PARAMS_OUT.write_text(json.dumps(output, indent=2))
    print(f"\nFull results saved to {PARAMS_OUT}")
    print(f"Individual scenarios in {OUT_DIR}/")
    print(f"Total time: {total_elapsed/60:.1f} min")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
