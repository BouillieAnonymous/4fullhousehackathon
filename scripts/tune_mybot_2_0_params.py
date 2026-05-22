"""Tune MyBot 2.0 CONFIG parameters with fixed CRN tests.

This script creates one temporary bot directory per trial under:

    docs/official-fullhouse-engine/bots/_tmp_mybot_2_0_trial_<id>/

The temporary bot is copied from bots/mybot_2_0/bot.py with only CONFIG
values changed. It does not modify engine/sandbox, old bots, or the canonical
mybot_2_0/bot.py.
"""

from __future__ import annotations

import argparse
import ast
import csv
import itertools
import json
import os
import random
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
SOURCE_BOT = BOTS_DIR / "mybot_2_0" / "bot.py"
TUNING_DIR = BOTS_DIR / "mybot_2_0" / "tuning"
MATCH_PATH = ENGINE_DIR / "sandbox" / "match.py"
VALIDATOR_PATH = ENGINE_DIR / "sandbox" / "validator.py"
SWISS_PATH = ROOT / "scripts" / "run_swiss_qualifier.py"
TMP_PREFIX = "_tmp_mybot_2_0_trial_"

PARAM_SPACE = {
    "temperature": [0.32, 0.38, 0.44, 0.50],
    "max_raise_prob": [0.12, 0.16, 0.20, 0.24],
    "max_bluff_prob": [0.02, 0.03, 0.04, 0.05],
    "fold_w_risk": [1.55, 1.75, 1.95],
    "fold_w_pressure": [0.95, 1.10, 1.25],
    "fold_w_stack_risk": [1.10, 1.30, 1.50],
    "call_w_risk": [-0.85, -1.05, -1.25],
    "call_w_pressure": [-0.85, -1.05, -1.25],
    "call_w_stack_risk": [-0.75, -0.95, -1.15],
    "safety_allin_buffer": [0.08, 0.10, 0.12],
    "safety_max_stack_risk_marginal": [0.24, 0.30, 0.36],
    "size_large": [0.55, 0.65, 0.75],
}

DIRECT_MATCHES = [
    {
        "name": "sixmax_3101",
        "seed": 3101,
        "opponents": ["shark", "aggressor", "mathematician", "template", "mybot_v_final"],
    },
    {
        "name": "sixmax_3102",
        "seed": 3102,
        "opponents": ["mybot_value_risk_v3", "mybot_v_final", "shark", "aggressor", "template"],
    },
]
SWISS_SEEDS = [3201, 3202, 3203]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=9001)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--keep-top", type=int, default=5)
    return parser.parse_args()


def default_python() -> str:
    if os.name == "nt":
        candidate = ENGINE_DIR / ".venv310" / "Scripts" / "python.exe"
    else:
        candidate = ENGINE_DIR / ".venv310" / "bin" / "python"
    return str(candidate if candidate.exists() else Path(sys.executable))


