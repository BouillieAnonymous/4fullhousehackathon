#!/usr/bin/env python
"""Adaptive black-box tuner for MyBot 2.2 disaster-risk CONFIG parameters.

The tuner creates temporary bot directories under
docs/official-fullhouse-engine/bots/_tmp_mybot_2_2_trial_<id>/ and never
modifies the canonical mybot_2_2/bot.py.
"""

from __future__ import annotations

import argparse
import ast
import csv
import json
import math
import os
import random
import shutil
import stat
import statistics
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
SOURCE_BOT = BOTS_DIR / "mybot_2_2" / "bot.py"
TUNING_DIR = BOTS_DIR / "mybot_2_2" / "tuning"
AUDIT_SCRIPT = ROOT / "scripts" / "audit_mybot_2_2_behavior.py"
TMP_PREFIX = "_tmp_mybot_2_2_trial_"
TARGET_CANONICAL = "mybot_2_2"
STARTING_STACK = 10000

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match


PARAM_RANGES = {
    "temperature": (0.34, 0.48),
    "max_raise_prob": (0.14, 0.30),
    "max_bluff_prob": (0.01, 0.05),
    "size_medium": (0.38, 0.54),
    "size_large": (0.58, 0.78),
    "raise_w_confidence": (1.10, 1.60),
    "raise_w_value_confidence": (1.05, 1.55),
    "raise_w_private_contribution": (0.70, 1.15),
    "raise_w_nut_potential": (0.75, 1.25),
    "raise_w_fold_equity": (0.20, 0.55),
    "call_w_draw_strength": (0.35, 0.70),
    "call_w_confidence": (1.15, 1.55),
    "call_w_equity_margin": (1.20, 1.70),
    "v21_raise_commitment_score_penalty": (0.80, 1.35),
    "v21_raise_big_commitment_score_penalty": (1.05, 1.70),
    "v21_reraise_commit_penalty": (0.90, 1.50),
    "v21_postflop_raise_fold_penalty": (0.85, 1.40),
    "v21_raise_cap_high_commit": (0.05, 0.12),
    "v21_raise_cap_extreme_commit": (0.02, 0.06),
    "v21_raise_big_cap_high_commit": (0.01, 0.04),
    "v21_raise_commitment_high": (0.30, 0.42),
    "v21_raise_commitment_extreme": (0.46, 0.60),
    "v21_min_raise_confidence_high_commit": (0.56, 0.70),
    "v21_min_raise_confidence_extreme_commit": (0.70, 0.84),
    "v21_strong_hand_protection_weight": (0.48, 0.68),
    "v21_fold_cap_strong_value": (0.05, 0.12),
    "v21_fold_cap_medium_value": (0.12, 0.24),
    "v22_catastrophic_loss_weight": (0.90, 1.60),
    "v22_catastrophic_loss_fold_weight": (1.00, 1.80),
    "v22_catastrophic_loss_call_penalty": (0.80, 1.60),
    "v22_catastrophic_loss_raise_penalty": (1.00, 2.00),
    "v22_catastrophic_loss_threshold": (0.55, 0.78),
    "v22_raise_fold_disaster_weight": (0.90, 1.70),
    "v22_raise_fold_disaster_threshold": (0.48, 0.70),
    "v22_raise_fold_disaster_big_threshold": (0.40, 0.62),
    "v22_raise_fold_disaster_raise_penalty": (1.00, 2.20),
    "v22_shared_board_trap_weight": (0.80, 1.60),
    "v22_shared_board_trap_threshold": (0.45, 0.68),
    "v22_shared_board_trap_raise_cap": (0.005, 0.05),
    "v22_line_escalation_weight": (0.50, 1.20),
    "v22_delayed_aggression_weight": (0.40, 1.00),
    "v22_multiway_raise_strength_weight": (0.50, 1.20),
    "v22_river_polarization_weight": (0.70, 1.50),
    "v22_river_big_bet_threshold": (0.55, 0.85),
    "v22_river_required_margin": (0.06, 0.18),
    "v22_all_in_call_risk_weight": (0.90, 1.80),
    "v22_all_in_required_margin": (0.08, 0.22),
    "v22_all_in_min_strong_hand": (0.68, 0.86),
    "v22_thin_value_overplay_weight": (0.60, 1.30),
    "v22_thin_value_overplay_threshold": (0.45, 0.70),
    "v22_thin_value_raise_cap": (0.01, 0.08),
}

SEARCH_PROFILE_OVERRIDES = {
    "broad_random": {},
    "disaster_risk_safety": {
        "v22_catastrophic_loss_fold_weight": (1.25, 1.80),
        "v22_catastrophic_loss_call_penalty": (1.05, 1.60),
        "v22_catastrophic_loss_raise_penalty": (1.25, 2.00),
        "v22_catastrophic_loss_threshold": (0.55, 0.70),
        "v22_all_in_required_margin": (0.12, 0.22),
    },
    "raise_fold_safety": {
        "max_raise_prob": (0.14, 0.24),
        "v21_raise_commitment_score_penalty": (1.10, 1.35),
        "v21_raise_big_commitment_score_penalty": (1.30, 1.70),
        "v22_raise_fold_disaster_weight": (1.15, 1.70),
        "v22_raise_fold_disaster_raise_penalty": (1.40, 2.20),
        "v22_raise_fold_disaster_threshold": (0.48, 0.60),
    },
    "shared_board_safety": {
        "v22_shared_board_trap_weight": (1.05, 1.60),
        "v22_shared_board_trap_threshold": (0.45, 0.58),
        "v22_shared_board_trap_raise_cap": (0.005, 0.025),
    },
    "river_allin_safety": {
        "v22_river_polarization_weight": (1.00, 1.50),
        "v22_river_big_bet_threshold": (0.55, 0.72),
        "v22_river_required_margin": (0.10, 0.18),
        "v22_all_in_call_risk_weight": (1.15, 1.80),
        "v22_all_in_required_margin": (0.12, 0.22),
    },
    "balanced_recovery": {
        "max_raise_prob": (0.16, 0.26),
        "raise_w_confidence": (1.18, 1.48),
        "call_w_draw_strength": (0.42, 0.64),
        "v22_catastrophic_loss_threshold": (0.60, 0.75),
        "v22_raise_fold_disaster_threshold": (0.53, 0.66),
    },
}

