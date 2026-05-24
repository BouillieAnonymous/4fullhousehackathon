#!/usr/bin/env python
"""Autonomous tuning campaign runner for MyBot 2.2.

The campaign creates temporary bot directories for candidate CONFIG values,
runs validator/audit checks, evaluates candidates with direct run_match()
Swiss pools, and writes checkpoint artifacts under the campaign output
directory. It never modifies the canonical mybot_2_2/bot.py.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import multiprocessing as mp
import os
import random
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
TUNING_DIR = BOTS_DIR / "mybot_2_2" / "tuning"
SOURCE_BOT = BOTS_DIR / "mybot_2_2" / "bot.py"
DEFAULT_CAMPAIGN_NAME = "autotune_campaign_2201"
TARGET_BOT = "mybot_2_2"
STARTING_STACK = 10000
TMP_PREFIX = "_tmp_mybot_2_2_trial_"
SAFETY_BASELINE_NAME = "_tmp_mybot_2_2_safety_baseline"
OFFICIAL_DECIDE_TIMEOUT_S = 2
DEFAULT_MATCH_WORKER_TIMEOUT_S = 180
DEFAULT_MATCH_TIMEOUT_S = DEFAULT_MATCH_WORKER_TIMEOUT_S  # Backward compatibility only.

PROTECTED_CHECKPOINT_PATHS = [
    "docs/official-fullhouse-engine/bots/mybot_2_2/bot.py",
    "docs/official-fullhouse-engine/bots/mybot_2_1/bot.py",
    "docs/official-fullhouse-engine/engine",
    "docs/official-fullhouse-engine/sandbox",
    "docs/official-fullhouse-engine/engine.py",
    "docs/official-fullhouse-engine/sandbox.py",
]

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match


def load_tuner_module():
    path = ROOT / "scripts" / "tune_mybot_2_2_params.py"
    spec = importlib.util.spec_from_file_location("tune_mybot_2_2_params", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import tuner from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TUNER = load_tuner_module()
# Reusable training loop: add future CONFIG keys to the formal bot and add
# their ranges in the tuner; this campaign consumes PARAM_RANGES generically.
PARAM_RANGES = TUNER.PARAM_RANGES


PROFILE_OVERRIDES = dict(TUNER.SEARCH_PROFILE_OVERRIDES)

PRIORITY_BOTS = [
    "mybot_2_2",
    "mybot_2_1",
    "mybot_2_0",
    "mybot_v_final",
    "mybot_value_risk_v3",
    "shark",
    "aggressor",
    "mathematician",
    "template",
]


def parse_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    return text in {"1", "true", "yes", "y", "on"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign-name", default=DEFAULT_CAMPAIGN_NAME)
    parser.add_argument("--time-budget-hours", type=float, default=2.0)
    parser.add_argument("--seed", type=int, default=2201)
    parser.add_argument("--max-cycles", type=int, default=2)
    parser.add_argument("--population-per-cycle", type=int, default=24)
    parser.add_argument("--quick", nargs="?", const=True, default=False, type=parse_bool)
    parser.add_argument("--resume", nargs="?", const=True, default=True, type=parse_bool)
    parser.add_argument("--commit-checkpoints", nargs="?", const=True, default=True, type=parse_bool)
    parser.add_argument("--push-checkpoints", nargs="?", const=True, default=True, type=parse_bool)
    parser.add_argument("--match-worker-timeout-s", type=int, default=None)
    parser.add_argument("--match-timeout-s", type=int, default=None, help="Deprecated alias for --match-worker-timeout-s.")
    parser.add_argument("--stop-after-cycles", nargs="?", const=True, default=False, type=parse_bool)
    parser.add_argument(
        "--run-mode",
        choices=["cycle_rebuild", "full_campaign", "smoke", "validation_only", "report_only"],
        default=None,
    )
    parser.add_argument("--require-push-checkpoint", nargs="?", const=True, default=True, type=parse_bool)
    parser.add_argument("--validation-stage", choices=["medium_holdout"], default=None)
    parser.add_argument("--save-full-logs", nargs="?", const=True, default=False, type=parse_bool)
    args = parser.parse_args()
    if args.match_worker_timeout_s is None:
        args.match_worker_timeout_s = args.match_timeout_s
    if args.run_mode is None:
        args.run_mode = "cycle_rebuild" if args.stop_after_cycles else "full_campaign"
    if args.run_mode == "cycle_rebuild":
        args.stop_after_cycles = True
    if args.run_mode == "smoke":
        args.quick = True
        args.max_cycles = min(args.max_cycles, 1)
    if args.run_mode == "full_campaign" and args.max_cycles > 2:
        raise ValueError("MyBot 2.2 first safety campaign is limited to cycle_0 and cycle_1.")
    return args


def compute_match_worker_timeout_s(hands: int, table_size: int, requested: int | None) -> int:
    """Return whole-match watchdog duration; it is unrelated to per-action decide timeout."""
    del table_size
    if requested is not None:
        return int(requested)
    if hands <= 50:
        return 60
    if hands <= 100:
        return 180
    if hands <= 200:
        return 300
    return 600


def reported_match_worker_timeout_s(args: argparse.Namespace) -> int:
    return compute_match_worker_timeout_s(100, 6, args.match_worker_timeout_s)


def checkpoint_pushes_ok(args: argparse.Namespace, checkpoint_history: list[dict]) -> bool:
    """Evaluate push outcomes in memory without writing a self-referential commit status."""
    if not args.push_checkpoints:
        return True
    failed = [
        item
        for item in checkpoint_history
        if item.get("status") == "push_failed" or item.get("stop_long_run")
    ]
    if failed:
        return False
    pushed_or_no_changes = [
        item
        for item in checkpoint_history
        if item.get("pushed") or item.get("status") in {"no_changes", "skipped"}
    ]
    return bool(pushed_or_no_changes)


def now_unix() -> int:
    return int(time.time())


def campaign_root(name: str) -> Path:
    return TUNING_DIR / name


def default_python() -> str:
    return TUNER.default_python()


def ensure_dirs(root: Path) -> None:
    for rel in [
        "",
        "bot_discovery",
        "bot_league_baseline",
        "search_cycles",
        "intermediate_validation",
        "candidate_pool",
        "final_validation",
        "final_validation/medium_holdout",
        "final_validation/long_holdout",
        "stress_validation",
        "reports",
        "artifacts",
        "errors",
    ]:
        (root / rel).mkdir(parents=True, exist_ok=True)


def write_json(path: Path, payload) -> None:
    path_str = str(path)
    if not path_str.startswith("\\\\?\\") and len(path_str) > 240:
        path = Path("\\\\?\\" + path_str)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return default


def append_log(root: Path, lines: list[str]) -> None:
    path = root / "campaign_log.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        keys = []
        for row in rows:
            for key in row:
                if key not in keys:
                    keys.append(key)
        fieldnames = keys
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_value(row.get(key)) for key in fieldnames})


def csv_value(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join("" if value is None else str(value) for value in row) + " |")
    return "\n".join(lines)


def run_command(cmd: list[str], cwd: Path | None = None, timeout: int = 600) -> dict:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, capture_output=True, timeout=timeout)
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except Exception as exc:
        return {"ok": False, "returncode": -1, "stdout": "", "stderr": str(exc)}


def save_error(root: Path, stage: str, exc: BaseException) -> None:
    path = root / "errors" / f"{stage}_{now_unix()}.txt"
    path.write_text(traceback.format_exc(), encoding="utf-8")


def load_state(root: Path) -> dict:
    state_path = root / "campaign_state.json"
    if state_path.exists():
        return read_json(state_path, {})
    return {
        "campaign_complete": False,
        "completed_stages": [],
        "cycles_completed": 0,
        "total_trials_evaluated": 0,
        "started_at_unix": now_unix(),
        "last_update_unix": now_unix(),
    }


def save_state(root: Path, state: dict) -> None:
    state["last_update_unix"] = now_unix()
    write_json(root / "campaign_state.json", state)


def mark_stage(state: dict, stage: str) -> None:
    stages = state.setdefault("completed_stages", [])
    if stage not in stages:
        stages.append(stage)


def protected_worktree_changes() -> list[str]:
    changed = []
    for command in [
        ["git", "diff", "--name-only", "--", *PROTECTED_CHECKPOINT_PATHS],
        ["git", "diff", "--cached", "--name-only", "--", *PROTECTED_CHECKPOINT_PATHS],
        ["git", "ls-files", "--others", "--exclude-standard", "--", *PROTECTED_CHECKPOINT_PATHS],
    ]:
        output = run_command(command, cwd=ROOT).get("stdout", "")
        changed.extend(line.strip() for line in output.splitlines() if line.strip())
    return sorted(set(changed))


def disallowed_staged_changes(root: Path) -> list[str]:
    allowed_files = {"scripts/run_mybot_2_2_autotune_campaign.py", "scripts/tune_mybot_2_2_params.py"}
    allowed_root = str(root.relative_to(ROOT)).replace("\\", "/") + "/"
    staged = run_command(["git", "diff", "--cached", "--name-only"], cwd=ROOT).get("stdout", "")
    return [
        path for path in (line.strip().replace("\\", "/") for line in staged.splitlines())
        if path and path not in allowed_files and not path.startswith(allowed_root)
    ]


def compact_cycle_rows(root: Path) -> list[dict]:
    rows = []
    for path in sorted((root / "search_cycles").glob("cycle_*/trials.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def summary_reject_counts(rows: list[dict]) -> dict[str, int]:
    keys = [
        "decide_timeout",
        "match_worker_timeout",
        "match_worker_no_result",
        "match_error",
        "bust_count",
        "min_hand_delta",
        "count_loss_2000",
        "no_hands_played",
        "hard_gate_failed",
        "raise_fold_big_loss",
        "all_in_loss",
    ]
    counts = {key: 0 for key in keys}
    for row in rows:
        for reason in row.get("reason_codes", []):
            if reason in counts:
                counts[reason] += 1
    return counts


def decide_next_action(state: dict, cycle_rows: list[dict], parents: list[dict], validation_rows: list[dict] | None = None, args: argparse.Namespace | None = None) -> dict:
    del validation_rows
    metrics = [row.get("metrics", {}) for row in cycle_rows]
    decide_timeouts = sum(int(item.get("decide_timeout_count", 0)) for item in metrics)
    worker_timeouts = sum(int(item.get("match_worker_timeout_count", item.get("timeout_count", 0))) for item in metrics)
    no_results = sum(int(item.get("match_worker_no_result_count", 0)) for item in metrics)
    valid_parents = [row for row in parents if risk_gate(row)]
    timeout_s = reported_match_worker_timeout_s(args) if args is not None else int(state.get("match_worker_timeout_s", DEFAULT_MATCH_WORKER_TIMEOUT_S))
    command = (
        "& 'docs/official-fullhouse-engine/.venv310/Scripts/python.exe' scripts/run_mybot_2_2_autotune_campaign.py "
        f"--campaign-name {state.get('campaign_name', args.campaign_name if args else DEFAULT_CAMPAIGN_NAME)} "
        "--time-budget-hours 2 --seed 2201 --max-cycles 2 "
        f"--population-per-cycle 24 --match-worker-timeout-s {timeout_s} --resume --commit-checkpoints "
        "--push-checkpoints --require-push-checkpoint --run-mode full_campaign"
    )
    action = "continue_search"
    reason = "no blocking state flag recorded"
    safe_continue = True
    if state.get("unexpected_worktree_changes"):
        action, reason, safe_continue = "unexpected_worktree_changes", "protected worktree path has changes", False
    elif state.get("checkpoint_push_success") is False and state.get("last_push_error"):
        action, reason, safe_continue = "fix_git_push_before_more_tests", "checkpoint push failed", False
    elif state.get("parent_revalidation_status") == "pending":
        action, reason = (
            "resume_parent_revalidation",
            "parent revalidation is pending; resume command should revalidate parents before rebuilding cycle_2",
        )
    elif worker_timeouts > 0 or no_results > 0:
        action, reason, safe_continue = "fix_match_worker_timeout_before_more_tests", "invalid worker timeout or missing worker result recorded", False
    elif decide_timeouts > 0:
        action, reason, safe_continue = "fix_bot_decide_timeout_before_more_tests", "official per-decision timeout recorded", False
    elif state.get("recovery_status") == "paused":
        action, reason, safe_continue = "pause_safe", "campaign is paused; no recovery test has completed", False
    elif cycle_rows and not valid_parents:
        best = max(
            (row for row in cycle_rows if row.get("status") == "evaluated"),
            key=lambda row: row.get("robust_score", -999999999),
            default={},
        )
        best_metrics = best.get("metrics", {})
        improved_tail = (
            best_metrics.get("min_hand_delta", -999999) > -9625
            and best_metrics.get("count_loss_2000", 999) < 4
            and best_metrics.get("bust_count", 999) == 0
        )
        if improved_tail:
            action, reason = "expand_param_space_or_relax_slightly", "no valid parent; best evaluated tail metrics exceed MyBot 2.1 cycle_2 reference bounds"
        else:
            action, reason = "structural_patch_needed", "no risk-gate-passing parent and tail metrics do not exceed MyBot 2.1 cycle_2 reference bounds"
        safe_continue = False
        command = "none: inspect tuning-summary.md before additional tests"
    elif valid_parents and state.get("cycles_completed", 0) >= state.get("max_cycles", 2):
        action, reason = "run_medium_holdout_validation", "safety-first search completed with risk-gate-passing parent output"
        safe_continue = False
        command = "none: medium holdout requires user confirmation"
    return {
        "next_action": action,
        "reason": reason,
        "safe_to_continue_search": safe_continue,
        "safe_to_apply_config": False,
        "recommended_command": command,
        "run_mode": state.get("run_mode", args.run_mode if args else "cycle_rebuild"),
        "official_decide_timeout_s": OFFICIAL_DECIDE_TIMEOUT_S,
        "match_worker_timeout_s": timeout_s,
        "checkpoint_stage_prepared": state.get("last_checkpoint_stage"),
        "previous_checkpoint_commit": state.get("previous_checkpoint_commit"),
        "current_checkpoint_commit": None,
        "current_checkpoint_pushed": None,
        "checkpoint_note": "current checkpoint commit hash is reported by the runner after commit; it is not written into the same commit to avoid a second status commit",
    }


def write_compact_outputs(root: Path, args: argparse.Namespace, state: dict, cycle_rows: list[dict] | None = None, parents: list[dict] | None = None, validation_rows: list[dict] | None = None) -> dict:
    rows = compact_cycle_rows(root) if cycle_rows is None else cycle_rows
    usable_parents = [] if state.get("parent_revalidation_status") == "pending" else (parents or [])
    next_action = decide_next_action(state, rows, usable_parents, validation_rows, args)
    write_json(root / "next_action.json", next_action)
    metrics = [row.get("metrics", {}) for row in rows]
    evaluated = [row for row in rows if row.get("status") == "evaluated"]
    best = max(evaluated, key=lambda row: row.get("robust_score", -999999999), default={})
    rejects = summary_reject_counts(rows)
    valid_cycles = sorted(path.name for path in (root / "search_cycles").glob("cycle_*") if (path / "trials.jsonl").exists())
    timeout_count = sum(int(item.get("timeout_count", 0)) for item in metrics)
    lines = [
        "# MyBot 2.2 Autotune Compact Summary",
        "",
        "## Status",
        f"- campaign_name: {args.campaign_name}",
        f"- run_mode: {state.get('run_mode', args.run_mode)}",
        f"- recovery_status: {state.get('recovery_status', 'active')}",
        f"- cycles_completed: {state.get('cycles_completed', len(valid_cycles))}",
        f"- total_trials_evaluated: {state.get('total_trials_evaluated', len(rows))}",
        f"- stop_reason: {state.get('stop_reason')}",
        f"- valid_completed_cycles: {', '.join(valid_cycles) or 'none'}",
        f"- invalidated_cycles: {json.dumps(state.get('invalidated_cycles', {}), ensure_ascii=False)}",
        f"- parent_revalidation_status: {state.get('parent_revalidation_status', 'not_started')}",
        f"- pending_parent_results_usable: {str(bool(state.get('pending_parent_results_usable', False))).lower()}",
        "",
        "## Timeout policy",
        f"- official_decide_timeout_s: {OFFICIAL_DECIDE_TIMEOUT_S}",
        f"- match_worker_timeout_s: {reported_match_worker_timeout_s(args)}",
        "- explanation: official decide timeout is per action; match worker timeout is whole-match watchdog.",
        "",
        "## Safety",
        f"- validator_failures: {rejects['hard_gate_failed']}",
        f"- decide_timeout_count: {sum(int(item.get('decide_timeout_count', 0)) for item in metrics)}",
        f"- match_worker_timeout_count: {sum(int(item.get('match_worker_timeout_count', item.get('timeout_count', 0))) for item in metrics)}",
        f"- match_worker_no_result_count: {sum(int(item.get('match_worker_no_result_count', 0)) for item in metrics)}",
        f"- error_count: {sum(int(item.get('error_count', 0)) for item in metrics)}",
        f"- bust_count: {sum(int(item.get('bust_count', 0)) for item in metrics)}",
        f"- worst_min_hand_delta: {min([item.get('min_hand_delta', 0) for item in metrics] or [0])}",
        "",
        "## Candidate status",
        f"- valid_parent_count: {len([row for row in usable_parents if risk_gate(row)])}",
        f"- best_trial_id: {best.get('trial_id')}",
        f"- best_robust_score: {best.get('robust_score')}",
        f"- best_total_delta: {best.get('metrics', {}).get('total_delta')}",
        f"- best_min_hand_delta: {best.get('metrics', {}).get('min_hand_delta')}",
        f"- risk_gate_passed: {bool(best and risk_gate(best))}",
        "",
        "## Reject reasons",
        *[f"- {key}: {value}" for key, value in rejects.items()],
        "",
        "## Strong reference pool",
        "- 命名使用 strong_reference_pool。",
        "- Pav 只是强参考池成员之一；训练目标是 general robust poker bot。",
        "",
        "## Checkpoint",
        f"- checkpoint_stage_prepared: {state.get('last_checkpoint_stage')}",
        f"- previous_checkpoint_commit: {state.get('previous_checkpoint_commit')}",
        "- current_checkpoint_commit: reported after commit in process output",
        "- current_checkpoint_pushed: reported after push in process output",
        f"- require_push_checkpoint: {bool(args.require_push_checkpoint)}",
        "- note: current commit hash is not written into this same commit to avoid double-commit status updates.",
        "",
        "## Next action",
        f"- next_action: {next_action['next_action']}",
        f"- reason: {next_action['reason']}",
        f"- safe_to_continue_search: {str(next_action['safe_to_continue_search']).lower()}",
        f"- safe_to_apply_config: {str(next_action['safe_to_apply_config']).lower()}",
        f"- recommended_command: `{next_action['recommended_command']}`",
    ]
    (root / "compact_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    state["official_decide_timeout_s"] = OFFICIAL_DECIDE_TIMEOUT_S
    state["match_worker_timeout_s"] = reported_match_worker_timeout_s(args)
    state["run_mode"] = args.run_mode
    state["timeout_count"] = timeout_count
    return next_action


def checkpoint(
    root: Path,
    stage: str,
    args: argparse.Namespace,
    state: dict | None = None,
    cycle_rows: list[dict] | None = None,
    parents: list[dict] | None = None,
    *,
    persist_state: bool = True,
    cleanup_runtime: bool = True,
) -> dict:
    state = state if state is not None else load_state(root)
    result = {"stage": stage, "commit": None, "pushed": False, "status": "skipped", "stop_long_run": False}
    if cleanup_runtime:
        cleanup_stale_runtime_artifacts(preserve_names={SAFETY_BASELINE_NAME})
    unexpected = protected_worktree_changes()
    if unexpected:
        state["unexpected_worktree_changes"] = unexpected
        state["checkpoint_push_success"] = False
        state["stop_reason"] = "unexpected_worktree_changes"
        write_compact_outputs(root, args, state, cycle_rows, parents)
        if persist_state:
            save_state(root, state)
        result.update({"status": "unexpected_worktree_changes", "stop_long_run": True})
        return result
    previous_commit = run_command(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).get("stdout", "").strip() or None
    state["previous_checkpoint_commit"] = previous_commit
    state["last_checkpoint_stage"] = stage
    state["last_checkpoint_commit"] = None
    state["last_checkpoint_commit_note"] = (
        "current checkpoint commit hash is reported in process output and visible in git log; "
        "files retain no self-referential current hash to avoid a second status commit"
    )
    state["last_checkpoint_pushed"] = False
    state["checkpoint_push_success"] = False
    state["git_status_clean_at_checkpoint"] = False
    write_compact_outputs(root, args, state, cycle_rows, parents)
    if persist_state:
        save_state(root, state)
    if not args.commit_checkpoints and not args.push_checkpoints:
        return result
    add_cmd = [
        "git",
        "add",
        "scripts/tune_mybot_2_2_params.py",
        "scripts/run_mybot_2_2_autotune_campaign.py",
        str(root.relative_to(ROOT)),
    ]
    run_command(add_cmd, cwd=ROOT)
    disallowed = disallowed_staged_changes(root)
    if disallowed:
        state["unexpected_worktree_changes"] = disallowed
        state["checkpoint_push_success"] = False
        state["stop_reason"] = "unexpected_worktree_changes"
        write_compact_outputs(root, args, state, cycle_rows, parents)
        if persist_state:
            save_state(root, state)
        result.update({"status": "unexpected_worktree_changes", "stop_long_run": True})
        return result
    staged = run_command(["git", "diff", "--cached", "--name-only"], cwd=ROOT).get("stdout", "").strip()
    if not staged:
        result["status"] = "no_changes"
        return result
    if args.commit_checkpoints:
        label = stage.replace("-", " ")
        commit = run_command(["git", "commit", "-m", f"Checkpoint MyBot 2.2 autotune: {label}"], cwd=ROOT, timeout=120)
        if not commit["ok"]:
            result.update({"status": "commit_failed", "stop_long_run": bool(args.require_push_checkpoint)})
            return result
        result["status"] = "committed"
        result["commit"] = run_command(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).get("stdout", "").strip()
    if args.push_checkpoints:
        push = run_command(["git", "push"], cwd=ROOT, timeout=600)
        if not push["ok"]:
            result.update(
                {
                    "status": "push_failed",
                    "pushed": False,
                    "stop_long_run": bool(args.require_push_checkpoint),
                    "push_error": push.get("stderr", "")[-2000:],
                    "next_action": "fix_git_push_before_more_tests",
                    "safe_to_continue_search": False,
                }
            )
            return result
        result["pushed"] = True
        result["status"] = "pushed"
    return result


def write_campaign_readme(root: Path, args: argparse.Namespace) -> None:
    text = f"""# MyBot 2.2 First Safety Tuning Campaign