def main() -> None:
    args = parse_args()
    started = time.time()
    match_python = default_python()
    quick = bool(args.quick)
    direct_hands = 100 if quick else 200
    swiss_rounds = 2
    swiss_hands = 100 if quick else 200

    TUNING_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_tmp_dirs()

    source = SOURCE_BOT.read_text(encoding="utf-8")
    base_config = extract_config(source)
    trial_params = sample_param_sets(args.trials, args.seed)
    swiss_bots_base = discover_swiss_bots()

    results = []
    partial_path = TUNING_DIR / "trials.partial.jsonl"
    if partial_path.exists():
        partial_path.unlink()

    for index, params in enumerate(trial_params, start=1):
        trial_id = f"{index:04d}"
        trial_name = TMP_PREFIX + trial_id
        trial_dir = BOTS_DIR / trial_name
        trial_config = dict(base_config)
        trial_config.update(params)
        result = {
            "trial_id": trial_id,
            "trial_bot": trial_name,
            "params": params,
            "status": "started",
            "validator": {},
            "direct_matches": [],
            "swiss": [],
            "deltas": [],
            "mean_delta": 0,
            "median_delta": 0,
            "worst_delta": 0,
            "bust_count": 0,
            "negative_10000_count": 0,
            "error_count": 0,
            "bust_rate": 0,
            "score": -999999999,
            "errors": [],
        }

        try:
            create_trial_bot(source, trial_config, trial_dir)
            validator = run_validator(match_python, trial_dir)
            result["validator"] = validator
            if not validator["passed"]:
                result["status"] = "validator_failed"
                result["errors"].append({"stage": "validator", **validator})
                finalize_metrics(result)
                results.append(result)
                append_jsonl(partial_path, result)
                continue

            for spec in DIRECT_MATCHES:
                direct = run_direct_match(
                    python_exe=match_python,
                    trial_name=trial_name,
                    trial_dir=trial_dir,
                    opponents=spec["opponents"],
                    seed=spec["seed"],
                    hands=direct_hands,
                )
                result["direct_matches"].append({"name": spec["name"], **direct})
                if direct.get("ok"):
                    result["deltas"].append(int(direct["delta"]))
                    if direct.get("busted"):
                        result["bust_count"] += 1
                else:
                    result["errors"].append({"stage": spec["name"], **direct})

            swiss_bots = list(swiss_bots_base)
            if trial_name not in swiss_bots:
                swiss_bots.append(trial_name)
            for seed in SWISS_SEEDS:
                swiss = run_swiss(
                    python_exe=match_python,
                    trial_name=trial_name,
                    bot_names=swiss_bots,
                    seed=seed,
                    rounds=swiss_rounds,
                    hands=swiss_hands,
                )
                result["swiss"].append(swiss)
                if swiss.get("ok"):
                    result["deltas"].append(int(swiss["cumulative_delta"]))
                    result["bust_count"] += int(swiss.get("bust_count", 0))
                else:
                    result["errors"].append({"stage": f"swiss_{seed}", **swiss})

            result["status"] = "completed"
            finalize_metrics(result)
            results.append(result)
            append_jsonl(partial_path, result)
            print_progress(result)
        finally:
            remove_tmp_dir(trial_dir)

    assign_objective_ranks(results)
    write_outputs(results, base_config, args, quick, direct_hands, swiss_rounds, swiss_hands, started)
    if partial_path.exists():
        partial_path.unlink()
    cleanup_tmp_dirs()


def extract_config(source: str) -> dict:
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "CONFIG" for target in node.targets):
                return ast.literal_eval(node.value)
    raise RuntimeError("CONFIG assignment not found in source bot")


def replace_config(source: str, new_config: dict) -> str:
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "CONFIG" for target in node.targets):
                lines = source.splitlines()
                start = node.lineno - 1
                end = node.end_lineno
                replacement = format_config_assignment(new_config).splitlines()
                return "\n".join(lines[:start] + replacement + lines[end:]) + "\n"
    raise RuntimeError("CONFIG assignment not found in source bot")


def format_config_assignment(config: dict) -> str:
    lines = ["CONFIG = {"]
    for key, value in config.items():
        lines.append(f'    "{key}": {format_python_value(value)},')
    lines.append("}")
    return "\n".join(lines)


def format_python_value(value):
    if isinstance(value, float):
        return repr(round(value, 10))
    return repr(value)


def sample_param_sets(trials: int, seed: int) -> list[dict]:
    keys = list(PARAM_SPACE)
    total = 1
    for values in PARAM_SPACE.values():
        total *= len(values)

    rng = random.Random(seed)
    seen = set()
    out = []
    target = min(max(0, trials), total)
    while len(out) < target:
        values = tuple(rng.choice(PARAM_SPACE[key]) for key in keys)
        if values in seen:
            continue
        seen.add(values)
        out.append({key: value for key, value in zip(keys, values)})
    return out


def create_trial_bot(source: str, config: dict, trial_dir: Path) -> None:
    remove_tmp_dir(trial_dir)
    trial_dir.mkdir(parents=True, exist_ok=False)
    patched = replace_config(source, config)
    (trial_dir / "bot.py").write_text(patched, encoding="utf-8")


def run_validator(python_exe: str, trial_dir: Path) -> dict:
    cmd = [
        python_exe,
        str(VALIDATOR_PATH),
        str(trial_dir / "bot.py"),
        "--json",
    ]
    completed = run_subprocess(cmd, cwd=ENGINE_DIR, timeout=120)
    payload = parse_json_stdout(completed)
    return {
        "passed": bool(payload.get("passed")) if payload else False,
        "returncode": completed.returncode,
        "errors": payload.get("errors", []) if payload else ["validator_json_parse_failed"],
        "warnings": payload.get("warnings", []) if payload else [],
        "tests": payload.get("tests", []) if payload else [],
        "stdout_tail": completed.stdout[-1200:] if completed.returncode != 0 else "",
        "stderr_tail": completed.stderr[-1200:] if completed.stderr else "",
    }


