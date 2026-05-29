"""MyBot 5.3.4 Parameter Ablation Test Suite.

Systematic parameter sensitivity experiments using direct match runner
(not subprocess) for reliable env-var propagation.

Test pool: logic_balanced + logic_position + Pav 7.9 + shark + v5_candidate
Each: 3 seeds x 200 hands = 600 hands/opponent

Usage:
  cd <repo_root>
  docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/ablation_5_3_4.py
  docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/ablation_5_3_4.py --experiment E1
"""

import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_5_3_4" / "experiments" / "ablation"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match  # noqa: E402

STARTING_STACK = 10000

TEST_POOL = [
    "logic_balanced",
    "logic_position",
    "external_pav_skantbot7_9",
    "shark",
    "mybot_v5_candidate",
]

EXPERIMENTS = {
    "E1": {
        "title": "E1: strategy_adjustment Global Scale",
        "question": "5.3.1's 44k collapse: mechanism or magnitude?",
        "env_var": "ABLATION_STRATEGY_ADJUSTMENT_SCALE",
        "values": [0.0, 0.05, 0.1, 0.2, 0.5, 1.0],
        "default": 1.0,
    },
    "E2": {
        "title": "E2: balanced_risk_factor",
        "question": "How much risk penalty should balanced opponents face?",
        "env_var": "ABLATION_BALANCED_RISK_FACTOR",
        "values": [0.0, 0.3, 0.5, 0.7, 0.85],
        "default": 0.50,
    },
    "E3": {
        "title": "E3: variance_penalty_factor",
        "question": "Is variance penalty ever beneficial?",
        "env_var": "ABLATION_VARIANCE_PENALTY_FACTOR",
        "values": [0.0, 0.02, 0.04, 0.08],
        "default": 0.08,
    },
    "E4": {
        "title": "E4: barrel_exploit Global Scale",
        "question": "Are Pav-7.9-calibrated barrel params harmful in mixed pools?",
        "env_var": "ABLATION_BARREL_EXPLOIT_SCALE",
        "values": [0.0, 0.3, 0.6, 1.0],
        "default": 1.0,
    },
    "E5": {
        "title": "E5: cold_start_caution",
        "question": "Is cold-start caution pure noise in mixed pools?",
        "multi_var": True,
        "values": [
            {"ABLATION_ENABLE_COLD_START_CAUTION": "false", "ABLATION_COLD_START_CAUTION": "0"},
            {"ABLATION_ENABLE_COLD_START_CAUTION": "true", "ABLATION_COLD_START_CAUTION": "0.005"},
            {"ABLATION_ENABLE_COLD_START_CAUTION": "true", "ABLATION_COLD_START_CAUTION": "0.01"},
            {"ABLATION_ENABLE_COLD_START_CAUTION": "true", "ABLATION_COLD_START_CAUTION": "0.02"},
        ],
        "value_labels": ["OFF", "0.005", "0.01", "0.02"],
        "default": "True / 0.0134",
    },
    "E6": {
        "title": "E6: positional call_bonus",
        "question": "Right magnitude for positional counter-strategy?",
        "env_var": "ABLATION_POSITIONAL_CALL_BONUS",
        "values": [0.0, 0.02, 0.04, 0.06],
        "default": 0.06,
    },
}

H2H_SEEDS = [9001, 9002, 9003]
H2H_HANDS = 200


def _bot_path(bot_name: str) -> str:
    bot_dir = BOTS_DIR / bot_name
    if not bot_dir.exists():
        return str(bot_dir)
    if (bot_dir / "__init__.py").exists() or (bot_dir / "data").exists():
        return str(bot_dir)
    if (bot_dir / "bot.py").exists():
        return str(bot_dir / "bot.py")
    return str(bot_dir)


def run_h2h_match(opponent: str, seed: int, hands: int) -> dict:
    """Run a single H2H match. Env vars must be set in os.environ BEFORE calling."""
    cand = str(BOTS_DIR / "mybot_5_3_4_submit" / "bot.py")
    opp_path = _bot_path(opponent)

    t0 = time.time()
    try:
        result = run_match(
            f"abl_h2h_{seed}",
            {"mybot_5_3_4": cand, opponent: opp_path},
            n_hands=hands, verbose=False, seed=seed,
        )
        elapsed = time.time() - t0
        deltas = {b: int(d) for b, d in result.get("chip_delta", {}).items()}
        target_delta = deltas.get("mybot_5_3_4", 0)
        errors = result.get("bot_errors", {})
        target_errors = len(errors.get("mybot_5_3_4", []))
        return {
            "target_delta": target_delta,
            "target_errors": target_errors,
            "elapsed_s": round(elapsed, 1),
        }
    except Exception as e:
        return {"target_delta": -10000, "target_errors": 1, "elapsed_s": time.time() - t0,
                "exception": str(e)}


