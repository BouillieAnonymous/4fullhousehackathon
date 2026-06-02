#!/usr/bin/env python3
"""Paired A/B candidate validation with floor rule.

Usage:
  python scripts/validate_candidate.py --baseline mybot_final_drawdiscipline_v1 \
      --candidate mybot_13_17_board_filter_v1 \
      --fields strong medium mix --seeds 8 --hands 400
"""

import argparse, json, os, sys, subprocess, time
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
MATCH_PATH = ENGINE_DIR / "sandbox" / "match.py"
SWISS_PATH = ROOT / "scripts" / "run_swiss_qualifier.py"
VENV_PYTHON = str(ENGINE_DIR / ".venv310" / "Scripts" / "python.exe")

# -- field definitions --------------------------------------------
FIELDS = {
    "strong": [
        "external_pav_skantbot8", "external_pav_skantbot7_9",
        "external_pav_skantbot7_13", "external_rank12_v16_ship",
        "external_rank12_competent_tag", "external_rank12_balanced_lag",
        "shark", "mathematician", "aggressor",
    ],
    "medium": [
        "logic_balanced", "logic_range", "logic_value", "logic_pot_odds",
        "logic_risk", "logic_exploit", "logic_tuning",
        "shark", "template",
    ],
    "weak": [
        "logic_bluff", "logic_random", "logic_texture", "logic_position",
        "template", "external_rank12_nit_folder", "external_rank12_calling_station",
    ],
    "mix": [
        "external_pav_skantbot8", "external_pav_skantbot7_9",
        "external_rank12_v16_ship", "external_rank12_competent_tag",
        "external_rank12_polar_3bettor", "external_rank12_squeezer",
        "logic_balanced", "logic_range", "logic_value",
        "shark", "mathematician", "template",
    ],
}


def discover_available_bots():
    """Return set of bot directory names that have bot.py."""
    available = set()
    if BOT_DIR.exists():
        for child in BOT_DIR.iterdir():
            if (child / "bot.py").is_file():
                available.add(child.name)
    return available


