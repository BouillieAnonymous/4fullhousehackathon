"""Run a larger objective Swiss benchmark and aggregate the results.

This is a batch wrapper around scripts/run_swiss_qualifier.py. It does not
modify bot strategies and does not run any external services.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
QUALIFIER = ROOT / "scripts" / "run_swiss_qualifier.py"
DEFAULT_OUT = ROOT / "docs" / "swiss-objective-benchmark"
ERROR_LOG_NAME = "objective-swiss-benchmark-run-errors.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--hands", type=int, default=400)
    parser.add_argument("--rounds", type=int, default=8)
    parser.add_argument("--sixmax-seed-start", type=int, default=3001)
    parser.add_argument("--sixmax-seeds", type=int, default=50)
    parser.add_argument("--ninemax-seed-start", type=int, default=4001)
    parser.add_argument("--ninemax-seeds", type=int, default=30)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--seed-timeout-seconds", type=int, default=1200)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--aggregate-only", action="store_true")
    return parser.parse_args()


def run_one(config: dict[str, Any]) -> dict[str, Any]:
    output_path = config["output_path"]
    if output_path.exists() and not config["overwrite"]:
        try:
            json.loads(output_path.read_text(encoding="utf-8-sig"))
            return {"ok": True, "skipped": True, **config}
        except Exception:
            pass

    cmd = [
        sys.executable,
        str(QUALIFIER),
        "--table-size",
        str(config["table_size"]),
        "--rounds",
        str(config["rounds"]),
        "--hands",
        str(config["hands"]),
        "--seed",
        str(config["seed"]),
        "--json",
    ]
    env = {**os.environ, "PYTHONUTF8": "1"}
    started = time.time()
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(ROOT),
            capture_output=True,
            text=True,
            env=env,
            timeout=config["seed_timeout_seconds"],
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.time() - started
        return {
            "ok": False,
            "elapsed_s": round(elapsed, 2),
            "returncode": "timeout",
            "stdout_tail": (exc.stdout or "")[-2000:] if isinstance(exc.stdout, str) else "",
            "stderr_tail": (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else "",
            **config,
        }
    elapsed = time.time() - started
    if completed.returncode != 0:
        return {
            "ok": False,
            "elapsed_s": round(elapsed, 2),
            "returncode": completed.returncode,
            "stdout_tail": completed.stdout[-2000:],
            "stderr_tail": completed.stderr[-2000:],
            **config,
        }
    text = completed.stdout.strip()
    try:
        json.loads(text)
    except Exception as exc:
        return {
            "ok": False,
            "elapsed_s": round(elapsed, 2),
            "parse_error": str(exc),
            "stdout_tail": completed.stdout[-2000:],
            "stderr_tail": completed.stderr[-2000:],
            **config,
        }
    output_path.write_text(text + "\n", encoding="utf-8")
    return {"ok": True, "skipped": False, "elapsed_s": round(elapsed, 2), **config}


def make_configs(args: argparse.Namespace) -> list[dict[str, Any]]:
    out = Path(args.output_dir)
    configs: list[dict[str, Any]] = []
    for table_size, start, count, label in [
        (6, args.sixmax_seed_start, args.sixmax_seeds, "6max"),
        (9, args.ninemax_seed_start, args.ninemax_seeds, "9max"),
    ]:
        for seed in range(start, start + count):
            configs.append(
                {
                    "table_size": table_size,
                    "rounds": args.rounds,
                    "hands": args.hands,
                    "seed": seed,
                    "label": label,
                    "output_path": out / f"swiss_{label}_rounds{args.rounds}_seed{seed}.json",
                    "overwrite": args.overwrite,
                    "seed_timeout_seconds": args.seed_timeout_seconds,
                }
            )
    return configs


def safe_load(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def tail_average(values: list[float], n: int = 3, reverse: bool = False) -> float:
    if not values:
        return 0.0
    picked = sorted(values, reverse=reverse)[: min(n, len(values))]
    return mean(picked)


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = (len(ordered) - 1) * pct
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    weight = index - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def summarize_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    deltas = [float(row["delta"]) for row in rows]
    final_ranks = [float(row["final_rank"]) for row in rows if row.get("is_final_row")]
    return {
        "matches": len(deltas),
        "total_cumulative": round(sum(deltas), 2),
        "avg_match": round(mean(deltas), 2),
        "median": round(statistics.median(deltas), 2) if deltas else 0,
        "positive_rate": round(sum(1 for value in deltas if value > 0) / len(deltas), 4) if deltas else 0,
        "bust_count": sum(1 for value in deltas if value <= -10000),
        "collapse_count": sum(1 for value in deltas if value <= -8000),
        "worst": min(deltas) if deltas else 0,
        "best": max(deltas) if deltas else 0,
        "worst_3": round(tail_average(deltas), 2),
        "best_3": round(tail_average(deltas, reverse=True), 2),
        "p10": round(percentile(deltas, 0.10), 2),
        "p90": round(percentile(deltas, 0.90), 2),
        "avg_final_rank": round(mean(final_ranks), 2) if final_ranks else 0,
        "top10_finish_count": sum(1 for value in final_ranks if value <= 10),
        "top10_finish_rate": round(sum(1 for value in final_ranks if value <= 10) / len(final_ranks), 4) if final_ranks else 0,
        "errors": sum(int(row.get("errors", 0) or 0) for row in rows if row.get("is_final_row")),
    }


def collect_rows(json_files: list[Path]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    pair_counts: dict[str, dict[tuple[str, str], int]] = {}
    pair_counts["combined"] = {}
    workload = {
        "runs": 0,
        "table_matches": 0,
        "hands": 0,
        "formats": {},
        "bot_names": set(),
        "json_errors": [],
    }

    for path in json_files:
        data = safe_load(path)
        if not data or not isinstance(data.get("bots"), dict):
            workload["json_errors"].append(str(path))
            continue
        config = data.get("config", {})
        table_size = int(config.get("table_size", 0) or 0)
        seed = int(config.get("seed", 0) or 0)
        rounds = int(config.get("rounds", 0) or 0)
        hands = int(config.get("hands", 0) or 0)
        label = f"{table_size}max"
        workload["runs"] += 1
        workload["formats"].setdefault(label, {"runs": 0, "table_matches": 0, "hands": 0})
        workload["formats"][label]["runs"] += 1

        for round_record in data.get("rounds", []):
            for table in round_record.get("tables", []):
                bots = table.get("bots") or []
                workload["table_matches"] += 1
                workload["hands"] += hands
                workload["formats"][label]["table_matches"] += 1
                workload["formats"][label]["hands"] += hands
                pair_counts.setdefault(label, {})
                for a, b in itertools.combinations(sorted(bots), 2):
                    pair_counts[label][(a, b)] = pair_counts[label].get((a, b), 0) + 1
                    pair_counts["combined"][(a, b)] = pair_counts["combined"].get((a, b), 0) + 1

        for bot, bot_data in data.get("bots", {}).items():
            workload["bot_names"].add(bot)
            errors = len(bot_data.get("errors") or [])
            rank_history = bot_data.get("rank_history") or []
            table_history = bot_data.get("table_history") or []
            for item in table_history:
                round_no = int(item.get("round", 0) or 0)
                previous_rank = rank_history[round_no - 1] if rank_history and round_no > 0 and round_no - 1 < len(rank_history) else None
                rank_after = rank_history[round_no] if rank_history and round_no < len(rank_history) else None
                rows.append(
                    {
                        "format": label,
                        "table_size": table_size,
                        "seed": seed,
                        "rounds": rounds,
                        "hands": hands,
                        "bot": bot,
                        "round": round_no,
                        "table_index": item.get("table_index"),
                        "previous_rank": previous_rank,
                        "rank_after": rank_after,
                        "delta": item.get("delta", 0),
                        "cumulative_after": item.get("cumulative_after", 0),
                        "opponents": ", ".join(map(str, item.get("opponents") or [])),
                        "final_rank": bot_data.get("final_rank"),
                        "errors": errors,
                        "is_final_row": round_no == rounds,
                    }
                )

    workload["bot_names"] = sorted(workload["bot_names"])
    return rows, {"workload": workload, "pair_counts": pair_counts}


def aggregate(rows: list[dict[str, Any]], context: dict[str, Any]) -> dict[str, Any]:
    bot_names = context["workload"]["bot_names"]
    pair_counts = context["pair_counts"]
    total_pairs = len(list(itertools.combinations(bot_names, 2)))

    summary: dict[str, list[dict[str, Any]]] = {}
    for key, filter_fn in {
        "combined": lambda row: True,
        "6max": lambda row: row["format"] == "6max",
        "9max": lambda row: row["format"] == "9max",
    }.items():
        bot_rows: dict[str, list[dict[str, Any]]] = {}
        for row in rows:
            if filter_fn(row):
                bot_rows.setdefault(row["bot"], []).append(row)
        records = []
        for bot, values in bot_rows.items():
            record = {"bot": bot, **summarize_rows(values)}
            records.append(record)
        records.sort(key=lambda item: (item["total_cumulative"], item["median"], -item["bust_count"]), reverse=True)
        for index, record in enumerate(records, start=1):
            record["rank"] = index
        summary[key] = records

    pair_summary = {}
    for label, counts in pair_counts.items():
        values = list(counts.values())
        pair_summary[label] = {
            "total_pairs": total_pairs,
            "covered_pairs": len(counts),
            "coverage_rate": round(len(counts) / total_pairs, 4) if total_pairs else 0,
            "missing_pairs": total_pairs - len(counts),
            "min_pair_meet_count": min(values) if values else 0,
            "median_pair_meet_count": statistics.median(values) if values else 0,
            "max_pair_meet_count": max(values) if values else 0,
            "avg_pair_meet_count": round(mean(values), 2) if values else 0,
            "repeat_pair_slots": sum(max(0, value - 1) for value in values),
        }

    return {
        "workload": context["workload"],
        "pair_coverage": pair_summary,
        "summary": summary,
        "rows": rows,
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def serializable_run_result(item: dict[str, Any]) -> dict[str, Any]:
    return {key: str(value) if isinstance(value, Path) else value for key, value in item.items()}


def append_failed_runs(out: Path, run_results: list[dict[str, Any]]) -> None:
    failed = [serializable_run_result(item) for item in run_results if not item.get("ok")]
    if not failed:
        return
    with (out / ERROR_LOG_NAME).open("a", encoding="utf-8") as handle:
        for item in failed:
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")


def load_failed_runs(out: Path) -> list[dict[str, Any]]:
    path = out / ERROR_LOG_NAME
    if not path.exists():
        return []
    results = []
    seen = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except Exception:
            continue
        key = (
            item.get("label"),
            item.get("seed"),
            item.get("returncode") or item.get("parse_error"),
        )
        if key in seen:
            continue
        seen.add(key)
        results.append(item)
    return results


def markdown_table(records: list[dict[str, Any]], limit: int | None = None) -> str:
    shown = records[:limit] if limit else records
    lines = [
        "| Rank | Bot | Total | Avg/match | Median | Positive | Busts | Collapse | Worst | Best | Worst-3 | Best-3 | Avg rank | Top-10 | Errors |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in shown:
        lines.append(
            f"| {row['rank']} | `{row['bot']}` | {row['total_cumulative']:.0f} | {row['avg_match']:.2f} | "
            f"{row['median']:.1f} | {row['positive_rate']*100:.1f}% | {row['bust_count']} | {row['collapse_count']} | "
            f"{row['worst']:.0f} | {row['best']:.0f} | {row['worst_3']:.2f} | {row['best_3']:.2f} | "
            f"{row['avg_final_rank']:.2f} | {row['top10_finish_count']} | {row['errors']} |"
        )
    return "\n".join(lines)


def write_report(out: Path, result: dict[str, Any], args: argparse.Namespace, run_results: list[dict[str, Any]]) -> None:
    workload = result["workload"]
    pair = result["pair_coverage"]
    elapsed = sum(float(item.get("elapsed_s", 0) or 0) for item in run_results)
    failed = load_failed_runs(out)
    runtime_note = f"{elapsed/3600:.2f} hours" if elapsed else "not captured in aggregate-only mode"
    report = out / "objective-swiss-benchmark.md"
    lines = [
        "# Objective Swiss Benchmark",
        "",
        "This benchmark evaluates the full local bot pool with a larger Swiss sample. It uses existing local bots only, calls `scripts/run_swiss_qualifier.py`, and records every raw JSON run.",
        "",
        "## Configuration",
        "",
        f"- 6-max seeds: `{args.sixmax_seed_start}` to `{args.sixmax_seed_start + args.sixmax_seeds - 1}`",
        f"- 9-max seeds: `{args.ninemax_seed_start}` to `{args.ninemax_seed_start + args.ninemax_seeds - 1}`",
        f"- Rounds per seed: `{args.rounds}`",
        f"- Hands per match: `{args.hands}`",
        f"- Bot count: `{len(workload['bot_names'])}`",
        f"- Worker jobs: `{args.jobs}`",
        f"- Approx summed process runtime: `{runtime_note}`",
        "",
        "## Workload",
        "",
        "| Format | Runs | Table matches | Hands |",
        "|---|---:|---:|---:|",
    ]
    for label, item in workload["formats"].items():
        lines.append(f"| {label} | {item['runs']} | {item['table_matches']} | {item['hands']} |")
    lines.extend(
        [
            f"| Combined | {workload['runs']} | {workload['table_matches']} | {workload['hands']} |",
            "",
            "## Pair Coverage",
            "",
            "| Format | Total pairs | Covered | Coverage | Missing | Min meet | Median meet | Avg meet | Max meet |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for label in ["6max", "9max", "combined"]:
        item = pair.get(label, {})
        lines.append(
            f"| {label} | {item.get('total_pairs', 0)} | {item.get('covered_pairs', 0)} | "
            f"{item.get('coverage_rate', 0)*100:.1f}% | {item.get('missing_pairs', 0)} | "
            f"{item.get('min_pair_meet_count', 0)} | {item.get('median_pair_meet_count', 0)} | "
            f"{item.get('avg_pair_meet_count', 0)} | {item.get('max_pair_meet_count', 0)} |"
        )
    if failed:
        lines.extend(["", "## Run Errors", ""])
        for item in failed:
            lines.append(f"- {item.get('label')} seed {item.get('seed')}: {item.get('returncode') or item.get('parse_error')}")
    else:
        lines.extend(["", "No run errors were reported."])

    for key, title in [("combined", "Combined Ranking"), ("6max", "6-Max Ranking"), ("9max", "9-Max Ranking")]:
        lines.extend(["", f"## {title}", "", markdown_table(result["summary"][key])])

    focus = {"mybot_v_final", "mybot_final_drawdiscipline_v1", "mybot_final_pressure_v1", "mybot_v5_candidate", "mybot_v5_low_variance", "mybot_stable_v4", "mybot"}
    focus_records = [row for row in result["summary"]["combined"] if row["bot"] in focus]
    lines.extend(["", "## Focus Bots", "", markdown_table(focus_records)])
    lines.extend(
        [
            "",
            "## Files",
            "",
            "- Raw JSON files: `docs/swiss-objective-benchmark/swiss_*_seed*.json`",
            "- Aggregate JSON: `docs/swiss-objective-benchmark/objective-swiss-benchmark-aggregate.json`",
            "- Match rows CSV: `docs/swiss-objective-benchmark/objective-swiss-benchmark-match-rows.csv`",
            "- Summary CSV: `docs/swiss-objective-benchmark/objective-swiss-benchmark-summary.csv`",
            "- Run error log: `docs/swiss-objective-benchmark/objective-swiss-benchmark-run-errors.jsonl`",
        ]
    )
    report.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def aggregate_outputs(out: Path, args: argparse.Namespace, run_results: list[dict[str, Any]]) -> dict[str, Any]:
    json_files = sorted(out.glob("swiss_*_rounds*_seed*.json"))
    rows, context = collect_rows(json_files)
    result = aggregate(rows, context)
    aggregate_path = out / "objective-swiss-benchmark-aggregate.json"
    aggregate_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    write_csv(out / "objective-swiss-benchmark-match-rows.csv", rows)
    summary_rows = []
    for label, records in result["summary"].items():
        for record in records:
            summary_rows.append({"format": label, **record})
    write_csv(out / "objective-swiss-benchmark-summary.csv", summary_rows)
    write_report(out, result, args, run_results)
    return result


def main() -> None:
    args = parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    configs = make_configs(args)
    run_results: list[dict[str, Any]] = []

    if not args.aggregate_only:
        print(f"Running {len(configs)} Swiss seeds with {args.jobs} workers...")
        started = time.time()
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as executor:
            future_map = {executor.submit(run_one, config): config for config in configs}
            completed_count = 0
            for future in as_completed(future_map):
                result = future.result()
                run_results.append(result)
                completed_count += 1
                status = "SKIP" if result.get("skipped") else "OK" if result.get("ok") else "FAIL"
                print(
                    f"[{completed_count:03d}/{len(configs):03d}] {status} "
                    f"{result.get('label')} seed={result.get('seed')} "
                    f"elapsed={result.get('elapsed_s', 0)}s",
                    flush=True,
                )
        print(f"Batch finished in {(time.time() - started) / 3600:.2f} hours")
    else:
        print("Aggregate-only mode; existing JSON files will be used.")

    append_failed_runs(out, run_results)
    result = aggregate_outputs(out, args, run_results)
    print("Wrote aggregate and report files.")
    print("Combined top 10:")
    for row in result["summary"]["combined"][:10]:
        print(f"{row['rank']:2d}. {row['bot']:34s} total={row['total_cumulative']:10.0f} median={row['median']:8.1f} busts={row['bust_count']:4d}")


if __name__ == "__main__":
    main()