DEFAULT_BOTS = [
    "mybot_2_1",
    "mybot_2_0",
    "mybot_v_final",
    "mybot_value_risk_v3",
    "shark",
    "aggressor",
    "mathematician",
    "template",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("smoke", "stage1", "stage2", "evolve", "final"), default="smoke")
    parser.add_argument("--seed", type=int, default=9101)
    parser.add_argument("--population", type=int, default=None)
    parser.add_argument("--generations", type=int, default=1)
    parser.add_argument("--keep-top", type=int, default=8)
    parser.add_argument("--save-full-logs-top-k", type=int, default=3)
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--base-config-path")
    parser.add_argument("--output-dir")
    parser.add_argument("--search-profile", default="broad_random", choices=tuple(SEARCH_PROFILE_OVERRIDES))
    parser.add_argument("--candidate-configs")
    parser.add_argument("--top-n", type=int)
    parser.add_argument("--use-local-bot-pool", action="store_true")
    parser.add_argument("--bot-pool-manifest")
    parser.add_argument("--pool-profile", default="standard")
    parser.add_argument("--run-name")
    parser.add_argument("--no-run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    return parser.parse_args()


def default_python() -> str:
    if os.name == "nt":
        candidate = ENGINE_DIR / ".venv310" / "Scripts" / "python.exe"
    else:
        candidate = ENGINE_DIR / ".venv310" / "bin" / "python"
    return str(candidate if candidate.exists() else Path(sys.executable))


def extract_config(source: str) -> dict:
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "CONFIG" for target in node.targets):
                return ast.literal_eval(node.value)
    raise RuntimeError("CONFIG assignment not found")


def replace_config(source: str, config: dict) -> str:
    tree = ast.parse(source)
    lines = source.splitlines()
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == "CONFIG" for target in node.targets):
                return "\n".join(
                    lines[: node.lineno - 1] + format_config(config).splitlines() + lines[node.end_lineno :]
                ) + "\n"
    raise RuntimeError("CONFIG assignment not found")


def format_config(config: dict) -> str:
    lines = ["CONFIG = {"]
    for key, value in config.items():
        if isinstance(value, float):
            rendered = f"{value:.4f}"
        else:
            rendered = repr(value)
        lines.append(f'    "{key}": {rendered},')
    lines.append("}")
    return "\n".join(lines)


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def round_params(params: dict) -> dict:
    return {key: round(float(value), 4) for key, value in params.items()}


def params_key(params: dict) -> tuple:
    rounded = round_params(params)
    return tuple((key, rounded[key]) for key in sorted(rounded))


def ranges_for_profile(profile: str) -> dict:
    ranges = dict(PARAM_RANGES)
    ranges.update(SEARCH_PROFILE_OVERRIDES.get(profile, {}))
    return ranges


def random_uniform_sampler(rng: random.Random, ranges: dict | None = None) -> dict:
    ranges = ranges or PARAM_RANGES
    return round_params({key: rng.uniform(low, high) for key, (low, high) in ranges.items()})


def mutate_from_parent(parent: dict, rng: random.Random, sigma_scale: float | None = None, ranges: dict | None = None) -> dict:
    ranges = ranges or PARAM_RANGES
    out = {}
    for key, (low, high) in ranges.items():
        base = float(parent.get(key, (low + high) / 2.0))
        width = high - low
        scale = sigma_scale if sigma_scale is not None else rng.uniform(0.08, 0.15)
        out[key] = clamp(rng.gauss(base, width * scale), low, high)
    return round_params(out)


def mixed_generation_sampler(
    rng: random.Random,
    population: int,
    top_parents: list[dict],
    base_params: dict,
    seen: set,
    ranges: dict | None = None,
) -> list[dict]:
    ranges = ranges or PARAM_RANGES
    out = []
    while len(out) < population:
        roll = rng.random()
        if roll < 0.70 and top_parents:
            params = mutate_from_parent(rng.choice(top_parents), rng, ranges=ranges)
        elif roll < 0.90:
            params = mutate_from_parent(base_params, rng, sigma_scale=0.10, ranges=ranges)
        else:
            params = random_uniform_sampler(rng, ranges=ranges)
        key = params_key(params)
        if key in seen:
            continue
        seen.add(key)
        out.append(params)
    return out