def run_direct_match(python_exe: str, trial_name: str, trial_dir: Path, opponents: list[str], seed: int, hands: int) -> dict:
    bot_paths = [str(trial_dir / "bot.py")] + [str(BOTS_DIR / bot / "bot.py") for bot in opponents]
    cmd = [
        python_exe,
        str(MATCH_PATH),
        *bot_paths,
        "--hands",
        str(hands),
        "--seed",
        str(seed),
        "--json",
    ]
    completed = run_subprocess(cmd, cwd=ENGINE_DIR, timeout=max(120, hands * 2))
    payload = parse_json_stdout(completed)
    if completed.returncode != 0 or not payload:
        return subprocess_error(completed, "direct_match")

    deltas = payload.get("chip_delta", {})
    stacks = payload.get("final_stacks", {})
    errors = payload.get("bot_errors", {}).get(trial_name, [])
    delta = int(deltas.get(trial_name, 0))
    final_stack = int(stacks.get(trial_name, 0))
    return {
        "ok": not errors,
        "seed": seed,
        "hands": payload.get("n_hands", hands),
        "delta": delta,
        "final_stack": final_stack,
        "rank": rank_from_mapping(stacks, trial_name),
        "busted": final_stack <= 0 or delta <= -10000,
        "errors": errors,
        "all_deltas": deltas,
    }


def run_swiss(
    python_exe: str,
    trial_name: str,
    bot_names: list[str],
    seed: int,
    rounds: int,
    hands: int,
) -> dict:
    cmd = [
        python_exe,
        str(SWISS_PATH),
        "--table-size",
        "6",
        "--rounds",
        str(rounds),
        "--hands",
        str(hands),
        "--seed",
        str(seed),
        "--match-python",
        python_exe,
        "--bots",
        *bot_names,
        "--json",
    ]
    completed = run_subprocess(cmd, cwd=ROOT, timeout=max(240, rounds * hands * 4))
    payload = parse_json_stdout(completed)
    if completed.returncode != 0 or not payload:
        return subprocess_error(completed, "swiss")

    bot_summary = payload.get("bots", {}).get(trial_name)
    if not bot_summary:
        return {
            "ok": False,
            "seed": seed,
            "errors": ["trial_bot_missing_from_swiss_output"],
            "stdout_tail": completed.stdout[-1200:],
            "stderr_tail": completed.stderr[-1200:],
        }
    return {
        "ok": not bot_summary.get("errors"),
        "seed": seed,
        "rounds": rounds,
        "hands": hands,
        "cumulative_delta": int(bot_summary.get("cumulative_delta", 0)),
        "average_delta": bot_summary.get("average_delta", 0),
        "median_delta": bot_summary.get("median_delta", 0),
        "worst_match": int(bot_summary.get("worst_match", 0)),
        "bust_count": int(bot_summary.get("bust_count", 0)),
        "rank": int(bot_summary.get("final_rank", 0)),
        "bot_count": payload.get("config", {}).get("bot_count"),
        "errors": bot_summary.get("errors", []),
    }


def run_subprocess(cmd: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1"}
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            cmd,
            returncode=124,
            stdout=(exc.stdout or "") if isinstance(exc.stdout, str) else "",
            stderr=((exc.stderr or "") if isinstance(exc.stderr, str) else "") + "\nTIMEOUT",
        )


def parse_json_stdout(completed: subprocess.CompletedProcess) -> dict | None:
    text = completed.stdout.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    try:
        return json.loads(text.splitlines()[-1])
    except Exception:
        return None


def subprocess_error(completed: subprocess.CompletedProcess, stage: str) -> dict:
    return {
        "ok": False,
        "stage": stage,
        "returncode": completed.returncode,
        "errors": [stage + "_failed"],
        "stdout_tail": completed.stdout[-1200:],
        "stderr_tail": completed.stderr[-1200:],
    }


