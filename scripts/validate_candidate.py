#!/usr/bin/env python3
"""Dual-baseline candidate validation: incremental + absolute.

Usage:
  python scripts/validate_candidate.py \
      --candidate mybot_13_25_fold_to_raise_v1 \
      --parent mybot_13_24_gated_lucas_v1 \
      --v1 mybot_final_drawdiscipline_v1 \
      --fields strong medium mix --seeds 8 --hands 400

Runs TWO comparisons:
  1. Incremental: candidate vs parent (Lucas-style A/B)
  2. Absolute: candidate vs v1 (our-style multi-field)

Combined verdict requires both incremental improvement AND absolute floor pass.
"""

import argparse, json, os, sys, subprocess
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
MATCH_PATH = ENGINE_DIR / "sandbox" / "match.py"
SWISS_PATH = ROOT / "scripts" / "run_swiss_qualifier.py"
VENV_PYTHON = str(ENGINE_DIR / ".venv310" / "Scripts" / "python.exe")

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
    available = set()
    if BOT_DIR.exists():
        for child in BOT_DIR.iterdir():
            if (child / "bot.py").is_file():
                available.add(child.name)
    return available


def validate_bot(bot_name):
    cmd = [VENV_PYTHON, str(ENGINE_DIR / "sandbox" / "validator.py"),
           str(BOT_DIR / bot_name / "bot.py"), "--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=str(ENGINE_DIR))
        d = json.loads(r.stdout)
        return d.get("passed", False), d.get("errors", [])
    except Exception as e:
        return False, [str(e)]


def run_h2h(bot_a, bot_b, seed, hands=400):
    cmd = [VENV_PYTHON, str(MATCH_PATH),
           str(BOT_DIR / bot_a / "bot.py"),
           str(BOT_DIR / bot_b / "bot.py"),
           "--hands", str(hands), "--seed", str(seed), "--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=max(120, hands), cwd=str(ENGINE_DIR))
        d = json.loads(r.stdout)
        return d.get("chip_delta", {}).get(bot_a, 0)
    except Exception:
        return None


def run_swiss(bots, seed, hands=400, rounds=3, table_size=6):
    available = discover_available_bots()
    valid_bots = [b for b in bots if b in available]
    if len(valid_bots) < 5:
        return {}
    cmd = [VENV_PYTHON, str(SWISS_PATH),
           "--table-size", str(table_size), "--rounds", str(rounds),
           "--hands", str(hands), "--seed", str(seed),
           "--bots"] + valid_bots + ["--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=max(300, hands * rounds * 2), cwd=str(ROOT))
        result = json.loads(r.stdout)
        stats = {}
        for rd in result.get("rounds", []):
            for t in rd.get("tables", []):
                table_deltas = t.get("deltas", {})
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


def compare_pair(candidate, baseline, fields, seeds, hands, h2h_seeds):
    """Run one comparison: candidate vs baseline across fields. Returns dict."""
    available = discover_available_bots()

    # H2H
    h2h_deltas = []
    for s in range(2201, 2201 + h2h_seeds):
        d = run_h2h(candidate, baseline, s, hands)
        if d is not None:
            h2h_deltas.append(d)
    h2h_avg = sum(h2h_deltas) / len(h2h_deltas) if h2h_deltas else 0
    h2h_wins = sum(1 for d in h2h_deltas if d > 0)

    # Field Swiss
    field_results = {}
    all_passed = True
    for field_name in fields:
        if field_name not in FIELDS:
            continue
        field_opponents = [b for b in FIELDS[field_name] if b in available]
        if len(field_opponents) < 4:
            continue

        deltas = []
        busts_c = 0; busts_b = 0
        scoops_c = 0; scoops_b = 0
        n_matches_c = 0; n_matches_b = 0

        for s in range(2201, 2201 + seeds):
            bots = list(dict.fromkeys([candidate, baseline] + field_opponents))
            result = run_swiss(bots, s, hands)
            if not result or candidate not in result or baseline not in result:
                continue
            d = result[candidate]["total"] - result[baseline]["total"]
            deltas.append(d)
            busts_c += result[candidate]["busts"]
            busts_b += result[baseline]["busts"]
            scoops_c += result[candidate]["scoops"]
            scoops_b += result[baseline]["scoops"]
            n_matches_c += result[candidate]["matches"]
            n_matches_b += result[baseline]["matches"]

        if deltas:
            avg_d = sum(deltas) / len(deltas)
            br_c = 100 * busts_c / max(1, n_matches_c)
            br_b = 100 * busts_b / max(1, n_matches_b)
            sc_c = 100 * scoops_c / max(1, n_matches_c)
            sc_b = 100 * scoops_b / max(1, n_matches_b)
            passed = avg_d > -500
            if not passed:
                all_passed = False
            field_results[field_name] = {
                "avg_delta": avg_d, "bust_c": br_c, "bust_b": br_b,
                "scoop_c": sc_c, "scoop_b": sc_b,
                "passed": passed, "matches": len(deltas),
            }

    avg_across = sum(r["avg_delta"] for r in field_results.values()) / max(1, len(field_results))
    floors_passed = sum(1 for r in field_results.values() if r["passed"])

    verdict = "PROMOTE" if (all_passed and h2h_avg > -300 and avg_across > 0) else \
              "WEAK" if avg_across > 0 else "REJECT"

    return {
        "h2h_avg": h2h_avg, "h2h_wins": h2h_wins, "h2h_matches": len(h2h_deltas),
        "fields": field_results,
        "avg_across_fields": avg_across,
        "floors_passed": f"{floors_passed}/{len(field_results)}",
        "verdict": verdict,
    }


def main():
    parser = argparse.ArgumentParser(description="Dual-baseline candidate validation")
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--parent", help="Immediate predecessor (incremental baseline)")
    parser.add_argument("--v1", default="mybot_final_drawdiscipline_v1",
                       help="v1 absolute baseline")
    parser.add_argument("--fields", nargs="+", default=["strong", "medium", "mix"])
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--hands", type=int, default=400)
    parser.add_argument("--h2h-seeds", type=int, default=3)
    args = parser.parse_args()

    candidate = args.candidate
    print(f"=" * 60)
    print(f"  Validation: {candidate}")
    print(f"=" * 60)

    # Step 0: Compile
    for bot in [args.v1, candidate] + ([args.parent] if args.parent else []):
        cmd = [VENV_PYTHON, "-m", "py_compile", str(BOT_DIR / bot / "bot.py")]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))
        if r.returncode != 0:
            print(f"COMPILE FAIL: {bot}")
            sys.exit(1)
    print(f"  compile: OK")

    # Step 1: Validator
    for bot in [args.v1, candidate] + ([args.parent] if args.parent else []):
        passed, _ = validate_bot(bot)
        if not passed:
            print(f"VALIDATOR FAIL: {bot}")
            sys.exit(1)
    print(f"  validator: ALL PASS")
    print()

    results = {}

    # Chain 1: Incremental (candidate vs parent)
    if args.parent:
        print(f"-- Chain 1: Incremental ({candidate[-8:]} vs {args.parent[-8:]}) --")
        inc = compare_pair(candidate, args.parent, args.fields, args.seeds, args.hands, args.h2h_seeds)
        results["incremental"] = inc
        _print_result(inc)
        print()

    # Chain 2: Absolute (candidate vs v1)
    print(f"-- Chain 2: Absolute ({candidate[-8:]} vs {args.v1[-8:]}) --")
    abs_result = compare_pair(candidate, args.v1, args.fields, args.seeds, args.hands, args.h2h_seeds)
    results["absolute"] = abs_result
    _print_result(abs_result)
    print()

    # Combined verdict
    print("=" * 60)
    print("  COMBINED VERDICT")
    print("=" * 60)

    inc_pass = results.get("incremental", {}).get("verdict") in ("PROMOTE", "WEAK")
    abs_pass = results["absolute"]["verdict"] in ("PROMOTE", "WEAK")

    if inc_pass and abs_pass and results["absolute"]["verdict"] == "PROMOTE":
        print("  [APPROVED] PROMOTE — passes both incremental and absolute")
    elif abs_pass and not inc_pass:
        print("  [CAUTION] Absolute OK but no incremental improvement over parent")
    elif inc_pass and not abs_pass:
        print("  [CAUTION] Incremental improvement but absolute fails")
    else:
        print("  [REJECTED] Fails both chains")

    # Summary table
    print()
    print(f"  {'Chain':<15} {'H2H':>8} {'Fields D':>10} {'Bust(c/b)':>12} {'Scoop':>6} {'Verdict':>10}")
    print(f"  {'-'*65}")
    for chain_name, r in results.items():
        label = f"{chain_name} ({candidate[-8:]} vs {'parent' if chain_name=='incremental' else 'v1'})"
        fields_str = ", ".join(f"{k}:{v['avg_delta']:+.0f}" for k, v in r["fields"].items())
        bust_str = f"{list(r['fields'].values())[0]['bust_c']:.0f}/{list(r['fields'].values())[0]['bust_b']:.0f}%" if r["fields"] else "?"
        scoop_str = f"{list(r['fields'].values())[0]['scoop_c']:.0f}%" if r["fields"] else "?"
        print(f"  {chain_name:<15} {r['h2h_avg']:>+8,.0f} {r['avg_across_fields']:>+10,.0f} {bust_str:>12} {scoop_str:>6} {r['verdict']:>10}")


def _print_result(r):
    print(f"  H2H: avg={r['h2h_avg']:+,.0f} ({r['h2h_wins']}/{r['h2h_matches']} wins)")
    for fn, fd in r["fields"].items():
        status = "PASS" if fd["passed"] else "FAIL"
        print(f"  {fn:<10}: D={fd['avg_delta']:>+8,.1f}  "
              f"bust(c={fd['bust_c']:.0f}% b={fd['bust_b']:.0f}%)  "
              f"scoop(c={fd['scoop_c']:.0f}% b={fd['scoop_b']:.0f}%)  [{status}]")
    print(f"  Avg D: {r['avg_across_fields']:+,.0f}  "
          f"Floors: {r['floors_passed']}  Verdict: {r['verdict']}")


if __name__ == "__main__":
    main()