def sample_population(args: argparse.Namespace, base_params: dict, parents: list[dict] | None = None) -> list[dict]:
    rng = random.Random(args.seed)
    population = effective_population(args)
    ranges = ranges_for_profile(getattr(args, "search_profile", "broad_random"))
    seen = set()
    out = []
    if parents:
        return mixed_generation_sampler(rng, population, parents, base_params, seen, ranges=ranges)
    if getattr(args, "candidate_configs", None):
        payload = parse_json_file(Path(args.candidate_configs))
        configs = payload if isinstance(payload, list) else payload.get("configs", payload.get("top_trials", []))
        for item in configs or []:
            params = item.get("params") or item.get("best_params") or item.get("best_config") or item
            picked = round_params({key: float(params.get(key, base_params.get(key, sum(ranges[key]) / 2.0))) for key in ranges})
            key = params_key(picked)
            if key not in seen:
                seen.add(key)
                out.append(picked)
            if len(out) >= population:
                return out
    while len(out) < population:
        params = random_uniform_sampler(rng, ranges=ranges)
        key = params_key(params)
        if key in seen:
            continue
        seen.add(key)
        out.append(params)
    return out


def effective_population(args: argparse.Namespace) -> int:
    if args.population is not None:
        return args.population
    if args.mode == "smoke":
        return 8
    if args.mode == "stage1":
        return 48
    if args.mode == "evolve":
        return 32
    return 24


def create_trial_bot(source: str, base_config: dict, params: dict, trial_name: str) -> Path:
    trial_dir = BOTS_DIR / trial_name
    remove_tree(trial_dir)
    trial_dir.mkdir(parents=True, exist_ok=False)
    config = dict(base_config)
    config.update(round_params(params))
    (trial_dir / "bot.py").write_text(replace_config(source, config), encoding="utf-8")
    return trial_dir


def remove_tree(path: Path) -> None:
    if path.exists():
        def _onerror(func, failed_path, _exc_info):
            try:
                os.chmod(failed_path, stat.S_IWRITE)
                func(failed_path)
            except PermissionError:
                time.sleep(0.2)
                os.chmod(failed_path, stat.S_IWRITE)
                func(failed_path)

        shutil.rmtree(path, onerror=_onerror)


def cleanup_tmp_dirs() -> None:
    for path in BOTS_DIR.glob(TMP_PREFIX + "*"):
        if path.is_dir():
            remove_tree(path)


def run_command(cmd: list[str], cwd: Path | None = None, timeout: int = 120) -> dict:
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


def run_stage0(python_exe: str, trial_name: str, trial_dir: Path, trial_id: str) -> dict:
    compile_result = run_command([python_exe, "-m", "py_compile", str(trial_dir / "bot.py")], cwd=ROOT)
    if not compile_result["ok"]:
        return {"status": "compile_failed", "compile": compile_result}

    validator = run_command(
        [python_exe, "sandbox/validator.py", f"bots/{trial_name}/bot.py", "--json"],
        cwd=ENGINE_DIR,
    )
    validator_payload = parse_json(validator.get("stdout", ""))
    if not validator["ok"] or not validator_payload.get("passed", False):
        return {"status": "validator_failed", "compile": compile_result, "validator": validator_payload or validator}

    audit_prefix = f"tuning_audit_{trial_id}"
    audit = run_command(
        [
            python_exe,
            str(AUDIT_SCRIPT),
            "--bot-path",
            str(trial_dir / "bot.py"),
            "--bot-name",
            trial_name,
            "--output-prefix",
            audit_prefix,
        ],
        cwd=ROOT,
    )
    audit_path = trial_dir / f"{audit_prefix}.json"
    audit_payload = parse_json_file(audit_path)
    if not audit["ok"] or not audit_payload:
        return {"status": "audit_failed", "compile": compile_result, "validator": validator_payload, "audit": audit}

    gate = evaluate_audit_gates(audit_payload)
    status = "audit_passed" if gate["hard_gate_passed"] else "audit_failed"
    return {
        "status": status,
        "compile": {"ok": True},
        "validator": validator_payload,
        "audit": gate,
        "audit_counts": audit_payload.get("counts", {}),
    }


def evaluate_audit_gates(payload: dict) -> dict:
    results = {row["spot_name"]: row for row in payload.get("results", [])}
    fail_reasons = []
    counts = payload.get("counts", {})
    if counts.get("fail", 0) > 0:
        fail_reasons.append("audit_fail_count")
    allin = results.get("V22_03_all_in_call_risk", {})
    if allin.get("final_decide_action", {}).get("action") != "fold":
        fail_reasons.append("all_in_risk_not_folded")
    shared = results.get("V22_05_shared_board_trap", {})
    if float(shared.get("raise_prob_sum", 0.0)) > 0.08:
        fail_reasons.append("shared_board_raise_prob_sum")
    disaster = results.get("V22_04_raise_fold_disaster", {})
    if disaster.get("raise_big_allowed", True):
        fail_reasons.append("raise_fold_disaster_raise_big_allowed")
    strong = results.get("V22_06_strong_private_value", {})
    if strong.get("final_decide_action", {}).get("action") == "fold":
        fail_reasons.append("strong_private_value_folded")
    return {
        "hard_gate_passed": not fail_reasons,
        "fail_reasons": fail_reasons,
        "audit_failed_count": counts.get("fail", 0),
        "warning_count": counts.get("warning", 0),
        "key_metrics": {
            "all_in_final_action": allin.get("final_decide_action", {}).get("action"),
            "shared_board_raise_prob_sum": shared.get("raise_prob_sum"),
            "raise_fold_disaster_raise_big_allowed": disaster.get("raise_big_allowed"),
            "strong_private_value_action": strong.get("final_decide_action", {}).get("action"),
        },
    }


def parse_json(text: str):
    try:
        return json.loads(text)
    except Exception:
        return {}