def set_ablation_env(env_var: str | None, value, multi_vars: dict | None = None):
    """Set ablation env vars in os.environ. Clear previous ablation vars first."""
    # Clear all previous ablation vars
    for k in list(os.environ.keys()):
        if k.startswith("ABLATION_"):
            del os.environ[k]
    # Set new ones
    if multi_vars:
        for k, v in multi_vars.items():
            os.environ[k] = str(v)
    elif env_var:
        os.environ[env_var] = str(value)


def run_experiment(exp_id: str, exp_def: dict) -> dict:
    print(f"\n{'='*70}")
    print(f"{exp_def['title']}")
    print(f"Question: {exp_def['question']}")
    print(f"Default: {exp_def['default']}")
    print(f"{'='*70}")

    results_by_value = []
    is_multi = exp_def.get("multi_var", False)
    labels = exp_def.get("value_labels", [])

    for i, val in enumerate(exp_def["values"]):
        if is_multi:
            set_ablation_env(None, None, multi_vars=val)
            label = labels[i]
        else:
            set_ablation_env(exp_def["env_var"], val)
            label = f"{val:.2f}" if isinstance(val, float) else str(val)

        print(f"\n  [{exp_id}] {label}")
        value_results = _run_value_batch()
        results_by_value.append({"value": val, "label": label, **value_results})

    # Clear ablation vars after experiment
    for k in list(os.environ.keys()):
        if k.startswith("ABLATION_"):
            del os.environ[k]

    return {"experiment": exp_id, "title": exp_def["title"], "results": results_by_value}


def _run_value_batch() -> dict:
    opponent_results = []
    total_delta = 0
    total_wins = 0
    total_losses = 0
    total_matches = 0

    for opp in TEST_POOL:
        opp_deltas = []
        for seed in H2H_SEEDS:
            r = run_h2h_match(opp, seed, H2H_HANDS)
            d = r["target_delta"]
            opp_deltas.append(d)
            total_delta += d
            total_matches += 1
            if d > 0:
                total_wins += 1
            elif d < 0:
                total_losses += 1

            status = "W" if d > 0 else "L" if d < 0 else "D"
            err = f" [E{r['target_errors']}]" if r.get("target_errors") else ""
            print(f"    vs {opp:35s} s={seed}: {d:+7d} {status} [{r['elapsed_s']:.0f}s]{err}")

        opp_total = sum(opp_deltas)
        opponent_results.append({
            "opponent": opp, "deltas": opp_deltas,
            "total": opp_total, "mean": opp_total / len(opp_deltas),
            "wins": sum(1 for d in opp_deltas if d > 0),
            "losses": sum(1 for d in opp_deltas if d < 0),
        })

    mean_delta = total_delta / max(1, total_matches)
    win_rate = total_wins / max(1, total_matches)

    print(f"    -- Total: {total_delta:+d} ({mean_delta:+.0f}/match), "
          f"{total_wins}W/{total_losses}L, WR={win_rate:.0%}")

    return {
        "opponent_results": opponent_results,
        "total_delta": total_delta, "mean_delta": mean_delta,
        "wins": total_wins, "losses": total_losses, "win_rate": win_rate,
    }


def print_summary(all_exp_results: list):
    print(f"\n{'='*70}")
    print("ABLATION SUMMARY")
    print(f"{'='*70}")

    for exp_result in all_exp_results:
        print(f"\n-- {exp_result['title']} --")
        header = f"  {'Value':>8}  {'Total':>9}  {'Mean':>7}  {'W/L':>8}  {'WR':>5}  Notes"
        print(header)
        print(f"  {'-'*62}")

        ranked = sorted(exp_result["results"], key=lambda r: r["total_delta"], reverse=True)
        best_total = ranked[0]["total_delta"] if ranked else 0

        for r in ranked:
            total = r["total_delta"]
            mean = r["mean_delta"]
            wr = r["win_rate"]
            wl = f"{r['wins']}W/{r['losses']}L"
            marker = " <-- BEST" if total == best_total else ""
            total_str = f"{total:+d}"
            mean_str = f"{mean:+.0f}"
            wl_str = f"{wl}"
            wr_str = f"{wr:.0%}"
            print(f"  {r['label']:>8s}  {total_str:>9s}  {mean_str:>7s}  {wl_str:>8s}  {wr_str:>5s}  {marker}")

        best = ranked[0]
        print(f"\n  Best ({best['label']}) per opponent:")
        for opp_r in best["opponent_results"]:
            print(f"    vs {opp_r['opponent']:35s}  {opp_r['total']:+6d}  "
                  f"({opp_r['mean']:+.0f}/m)  {opp_r['wins']}W/{opp_r['losses']}L")