def finalize_metrics(result: dict) -> None:
    deltas = [int(value) for value in result.get("deltas", [])]
    if deltas:
        result["mean_delta"] = round(sum(deltas) / len(deltas), 2)
        result["median_delta"] = statistics.median(deltas)
        result["worst_delta"] = min(deltas)
        result["negative_10000_count"] = sum(1 for value in deltas if value <= -10000)
    else:
        result["mean_delta"] = 0
        result["median_delta"] = 0
        result["worst_delta"] = 0
        result["negative_10000_count"] = 0

    result["error_count"] = count_errors(result)
    direct_count = len(result.get("direct_matches", []))
    swiss_match_count = sum(int(row.get("rounds", 0)) for row in result.get("swiss", []) if row.get("ok"))
    exposure_count = max(1, direct_count + swiss_match_count)
    result["bust_rate"] = round(result.get("bust_count", 0) / exposure_count, 4)
    result["score"] = round(
        result["mean_delta"]
        + 0.5 * result["median_delta"]
        + 0.35 * result["worst_delta"]
        - 12000 * result["bust_rate"]
        - 20000 * result["error_count"]
        - 6000 * result["negative_10000_count"],
        2,
    )


def count_errors(result: dict) -> int:
    count = len(result.get("errors", []))
    for row in result.get("direct_matches", []):
        count += len(row.get("errors", []) or [])
    for row in result.get("swiss", []):
        count += len(row.get("errors", []) or [])
    if result.get("validator") and not result["validator"].get("passed", False):
        count += max(1, len(result["validator"].get("errors", [])))
    return count


def assign_objective_ranks(results: list[dict]) -> None:
    ordered = sorted(results, key=lambda row: (-row.get("score", -999999999), row["trial_id"]))
    for rank, row in enumerate(ordered, start=1):
        row["rank"] = rank


def rank_from_mapping(values: dict, target: str) -> int:
    ordered = sorted(values, key=lambda key: (-int(values[key]), key))
    return ordered.index(target) + 1 if target in ordered else 0