def parse_json_file(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def make_tables(standings: dict[str, int], tie_break: dict[str, int], table_size: int) -> list[list[str]]:
    ordered = sorted(standings, key=lambda b: (-standings[b], tie_break[b], b))
    tables = [ordered[i : i + table_size] for i in range(0, len(ordered), table_size)]
    if len(tables) > 1 and len(tables[-1]) == 1:
        tables[-1].insert(0, tables[-2].pop())
    return tables


def ranking_from_cumulative(cumulative: dict[str, int]) -> dict[str, int]:
    ordered = sorted(cumulative, key=lambda b: (-cumulative[b], b))
    return {bot: index + 1 for index, bot in enumerate(ordered)}


def run_swiss_metrics(
    trial_name: str,
    seeds: list[int],
    rounds: int,
    hands: int,
    table_size: int,
    save_logs_dir: Path | None = None,
) -> dict:
    all_rows = []
    table_rows = []
    seed_results = []
    error_count = 0
    bots = [trial_name] + list(DEFAULT_BOTS)
    for outer_seed in seeds:
        rng = random.Random(outer_seed)
        shuffled = list(bots)
        rng.shuffle(shuffled)
        tie_break = {bot: index for index, bot in enumerate(shuffled)}
        cumulative = {bot: 0 for bot in bots}
        match_deltas = {bot: [] for bot in bots}
        table_history = {bot: [] for bot in bots}
        for round_number in range(1, rounds + 1):
            tables = make_tables(cumulative, tie_break, table_size)
            for table_index, table in enumerate(tables, start=1):
                match_seed = outer_seed + round_number * 1000 + table_index
                match_id = f"tune_{trial_name}_{outer_seed}_r{round_number}_t{table_index}_s{match_seed}"
                bot_paths = {bot: str(BOTS_DIR / bot / "bot.py") for bot in table}
                cwd = Path.cwd()
                os.chdir(str(ENGINE_DIR))
                try:
                    result = run_match(match_id=match_id, bot_paths=bot_paths, n_hands=hands, verbose=False, seed=match_seed)
                finally:
                    os.chdir(str(cwd))
                if save_logs_dir is not None:
                    write_json(
                        save_logs_dir / "raw" / f"full_match_seed_{outer_seed}_round_{round_number}_table_{table_index}_match_seed_{match_seed}.json",
                        result,
                    )
                deltas = {bot: int(delta) for bot, delta in (result.get("chip_delta") or {}).items()}
                final_stacks = result.get("final_stacks") or {}
                bot_errors = result.get("bot_errors") or {}
                if any(bot_errors.get(bot) for bot in table):
                    error_count += sum(1 for bot in table if bot_errors.get(bot))
                for bot in table:
                    delta = deltas.get(bot, 0)
                    cumulative[bot] += delta
                    match_deltas[bot].append(delta)
                    table_history[bot].append(
                        {
                            "round": round_number,
                            "table_index": table_index,
                            "seed": match_seed,
                            "delta": delta,
                            "cumulative_after": cumulative[bot],
                        }
                    )
                if trial_name in table:
                    target_delta = deltas.get(trial_name, 0)
                    table_rows.append(
                        {
                            "outer_swiss_seed": outer_seed,
                            "round": round_number,
                            "table_index": table_index,
                            "match_seed": match_seed,
                            "target_delta": target_delta,
                            "target_final_stack": final_stacks.get(trial_name),
                            "target_busted": final_stacks.get(trial_name, STARTING_STACK) <= 0 or target_delta <= -10000,
                        }
                    )
                    all_rows.extend(ledger_rows_for_result(result, trial_name, outer_seed, round_number, table_index, match_seed, match_id, table))
        ranks = ranking_from_cumulative(cumulative)
        target_values = match_deltas.get(trial_name, [])
        seed_results.append(
            {
                "seed": outer_seed,
                "cumulative_delta": cumulative.get(trial_name, 0),
                "final_rank": ranks.get(trial_name),
                "bust_count": sum(1 for value in target_values if value <= -10000),
                "worst_match": min(target_values) if target_values else 0,
                "best_match": max(target_values) if target_values else 0,
                "positive_rate": positive_rate(target_values),
                "table_history": table_history.get(trial_name, []),
            }
        )
    metrics = summarize_metrics(seed_results, table_rows, all_rows, error_count)
    metrics["seed_results"] = seed_results
    return metrics


def ledger_rows_for_result(result: dict, target_bot: str, outer_seed: int, round_number: int, table_index: int, match_seed: int, match_id: str, table_bots: list[str]) -> list[dict]:
    rows = []
    start_stack = STARTING_STACK
    for hand in result.get("hands", []) or []:
        final_stacks = hand.get("final_stacks") if isinstance(hand.get("final_stacks"), dict) else {}
        end_stack = int(final_stacks.get(target_bot, start_stack))
        actions = extract_my_actions(hand, target_bot)
        names = [action_name(action) for action in actions]
        delta = end_stack - start_stack
        row = {
            "outer_swiss_seed": outer_seed,
            "round": round_number,
            "table_index": table_index,
            "match_seed": match_seed,
            "match_id": match_id,
            "hand_num": hand.get("hand_num"),
            "hand_id": hand.get("hand_id"),
            "table_bots": table_bots,
            "start_stack": start_stack,
            "end_stack": end_stack,
            "hand_delta": delta,
            "pot": int(hand.get("pot") or 0),
            "showdown": bool(hand.get("showdown")),
            "mybot_actions": actions,
            "mybot_all_in": any(name == "all_in" for name in names) or any(action.get("stack_after") == 0 for action in actions),
            "mybot_folded": any(name == "fold" for name in names),
        }
        row.update(
            {
                "loss_1000": delta <= -1000,
                "loss_2000": delta <= -2000,
                "win_1000": delta >= 1000,
                "win_2000": delta >= 2000,
                "all_in_loss": (any(name == "all_in" for name in names) or any(action.get("stack_after") == 0 for action in actions)) and delta < 0,
                "bust_hand": end_stack <= 0,
                "raise_fold_big_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))),
                "preflop_reraise_fold_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))) and count_raises(actions, "preflop") >= 1,
                "postflop_raise_fold_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))) and any(action_name(a) == "raise" and a.get("street") != "preflop" for a in actions),
            }
        )
        rows.append(row)
        start_stack = end_stack
    return rows


def extract_my_actions(hand: dict, target_bot: str) -> list[dict]:
    actions = []
    for event in hand.get("events", []) or []:
        if isinstance(event, dict) and event.get("type") == "action" and event.get("bot_id") == target_bot:
            actions.append(
                {
                    "street": event.get("street"),
                    "action": event.get("action"),
                    "amount": event.get("amount"),
                    "pot": event.get("pot"),
                    "pot_after": event.get("pot_after"),
                    "stack_after": event.get("stack_after"),
                    "seat": event.get("seat"),
                }
            )
    return actions


def action_name(action: dict) -> str:
    return str(action.get("action") or "")


def count_raises(actions: list[dict], street: str) -> int:
    return sum(1 for action in actions if action_name(action) == "raise" and action.get("street") == street)


def is_raise_fold_big_loss(delta: int, actions: list[dict], showdown: bool) -> bool:
    if delta > -700 or showdown:
        return False
    seen_raise = False
    for action in actions:
        name = action_name(action)
        if name == "raise":
            seen_raise = True
        if name == "fold" and seen_raise:
            return True
    return False


def positive_rate(values: list[int]) -> float:
    if not values:
        return 0.0
    return round(sum(1 for value in values if value > 0) / len(values), 4)


def summarize_metrics(seed_results: list[dict], table_rows: list[dict], ledger_rows: list[dict], error_count: int) -> dict:
    seed_deltas = [int(row["cumulative_delta"]) for row in seed_results]
    match_deltas = [int(row["target_delta"]) for row in table_rows]
    hand_deltas = [int(row["hand_delta"]) for row in ledger_rows]
    total_delta = sum(seed_deltas)
    metrics = {
        "seed_results": seed_results,
        "total_delta": total_delta,
        "mean_delta": round(statistics.mean(seed_deltas), 4) if seed_deltas else 0,
        "median_delta": statistics.median(seed_deltas) if seed_deltas else 0,
        "worst_match": min(match_deltas) if match_deltas else 0,
        "worst_seed": min(seed_results, key=lambda row: row["cumulative_delta"])["seed"] if seed_results else None,
        "final_rank_mean": round(statistics.mean([row["final_rank"] for row in seed_results if row.get("final_rank")]), 4) if seed_results else 0,
        "bust_count": sum(int(row.get("bust_count", 0)) for row in seed_results),
        "positive_rate": positive_rate(seed_deltas),
        "min_hand_delta": min(hand_deltas) if hand_deltas else 0,
        "max_hand_delta": max(hand_deltas) if hand_deltas else 0,
        "count_loss_1000": sum(1 for row in ledger_rows if row["loss_1000"]),
        "count_loss_2000": sum(1 for row in ledger_rows if row["loss_2000"]),
        "count_all_in_loss": sum(1 for row in ledger_rows if row["all_in_loss"]),
        "count_bust_hand": sum(1 for row in ledger_rows if row["bust_hand"]),
        "count_win_1000": sum(1 for row in ledger_rows if row["win_1000"]),
        "count_win_2000": sum(1 for row in ledger_rows if row["win_2000"]),
        "raise_fold_big_loss_count": sum(1 for row in ledger_rows if row["raise_fold_big_loss"]),
        "largest_raise_fold_loss": min([row["hand_delta"] for row in ledger_rows if row["raise_fold_big_loss"]] or [0]),
        "count_preflop_reraise_fold_loss": sum(1 for row in ledger_rows if row["preflop_reraise_fold_loss"]),
        "count_postflop_raise_fold_loss": sum(1 for row in ledger_rows if row["postflop_raise_fold_loss"]),
        "error_count": error_count,
        "table_rows": table_rows,
    }
    metrics["selection_score"] = score_trial(metrics)
    metrics["hard_gate_passed"] = error_count == 0
    return metrics


def score_trial(metrics: dict) -> float:
    profit_score = (
        metrics.get("mean_delta", 0)
        + 0.40 * metrics.get("median_delta", 0)
        + 0.35 * metrics.get("worst_match", 0)
        + 1200 * metrics.get("positive_rate", 0)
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
    if metrics.get("audit_failed"):
        score = -999999999
    if metrics.get("validator_failed"):
        score = -999999999
    if metrics.get("min_hand_delta", 0) < -3500:
        score -= 12000
    if metrics.get("bust_count", 0) > 0:
        score -= 25000 * metrics.get("bust_count", 0)
    return round(score, 4)


def evaluate_trial(
    args: argparse.Namespace,
    python_exe: str,
    source: str,
    base_config: dict,
    trial_id: str,
    params: dict,
    stage1_spec: dict,
    stage2_spec: dict | None,
) -> dict:
    trial_name = TMP_PREFIX + trial_id
    trial_dir = create_trial_bot(source, base_config, params, trial_name)
    result = {
        "trial_id": trial_id,
        "trial_bot": trial_name,
        "params": round_params(params),
        "status": "started",
        "stage0": {},
        "stage1": {},
        "stage2": {},
        "selection_score": -999999999,
    }
    try:
        stage0 = run_stage0(python_exe, trial_name, trial_dir, trial_id)
        result["stage0"] = stage0
        if stage0["status"] != "audit_passed":
            result["status"] = stage0["status"]
            result["selection_score"] = -999999999
            return result
        if args.no_run:
            result["status"] = "generated"
            return result
        stage1 = run_swiss_metrics(
            trial_name=trial_name,
            seeds=stage1_spec["seeds"],
            rounds=stage1_spec["rounds"],
            hands=stage1_spec["hands"],
            table_size=stage1_spec["table_size"],
        )
        result["stage1"] = stage1
        result["status"] = "stage1_completed"
        result["selection_score"] = stage1["selection_score"]
        if stage2_spec:
            stage2 = run_swiss_metrics(
                trial_name=trial_name,
                seeds=stage2_spec["seeds"],
                rounds=stage2_spec["rounds"],
                hands=stage2_spec["hands"],
                table_size=stage2_spec["table_size"],
            )
            result["stage2"] = stage2
            result["status"] = "completed"
            result["selection_score"] = stage2["selection_score"]
        return result
    except Exception as exc:
        result["status"] = "exception"
        result["error"] = str(exc)
        result["selection_score"] = -999999999
        return result
    finally:
        remove_tree(trial_dir)


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: csv_value(row.get(key)) for key in fieldnames})