def generate_report(all_exp_results: list, elapsed_total: float):
    lines = []
    lines.append("# MyBot 5.3.4 Parameter Ablation Report")
    lines.append("")
    lines.append(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**Candidate**: `mybot_5_3_4_submit` (bundled 5.3.4)")
    lines.append(f"**Test Pool**: {', '.join(f'`{b}`' for b in TEST_POOL)}")
    lines.append(f"**Config**: {len(H2H_SEEDS)} seeds x {H2H_HANDS} hands per opponent")
    lines.append(f"**Total Runtime**: {elapsed_total/60:.1f} minutes")
    lines.append("")

    for exp_result in all_exp_results:
        exp_id = exp_result["experiment"]
        exp_def = EXPERIMENTS[exp_id]
        lines.append(f"## {exp_result['title']}")
        lines.append("")
        lines.append(f"**Question**: {exp_def['question']}")
        lines.append(f"**Default**: `{exp_def['default']}`")
        lines.append("")

        lines.append("| Value | Total Delta | Mean/Match | W/L | Win Rate |")
        lines.append("|-------|------------|------------|-----|----------|")

        ranked = sorted(exp_result["results"], key=lambda r: r["total_delta"], reverse=True)
        best_total = ranked[0]["total_delta"] if ranked else 0

        for r in ranked:
            total = r["total_delta"]
            mean = r["mean_delta"]
            wr = r["win_rate"]
            wl = f"{r['wins']}/{r['losses']}"
            marker = " **<- BEST**" if total == best_total else ""
            lines.append(f"| `{r['label']}` | {total:+,} | {mean:+,.0f} | {wl} | {wr:.0%}{marker} |")

        lines.append("")

        best = ranked[0]
        lines.append(f"**Best (`{best['label']}`) per opponent:**")
        lines.append("")
        lines.append("| Opponent | Total | Mean | W/L |")
        lines.append("|----------|-------|------|-----|")
        for opp_r in best["opponent_results"]:
            lines.append(f"| `{opp_r['opponent']}` | {opp_r['total']:+,} | "
                        f"{opp_r['mean']:+,.0f} | {opp_r['wins']}/{opp_r['losses']} |")
        lines.append("")

        default_str = str(exp_def["default"])
        default_result = None
        for r in exp_result["results"]:
            rv = r.get("value")
            if rv is not None and isinstance(rv, (int, float)):
                if abs(float(rv) - float(exp_def["default"])) < 0.001:
                    default_result = r
                    break

        if default_result and best["label"] != default_str:
            improvement = best["total_delta"] - default_result["total_delta"]
            lines.append(f"**Improvement over default**: {improvement:+,} chips")
            lines.append("")

    lines.append("---")
    lines.append(f"*Report auto-generated by `scripts/ablation_5_3_4.py`*")
    return "\n".join(lines)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="MyBot 5.3.4 Parameter Ablation")
    parser.add_argument("--experiment", "-e", type=str, default=None,
                       help="Run a single experiment (E1-E6). Omit to run all.")
    args = parser.parse_args()

    print("=" * 70)
    print("MyBot 5.3.4 Parameter Ablation Test Suite")
    print("=" * 70)
    print(f"Test pool: {TEST_POOL}")
    print(f"Seeds: {H2H_SEEDS}, Hands: {H2H_HANDS}")
    print(f"Output: {OUT_DIR}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.experiment:
        if args.experiment not in EXPERIMENTS:
            print(f"Unknown experiment: {args.experiment}. Choose from {list(EXPERIMENTS)}")
            return 1
        exp_ids = [args.experiment]
    else:
        exp_ids = list(EXPERIMENTS.keys())

    total_start = time.time()
    all_results = []

    for exp_id in exp_ids:
        exp_def = EXPERIMENTS[exp_id]
        t0 = time.time()
        exp_result = run_experiment(exp_id, exp_def)
        exp_elapsed = time.time() - t0
        exp_result["elapsed_s"] = exp_elapsed
        all_results.append(exp_result)

        (OUT_DIR / f"ablation_{exp_id}.json").write_text(
            json.dumps(exp_result, indent=2, default=str), encoding="utf-8")
        print(f"\n  [{exp_id}] completed in {exp_elapsed/60:.1f} min")

    total_elapsed = time.time() - total_start

    # Ensure ablation vars are cleared
    for k in list(os.environ.keys()):
        if k.startswith("ABLATION_"):
            del os.environ[k]

    print_summary(all_results)

    aggregate_path = OUT_DIR / "ablation_aggregate.json"
    aggregate_path.write_text(json.dumps({
        "timestamp": datetime.now().isoformat(),
        "candidate": "mybot_5_3_4_submit",
        "test_pool": TEST_POOL,
        "seeds": H2H_SEEDS,
        "hands_per_match": H2H_HANDS,
        "total_elapsed_s": total_elapsed,
        "experiments": all_results,
    }, indent=2, default=str), encoding="utf-8")

    report = generate_report(all_results, total_elapsed)
    report_path = OUT_DIR / "ablation_report.md"
    report_path.write_text(report, encoding="utf-8")

    print(f"\nSaved aggregate to {aggregate_path}")
    print(f"Saved report to {report_path}")
    print(f"\n{'='*70}")
    print(f"Ablation complete in {total_elapsed/60:.1f} minutes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