- campaign_name: {args.campaign_name}
- target_bot: mybot_2_2
- source_bot_path: docs/official-fullhouse-engine/bots/mybot_2_2/bot.py
- formal_bot_modified: false
- time_budget_hours: {args.time_budget_hours}
- max_cycles: {args.max_cycles}
- population_per_cycle: {args.population_per_cycle}
- seed: {args.seed}

Artifacts are written inside this campaign directory. Candidate bots are created as temporary bot directories and removed after each evaluation.
"""
    (root / "README.md").write_text(text, encoding="utf-8")


def category_guess(bot_name: str) -> str:
    lower = bot_name.lower()
    if lower.startswith("mybot"):
        return "mybot"
    if "pav" in lower or "threat" in lower or "strong" in lower:
        return "strong_reference"
    if "shark" in lower:
        return "shark"
    if "aggress" in lower or "bluff" in lower:
        return "aggressive"
    if "math" in lower or "pot_odds" in lower or "gto" in lower:
        return "math"
    if "template" in lower or "random" in lower or "ref" in lower:
        return "template"
    if "logic" in lower:
        return "baseline"
    return "unknown"


def discover_bots(root: Path, python_exe: str) -> dict:
    rows = []
    for bot_dir in sorted(BOTS_DIR.iterdir()):
        if not bot_dir.is_dir():
            continue
        name = bot_dir.name
        if name.startswith("_tmp_") or name == "tuning":
            continue
        bot_py = bot_dir / "bot.py"
        if not bot_py.is_file():
            continue
        validator = run_command([python_exe, "sandbox/validator.py", f"bots/{name}/bot.py", "--json"], cwd=ENGINE_DIR, timeout=120)
        payload = read_json_from_text(validator.get("stdout", ""))
        passed = bool(validator["ok"] and payload.get("passed", False))
        errors = payload.get("errors", [])
        if not passed and validator.get("stderr"):
            errors = errors + [validator["stderr"][:1000]]
        rows.append(
            {
                "bot_name": name,
                "path": str(bot_py.relative_to(ROOT)),
                "validator_passed": passed,
                "category_guess": category_guess(name),
                "errors": errors,
            }
        )
    out_dir = root / "bot_discovery"
    write_json(out_dir / "local_bots.json", rows)
    write_csv(out_dir / "local_bots.csv", rows, ["bot_name", "path", "validator_passed", "category_guess", "errors"])
    passing = [row for row in rows if row["validator_passed"]]
    report = [
        "# Bot Discovery Report",
        "",
        md_table(
            ["metric", "value"],
            [
                ["local_bots_discovered", len(rows)],
                ["validator_passing_bots", len(passing)],
                ["bot_pool_small", len(passing) < 8],
            ],
        ),
        "",
        md_table(
            ["bot_name", "validator_passed", "category_guess"],
            [[row["bot_name"], row["validator_passed"], row["category_guess"]] for row in rows],
        ),
        "",
    ]
    (out_dir / "bot-discovery-report.md").write_text("\n".join(report), encoding="utf-8")
    return {"rows": rows, "passing": passing}


def read_json_from_text(text: str) -> dict:
    try:
        return json.loads(text)
    except Exception:
        return {}


def select_league_bots(passing_rows: list[dict], limit: int = 50) -> list[str]:
    names = [row["bot_name"] for row in passing_rows]
    picked = []
    for name in PRIORITY_BOTS:
        if name in names and name not in picked:
            picked.append(name)
    strong_references = [name for name in names if category_guess(name) == "strong_reference" and name not in picked]
    for name in strong_references:
        picked.append(name)
        if len(picked) >= limit:
            return picked
    for name in names:
        if name not in picked:
            picked.append(name)
        if len(picked) >= limit:
            break
    return picked


def make_tables(standings: dict[str, int], tie_break: dict[str, int], table_size: int) -> list[list[str]]:
    ordered = sorted(standings, key=lambda bot: (-standings[bot], tie_break[bot], bot))
    tables = [ordered[i : i + table_size] for i in range(0, len(ordered), table_size)]
    if len(tables) > 1 and len(tables[-1]) == 1:
        tables[-1].insert(0, tables[-2].pop())
    return tables


def ranking_from_cumulative(cumulative: dict[str, int]) -> dict[str, int]:
    ordered = sorted(cumulative, key=lambda bot: (-cumulative[bot], bot))
    return {bot: index + 1 for index, bot in enumerate(ordered)}


def count_decide_timeouts(errors) -> int:
    if not errors:
        return 0
    texts = errors if isinstance(errors, list) else [errors]
    count = 0
    for value in texts:
        text = str(value).lower()
        if "timeout" in text and ("decide" in text or "2-second" in text or "2 second" in text or "validator" in text or "timeout" == text.strip()):
            count += 1
    return count


def payload_has_decide_timeout(payload) -> bool:
    text = json.dumps(payload, ensure_ascii=False).lower()
    return "timeout" in text and ("decide" in text or "2-second" in text or "2 second" in text or "validator" in text)


def _run_match_worker(result_path: str, match_id: str, bot_paths: dict[str, str], hands: int, seed: int) -> None:
    cwd = Path.cwd()
    os.chdir(str(ENGINE_DIR))
    try:
        result = run_match(match_id=match_id, bot_paths=bot_paths, n_hands=hands, verbose=False, seed=seed)
        payload = {"ok": True, "result": result}
    except Exception as exc:
        payload = {"ok": False, "error": str(exc)}
    finally:
        os.chdir(str(cwd))
    Path(result_path).write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def run_match_with_timeout(match_id: str, bot_paths: dict[str, str], hands: int, seed: int, timeout_s: int = DEFAULT_MATCH_WORKER_TIMEOUT_S) -> dict:
    temp_dir = TUNING_DIR / ".match_worker_results"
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
            return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths}, "final_stacks": {bot: STARTING_STACK for bot in bot_paths}, "bot_errors": {bot: ["match_timeout"] for bot in bot_paths}, "hands": [], "run_error": "match_timeout"}
        payload = read_json(result_path, {})
        if not payload:
            return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths}, "final_stacks": {bot: STARTING_STACK for bot in bot_paths}, "bot_errors": {bot: ["match_worker_no_result"] for bot in bot_paths}, "hands": [], "run_error": "match_worker_no_result"}
        if payload.get("ok"):
            return payload["result"]
        return {"match_id": match_id, "chip_delta": {bot: 0 for bot in bot_paths}, "final_stacks": {bot: STARTING_STACK for bot in bot_paths}, "bot_errors": {bot: [payload.get("error", "match_error")] for bot in bot_paths}, "hands": [], "run_error": payload.get("error")}
    finally:
        result_path.unlink(missing_ok=True)


def run_league(
    bot_names: list[str],
    seeds: list[int],
    rounds: int,
    hands: int,
    table_size: int,
    target_bot: str | None = None,
    save_full_logs_dir: Path | None = None,
    match_id_prefix: str = "league",
    match_worker_timeout_s: int | None = None,
) -> dict:
    all_match_deltas = {bot: [] for bot in bot_names}
    final_ranks = {bot: [] for bot in bot_names}
    bot_errors = {bot: 0 for bot in bot_names}
    table_history = {bot: [] for bot in bot_names}
    target_ledger = []
    table_rows = []
    worker_timeout_s = compute_match_worker_timeout_s(hands, table_size, match_worker_timeout_s)
    for outer_seed in seeds:
        rng = random.Random(outer_seed)
        shuffled = list(bot_names)
        rng.shuffle(shuffled)
        tie_break = {bot: index for index, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in bot_names}
        for round_number in range(1, rounds + 1):
            tables = make_tables(cumulative, tie_break, table_size)
            for table_index, table in enumerate(tables, start=1):
                match_seed = outer_seed + round_number * 1000 + table_index
                match_id = f"{match_id_prefix}_{outer_seed}_r{round_number}_t{table_index}_s{match_seed}"
                bot_paths = {bot: str(BOTS_DIR / bot / "bot.py") for bot in table}
                result = run_match_with_timeout(match_id=match_id, bot_paths=bot_paths, hands=hands, seed=match_seed, timeout_s=worker_timeout_s)
                if save_full_logs_dir is not None and target_bot in table:
                    write_json(
                        save_full_logs_dir / "raw" / f"full_match_seed_{outer_seed}_round_{round_number}_table_{table_index}_match_seed_{match_seed}.json",
                        result,
                    )
                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}
                errors = result.get("bot_errors") or {}
                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] += delta
                    all_match_deltas[bot].append(delta)
                    if errors.get(bot):
                        bot_errors[bot] += 1
                    table_history[bot].append(
                        {
                            "outer_seed": outer_seed,
                            "round": round_number,
                            "table_index": table_index,
                            "match_seed": match_seed,
                            "delta": delta,
                            "cumulative_after": cumulative[bot],
                        }
                    )
                if target_bot and target_bot in table:
                    target_delta = deltas.get(target_bot, 0)
                    table_rows.append(
                        {
                            "outer_swiss_seed": outer_seed,
                            "round": round_number,
                            "table_index": table_index,
                            "match_seed": match_seed,
                            "match_id": match_id,
                            "table_bots": list(table),
                            "target_delta": target_delta,
                            "target_final_stack": final_stacks.get(target_bot),
                            "target_busted": final_stacks.get(target_bot, STARTING_STACK) <= 0 or target_delta <= -10000,
                            "run_error": result.get("run_error"),
                            "timeout": result.get("run_error") in {"match_timeout", "match_worker_no_result"},
                            "match_worker_timeout_s": worker_timeout_s,
                            "match_worker_timeout": result.get("run_error") == "match_timeout",
                            "match_worker_no_result": result.get("run_error") == "match_worker_no_result",
                            "decide_timeout_count": count_decide_timeouts(errors.get(target_bot, [])),
                        }
                    )
                    target_ledger.extend(TUNER.ledger_rows_for_result(result, target_bot, outer_seed, round_number, table_index, match_seed, match_id, list(table)))
        ranks = ranking_from_cumulative(cumulative)
        for bot, rank in ranks.items():
            final_ranks[bot].append(rank)
    bot_rows = []
    for bot in bot_names:
        values = all_match_deltas.get(bot, [])
        bot_rows.append(
            {
                "bot_name": bot,
                "matches": len(values),
                "average_delta": round(statistics.mean(values), 4) if values else 0,
                "median_delta": statistics.median(values) if values else 0,
                "worst_match": min(values) if values else 0,
                "best_match": max(values) if values else 0,
                "bust_count": sum(1 for value in values if value <= -10000),
                "final_rank_average": round(statistics.mean(final_ranks.get(bot, [])), 4) if final_ranks.get(bot) else 0,
                "error_count": bot_errors.get(bot, 0),
                "table_history": table_history.get(bot, []),
            }
        )
    return {
        "config": {
            "seeds": seeds,
            "rounds": rounds,
            "hands": hands,
            "table_size": table_size,
            "bots": bot_names,
            "official_decide_timeout_s": OFFICIAL_DECIDE_TIMEOUT_S,
            "match_worker_timeout_s": worker_timeout_s,
        },
        "bots": bot_rows,
        "target_metrics": summarize_target(table_rows, target_ledger, bot_rows, target_bot) if target_bot else {},
        "target_ledger": target_ledger,
        "target_table_rows": table_rows,
    }


def summarize_target(table_rows: list[dict], ledger_rows: list[dict], bot_rows: list[dict], target_bot: str | None) -> dict:
    match_deltas = [int(row["target_delta"]) for row in table_rows]
    hand_deltas = [int(row["hand_delta"]) for row in ledger_rows]
    target_bot_row = next((row for row in bot_rows if row["bot_name"] == target_bot), {})
    seed_totals = {}
    pool_totals = {}
    for row in table_rows:
        seed_key = row["outer_swiss_seed"]
        seed_totals[seed_key] = seed_totals.get(seed_key, 0) + int(row["target_delta"])
        pool_key = row.get("pool_name", "pool")
        pool_totals[pool_key] = pool_totals.get(pool_key, 0) + int(row["target_delta"])
    seed_values = list(seed_totals.values())
    metrics = {
        "total_delta": sum(match_deltas),
        "mean_delta": round(statistics.mean(match_deltas), 4) if match_deltas else 0,
        "median_delta": statistics.median(match_deltas) if match_deltas else 0,
        "worst_match": min(match_deltas) if match_deltas else 0,
        "worst_seed_delta": min(seed_values) if seed_values else 0,
        "median_seed_delta": statistics.median(seed_values) if seed_values else 0,
        "worst_seed": min(seed_totals, key=seed_totals.get) if seed_totals else None,
        "final_rank_mean": target_bot_row.get("final_rank_average", 0),
        "positive_seed_rate": round(sum(1 for value in seed_values if value > 0) / len(seed_values), 4) if seed_values else 0,
        "positive_pool_rate": round(sum(1 for value in pool_totals.values() if value > 0) / len(pool_totals), 4) if pool_totals else 0,
        "bust_count": sum(1 for row in table_rows if row.get("target_busted")),
        "min_hand_delta": min(hand_deltas) if hand_deltas else 0,
        "max_hand_delta": max(hand_deltas) if hand_deltas else 0,
        "count_loss_1000": sum(1 for row in ledger_rows if row.get("loss_1000")),
        "count_loss_2000": sum(1 for row in ledger_rows if row.get("loss_2000")),
        "count_all_in_loss": sum(1 for row in ledger_rows if row.get("all_in_loss")),
        "count_bust_hand": sum(1 for row in ledger_rows if row.get("bust_hand")),
        "count_win_1000": sum(1 for row in ledger_rows if row.get("win_1000")),
        "count_win_2000": sum(1 for row in ledger_rows if row.get("win_2000")),
        "raise_fold_big_loss_count": sum(1 for row in ledger_rows if row.get("raise_fold_big_loss")),
        "largest_raise_fold_loss": min([row["hand_delta"] for row in ledger_rows if row.get("raise_fold_big_loss")] or [0]),
        "count_preflop_reraise_fold_loss": sum(1 for row in ledger_rows if row.get("preflop_reraise_fold_loss")),
        "count_postflop_raise_fold_loss": sum(1 for row in ledger_rows if row.get("postflop_raise_fold_loss")),
        "bottom_rank_count": sum(1 for row in bot_rows if row["bot_name"] == target_bot and row.get("final_rank_average", 0) >= 6),
        "seed_delta_stddev": round(statistics.pstdev(seed_values), 4) if len(seed_values) > 1 else 0,
        "negative_seed_count": sum(1 for value in seed_values if value < 0),
        "worst_pool_rank_count": 0,
        "error_count": target_bot_row.get("error_count", 0),
        "timeout_count": sum(1 for row in table_rows if row.get("timeout")),
        "decide_timeout_count": sum(int(row.get("decide_timeout_count", 0)) for row in table_rows),
        "match_worker_timeout_count": sum(1 for row in table_rows if row.get("match_worker_timeout")),
        "match_worker_no_result_count": sum(1 for row in table_rows if row.get("match_worker_no_result")),
        "official_decide_timeout_s": OFFICIAL_DECIDE_TIMEOUT_S,
        "match_worker_timeout_s": next((row.get("match_worker_timeout_s") for row in table_rows if row.get("match_worker_timeout_s")), None),
        "hands_played": len(ledger_rows),
        "seed_totals": seed_totals,
        "pool_totals": pool_totals,
    }
    metrics["selection_score"] = selection_score(metrics)
    metrics["robust_score"] = robust_score(metrics)
    return metrics


def selection_score(metrics: dict) -> float:
    profit_score = (
        metrics.get("mean_delta", 0)
        + 0.40 * metrics.get("median_delta", 0)
        + 0.35 * metrics.get("worst_match", 0)
        + 1200 * metrics.get("positive_seed_rate", metrics.get("positive_rate", 0))
        + 450 * metrics.get("count_win_1000", 0)
        + 800 * metrics.get("count_win_2000", 0)
    )
    safety_score = (
        -25000 * metrics.get("bust_count", 0)
        -8000 * metrics.get("count_loss_2000", 0)
        -2500 * metrics.get("count_loss_1000", 0)
        -1.5 * max(0, abs(metrics.get("min_hand_delta", 0)) - 1500)
        -5000 * metrics.get("count_all_in_loss", 0)
        -3000 * metrics.get("raise_fold_big_loss_count", 0)
    )
    score = profit_score + safety_score - 20000 * metrics.get("error_count", 0)
    if metrics.get("min_hand_delta", 0) < -3500:
        score -= 12000
    if metrics.get("bust_count", 0) > 0:
        score -= 25000 * metrics.get("bust_count", 0)
    return round(score, 4)


def evaluation_status_from_metrics(metrics: dict) -> tuple[str, list[str]]:
    if metrics.get("decide_timeout_count", 0) > 0:
        return "rejected_by_hard_gate", ["decide_timeout"]
    if metrics.get("match_worker_timeout_count", 0) > 0:
        return "invalid_timeout", ["match_worker_timeout"]
    if metrics.get("match_worker_no_result_count", 0) > 0:
        return "invalid_error", ["match_worker_no_result"]
    if metrics.get("error_count", 0) > 0:
        return "invalid_error", ["match_error"]
    if metrics.get("hands_played", 0) <= 0:
        return "invalid_error", ["no_hands_played"]
    return "evaluated", []


def robust_score(metrics: dict) -> float:
    profit_component = (
        metrics.get("total_delta", 0)
        + 0.50 * metrics.get("median_seed_delta", 0)
        + 0.35 * metrics.get("worst_seed_delta", 0)
        + 1500 * metrics.get("positive_seed_rate", 0)
        + 300 * metrics.get("count_win_1000", 0)
        + 600 * metrics.get("count_win_2000", 0)
    )
    safety_component = (
        -30000 * metrics.get("bust_count", 0)
        -10000 * metrics.get("count_loss_2000", 0)
        -3000 * metrics.get("count_loss_1000", 0)
        -2.0 * max(0, abs(metrics.get("min_hand_delta", 0)) - 1500)
        -7000 * metrics.get("count_all_in_loss", 0)
        -4500 * metrics.get("raise_fold_big_loss_count", 0)
        -2000 * metrics.get("bottom_rank_count", 0)
    )
    stability_component = (
        -0.35 * metrics.get("seed_delta_stddev", 0)
        -1000 * metrics.get("negative_seed_count", 0)
        -1500 * metrics.get("worst_pool_rank_count", 0)
    )
    return round(profit_component + safety_component + stability_component - 25000 * metrics.get("error_count", 0), 4)


def assign_tiers(root: Path, league: dict) -> dict:
    rows = list(league["bots"])
    sorted_rows = sorted(rows, key=lambda row: row["average_delta"], reverse=True)
    count = len(sorted_rows)
    tier_rows = []
    tiers = {}
    for index, row in enumerate(sorted_rows):
        if row["bust_count"] > 0 or row["worst_match"] <= -10000:
            tier = "unstable"
        elif index < max(1, math.ceil(count * 0.25)):
            tier = "strong"
        elif index >= math.floor(count * 0.75):
            tier = "weak"
        else:
            tier = "mid"
        item = dict(row)
        item["tier"] = tier
        item["category_guess"] = category_guess(row["bot_name"])
        tier_rows.append(item)
        tiers[row["bot_name"]] = {"tier": tier, "category_guess": item["category_guess"]}
    out = root / "bot_league_baseline"
    write_json(out / "bot_strength_tiers.json", tier_rows)
    write_csv(out / "bot_strength_tiers.csv", tier_rows)
    return tiers


def run_baseline(root: Path, passing_rows: list[dict], quick: bool, match_worker_timeout_s: int | None = None) -> dict:
    del quick
    bots = select_league_bots(passing_rows, limit=8)
    seeds = [2201]
    rounds = 1
    hands = 50
    league = run_league(
        bots,
        seeds=seeds,
        rounds=rounds,
        hands=hands,
        table_size=6,
        match_id_prefix="baseline",
        match_worker_timeout_s=match_worker_timeout_s,
    )
    tiers = assign_tiers(root, league)
    out = root / "bot_league_baseline"
    write_json(out / "baseline_league.json", league)
    write_csv(out / "baseline_league.csv", league["bots"])
    report = [
        "# Bot League Report",
        "",
        md_table(
            ["metric", "value"],
            [["bots", len(bots)], ["seeds", seeds], ["rounds", rounds], ["hands", hands]],
        ),
        "",
        md_table(
            ["bot_name", "average_delta", "median_delta", "worst_match", "bust_count", "final_rank_average", "tier"],
            [
                [row["bot_name"], row["average_delta"], row["median_delta"], row["worst_match"], row["bust_count"], row["final_rank_average"], tiers.get(row["bot_name"], {}).get("tier")]
                for row in sorted(league["bots"], key=lambda item: item["average_delta"], reverse=True)
            ],
        ),
        "",
    ]
    (out / "bot-league-report.md").write_text("\n".join(report), encoding="utf-8")
    return {"league": league, "tiers": tiers, "bots": bots}


def profile_ranges(profile: str) -> dict:
    ranges = dict(PARAM_RANGES)
    ranges.update(PROFILE_OVERRIDES.get(profile, {}))
    return ranges


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def round_params(params: dict) -> dict:
    return {key: round(float(value), 4) for key, value in params.items()}


def sample_uniform(rng: random.Random, profile: str) -> dict:
    ranges = profile_ranges(profile)
    return round_params({key: rng.uniform(low, high) for key, (low, high) in ranges.items()})


def mutate(parent: dict, rng: random.Random, profile: str, sigma_scale: float = 0.10) -> dict:
    ranges = profile_ranges(profile)
    out = {}
    for key, (low, high) in ranges.items():
        base = float(parent.get(key, (low + high) / 2.0))
        out[key] = clamp(rng.gauss(base, (high - low) * sigma_scale), low, high)
    return round_params(out)


def params_key(params: dict) -> tuple:
    return tuple((key, round(float(params[key]), 4)) for key in sorted(PARAM_RANGES))


def load_base_config() -> dict:
    return TUNER.extract_config(SOURCE_BOT.read_text(encoding="utf-8"))


def extract_params(config: dict) -> dict:
    return round_params({key: float(config[key]) for key in PARAM_RANGES})


def load_safety_baseline_params(base_params: dict) -> dict:
    payload = read_json(TUNING_DIR / "best_config.json", {})
    cfg = payload.get("best_config") or payload.get("best_params") or {}
    return round_params({key: float(cfg.get(key, base_params[key])) for key in PARAM_RANGES})


def create_config_bot(name: str, params: dict, base_config: dict) -> Path:
    return TUNER.create_trial_bot(SOURCE_BOT.read_text(encoding="utf-8"), base_config, params, name)


def cleanup_temp_bot(name: str) -> None:
    path = BOTS_DIR / name
    if path.is_dir() and name.startswith("_tmp_"):
        TUNER.remove_tree(path)


def cleanup_stale_runtime_artifacts(preserve_names: set[str] | None = None) -> None:
    preserve_names = preserve_names or set()
    for path in BOTS_DIR.glob("_tmp_mybot_2_2_*"):
        if path.is_dir() and path.name not in preserve_names:
            TUNER.remove_tree(path)
    worker_results = TUNING_DIR / ".match_worker_results"
    if worker_results.is_dir():
        for path in worker_results.glob("match_*.json"):
            path.unlink(missing_ok=True)


def generate_candidates(cycle: int, population: int, rng: random.Random, base_params: dict, safety_baseline_params: dict, parents: list[dict], seen: set[tuple]) -> list[dict]:
    candidates = []
    if cycle == 0:
        plan = [
            ("disaster_risk_safety", 0.30),
            ("raise_fold_safety", 0.25),
            ("shared_board_safety", 0.15),
            ("river_allin_safety", 0.20),
            ("balanced_recovery", 0.10),
        ]
    else:
        plan = [
            ("balanced_recovery", 0.25),
            ("disaster_risk_safety", 0.25),
            ("raise_fold_safety", 0.25),
            ("river_allin_safety", 0.15),
            ("broad_random", 0.05),
            ("shared_board_safety", 0.05),
        ]
    counts = allocate_counts(population, plan)
    for profile, count in counts:
        for _ in range(count):
            for _attempt in range(100):
                if cycle > 0 and parents and rng.random() < 0.60:
                    params = mutate(rng.choice(parents), rng, profile, sigma_scale=0.10)
                elif profile == "balanced_recovery":
                    params = mutate(safety_baseline_params, rng, profile, sigma_scale=0.09)
                else:
                    params = sample_uniform(rng, profile)
                key = params_key(params)
                if key not in seen:
                    seen.add(key)
                    candidates.append({"params": params, "profile": profile})
                    break
    return candidates


def generate_rebuild_candidates(population: int, rng: random.Random, parents: list[dict], seen: set[tuple]) -> list[dict]:
    candidates = []
    parent_params = [row["params"] for row in parents if row.get("params")]
    if not parent_params:
        return candidates
    for _ in range(population):
        for _attempt in range(200):
            params = mutate(rng.choice(parent_params), rng, "broad_random", sigma_scale=0.10)
            key = params_key(params)
            if key not in seen:
                seen.add(key)
                candidates.append({"params": params, "profile": "cluster_exploit_rebuild_valid_parent"})
                break
    return candidates


def invalidated_cycle_exists(root: Path, cycle: int) -> bool:
    invalidated = root / "search_cycles" / "invalidated"
    return any(invalidated.glob(f"cycle_{cycle}_invalid*/INVALIDATION.json"))


def allocate_counts(population: int, plan: list[tuple[str, float]]) -> list[tuple[str, int]]:
    raw = [(profile, population * weight) for profile, weight in plan]
    counts = [(profile, int(value)) for profile, value in raw]
    remaining = population - sum(count for _profile, count in counts)
    fractions = sorted(((value - int(value), idx) for idx, (_profile, value) in enumerate(raw)), reverse=True)
    for _frac, idx in fractions[:remaining]:
        profile, count = counts[idx]
        counts[idx] = (profile, count + 1)
    return counts


def build_pools(target: str, passing_rows: list[dict], tiers: dict, rng: random.Random, quick: bool) -> dict[str, list[str]]:
    del tiers, rng, quick
    passing = [row["bot_name"] for row in passing_rows if row["validator_passed"]]
    def available(items):
        out = []
        for item in items:
            if item and item in passing + [target, SAFETY_BASELINE_NAME] and item not in out:
                out.append(item)
        return out
    return {
        "strong_reference_pool": available([target, TARGET_BOT, "mybot_2_1", "mybot_v_final", "mybot_value_risk_v3", "shark"]),
        "style_mix": available([target, TARGET_BOT, "mybot_2_1", "aggressor", "mathematician", "template"]),
    }


def stratified_sample(names: list[str], tiers: dict, rng: random.Random, count: int) -> list[str]:
    buckets = {}
    for name in names:
        key = (tiers.get(name, {}).get("tier", "mid"), tiers.get(name, {}).get("category_guess", category_guess(name)))
        buckets.setdefault(key, []).append(name)
    picked = []
    for bucket in buckets.values():
        rng.shuffle(bucket)
        if bucket:
            picked.append(bucket[0])
    rng.shuffle(picked)
    return picked[:count]


def run_candidate_pools(
    target_name: str,
    pools: dict[str, list[str]],
    quick: bool,
    prefix: str,
    save_dir: Path | None = None,
    spec: dict | None = None,
    match_worker_timeout_s: int | None = None,
) -> dict:
    all_table_rows = []
    all_ledger = []
    seed_results = []
    pool_results = []
    total_errors = 0
    del quick
    spec = spec or {"seeds": [2201, 2202], "rounds": 1, "hands": 60}
    seeds = spec["seeds"]
    rounds = spec["rounds"]
    hands = spec["hands"]
    for pool_name, bots in pools.items():
        if not bots:
            continue
        if target_name not in bots:
            bots = [target_name] + list(bots)
        league = run_league(
            bots,
            seeds=seeds,
            rounds=rounds,
            hands=hands,
            table_size=6,
            target_bot=target_name,
            save_full_logs_dir=(save_dir / pool_name) if save_dir else None,
            match_id_prefix=f"{prefix}_{pool_name}",
            match_worker_timeout_s=match_worker_timeout_s,
        )
        metrics = league["target_metrics"]
        total_errors += int(metrics.get("error_count", 0))
        pool_results.append({"pool_name": pool_name, **strip_large(metrics)})
        for row in league["target_table_rows"]:
            row["pool_name"] = pool_name
            all_table_rows.append(row)
        for row in league["target_ledger"]:
            row["pool_name"] = pool_name
            all_ledger.append(row)
        for seed, delta in metrics.get("seed_totals", {}).items():
            seed_results.append({"pool_name": pool_name, "seed": seed, "delta": delta})
        if total_errors > 0:
            break
    metrics = summarize_target(all_table_rows, all_ledger, [{"bot_name": target_name, "error_count": total_errors, "final_rank_average": 0}], target_name)
    metrics["seed_results"] = seed_results
    metrics["pool_results"] = pool_results
    return metrics


def strip_large(metrics: dict) -> dict:
    return {key: value for key, value in metrics.items() if key not in {"seed_totals", "pool_totals"}}


def evaluate_candidate(
    trial_id: str,
    params: dict,
    profile: str,
    base_config: dict,
    python_exe: str,
    pools: dict[str, list[str]],
    quick: bool,
    cycle_dir: Path,
    match_worker_timeout_s: int | None,
) -> dict:
    trial_name = TMP_PREFIX + trial_id
    trial_dir = create_config_bot(trial_name, params, base_config)
    row = {
        "trial_id": trial_id,
        "trial_bot": trial_name,
        "source_cycle": int(trial_id.split("_", 1)[0][1:]) if trial_id.startswith("c") and "_" in trial_id else None,
        "profile": profile,
        "params": params,
        "status": "started",
        "hard_gate_passed": False,
        "metrics": {},
    }
    try:
        stage0 = TUNER.run_stage0(python_exe, trial_name, trial_dir, trial_id)
        row["stage0"] = stage0
        if stage0.get("status") != "audit_passed":
            row["status"] = "rejected_by_hard_gate"
            row["reason_codes"] = ["decide_timeout"] if payload_has_decide_timeout(stage0) else [stage0.get("status", "stage0_failed")]
            return row
        row["hard_gate_passed"] = True
        metrics = run_candidate_pools(trial_name, pools, quick, trial_id, match_worker_timeout_s=match_worker_timeout_s)
        row["metrics"] = metrics
        row["status"], row["reason_codes"] = evaluation_status_from_metrics(metrics)
        row["selection_score"] = metrics["selection_score"]
        row["robust_score"] = metrics["robust_score"]
        return row
    except Exception as exc:
        row["status"] = "exception"
        row["reason_codes"] = ["exception"]
        row["error"] = str(exc)
        return row
    finally:
        cleanup_temp_bot(trial_name)


def flatten_trial(row: dict) -> dict:
    metrics = row.get("metrics", {})
    return {
        "trial_id": row.get("trial_id"),
        "profile": row.get("profile"),
        "status": row.get("status"),
        "hard_gate_passed": row.get("hard_gate_passed"),
        "selection_score": row.get("selection_score", metrics.get("selection_score")),
        "robust_score": row.get("robust_score", metrics.get("robust_score")),
        "total_delta": metrics.get("total_delta"),
        "mean_delta": metrics.get("mean_delta"),
        "median_delta": metrics.get("median_delta"),
        "worst_match": metrics.get("worst_match"),
        "worst_seed_delta": metrics.get("worst_seed_delta"),
        "final_rank_mean": metrics.get("final_rank_mean"),
        "positive_seed_rate": metrics.get("positive_seed_rate"),
        "positive_pool_rate": metrics.get("positive_pool_rate"),
        "bust_count": metrics.get("bust_count"),
        "min_hand_delta": metrics.get("min_hand_delta"),
        "max_hand_delta": metrics.get("max_hand_delta"),
        "count_loss_1000": metrics.get("count_loss_1000"),
        "count_loss_2000": metrics.get("count_loss_2000"),
        "count_all_in_loss": metrics.get("count_all_in_loss"),
        "count_bust_hand": metrics.get("count_bust_hand"),
        "count_win_1000": metrics.get("count_win_1000"),
        "count_win_2000": metrics.get("count_win_2000"),
        "raise_fold_big_loss_count": metrics.get("raise_fold_big_loss_count"),
        "largest_raise_fold_loss": metrics.get("largest_raise_fold_loss"),
        "count_preflop_reraise_fold_loss": metrics.get("count_preflop_reraise_fold_loss"),
        "count_postflop_raise_fold_loss": metrics.get("count_postflop_raise_fold_loss"),
        "bottom_rank_count": metrics.get("bottom_rank_count"),
        "seed_delta_stddev": metrics.get("seed_delta_stddev"),
        "error_count": metrics.get("error_count"),
        "timeout_count": metrics.get("timeout_count"),
        "decide_timeout_count": metrics.get("decide_timeout_count"),
        "match_worker_timeout_count": metrics.get("match_worker_timeout_count"),
        "match_worker_no_result_count": metrics.get("match_worker_no_result_count"),
        "official_decide_timeout_s": metrics.get("official_decide_timeout_s"),
        "match_worker_timeout_s": metrics.get("match_worker_timeout_s"),
        "hands_played": metrics.get("hands_played"),
        "cluster_label": row.get("cluster_label"),
        "label": row.get("label"),
        "reason_codes": row.get("reason_codes"),
        "params": row.get("params"),
    }


def distance(params_a: dict, params_b: dict) -> float:
    values = []
    for key, (low, high) in PARAM_RANGES.items():
        denom = max(1e-9, high - low)
        values.append(abs(float(params_a.get(key, low)) - float(params_b.get(key, low))) / denom)
    return round(sum(values) / len(values), 4) if values else 0


def cluster_trials(rows: list[dict], base_params: dict, safety_baseline_params: dict) -> tuple[list[dict], list[dict]]:
    for row in rows:
        params = row.get("params", {})
        d_smoke = distance(params, safety_baseline_params)
        d_base = distance(params, base_params)
        row["distance_to_safety_baseline"] = d_smoke
        row["distance_to_baseline"] = d_base
        if d_smoke <= 0.18:
            label = "safety_baseline_like"
        elif d_base <= 0.18:
            label = "baseline_like"
        else:
            label = "independent_region"
        row["cluster_label"] = label
    clusters = []
    for label in sorted({row.get("cluster_label") for row in rows}):
        group = [row for row in rows if row.get("cluster_label") == label]
        evaluated = [row for row in group if row.get("status") == "evaluated"]
        clusters.append(
            {
                "cluster_label": label,
                "candidate_count": len(group),
                "average_total_delta": round(statistics.mean([row["metrics"]["total_delta"] for row in evaluated]), 4) if evaluated else 0,
                "average_robust_score": round(statistics.mean([row["robust_score"] for row in evaluated]), 4) if evaluated else 0,
                "average_min_hand_delta": round(statistics.mean([row["metrics"]["min_hand_delta"] for row in evaluated]), 4) if evaluated else 0,
                "count_loss_2000_sum": sum(row["metrics"].get("count_loss_2000", 0) for row in evaluated),
                "best_candidate_id": max(evaluated, key=lambda row: row.get("robust_score", -999999999))["trial_id"] if evaluated else None,
                "worst_candidate_id": min(evaluated, key=lambda row: row.get("robust_score", 999999999))["trial_id"] if evaluated else None,
                "parents_selected_count": 0,
            }
        )
    return rows, clusters


def risk_gate(row: dict) -> bool:
    m = row.get("metrics", {})
    costly_raise_fold = (
        m.get("raise_fold_big_loss_count", 0) > 0
        and m.get("largest_raise_fold_loss", 0) < -1800
    )
    return (
        row.get("status") == "evaluated"
        and row.get("hard_gate_passed") is True
        and m.get("decide_timeout_count", 0) == 0
        and m.get("match_worker_timeout_count", 0) == 0
        and m.get("match_worker_no_result_count", 0) == 0
        and m.get("error_count", 999) == 0
        and m.get("timeout_count", 999) == 0
        and row.get("robust_score", m.get("robust_score", -999999999)) > -99999
        and m.get("hands_played", 0) > 0
        and m.get("bust_count", 999) == 0
        and m.get("count_loss_2000", 999) <= 1
        and m.get("min_hand_delta", -999999) >= -2600
        and not costly_raise_fold
        and m.get("count_all_in_loss", 999) == 0
    )


def select_parents(rows: list[dict], clusters: list[dict]) -> list[dict]:
    evaluated = [
        row for row in rows
        if row.get("label") != "reject"
        and row.get("metrics", {}).get("decide_timeout_count", 0) == 0
        and row.get("metrics", {}).get("match_worker_timeout_count", 0) == 0
        and row.get("metrics", {}).get("match_worker_no_result_count", 0) == 0
        and row.get("metrics", {}).get("error_count", 999) == 0
        and row.get("metrics", {}).get("timeout_count", 999) == 0
        and row.get("robust_score", -999999999) > -99999
        and risk_gate(row)
    ]
    selected = []
    def add(items, limit):
        for item in items:
            if item["trial_id"] not in {row["trial_id"] for row in selected}:
                selected.append(item)
            if len(selected) >= limit:
                return
    add(sorted(evaluated, key=lambda row: row.get("robust_score", -999999999), reverse=True), 5)
    add(sorted([row for row in evaluated if row.get("cluster_label") == "safety_baseline_like"], key=lambda row: row.get("robust_score", -999999999), reverse=True), 8)
    add(sorted([row for row in evaluated if row.get("cluster_label") == "independent_region"], key=lambda row: row.get("robust_score", -999999999), reverse=True), 11)
    add(sorted([row for row in evaluated if row.get("cluster_label") == "baseline_like"], key=lambda row: row.get("min_hand_delta", -999999), reverse=True), 13)
    add(sorted(evaluated, key=lambda row: (row["metrics"].get("min_hand_delta", -999999), row.get("robust_score", -999999999)), reverse=True), 15)
    selected_ids = {row["trial_id"] for row in selected}
    for cluster in clusters:
        cluster["parents_selected_count"] = sum(1 for row in selected if row.get("cluster_label") == cluster["cluster_label"])
    return selected


def label_against(row: dict, baseline: dict, smoke: dict) -> dict:
    metrics = row.get("metrics", row)
    baseline_m = baseline.get("metrics", baseline)
    smoke_m = smoke.get("metrics", smoke)
    reason_codes = []
    label = "reject"
    if not row.get("hard_gate_passed", True):
        reason_codes.append("hard_gate_failed")
    if metrics.get("error_count", 0) > 0:
        reason_codes.append("error_count")
    if metrics.get("bust_count", 0) > 0:
        reason_codes.append("bust_count")
    if metrics.get("count_loss_2000", 0) >= 3:
        reason_codes.append("count_loss_2000")
    if metrics.get("min_hand_delta", 0) < -3500:
        reason_codes.append("min_hand_delta")
    if metrics.get("raise_fold_big_loss_count", 0) >= 3:
        reason_codes.append("raise_fold_big_loss_count")
    beats_baseline = metrics.get("total_delta", -999999999) > baseline_m.get("total_delta", 999999999) and metrics.get("robust_score", -999999999) > baseline_m.get("robust_score", 999999999)
    beats_smoke = metrics.get("total_delta", -999999999) > smoke_m.get("total_delta", 999999999) or metrics.get("robust_score", -999999999) > smoke_m.get("robust_score", 999999999)
    if not beats_baseline:
        reason_codes.append("baseline_comparison")
    if not reason_codes and metrics.get("positive_seed_rate", 0) >= 0.40:
        label = "candidate"
        if beats_smoke and metrics.get("count_loss_2000", 99) <= 1 and metrics.get("min_hand_delta", -999999) >= -2500 and metrics.get("raise_fold_big_loss_count", 99) <= 1 and metrics.get("positive_seed_rate", 0) >= 0.50:
            label = "finalist"
            if (
                metrics.get("total_delta", -1) > 0
                and metrics.get("bust_count", 1) == 0
                and metrics.get("count_loss_2000", 1) == 0
                and metrics.get("min_hand_delta", -999999) >= -2200
                and metrics.get("raise_fold_big_loss_count", 1) == 0
                and metrics.get("positive_seed_rate", 0) >= 0.55
                and metrics.get("positive_pool_rate", 0) >= 0.50
                and metrics.get("count_loss_1000", 0) <= baseline_m.get("count_loss_1000", 0) + 2
                and metrics.get("bottom_rank_count", 0) <= baseline_m.get("bottom_rank_count", 0)
            ):
                label = "apply_candidate"
    return {"label": label, "reason_codes": reason_codes, "beats_patch2_baseline": beats_baseline, "beats_safety_baseline": beats_smoke}


def write_cycle_outputs(cycle_dir: Path, rows: list[dict], clusters: list[dict], parents: list[dict]) -> None:
    cycle_dir.mkdir(parents=True, exist_ok=True)
    for row in rows:
        TUNER.append_jsonl(cycle_dir / "trials.jsonl", row)
    flat = [flatten_trial(row) for row in rows]
    write_csv(cycle_dir / "summary.csv", flat)
    write_json(cycle_dir / "cluster_summary.json", clusters)
    write_csv(cycle_dir / "cluster_summary.csv", clusters)
    write_json(cycle_dir / "parents_for_next_cycle.json", [{"trial_id": row["trial_id"], "params": row["params"], "cluster_label": row.get("cluster_label"), "robust_score": row.get("robust_score")} for row in parents])
    top = sorted([row for row in rows if row.get("status") == "evaluated"], key=lambda row: row.get("robust_score", -999999999), reverse=True)
    best = top[0] if top else {}
    write_json(
        cycle_dir / "best_config.json",
        {
            "best_trial": best.get("trial_id"),
            "best_params": best.get("params"),
            "top_trials": [flatten_trial(row) for row in top[:10]],
        },
    )
    report = [
        f"# Cycle {cycle_dir.name.split('_')[-1]} Report",
        "",
        md_table(
            ["metric", "value"],
            [["trials", len(rows)], ["evaluated", sum(1 for row in rows if row.get("status") == "evaluated")], ["parents", len(parents)]],
        ),
        "",
        md_table(
            ["trial_id", "profile", "cluster", "robust_score", "total_delta", "min_hand_delta", "count_loss_2000", "label"],
            [[row.get("trial_id"), row.get("profile"), row.get("cluster_label"), row.get("robust_score"), row.get("metrics", {}).get("total_delta"), row.get("metrics", {}).get("min_hand_delta"), row.get("metrics", {}).get("count_loss_2000"), row.get("label")] for row in top[:20]],
        ),
        "",
    ]
    (cycle_dir / "cycle-report.md").write_text("\n".join(report), encoding="utf-8")


def load_existing_cycle_rows(root: Path) -> list[dict]:
    rows = []
    for path in sorted((root / "search_cycles").glob("cycle_*/trials.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_existing_parents(root: Path) -> list[dict]:
    paths = sorted((root / "search_cycles").glob("cycle_*/parents_for_next_cycle.json"))
    if not paths:
        return []
    return read_json(paths[-1], [])


def revalidate_parent_sources(
    root: Path,
    args: argparse.Namespace,
    prior_rows: list[dict],
    passing_rows: list[dict],
    tiers: dict,
    base_config: dict,
) -> list[dict]:
    out_dir = root / "candidate_pool" / "parent_revalidation"
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed + 77)
    ordered = sorted(
        [row for row in prior_rows if row.get("status") == "evaluated" and row.get("metrics", {}).get("error_count", 0) == 0],
        key=lambda row: row.get("robust_score", -999999999),
        reverse=True,
    )
    results = []
    parents = []
    for index, source_row in enumerate(ordered[:8], start=1):
        trial_name = TMP_PREFIX + f"parent_revalidation_{index:04d}"
        pools = build_pools(trial_name, passing_rows, tiers, rng, False)
        strong_pool = {"strong_reference_pool": pools["strong_reference_pool"]} if "strong_reference_pool" in pools else dict(list(pools.items())[:1])
        trial_dir = create_config_bot(trial_name, source_row["params"], base_config)
        try:
            metrics = run_candidate_pools(
                trial_name,
                strong_pool,
                False,
                trial_name,
                spec={"seeds": [3201], "rounds": 1, "hands": 80},
                match_worker_timeout_s=args.match_worker_timeout_s,
            )
        finally:
            cleanup_temp_bot(trial_name)
        status, reason_codes = evaluation_status_from_metrics(metrics)
        row = {
            "trial_id": f"parent_{source_row['trial_id']}",
            "source_trial_id": source_row["trial_id"],
            "params": source_row["params"],
            "status": status,
            "hard_gate_passed": source_row.get("hard_gate_passed", True),
            "metrics": metrics,
            "robust_score": metrics["robust_score"],
            "selection_score": metrics["selection_score"],
            "label": "candidate",
            "parent_revalidation_passed": False,
            "reason_codes": reason_codes,
        }
        if not risk_gate(row):
            row["label"] = "reject"
        else:
            row["parent_revalidation_passed"] = True
        results.append(row)
        if risk_gate(row):
            parents.append(row)
        if len(parents) >= 3:
            break
    write_json(out_dir / "parent_revalidation.json", results)
    write_csv(out_dir / "parent_revalidation.csv", [flatten_trial(row) for row in results])
    write_json(out_dir / "validated_parents.json", [{"trial_id": row["trial_id"], "source_trial_id": row.get("source_trial_id"), "params": row["params"], "robust_score": row["robust_score"]} for row in parents])
    return parents


def run_cycles(
    root: Path,
    args: argparse.Namespace,
    passing_rows: list[dict],
    tiers: dict,
    base_config: dict,
    base_params: dict,
    safety_baseline_params: dict,
    deadline: float,
    state: dict,
    checkpoint_history: list[dict],
) -> tuple[list[dict], list[dict]]:
    python_exe = default_python()
    rng = random.Random(args.seed)
    all_rows = load_existing_cycle_rows(root) if args.resume else []
    parents = load_existing_parents(root) if args.resume else []
    seen = {params_key(row["params"]) for row in all_rows if row.get("params")}
    completed_cycle_dirs = sorted(path for path in (root / "search_cycles").glob("cycle_*") if (path / "trials.jsonl").exists()) if args.resume else []
    start_cycle = len(completed_cycle_dirs)
    if args.resume and state.get("search_halted_unsafe_next_action"):
        return all_rows, []
    rebuilding_invalid_cycle = invalidated_cycle_exists(root, start_cycle)
    if rebuilding_invalid_cycle:
        state["parent_revalidation_status"] = "pending"
        state["pending_parent_results_usable"] = False
        save_state(root, state)
        parents = revalidate_parent_sources(root, args, all_rows, passing_rows, tiers, base_config)
    elif start_cycle >= 2 and not parents:
        state["parent_revalidation_status"] = "pending"
        state["pending_parent_results_usable"] = False
        save_state(root, state)
        parents = revalidate_parent_sources(root, args, all_rows, passing_rows, tiers, base_config)
    if rebuilding_invalid_cycle:
        parents = [row for row in parents if row.get("parent_revalidation_passed") is True and risk_gate(row)]
    if start_cycle >= 2:
        state["parent_revalidation_status"] = "completed"
        state["pending_parent_results_usable"] = False
        save_state(root, state)
        checkpoint_result = checkpoint(root, "parent-revalidation", args, state, all_rows, parents)
        checkpoint_history.append(checkpoint_result)
        if checkpoint_result.get("stop_long_run") and args.require_push_checkpoint:
            state["stop_reason"] = "checkpoint_required_before_more_tests"
            state["checkpoint_blocked"] = True
            save_state(root, state)
            return all_rows, []
    if start_cycle >= 2 and not parents:
        state["campaign_complete"] = False
        state["stop_reason"] = "no_valid_parent_after_revalidation"
        state["remaining_stages"] = ["cycle_2_rebuild"]
        save_state(root, state)
        append_log(
            root,
            [
                "Cycle rebuild halted:",
                "- status: no_valid_parent_after_revalidation",
                "- source_cycles_checked: cycle_0, cycle_1",
                "- next_action: no cycle generated",
                "",
            ],
        )
        return all_rows, []
    for cycle in range(start_cycle, args.max_cycles):
        if time.time() > deadline:
            break
        cycle_dir = root / "search_cycles" / f"cycle_{cycle}"
        cycle_dir.mkdir(parents=True, exist_ok=True)
        pools = build_pools("PLACEHOLDER", passing_rows, tiers, rng, args.quick)
        candidate_path = cycle_dir / "candidate_specs.json"
        if candidate_path.exists() and args.resume:
            candidate_specs = read_json(candidate_path, [])
        else:
            if invalidated_cycle_exists(root, cycle) and parents:
                candidate_specs = generate_rebuild_candidates(args.population_per_cycle, rng, parents, seen)
            else:
                candidate_specs = generate_candidates(cycle, args.population_per_cycle, rng, base_params, safety_baseline_params, [row["params"] for row in parents], seen)
            write_json(candidate_path, candidate_specs)
        partial_path = cycle_dir / "trials.partial.jsonl"
        rows = []
        if partial_path.exists() and args.resume:
            rows = [json.loads(line) for line in partial_path.read_text(encoding="utf-8").splitlines() if line.strip()]
            all_rows.extend(rows)
        completed_ids = {row["trial_id"] for row in rows}
        for index, spec in enumerate(candidate_specs, start=1):
            if time.time() > deadline:
                break
            trial_id = f"c{cycle}_{index:04d}"
            if trial_id in completed_ids:
                continue
            trial_pools = {}
            for name, bots in pools.items():
                trial_pools[name] = [spec_bot if (spec_bot := bot) != "PLACEHOLDER" else TMP_PREFIX + trial_id for bot in bots]
                if TMP_PREFIX + trial_id not in trial_pools[name]:
                    trial_pools[name].insert(0, TMP_PREFIX + trial_id)
            row = evaluate_candidate(trial_id, spec["params"], spec["profile"], base_config, python_exe, trial_pools, args.quick, cycle_dir, args.match_worker_timeout_s)
            rows.append(row)
            all_rows.append(row)
            TUNER.append_jsonl(partial_path, row)
            write_json(root / "artifacts" / "latest_trial_progress.json", {"last_trial": trial_id, "cycles_completed": cycle, "total_trials_evaluated": len(all_rows), "campaign_complete": False})
        rows, clusters = cluster_trials(rows, base_params, safety_baseline_params)
        for row in rows:
            if risk_gate(row):
                row["label"] = "candidate"
                row.setdefault("reason_codes", [])
            else:
                row["label"] = "reject"
                reasons = row.setdefault("reason_codes", [])
                if row.get("metrics", {}).get("decide_timeout_count", 0) > 0 and "decide_timeout" not in reasons:
                    reasons.append("decide_timeout")
                if row.get("metrics", {}).get("match_worker_timeout_count", 0) > 0 and "match_worker_timeout" not in reasons:
                    reasons.append("match_worker_timeout")
                if row.get("metrics", {}).get("match_worker_no_result_count", 0) > 0 and "match_worker_no_result" not in reasons:
                    reasons.append("match_worker_no_result")
                if row.get("metrics", {}).get("error_count", 0) > 0 and "match_error" not in reasons:
                    reasons.append("match_error")
                if row.get("metrics", {}).get("hands_played", 0) <= 0 and "no_hands_played" not in reasons:
                    reasons.append("no_hands_played")
                if row.get("metrics", {}).get("bust_count", 0) > 0 and "bust_count" not in reasons:
                    reasons.append("bust_count")
                if row.get("metrics", {}).get("min_hand_delta", 0) < -2600 and "min_hand_delta" not in reasons:
                    reasons.append("min_hand_delta")
                if row.get("metrics", {}).get("count_loss_2000", 0) > 1 and "count_loss_2000" not in reasons:
                    reasons.append("count_loss_2000")
                if (
                    row.get("metrics", {}).get("raise_fold_big_loss_count", 0) > 0
                    and row.get("metrics", {}).get("largest_raise_fold_loss", 0) < -1800
                    and "raise_fold_big_loss" not in reasons
                ):
                    reasons.append("raise_fold_big_loss")
                if row.get("metrics", {}).get("count_all_in_loss", 0) > 0 and "all_in_loss" not in reasons:
                    reasons.append("all_in_loss")
        parents = select_parents(rows, clusters)
        write_cycle_outputs(cycle_dir, rows, clusters, parents)
        state["cycles_completed"] = cycle + 1
        state["total_trials_evaluated"] = len(all_rows)
        state["campaign_complete"] = False
        post_cycle_action = decide_next_action(state, all_rows, parents, args=args)
        state["search_halted_no_valid_parent"] = post_cycle_action["next_action"] in {
            "structural_patch_needed",
            "expand_param_space_or_relax_slightly",
        }
        state["search_halted_unsafe_next_action"] = (
            not post_cycle_action["safe_to_continue_search"]
            and post_cycle_action["next_action"] != "run_medium_holdout_validation"
        )
        if state["search_halted_unsafe_next_action"]:
            state["stop_reason"] = post_cycle_action["next_action"]
            state["remaining_stages"] = [
                "structural_patch_or_parameter_space_update",
                "intermediate_validation",
                "medium_holdout",
                "long_holdout",
                "stress_validation",
            ]
        else:
            state["stop_reason"] = "running"
        save_state(root, state)
        append_log(
            root,
            [
                f"Cycle {cycle} rule decision:",
                f"- status: {'has_candidate' if parents else 'no_candidate'}",
                "- metrics used: robust_score, total_delta, min_hand_delta, count_loss_2000, bust_count",
                f"- next_cycle_sampling_plan: parents={len(parents)}",
                "",
            ],
        )
        checkpoint_result = checkpoint(root, f"cycle-{cycle}-search", args, state, all_rows, parents)
        checkpoint_history.append(checkpoint_result)
        if checkpoint_result.get("stop_long_run") and args.require_push_checkpoint:
            state["stop_reason"] = "checkpoint_required_before_more_tests"
            state["checkpoint_blocked"] = True
            save_state(root, state)
            break
        if state["search_halted_unsafe_next_action"]:
            break
    return all_rows, parents


def evaluate_named_config(name: str, params: dict, base_config: dict, pools: dict[str, list[str]], quick: bool, output_dir: Path | None = None, match_worker_timeout_s: int | None = None) -> dict:
    trial_dir = create_config_bot(name, params, base_config)
    try:
        metrics = run_candidate_pools(name, pools, quick, name, save_dir=output_dir, match_worker_timeout_s=match_worker_timeout_s)
        status, reason_codes = evaluation_status_from_metrics(metrics)
        return {"trial_id": name, "trial_bot": name, "params": params, "status": status, "reason_codes": reason_codes, "hard_gate_passed": True, "metrics": metrics, "selection_score": metrics["selection_score"], "robust_score": metrics["robust_score"]}
    finally:
        if name.startswith("_tmp_"):
            cleanup_temp_bot(name)


def run_validation_set(
    root: Path,
    name: str,
    candidates: list[dict],
    passing_rows: list[dict],
    tiers: dict,
    base_config: dict,
    quick: bool,
    seed: int,
    limit: int,
    spec: dict,
    save_logs: bool = False,
    logs_base_dir: Path | None = None,
    match_worker_timeout_s: int | None = None,
) -> list[dict]:
    out_dir = root / name
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    selected = candidates[:limit]
    rows = []
    for index, candidate in enumerate(selected, start=1):
        trial_name = TMP_PREFIX + f"{name.replace('/', '_')}_{index:04d}"
        short_trial = f"f_{index:04d}"
        pools = build_pools(trial_name, passing_rows, tiers, rng, quick)
        trial_dir = create_config_bot(trial_name, candidate["params"], base_config)
        try:
            metrics = run_candidate_pools(
                trial_name,
                pools,
                quick,
                trial_name,
                save_dir=(logs_base_dir / short_trial) if (save_logs and logs_base_dir) else ((out_dir / "full_logs" / trial_name) if save_logs else None),
                spec=spec,
                match_worker_timeout_s=match_worker_timeout_s,
            )
            status, reason_codes = evaluation_status_from_metrics(metrics)
            row = {"trial_id": trial_name, "trial_bot": trial_name, "params": candidate["params"], "status": status, "reason_codes": reason_codes, "hard_gate_passed": True, "metrics": metrics, "selection_score": metrics["selection_score"], "robust_score": metrics["robust_score"]}
        finally:
            cleanup_temp_bot(trial_name)
        row["source_trial_id"] = candidate.get("trial_id")
        row["source_cycle"] = candidate.get("source_cycle")
        row["cluster_label"] = candidate.get("cluster_label")
        rows.append(row)
    write_json(out_dir / f"{name.replace('/', '-')}_results.json", rows)
    write_csv(out_dir / f"{name.replace('/', '-')}_results.csv", [flatten_trial(row) for row in rows])
    (out_dir / f"{name.replace('/', '-')}-report.md").write_text(
        "# Validation Report\n\n" + md_table(
            ["trial_id", "source_trial_id", "robust_score", "total_delta", "min_hand_delta", "count_loss_2000"],
            [[row["trial_id"], row.get("source_trial_id"), row.get("robust_score"), row["metrics"].get("total_delta"), row["metrics"].get("min_hand_delta"), row["metrics"].get("count_loss_2000")] for row in rows],
        ) + "\n",
        encoding="utf-8",
    )
    return rows


def top_candidates(rows: list[dict], limit: int) -> list[dict]:
    evaluated = [row for row in rows if row.get("status") == "evaluated" and risk_gate(row)]
    ordered = sorted(evaluated, key=lambda row: row.get("robust_score", -999999999), reverse=True)
    unique = []
    seen = set()
    for row in ordered:
        key = params_key(row["params"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
        if len(unique) >= limit:
            break
    return unique


def build_final_reports(root: Path, args: argparse.Namespace, state: dict, discovery: dict, baseline: dict, cycle_rows: list[dict], intermediate: list[dict], medium: list[dict], long_rows: list[dict], stress: list[dict], base_params: dict, safety_baseline_params: dict) -> dict:
    all_final = medium + long_rows + stress + intermediate + cycle_rows
    preferred = long_rows or medium or intermediate or cycle_rows
    best = max([row for row in preferred if row.get("status") == "evaluated"], key=lambda row: row.get("robust_score", -999999999), default={})
    best_label = best.get("label") or "reject"
    apply_exists = best_label == "apply_candidate" or any(row.get("label") == "apply_candidate" for row in all_final)
    payload = {
        "campaign_name": args.campaign_name,
        "campaign_complete": state.get("campaign_complete", False),
        "stop_reason": state.get("stop_reason"),
        "run_mode": args.run_mode,
        "official_decide_timeout_s": OFFICIAL_DECIDE_TIMEOUT_S,
        "match_worker_timeout_s": reported_match_worker_timeout_s(args),
        "time_budget_hours_requested": args.time_budget_hours,
        "quick": bool(args.quick),
        "max_cycles": args.max_cycles,
        "population_per_cycle": args.population_per_cycle,
        "local_bots_discovered": len(discovery.get("rows", [])),
        "validator_passing_bots": len(discovery.get("passing", [])),
        "bot_league_baseline_completed": bool(baseline),
        "cycles_completed": state.get("cycles_completed", 0),
        "total_trials_evaluated": state.get("total_trials_evaluated", len(cycle_rows)),
        "intermediate_candidates_evaluated": len(intermediate),
        "medium_holdout_configs": len(medium),
        "long_holdout_configs": len(long_rows),
        "stress_validation_configs": len(stress),
        "intermediate_validation_completed": bool(state.get("intermediate_validation_completed")),
        "medium_holdout_completed": bool(state.get("medium_holdout_completed")),
        "long_holdout_attempted": bool(state.get("long_holdout_attempted")),
        "stress_validation_attempted": bool(state.get("stress_validation_attempted")),
        "apply_candidate_exists": apply_exists,
        "best_candidate_id": best.get("trial_id"),
        "best_candidate_source_cycle": best.get("source_cycle"),
        "best_candidate_cluster_label": best.get("cluster_label"),
        "best_candidate_label": best_label,
        "beats_patch2_baseline": best.get("beats_patch2_baseline", False),
        "beats_safety_baseline": best.get("beats_safety_baseline", False),
        "best_candidate_metrics": best.get("metrics", {}),
        "run_scale_check": state.get("run_scale_check", {}),
        "formal_bot_modified": False,
        "best_config_path": str((root / "reports" / "best_config.json").relative_to(ROOT)) if best else None,
    }
    if best:
        best_config = load_base_config()
        best_config.update(best["params"])
        write_json(root / "reports" / "best_config.json", {"best_candidate_id": best.get("trial_id"), "best_params": best["params"], "best_config": best_config})
    write_json(root / "reports" / "final-campaign-report.json", payload)
    md = render_final_markdown(root, args, payload, discovery, baseline, cycle_rows, intermediate, medium, long_rows, stress, best, base_params, safety_baseline_params)
    (root / "reports" / "final-campaign-report.md").write_text(md, encoding="utf-8")
    return payload


def render_final_markdown(root: Path, args: argparse.Namespace, payload: dict, discovery: dict, baseline: dict, cycle_rows: list[dict], intermediate: list[dict], medium: list[dict], long_rows: list[dict], stress: list[dict], best: dict, base_params: dict, safety_baseline_params: dict) -> str:
    cycle_summary = []
    for cycle_dir in sorted((root / "search_cycles").glob("cycle_*")):
        rows = [json.loads(line) for line in (cycle_dir / "trials.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()] if (cycle_dir / "trials.jsonl").exists() else []
        evaluated = [row for row in rows if row.get("status") == "evaluated"]
        top = max(evaluated, key=lambda row: row.get("robust_score", -999999999), default={})
        cycle_summary.append([cycle_dir.name, len(rows), ",".join(sorted({row.get("profile", "") for row in rows})), top.get("trial_id"), top.get("robust_score"), top.get("metrics", {}).get("total_delta"), sum(1 for row in rows if row.get("label") == "candidate"), sum(1 for row in rows if row.get("label") == "finalist"), sum(1 for row in rows if row.get("label") == "apply_candidate")])
    best_metrics = best.get("metrics", {}) if best else {}
    diff = {}
    if best:
        for key in sorted(PARAM_RANGES):
            if best["params"].get(key) != base_params.get(key):
                diff[key] = best["params"].get(key)
    lines = [
        "# MyBot 2.2 First Safety Tuning Campaign Report",
        "",
        "## Scope",
        f"- campaign name: {args.campaign_name}",
        f"- run mode: {payload.get('run_mode')}",
        f"- official_decide_timeout_s: {payload.get('official_decide_timeout_s')}",
        f"- match_worker_timeout_s: {payload.get('match_worker_timeout_s')}",
        f"- time budget: {args.time_budget_hours}",
        f"- max cycles: {args.max_cycles}",
        f"- local bot count: {payload['local_bots_discovered']}",
        f"- validator-passing bot count: {payload['validator_passing_bots']}",
        "- no automatic bot.py modification",
        "",
        "## Run Scale Check",
        md_table(
            ["metric", "required", "actual", "pass"],
            [[key, "run_mode policy", value, value] for key, value in payload.get("run_scale_check", {}).items()],
        ),
        "",
        "## Bot Discovery Summary",
        md_table([ "metric", "value" ], [["local_bots_discovered", payload["local_bots_discovered"]], ["validator_passing_bots", payload["validator_passing_bots"]]]),
        "",
        "## Bot League Baseline",
        md_table(["metric", "value"], [["completed", bool(baseline)], ["league_bots", len((baseline or {}).get("bots", []))]]),
        "",
        "## Search Cycle Summary",
        md_table(["cycle", "population", "profiles used", "best_trial", "best_robust_score", "best_total_delta", "candidates", "finalists", "apply_candidates"], cycle_summary),
        "",
        "## Cluster Summary Across Cycles",
        "Cluster files are stored under search_cycles/cycle_*/cluster_summary.csv.",
        "",
        "## Intermediate Validation Results",
        md_table(["trial_id", "robust_score", "total_delta", "min_hand_delta"], [[row.get("trial_id"), row.get("robust_score"), row.get("metrics", {}).get("total_delta"), row.get("metrics", {}).get("min_hand_delta")] for row in intermediate[:20]]),
        "",
        "## Medium Holdout Results",
        md_table(["trial_id", "robust_score", "total_delta", "min_hand_delta"], [[row.get("trial_id"), row.get("robust_score"), row.get("metrics", {}).get("total_delta"), row.get("metrics", {}).get("min_hand_delta")] for row in medium[:20]]),
        "",
        "## Long Holdout Results",
        md_table(["trial_id", "robust_score", "total_delta", "min_hand_delta"], [[row.get("trial_id"), row.get("robust_score"), row.get("metrics", {}).get("total_delta"), row.get("metrics", {}).get("min_hand_delta")] for row in long_rows[:20]]),
        "",
        "## Stress Validation Results",
        md_table(["trial_id", "robust_score", "total_delta", "min_hand_delta"], [[row.get("trial_id"), row.get("robust_score"), row.get("metrics", {}).get("total_delta"), row.get("metrics", {}).get("min_hand_delta")] for row in stress[:20]]),
        "",
        "## Baseline Comparison",
        md_table(["id", "total_delta", "robust_score", "positive_seed_rate", "positive_pool_rate", "bust_count", "min_hand_delta", "count_loss_1000", "count_loss_2000", "raise_fold_big_loss_count", "bottom_rank_count", "count_win_1000", "count_win_2000"], [["best", best_metrics.get("total_delta"), best_metrics.get("robust_score"), best_metrics.get("positive_seed_rate"), best_metrics.get("positive_pool_rate"), best_metrics.get("bust_count"), best_metrics.get("min_hand_delta"), best_metrics.get("count_loss_1000"), best_metrics.get("count_loss_2000"), best_metrics.get("raise_fold_big_loss_count"), best_metrics.get("bottom_rank_count"), best_metrics.get("count_win_1000"), best_metrics.get("count_win_2000")]]),
        "",
        "## Final Labels",
        md_table(["trial_id", "label", "robust_score", "total_delta"], [[row.get("trial_id"), row.get("label"), row.get("robust_score"), row.get("metrics", {}).get("total_delta")] for row in sorted([r for r in cycle_rows + intermediate + medium + long_rows + stress if r.get("status") == "evaluated"], key=lambda r: r.get("robust_score", -999999999), reverse=True)[:30]]),
        "",
        "## Best Candidate Config Diff",
        "```json",
        json.dumps(diff, ensure_ascii=False, indent=2),
        "```",
        "",
        "## Top 30 Biggest Loss Hands For Best Candidate",
        "Stored in full logs when generated.",
        "",
        "## Top 30 Biggest Win Hands For Best Candidate",
        "Stored in full logs when generated.",
        "",
        "## Apply Candidate Status",
        f"- apply_candidate_exists: {payload['apply_candidate_exists']}",
        f"- best_candidate_id: {payload.get('best_candidate_id')}",
        f"- best_label: {payload.get('best_candidate_label')}",
        f"- beats_source_baseline: {payload.get('beats_patch2_baseline')}",
        f"- beats_safety_baseline: {payload.get('beats_safety_baseline')}",
        "- formal_bot_modified: false",
        f"- best_config_path: {payload.get('best_config_path')}",
        "",
        "## Files Written",
        "- campaign_state.json",
        "- campaign_log.md",
        "- bot_discovery/",
        "- bot_league_baseline/",
        "- search_cycles/",
        "- intermediate_validation/",
        "- final_validation/",
        "- stress_validation/",
        "- reports/final-campaign-report.md",
        "- reports/final-campaign-report.json",
        "- compact_summary.md",
        "- next_action.json",
        "",
    ]
    return "\n".join(lines)


def write_tuning_summary(root: Path, rows: list[dict], parents: list[dict], next_action: dict) -> None:
    evaluated = [row for row in rows if row.get("status") == "evaluated"]
    best = max(evaluated, key=lambda row: row.get("robust_score", -999999999), default={})
    metrics = best.get("metrics", {})
    reject_counts = summary_reject_counts(rows)
    reference = {
        "valid_parent_count": 0,
        "worst_min_hand_delta": -9625,
        "timeout_count": 0,
        "source": "mybot_2_1 autotune_campaign_9701 compact_summary and rebuilt cycle_2",
    }
    lines = [
        "# MyBot 2.2 First Safety Tuning Summary",
        "",
        "## 1. 本轮目标",
        "",
        "本轮只验证 MyBot 2.2 灾难风险变量下的尾部风险筛选效果，不以最高 `total_delta` 作为首要选择标准。",
        "",
        "## 2. 与 MyBot 2.1 cycle_2 的对比",
        "",
        "| metric | MyBot 2.1 cycle_2 reference | MyBot 2.2 best evaluated |",
        "|---|---:|---:|",
        f"| valid_parent_count | {reference['valid_parent_count']} | {len(parents)} |",
        f"| bust_count | recorded in source cycle outputs | {metrics.get('bust_count')} |",
        f"| worst_min_hand_delta | {reference['worst_min_hand_delta']} | {metrics.get('min_hand_delta')} |",
        f"| count_loss_2000 | recorded in source cycle outputs | {metrics.get('count_loss_2000')} |",
        f"| raise_fold_big_loss_count | recorded in source cycle outputs | {metrics.get('raise_fold_big_loss_count')} |",
        f"| timeout_count | {reference['timeout_count']} | {metrics.get('timeout_count')} |",
        f"| total_trials_evaluated | 104 campaign rows recorded | {len(rows)} |",
        "",
        "## 3. 最好 candidate",
        "",
        f"- trial_id: {best.get('trial_id')}",
        f"- profile: {best.get('profile')}",
        f"- robust_score: {best.get('robust_score')}",
        f"- total_delta: {metrics.get('total_delta')}",
        f"- min_hand_delta: {metrics.get('min_hand_delta')}",
        f"- count_loss_2000: {metrics.get('count_loss_2000')}",
        f"- bust_count: {metrics.get('bust_count')}",
        f"- raise_fold_big_loss_count: {metrics.get('raise_fold_big_loss_count')}",
        f"- positive_seed_rate: {metrics.get('positive_seed_rate')}",
        f"- label: {best.get('label')}",
        "",
        "## 4. 失败原因",
        "",
        *[f"- {key}: {value}" for key, value in reject_counts.items()],
        "",
        "## 5. 下一步",
        "",
        f"- next_action: {next_action.get('next_action')}",
        f"- reason: {next_action.get('reason')}",
        f"- safe_to_continue_search: {str(bool(next_action.get('safe_to_continue_search'))).lower()}",
        "- 此轮不会自动执行 medium holdout、long holdout、stress validation 或 best config 应用。",
        "",
        f"- reference_source: {reference['source']}",
    ]
    (root / "tuning-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    root = campaign_root(args.campaign_name)
    ensure_dirs(root)
    state = load_state(root)
    checkpoint_history: list[dict] = []
    if args.run_mode == "report_only":
        report_state = dict(state)
        report_state["run_mode"] = "report_only"
        report_state["official_decide_timeout_s"] = OFFICIAL_DECIDE_TIMEOUT_S
        report_state["match_worker_timeout_s"] = reported_match_worker_timeout_s(args)
        write_compact_outputs(root, args, report_state)
        checkpoint_result = None
        if args.commit_checkpoints or args.push_checkpoints:
            checkpoint_result = checkpoint(
                root,
                "compact-summary",
                args,
                report_state,
                persist_state=False,
                cleanup_runtime=False,
            )
        print(json.dumps({"next_action": read_json(root / "next_action.json", {}), "checkpoint": checkpoint_result}, ensure_ascii=False))
        return 0
    cleanup_stale_runtime_artifacts()
    write_campaign_readme(root, args)
    state.update(
        {
            "campaign_complete": False,
            "stop_reason": "running",
            "recovery_status": "active",
            "run_mode": args.run_mode,
            "official_decide_timeout_s": OFFICIAL_DECIDE_TIMEOUT_S,
            "match_worker_timeout_s": reported_match_worker_timeout_s(args),
            "require_push_checkpoint": bool(args.require_push_checkpoint),
            "time_budget_hours_requested": args.time_budget_hours,
            "quick": bool(args.quick),
            "max_cycles": args.max_cycles,
            "population_per_cycle": args.population_per_cycle,
        }
    )
    save_state(root, state)
    deadline = time.time() + max(60, args.time_budget_hours * 3600)
    python_exe = default_python()
    base_config = load_base_config()
    base_params = extract_params(base_config)
    safety_baseline_params = load_safety_baseline_params(base_params)
    discovery = {"rows": [], "passing": []}
    baseline = {}
    cycle_rows = []
    parents = []
    intermediate = []
    medium = []
    long_rows = []
    stress = []
    try:
        discovery_path = root / "bot_discovery" / "local_bots.json"
        if args.resume and discovery_path.exists():
            rows = read_json(discovery_path, [])
            discovery = {"rows": rows, "passing": [row for row in rows if row.get("validator_passed")]}
        else:
            discovery = discover_bots(root, python_exe)
        state["local_bots_discovered"] = len(discovery["rows"])
        state["validator_passing_bots"] = len(discovery["passing"])
        mark_stage(state, "bot_discovery")
        save_state(root, state)
        if not (args.resume and discovery_path.exists()):
            result = checkpoint(root, "bot-discovery", args, state)
            checkpoint_history.append(result)
            if result.get("stop_long_run") and args.require_push_checkpoint:
                return 2
    except Exception as exc:
        save_error(root, "bot_discovery", exc)
    try:
        baseline_path = root / "bot_league_baseline" / "baseline_league.json"
        tiers_path = root / "bot_league_baseline" / "bot_strength_tiers.json"
        existing_baseline = read_json(baseline_path, {}) if baseline_path.exists() else {}
        is_full_baseline = (
            existing_baseline.get("config", {}).get("seeds") == [3101, 3102, 3103, 3104, 3105]
            and existing_baseline.get("config", {}).get("rounds") == 4
            and existing_baseline.get("config", {}).get("hands") == 100
        )
        if args.resume and is_full_baseline and tiers_path.exists():
            tier_rows = read_json(tiers_path, [])
            baseline = {
                "league": existing_baseline,
                "tiers": {row["bot_name"]: {"tier": row.get("tier"), "category_guess": row.get("category_guess")} for row in tier_rows},
                "bots": existing_baseline.get("config", {}).get("bots", []),
            }
        else:
            baseline = run_baseline(root, discovery.get("passing", []), args.quick, match_worker_timeout_s=args.match_worker_timeout_s)
        state["bot_league_baseline_completed"] = True
        mark_stage(state, "bot_league_baseline")
        save_state(root, state)
        if not (args.resume and is_full_baseline and tiers_path.exists()):
            result = checkpoint(root, "baseline-league", args, state)
            checkpoint_history.append(result)
            if result.get("stop_long_run") and args.require_push_checkpoint:
                return 2
    except Exception as exc:
        save_error(root, "bot_league_baseline", exc)
        baseline = {"tiers": {}, "bots": []}
    if args.run_mode == "validation_only" and args.validation_stage == "medium_holdout":
        cycle_rows = load_existing_cycle_rows(root)
        parents = load_existing_parents(root)
        top = top_candidates(cycle_rows, 5)
        if not top:
            print(json.dumps({"error": "no valid candidates for medium holdout"}))
            return 1
        logs_base = root / "holdout_full_logs" if args.save_full_logs else None
        medium = run_validation_set(
            root, "final_validation/medium_holdout", top,
            discovery.get("passing", []), baseline.get("tiers", {}),
            base_config, args.quick, args.seed + 201,
            min(2 if not args.quick else 4, len(top)),
            {"seeds": list(range(2251, 2261)), "rounds": 3, "hands": 150},
            save_logs=args.save_full_logs,
            logs_base_dir=logs_base,
            match_worker_timeout_s=args.match_worker_timeout_s,
        )
        state["medium_holdout_completed"] = bool(medium)
        mark_stage(state, "medium_holdout")
        save_state(root, state)
        final_payload = build_final_reports(root, args, state, discovery, baseline, cycle_rows, [], medium, [], [], base_params, safety_baseline_params)
        next_action = write_compact_outputs(root, args, state, cycle_rows, parents, medium)
        write_tuning_summary(root, cycle_rows, parents, next_action)
        final_checkpoint = checkpoint(root, "medium-holdout", args, state, cycle_rows, parents)
        checkpoint_history.append(final_checkpoint)
        print(json.dumps({"report": final_payload, "checkpoint": final_checkpoint, "next_action": next_action}, ensure_ascii=False))
        return 0 if not final_checkpoint.get("stop_long_run") else 2
    try:
        smoke_dir = create_config_bot(SAFETY_BASELINE_NAME, safety_baseline_params, base_config)
        try:
            cycle_rows, parents = run_cycles(
                root,
                args,
                discovery.get("passing", []),
                baseline.get("tiers", {}),
                base_config,
                base_params,
                safety_baseline_params,
                deadline,
                state,
                checkpoint_history,
            )
        finally:
            cleanup_temp_bot(SAFETY_BASELINE_NAME)
        state["cycles_completed"] = len([path for path in (root / "search_cycles").glob("cycle_*") if (path / "trials.jsonl").exists()])
        state["total_trials_evaluated"] = len(cycle_rows)
        mark_stage(state, "search_cycles")
        save_state(root, state)
    except Exception as exc:
        cleanup_temp_bot(SAFETY_BASELINE_NAME)
        save_error(root, "search_cycles", exc)
    if state.get("checkpoint_blocked") and args.require_push_checkpoint:
        return 2
    if state.get("search_halted_unsafe_next_action"):
        state["campaign_complete"] = False
        state["stop_reason"] = state.get("stop_reason", "unsafe_next_action")
        state["remaining_stages"] = [
            "structural_patch_or_parameter_space_update",
            "intermediate_validation",
            "medium_holdout",
            "long_holdout",
            "stress_validation",
        ]
        save_state(root, state)
        final_payload = build_final_reports(root, args, state, discovery, baseline, cycle_rows, [], [], [], [], base_params, safety_baseline_params)
        next_action = write_compact_outputs(root, args, state, cycle_rows, parents)
        write_tuning_summary(root, cycle_rows, parents, next_action)
        final_checkpoint = checkpoint(root, "safe-stop-no-valid-parent", args, state, cycle_rows, parents)
        checkpoint_history.append(final_checkpoint)
        print(json.dumps({"report": final_payload, "checkpoint": final_checkpoint}, ensure_ascii=False))
        return 0 if not final_checkpoint.get("stop_long_run") else 2
    if args.stop_after_cycles or (args.run_mode == "full_campaign" and args.max_cycles <= 2):
        state["campaign_complete"] = False
        state["stop_reason"] = "first_safety_cycles_completed_holdout_pending"
        state["remaining_stages"] = ["medium_holdout_user_confirmation"]
        state["intermediate_validation_completed"] = False
        state["medium_holdout_completed"] = False
        state["long_holdout_attempted"] = False
        state["stress_validation_attempted"] = False
        mark_stage(state, "search_cycles")
        save_state(root, state)
        final_payload = build_final_reports(root, args, state, discovery, baseline, cycle_rows, [], [], [], [], base_params, safety_baseline_params)
        next_action = write_compact_outputs(root, args, state, cycle_rows, parents)
        write_tuning_summary(root, cycle_rows, parents, next_action)
        final_checkpoint = checkpoint(root, "final-report", args, state, cycle_rows, parents)
        checkpoint_history.append(final_checkpoint)
        print(json.dumps(final_payload, ensure_ascii=False))
        return 0
    try:
        candidates = top_candidates(cycle_rows, 32 if not args.quick else 6)
        write_json(root / "candidate_pool" / "candidate_pool.json", [flatten_trial(row) for row in candidates])
        if time.time() < deadline and candidates:
            smoke_dir = create_config_bot(SAFETY_BASELINE_NAME, safety_baseline_params, base_config)
            try:
                intermediate = run_validation_set(
                    root, "intermediate_validation", candidates, discovery.get("passing", []), baseline.get("tiers", {}), base_config, args.quick, args.seed + 101,
                    min(len(candidates), 4 if not args.quick else 4),
                    {"seeds": list(range(3251, 3261)), "rounds": 3, "hands": 120} if not args.quick else {"seeds": [3201], "rounds": 1, "hands": 50},
                    match_worker_timeout_s=args.match_worker_timeout_s,
                )
                state["intermediate_validation_completed"] = bool(intermediate)
                mark_stage(state, "intermediate_validation")
                save_state(root, state)
                result = checkpoint(root, "intermediate-validation", args, state, cycle_rows, parents)
                checkpoint_history.append(result)
                if result.get("stop_long_run") and args.require_push_checkpoint:
                    raise RuntimeError("checkpoint push required before medium holdout")
                medium = run_validation_set(
                    root, "final_validation/medium_holdout", top_candidates(intermediate, 5), discovery.get("passing", []), baseline.get("tiers", {}), base_config, args.quick, args.seed + 201,
                    min(2 if not args.quick else 4, len(intermediate)),
                    {"seeds": list(range(3301, 3311)), "rounds": 3, "hands": 150} if not args.quick else {"seeds": [3201], "rounds": 1, "hands": 50},
                    match_worker_timeout_s=args.match_worker_timeout_s,
                )
                state["medium_holdout_completed"] = bool(medium)
                mark_stage(state, "medium_holdout")
                save_state(root, state)
                result = checkpoint(root, "medium-holdout", args, state, cycle_rows, parents)
                checkpoint_history.append(result)
                if result.get("stop_long_run") and args.require_push_checkpoint:
                    raise RuntimeError("checkpoint push required before long holdout")
                if not args.quick and time.time() < deadline:
                    state["long_holdout_attempted"] = True
                    save_state(root, state)
                    long_rows = run_validation_set(
                        root, "final_validation/long_holdout", top_candidates(medium, 5), discovery.get("passing", []), baseline.get("tiers", {}), base_config, args.quick, args.seed + 301,
                        min(1, len(medium)),
                        {"seeds": list(range(3401, 3421)), "rounds": 4, "hands": 200},
                        save_logs=True,
                        match_worker_timeout_s=args.match_worker_timeout_s,
                    )
                    mark_stage(state, "long_holdout")
                    save_state(root, state)
                    result = checkpoint(root, "long-holdout", args, state, cycle_rows, parents)
                    checkpoint_history.append(result)
                    if result.get("stop_long_run") and args.require_push_checkpoint:
                        raise RuntimeError("checkpoint push required before stress validation")
                if not args.quick and time.time() < deadline:
                    state["stress_validation_attempted"] = True
                    save_state(root, state)
                    stress = run_validation_set(
                        root, "stress_validation", top_candidates(medium + long_rows, 5), discovery.get("passing", []), baseline.get("tiers", {}), base_config, args.quick, args.seed + 401,
                        min(1, len(medium + long_rows)),
                        {"seeds": list(range(3501, 3511)), "rounds": 4, "hands": 200},
                        save_logs=True,
                        match_worker_timeout_s=args.match_worker_timeout_s,
                    )
                    mark_stage(state, "stress_validation")
                    save_state(root, state)
                    result = checkpoint(root, "stress-validation", args, state, cycle_rows, parents)
                    checkpoint_history.append(result)
                    if result.get("stop_long_run") and args.require_push_checkpoint:
                        raise RuntimeError("checkpoint push failed")
            finally:
                cleanup_temp_bot(SAFETY_BASELINE_NAME)
        mark_stage(state, "validation")
        save_state(root, state)
    except Exception as exc:
        cleanup_temp_bot(SAFETY_BASELINE_NAME)
        save_error(root, "validation", exc)
    if args.run_mode == "cycle_rebuild":
        scale_checks = {
            "pending_parent_results_unused": not bool(state.get("pending_parent_results_usable")),
            "parent_revalidation_status_clear": state.get("parent_revalidation_status") in {"pending", "completed"},
            "cycle_2_rebuilt_or_paused": state.get("cycles_completed", 0) >= 3 or state.get("recovery_status") == "paused",
            "no_unhandled_exception": not bool(state.get("unhandled_exception")),
            "checkpoint_push_success": checkpoint_pushes_ok(args, checkpoint_history),
        }
    elif args.run_mode == "smoke":
        scale_checks = {"py_compile_pass": True, "no_long_tests_run": True}
    else:
        scale_checks = {
            "time_budget_hours": args.time_budget_hours >= 5,
            "quick": not args.quick,
            "max_cycles": args.max_cycles >= 4,
            "cycles_completed": state.get("cycles_completed", 0) >= 3,
            "population_per_cycle": args.population_per_cycle >= 48,
            "total_trials_evaluated": state.get("total_trials_evaluated", 0) >= 96,
            "intermediate_validation": bool(state.get("intermediate_validation_completed")),
            "medium_holdout": bool(state.get("medium_holdout_completed")),
            "long_holdout_attempted": bool(state.get("long_holdout_attempted")),
            "git_push_success": checkpoint_pushes_ok(args, checkpoint_history),
        }
    state["run_scale_check"] = scale_checks
    state["campaign_complete"] = all(scale_checks.values())
    state["remaining_stages"] = [key for key, passed in scale_checks.items() if not passed]
    state["stop_reason"] = "scale_check_passed" if state["campaign_complete"] else "scale_check_incomplete"
    save_state(root, state)
    final_payload = build_final_reports(root, args, state, discovery, baseline, cycle_rows, intermediate, medium, long_rows, stress, base_params, safety_baseline_params)
    write_compact_outputs(root, args, state, cycle_rows, parents, intermediate + medium + long_rows + stress)
    final_checkpoint = checkpoint(root, "final-report", args, state, cycle_rows, parents)
    checkpoint_history.append(final_checkpoint)
    print(json.dumps({"report": final_payload, "checkpoint": final_checkpoint}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