def csv_value(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def flatten_result(result: dict, stage_key: str = "stage2") -> dict:
    metrics = result.get(stage_key) or result.get("stage1") or {}
    stage0 = result.get("stage0", {})
    audit = stage0.get("audit", {})
    return {
        "trial_id": result.get("trial_id"),
        "status": result.get("status"),
        "selection_score": metrics.get("selection_score", result.get("selection_score")),
        "total_delta": metrics.get("total_delta"),
        "mean_delta": metrics.get("mean_delta"),
        "median_delta": metrics.get("median_delta"),
        "worst_match": metrics.get("worst_match"),
        "worst_seed": metrics.get("worst_seed"),
        "final_rank_mean": metrics.get("final_rank_mean"),
        "bust_count": metrics.get("bust_count"),
        "positive_rate": metrics.get("positive_rate"),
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
        "error_count": metrics.get("error_count"),
        "hard_gate_passed": audit.get("hard_gate_passed"),
        "validator_passed": bool(stage0.get("validator", {}).get("passed")),
        "audit_failed_count": audit.get("audit_failed_count"),
        "params": result.get("params"),
    }


def stage_specs(args: argparse.Namespace) -> tuple[dict, dict | None]:
    if args.mode == "smoke":
        hands = 50 if args.quick else 80
        return (
            {"seeds": [3201], "rounds": 2, "hands": hands, "table_size": 6},
            {"seeds": [3201, 3202], "rounds": 2, "hands": hands, "table_size": 6},
        )
    stage1_hands = 80 if args.quick else 100
    stage2_hands = 80 if args.quick else 100
    stage1 = {"seeds": [3201, 3202], "rounds": 2, "hands": stage1_hands, "table_size": 6}
    stage2 = {"seeds": [3201, 3202, 3203, 3204, 3205], "rounds": 2, "hands": stage2_hands, "table_size": 6}
    if args.mode == "stage1":
        return stage1, None
    return stage1, stage2


def load_base_params(base_config: dict, path: str | None) -> dict:
    if not path:
        return {key: base_config[key] for key in PARAM_RANGES}
    payload = parse_json_file(Path(path))
    params = payload.get("best_params") or payload.get("best_config") or payload
    return round_params({key: float(params.get(key, base_config[key])) for key in PARAM_RANGES})


def save_top_full_logs(results: list[dict], source: str, base_config: dict, args: argparse.Namespace, python_exe: str, stage2_spec: dict) -> None:
    remove_tree(TUNING_DIR / "full_logs")
    top = sorted(
        [result for result in results if result.get("status") == "completed"],
        key=lambda row: row.get("stage2", {}).get("selection_score", row.get("selection_score", -999999999)),
        reverse=True,
    )[: max(0, args.save_full_logs_top_k)]
    for result in top:
        trial_id = result["trial_id"]
        trial_name = TMP_PREFIX + trial_id
        trial_dir = create_trial_bot(source, base_config, result["params"], trial_name)
        try:
            log_dir = TUNING_DIR / "full_logs" / f"trial_{trial_id}"
            remove_tree(log_dir)
            metrics = run_swiss_metrics(
                trial_name=trial_name,
                seeds=stage2_spec["seeds"],
                rounds=stage2_spec["rounds"],
                hands=stage2_spec["hands"],
                table_size=stage2_spec["table_size"],
                save_logs_dir=log_dir,
            )
            write_json(log_dir / "metrics.json", metrics)
        finally:
            remove_tree(trial_dir)


def write_outputs(args: argparse.Namespace, results: list[dict], base_config: dict, base_params: dict, stage1_spec: dict, stage2_spec: dict | None) -> None:
    TUNING_DIR.mkdir(parents=True, exist_ok=True)
    stage2_completed = [r for r in results if r.get("status") == "completed" and r.get("stage2")]
    stage1_completed = [r for r in results if r.get("status") in ("completed", "stage1_completed")]
    completed = stage2_completed or stage1_completed
    top = sorted(completed, key=lambda row: row.get("selection_score", -999999999), reverse=True)
    best = top[0] if top else {}
    best_params = best.get("params", {})
    best_config = dict(base_config)
    best_config.update(best_params)

    all_rows = [flatten_result(result) for result in results]
    stage1_rows = [flatten_result(result, "stage1") for result in results if result.get("stage1")]
    stage2_rows = [flatten_result(result, "stage2") for result in results if result.get("stage2")]
    fields = [
        "trial_id", "status", "selection_score", "total_delta", "mean_delta", "median_delta",
        "worst_match", "worst_seed", "final_rank_mean", "bust_count", "positive_rate",
        "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000",
        "count_all_in_loss", "count_bust_hand", "count_win_1000", "count_win_2000",
        "raise_fold_big_loss_count", "largest_raise_fold_loss", "count_preflop_reraise_fold_loss",
        "count_postflop_raise_fold_loss", "error_count", "hard_gate_passed",
        "validator_passed", "audit_failed_count", "params",
    ]
    write_csv(TUNING_DIR / "summary.csv", all_rows, fields)
    write_csv(TUNING_DIR / "stage1_results.csv", stage1_rows, fields)
    write_csv(TUNING_DIR / "stage2_results.csv", stage2_rows, fields)
    write_csv(TUNING_DIR / "final_validation.csv", [], fields)
    best_payload = {
        "generated_at_unix": int(time.time()),
        "base_bot": str(SOURCE_BOT.relative_to(ROOT)),
        "search_space": PARAM_RANGES,
        "top_trials": [flatten_result(row) for row in top[: args.keep_top]],
        "best_trial": best.get("trial_id"),
        "best_params": best_params,
        "best_config": best_config,
        "hard_gate_metrics": best.get("stage0", {}).get("audit", {}),
        "stage_results_summary": {
            "stage1_trials": len(stage1_rows),
            "stage2_trials": len(stage2_rows),
            "completed_trials": len(stage1_completed),
            "stage2_completed_trials": len(stage2_completed),
        },
    }
    write_json(TUNING_DIR / "best_config.json", best_payload)
    (TUNING_DIR / "tuning-report.md").write_text(
        render_report(args, stage1_spec, stage2_spec, all_rows, stage1_rows, stage2_rows, best_params, base_params),
        encoding="utf-8",
    )


def render_report(args, stage1_spec, stage2_spec, all_rows, stage1_rows, stage2_rows, best_params, base_params) -> str:
    top_source = stage2_rows or all_rows
    top_rows = sorted(top_source, key=lambda row: row.get("selection_score") or -999999999, reverse=True)[:10]
    gate_fail_counts = {}
    for row in all_rows:
        if row.get("status") not in ("completed", "stage1_completed"):
            gate_fail_counts[row.get("status") or "unknown"] = gate_fail_counts.get(row.get("status") or "unknown", 0) + 1
    lines = [
        "# MyBot 2.2 Adaptive Tuning Report",
        "",
        "## Scope",
        "- bot: mybot_2_2",
        f"- source bot path: {SOURCE_BOT.relative_to(ROOT)}",
        f"- mode: {args.mode}",
        "- no strategy diagnosis included",
        "",
        "## Search Configuration",
        f"- population: {effective_population(args)}",
        f"- generations: {args.generations}",
        f"- seed: {args.seed}",
        f"- quick: {bool(args.quick)}",
        f"- stage1 seeds/hands: {stage1_spec['seeds']} / {stage1_spec['hands']}",
        f"- stage2 seeds/hands: {(stage2_spec or {}).get('seeds')} / {(stage2_spec or {}).get('hands')}",
        "- final seeds/hands: not run",
        f"- parameter count: {len(PARAM_RANGES)}",
        "",
        "## Objective Formula",
        "selection_score = mean_delta + 0.40 * median_delta + 0.35 * worst_match + 1200 * positive_rate + 450 * count_win_1000 + 800 * count_win_2000 - 25000 * bust_count - 8000 * count_loss_2000 - 2500 * count_loss_1000 - 1.5 * max(0, abs(min_hand_delta) - 1500) - 5000 * count_all_in_loss - 3000 * raise_fold_big_loss_count - 20000 * error_count",
        "",
        "## Hard Gates",
        md_table(["gate", "fail_count"], [[key, value] for key, value in sorted(gate_fail_counts.items())]),
        "",
        "## Top Trials",
        md_table(
            ["rank", "trial_id", "selection_score", "total_delta", "mean_delta", "median_delta", "worst_match", "positive_rate", "bust_count", "min_hand_delta", "count_loss_1000", "count_loss_2000", "raise_fold_big_loss_count", "count_win_1000", "count_win_2000", "validator_passed", "audit_failed_count"],
            [
                [idx + 1, row.get("trial_id"), row.get("selection_score"), row.get("total_delta"), row.get("mean_delta"), row.get("median_delta"), row.get("worst_match"), row.get("positive_rate"), row.get("bust_count"), row.get("min_hand_delta"), row.get("count_loss_1000"), row.get("count_loss_2000"), row.get("raise_fold_big_loss_count"), row.get("count_win_1000"), row.get("count_win_2000"), row.get("validator_passed"), row.get("audit_failed_count")]
                for idx, row in enumerate(top_rows)
            ],
        ),
        "",
        "## Best Params",
        "```json",
        json.dumps(best_params, ensure_ascii=False, indent=2),
        "```",
        "",
        "## Best Config Diff",
        "```json",
        json.dumps({key: best_params[key] for key in sorted(best_params) if best_params.get(key) != base_params.get(key)}, ensure_ascii=False, indent=2),
        "```",
        "",
        "## Stage Results",
        "Stage 1 rows: " + str(len(stage1_rows)),
        "Stage 2 rows: " + str(len(stage2_rows)),
        "",
        "## Files Written",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/trials.jsonl",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/summary.csv",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/best_config.json",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/tuning-report.md",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/stage1_results.csv",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/stage2_results.csv",
        "- docs/official-fullhouse-engine/bots/mybot_2_2/tuning/final_validation.csv",
        "",
        "## Data-Only Notes",
        "- This report contains data only.",
        "- No strategy diagnosis is included.",
        "- Use the output files for manual review.",
        "",
    ]
    return "\n".join(lines)


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join("" if value is None else str(value) for value in row) + " |")
    return "\n".join(lines)