def append_jsonl(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def write_outputs(
    results: list[dict],
    base_config: dict,
    args: argparse.Namespace,
    quick: bool,
    direct_hands: int,
    swiss_rounds: int,
    swiss_hands: int,
    started: float,
) -> None:
    ordered = sorted(results, key=lambda row: (row.get("rank", 999999), row["trial_id"]))
    trials_path = TUNING_DIR / "trials.jsonl"
    with trials_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in sorted(results, key=lambda item: item["trial_id"]):
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    write_summary_csv(TUNING_DIR / "summary.csv", ordered)
    best = ordered[0] if ordered else None
    best_payload = {
        "generated_at_unix": int(time.time()),
        "trials": len(results),
        "seed": args.seed,
        "quick": quick,
        "best": best,
        "base_config_subset": {key: base_config[key] for key in PARAM_SPACE if key in base_config},
        "best_config": merge_config(base_config, best["params"]) if best else {},
    }
    (TUNING_DIR / "best_config.json").write_text(
        json.dumps(best_payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_tuning_report(
        path=TUNING_DIR / "tuning-report.md",
        ordered=ordered,
        args=args,
        quick=quick,
        direct_hands=direct_hands,
        swiss_rounds=swiss_rounds,
        swiss_hands=swiss_hands,
        elapsed=time.time() - started,
    )


def write_summary_csv(path: Path, ordered: list[dict]) -> None:
    fieldnames = [
        "rank",
        "trial_id",
        "score",
        "mean_delta",
        "median_delta",
        "worst_delta",
        "bust_count",
        "bust_rate",
        "negative_10000_count",
        "error_count",
        "status",
        *PARAM_SPACE.keys(),
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in ordered:
            out = {key: row.get(key, "") for key in fieldnames}
            out.update(row.get("params", {}))
            writer.writerow(out)


def write_tuning_report(
    path: Path,
    ordered: list[dict],
    args: argparse.Namespace,
    quick: bool,
    direct_hands: int,
    swiss_rounds: int,
    swiss_hands: int,
    elapsed: float,
) -> None:
    best = ordered[0] if ordered else None
    lines = [
        "# MyBot 2.0 Parameter Tuning Report",
        "",
        "## Run configuration",
        "",
        f"- Trials requested: `{args.trials}`",
        f"- Trials completed: `{len(ordered)}`",
        f"- Sampler seed: `{args.seed}`",
        f"- Quick mode: `{quick}`",
        f"- Direct 6-max hands: `{direct_hands}`",
        f"- Swiss seeds: `{', '.join(str(seed) for seed in SWISS_SEEDS)}`",
        f"- Swiss rounds/hands: `{swiss_rounds}` rounds x `{swiss_hands}` hands",
        f"- Keep top in report: `{args.keep_top}`",
        f"- Elapsed seconds: `{round(elapsed, 2)}`",
        "",
        "## Objective",
        "",
        "```text",
        "score = mean_delta + 0.5 * median_delta + 0.35 * worst_delta",
        "        - 12000 * bust_rate",
        "        - 20000 * error_count",
        "        - 6000 * negative_10000_count",
        "```",
        "",
        "## Best trial",
        "",
    ]
    if not best:
        lines.extend(["No completed trials.", ""])
    else:
        lines.extend(
            [
                f"- Trial: `{best['trial_id']}`",
                f"- Score: `{best['score']}`",
                f"- mean_delta: `{best['mean_delta']}`",
                f"- median_delta: `{best['median_delta']}`",
                f"- worst_delta: `{best['worst_delta']}`",
                f"- bust_count: `{best['bust_count']}`",
                f"- bust_rate: `{best['bust_rate']}`",
                f"- negative_10000_count: `{best['negative_10000_count']}`",
                f"- error_count: `{best['error_count']}`",
                "",
                "Best searched params:",
                "",
                "```json",
                json.dumps(best["params"], ensure_ascii=False, indent=2, sort_keys=True),
                "```",
                "",
            ]
        )

    top_n = max(0, min(args.keep_top, len(ordered)))
    lines.extend(
        [
            f"## Top {top_n} trials",
            "",
            "| Rank | Trial | Score | Mean | Median | Worst | Busts | -10000 count | Errors |",
            "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for row in ordered[:top_n]:
        lines.append(
            f"| {row['rank']} | {row['trial_id']} | {row['score']} | {row['mean_delta']} | "
            f"{row['median_delta']} | {row['worst_delta']} | {row['bust_count']} | "
            f"{row['negative_10000_count']} | {row['error_count']} |"
        )

    lines.extend(
        [
            "",
            "## Files",
            "",
            "- `trials.jsonl`: full trial records.",
            "- `summary.csv`: objective-sorted summary.",
            "- `best_config.json`: best config payload; this is not written back to `bot.py`.",
            "- `tuning-report.md`: this report.",
            "",
            "## Notes",
            "",
            "- The script does not modify `engine/`, `sandbox/`, old bots, or canonical `mybot_2_0/bot.py`.",
            "- Temporary trial bot directories are removed after each trial so Swiss discovery is not polluted by previous trials.",
            "- `best_config.json` is the handoff artifact for review before any later manual bot.py update.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def merge_config(base_config: dict, params: dict) -> dict:
    merged = dict(base_config)
    merged.update(params)
    return merged


def discover_swiss_bots() -> list[str]:
    names = []
    for child in BOTS_DIR.iterdir():
        if not child.is_dir():
            continue
        if child.name.startswith(TMP_PREFIX):
            continue
        if (child / "bot.py").is_file():
            names.append(child.name)
    return sorted(names)


def cleanup_tmp_dirs() -> None:
    if not BOTS_DIR.exists():
        return
    for child in BOTS_DIR.iterdir():
        if child.is_dir() and child.name.startswith(TMP_PREFIX):
            remove_tmp_dir(child)


def remove_tmp_dir(path: Path) -> None:
    resolved = path.resolve()
    bots_resolved = BOTS_DIR.resolve()
    if not str(resolved).startswith(str(bots_resolved)):
        raise RuntimeError("Refusing to remove path outside bots dir: " + str(path))
    if path.exists() and path.is_dir() and path.name.startswith(TMP_PREFIX):
        for _ in range(3):
            try:
                shutil.rmtree(path, onerror=_rmtree_onerror)
                return
            except PermissionError:
                time.sleep(0.25)
        shutil.rmtree(path, ignore_errors=True)


def _rmtree_onerror(func, path, _exc_info) -> None:
    try:
        os.chmod(path, 0o700)
        func(path)
    except Exception:
        pass


def print_progress(result: dict) -> None:
    print(
        "trial",
        result["trial_id"],
        "score",
        result["score"],
        "mean",
        result["mean_delta"],
        "worst",
        result["worst_delta"],
        "busts",
        result["bust_count"],
        "errors",
        result["error_count"],
        flush=True,
    )


if __name__ == "__main__":
    main()