def validate_bot(bot_name):
    """Run sandbox validator, return (passed, errors)."""
    cmd = [VENV_PYTHON, str(ENGINE_DIR / "sandbox" / "validator.py"),
           str(BOT_DIR / bot_name / "bot.py"), "--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=str(ENGINE_DIR))
        d = json.loads(r.stdout)
        return d.get("passed", False), d.get("errors", [])
    except Exception as e:
        return False, [str(e)]


def run_h2h(bot_a, bot_b, seed, hands=400):
    """Head-to-head match, returns chip_delta for bot_a."""
    cmd = [VENV_PYTHON, str(MATCH_PATH),
           str(BOT_DIR / bot_a / "bot.py"),
           str(BOT_DIR / bot_b / "bot.py"),
           "--hands", str(hands), "--seed", str(seed), "--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max(120, hands),
                          cwd=str(ENGINE_DIR))
        d = json.loads(r.stdout)
        return d.get("chip_delta", {}).get(bot_a, 0)
    except Exception:
        return None


def run_swiss(bots, seed, hands=400, rounds=3, table_size=6):
    """Run one Swiss tournament, returns {bot: {total_delta, matches, busts, scoops}}."""
    # Filter to available bots only
    available = discover_available_bots()
    valid_bots = [b for b in bots if b in available]
    if len(valid_bots) < len(bots):
        missing = set(bots) - set(valid_bots)
        print(f"    Warning: {len(missing)} bots not available: {list(missing)[:5]}...")
    if len(valid_bots) < 5:
        print(f"    ERROR: only {len(valid_bots)} valid bots, skipping")
        return {}

    cmd = [VENV_PYTHON, str(SWISS_PATH),
           "--table-size", str(table_size),
           "--rounds", str(rounds),
           "--hands", str(hands),
           "--seed", str(seed),
           "--bots"] + valid_bots + ["--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=max(300, hands * rounds * 2), cwd=str(ROOT))
        result = json.loads(r.stdout)
        stats = {}
        for rd in result.get("rounds", []):
            for t in rd.get("tables", []):
                table_deltas = t.get("deltas", {})
                # Detect scoop: one bot dominates the table
                max_d = max(table_deltas.values()) if table_deltas else 0
                for b, delta in table_deltas.items():
                    if b not in stats:
                        stats[b] = {"total": 0, "matches": 0, "busts": 0, "scoops": 0}
                    stats[b]["total"] += delta
                    stats[b]["matches"] += 1
                    if delta == -10000:
                        stats[b]["busts"] += 1
                    if delta >= 35000:
                        stats[b]["scoops"] += 1
        return stats
    except Exception as e:
        print(f"    Swiss error: {e}")
        return {}


def main():
    parser = argparse.ArgumentParser(description="Paired A/B candidate validation")
    parser.add_argument("--baseline", required=True, help="Baseline bot name")
    parser.add_argument("--candidate", required=True, help="Candidate bot name")
    parser.add_argument("--fields", nargs="+", default=["strong", "medium", "mix"],
                       help="Field types to test")
    parser.add_argument("--seeds", type=int, default=8, help="Seeds per field")
    parser.add_argument("--hands", type=int, default=400, help="Hands per match")
    parser.add_argument("--h2h-seeds", type=int, default=3, help="H2H seeds")
    parser.add_argument("--floor", type=int, default=-500,
                       help="Floor: candidate avg must be > baseline + floor")
    args = parser.parse_args()

    available = discover_available_bots()
    baseline = args.baseline
    candidate = args.candidate

    print(f"?======================================================?")
    print(f"?  Candidate Validation: {candidate} vs {baseline}")
    print(f"?======================================================?")
    print()

    # -- Step 0: Compile check --
    print("-- Step 0: Compile --")
    for bot in [baseline, candidate]:
        cmd = [VENV_PYTHON, "-m", "py_compile", str(BOT_DIR / bot / "bot.py")]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        ok = r.returncode == 0
        print(f"  {bot}: {'OK' if ok else 'FAIL'}")
        if not ok:
            print(f"    {r.stderr[:200]}")
            sys.exit(1)

    # -- Step 1: Validator --
    print("\n-- Step 1: Validator --")
    for bot in [baseline, candidate]:
        passed, errors = validate_bot(bot)
        print(f"  {bot}: {'PASS' if passed else 'FAIL'} ({len(errors)} errors)")
        if not passed:
            sys.exit(1)

    # -- Step 2: H2H --
    print(f"\n-- Step 2: H2H ({args.h2h_seeds} seeds) --")
    h2h_deltas = []
    for s in range(2201, 2201 + args.h2h_seeds):
        d = run_h2h(candidate, baseline, s, args.hands)
        if d is not None:
            h2h_deltas.append(d)
            print(f"  seed {s}: {d:+,}")
    h2h_avg = sum(h2h_deltas) / len(h2h_deltas) if h2h_deltas else 0
    h2h_wins = sum(1 for d in h2h_deltas if d > 0)
    print(f"  H2H: avg={h2h_avg:+,.0f}  wins={h2h_wins}/{len(h2h_deltas)}")

    # -- Step 3: Field tests --
    print(f"\n-- Step 3: Field Swiss ({len(args.fields)} fields ? {args.seeds} seeds) --")
    field_results = {}
    all_passed = True

    for field_name in args.fields:
        if field_name not in FIELDS:
            print(f"  Unknown field: {field_name}, skipping")
            continue

        field_opponents = [b for b in FIELDS[field_name] if b in available]
        if len(field_opponents) < 4:
            print(f"  {field_name}: insufficient opponents ({len(field_opponents)}), skipping")
            continue

        deltas = []
        busts_c = 0; busts_b = 0
        scoops_c = 0; scoops_b = 0
        n_matches_c = 0; n_matches_b = 0
        for s in range(2201, 2201 + args.seeds):
            bots = list(dict.fromkeys([candidate, baseline] + field_opponents))  # dedup
            result = run_swiss(bots, s, args.hands)
            if not result or candidate not in result or baseline not in result:
                continue
            d = result[candidate]["total"] - result[baseline]["total"]
            deltas.append(d)
            busts_c += result[candidate]["busts"]
            busts_b += result[baseline]["busts"]
            scoops_c += result[candidate]["scoops"]
            scoops_b += result[baseline]["scoops"]
            n_matches_c = result[candidate]["matches"]
            n_matches_b = result[baseline]["matches"]

        if deltas:
            avg_d = sum(deltas) / len(deltas)
            total_matches = sum(1 for _ in deltas) * (3 if 'rounds' not in locals() else 3)  # 3 rounds
            br_c = 100 * busts_c / max(1, n_matches_c)
            br_b = 100 * busts_b / max(1, n_matches_b)
            sc_c = 100 * scoops_c / max(1, n_matches_c)
            sc_b = 100 * scoops_b / max(1, n_matches_b)
            passed_floor = avg_d > args.floor
            if not passed_floor:
                all_passed = False

            status = "[PASS]" if passed_floor else "[FAIL] FLOOR"
            print(f"  {field_name:<10}: D={avg_d:>+8,.1f}  "
                  f"bust(c={br_c:.0f}% b={br_b:.0f}%)  "
                  f"scoop(c={sc_c:.0f}% b={sc_b:.0f}%)  "
                  f"{status}")
            field_results[field_name] = {
                "avg_delta": avg_d, "bust_c": br_c, "bust_b": br_b,
                "scoop_c": sc_c, "scoop_b": sc_b,
                "passed": passed_floor, "matches": len(deltas),
            }

    # -- Step 4: Verdict --
    print(f"\n-- Verdict --")
    if not field_results:
        print("  INCONCLUSIVE: no field results")
        return

    avg_across = sum(r["avg_delta"] for r in field_results.values()) / len(field_results)
    floors_passed = sum(1 for r in field_results.values() if r["passed"])
    total_floors = len(field_results)

    print(f"  H2H vs baseline: {h2h_avg:+,.0f} ({h2h_wins}/{len(h2h_deltas)} wins)")
    print(f"  Avg D across fields: {avg_across:+,.0f}")
    print(f"  Floors passed: {floors_passed}/{total_floors}")

    if all_passed and h2h_avg > 0 and avg_across > 0:
        print(f"\n  [PASS] PROMOTE: {candidate} beats {baseline}")
    elif avg_across > 0 and floors_passed >= total_floors * 0.5:
        print(f"\n  ~ WEAK PROMOTE: {candidate} ahead but check field details")
    else:
        print(f"\n  [FAIL] REJECT: {candidate} does not beat {baseline}")

    # -- JSON output --
    print(f"\n-- JSON --")
    print(json.dumps({
        "baseline": baseline, "candidate": candidate,
        "h2h_avg": h2h_avg, "h2h_wins": h2h_wins, "h2h_matches": len(h2h_deltas),
        "fields": {k: {"avg_delta": v["avg_delta"], "passed": v["passed"]}
                   for k, v in field_results.items()},
        "avg_across_fields": avg_across,
        "verdict": "PROMOTE" if all_passed else ("WEAK" if avg_across > 0 else "REJECT"),
    }, indent=2))


if __name__ == "__main__":
    main()