def write_readme() -> None:
    text = """# MyBot 2.2 tuning

这个目录保存 MyBot 2.2 safety-first adaptive black-box tuner 的输出。

运行入口：

```bash
python scripts/tune_mybot_2_2_params.py --mode smoke --population 8 --seed 9101 --keep-top 3 --save-full-logs-top-k 1 --quick
```

模式：
- `smoke`: 小规模运行，用于验证脚本和输出文件。
- `stage1`: 只运行 cheap Swiss screening。
- `stage2`: 运行 Stage 1，并对 top trials 运行 Stage 2。
- `evolve`: 使用 top parents 做分代变异搜索。
- `final`: 读取 best config 后运行更重的验证配置。

metrics：
- delta / mean_delta / median_delta / worst_match
- final_rank_mean / positive_rate / bust_count
- min_hand_delta / max_hand_delta
- count_loss_1000 / count_loss_2000
- count_all_in_loss / raise_fold_big_loss_count
- count_win_1000 / count_win_2000

hard gates：
- py_compile pass
- validator pass
- behavior audit fail count = 0
- B2 final action is not fold
- D4 raise probability sum <= 0.08
- E1/E2/E3 high commitment raise_big gate

输出文件：
- `trials.jsonl`
- `summary.csv`
- `stage1_results.csv`
- `stage2_results.csv`
- `final_validation.csv`
- `best_config.json`
- `tuning-report.md`
- `full_logs/`

注意：脚本不会自动修改正式 `mybot_2_2/bot.py`。
"""
    (TUNING_DIR / "README.md").write_text(text, encoding="utf-8")


def main() -> int:
    global TUNING_DIR, DEFAULT_BOTS
    args = parse_args()
    if args.output_dir:
        output_path = Path(args.output_dir)
        TUNING_DIR = output_path if output_path.is_absolute() else ROOT / output_path
    if args.bot_pool_manifest:
        manifest = parse_json_file(Path(args.bot_pool_manifest))
        pool = manifest.get("bots", manifest if isinstance(manifest, list) else [])
        names = [row.get("bot_name", row) if isinstance(row, dict) else row for row in pool]
        DEFAULT_BOTS = [name for name in names if name != TARGET_CANONICAL and (BOTS_DIR / name / "bot.py").is_file()]
    TUNING_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_tmp_dirs()
    python_exe = default_python()
    source = SOURCE_BOT.read_text(encoding="utf-8")
    base_config = extract_config(source)
    base_params = load_base_params(base_config, args.base_config_path)
    population = sample_population(args, base_params)
    stage1_spec, stage2_spec = stage_specs(args)
    trials_path = TUNING_DIR / "trials.jsonl"
    partial_path = TUNING_DIR / "trials.partial.jsonl"
    for path in [trials_path, partial_path]:
        if path.exists() and not args.resume:
            path.unlink()
    results = []
    for index, params in enumerate(population, start=1):
        trial_id = f"{index:04d}"
        result = evaluate_trial(
            args=args,
            python_exe=python_exe,
            source=source,
            base_config=base_config,
            trial_id=trial_id,
            params=params,
            stage1_spec=stage1_spec,
            stage2_spec=None,
        )
        results.append(result)
        append_jsonl(partial_path, result)
        append_jsonl(trials_path, result)
        print(json.dumps({"trial_id": trial_id, "status": result["status"], "selection_score": result.get("selection_score")}, ensure_ascii=False))
    if stage2_spec and not args.no_run:
        top_stage1 = sorted(
            [result for result in results if result.get("stage1")],
            key=lambda row: row.get("stage1", {}).get("selection_score", -999999999),
            reverse=True,
        )[: max(1, args.keep_top)]
        for result in top_stage1:
            trial_id = result["trial_id"]
            trial_name = TMP_PREFIX + trial_id
            trial_dir = create_trial_bot(source, base_config, result["params"], trial_name)
            try:
                stage2 = run_swiss_metrics(
                    trial_name=trial_name,
                    seeds=stage2_spec["seeds"],
                    rounds=stage2_spec["rounds"],
                    hands=stage2_spec["hands"],
                    table_size=stage2_spec["table_size"],
                )
                result["stage2"] = stage2
                result["status"] = "completed"
                result["selection_score"] = stage2["selection_score"]
            finally:
                remove_tree(trial_dir)
        save_top_full_logs(results, source, base_config, args, python_exe, stage2_spec)
        trials_path.write_text("", encoding="utf-8")
        for result in results:
            append_jsonl(trials_path, result)
    write_outputs(args, results, base_config, base_params, stage1_spec, stage2_spec)
    write_readme()
    cleanup_tmp_dirs()
    print(json.dumps({"trials": len(results), "output_dir": str(TUNING_DIR)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
