"""Run a local Swiss-style Fullhouse qualifier simulation.

The script is intended to be launched from the repository root:

    python scripts/run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201

It groups bots by cumulative chip delta at the start of each round, runs the
official sandbox/match.py for each table, and reports cumulative standings plus
per-bot risk metrics.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path


REQUIRED_POOL = [
    "mybot",
    "mybot_v5_candidate",
    "mybot_v5_low_variance",
    "mybot_v5_anti_balanced",
    "mybot_stable_v4",
    "mybot_balanced_exploit_v3",
    "mybot_value_risk_v3",
    "logic_balanced",
    "logic_value",
    "logic_exploit",
    "logic_risk",
    "logic_texture",
    "logic_pot_odds",
    "shark",
    "template",
    "mathematician",
    "ref_bot_2",
    "aggressor",
    "logic_random",
]


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
MATCH_PATH = ENGINE_DIR / "sandbox" / "match.py"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table-size", type=int, choices=(6, 9), default=9)
    parser.add_argument("--rounds", type=int, default=6)
    parser.add_argument("--hands", type=int, default=400)
    parser.add_argument("--seed", type=int, default=2101)
    parser.add_argument(
        "--bots",
        nargs="*",
        help="Optional explicit bot names. Defaults to required pool plus all discovered bots.",
    )
    parser.add_argument(
        "--match-python",
        default=None,
        help="Python executable used to run sandbox/match.py. Defaults to .venv310 if present.",
    )
    parser.add_argument("--json", action="store_true", help="Emit full JSON instead of a concise table.")
    return parser.parse_args()


def default_match_python() -> str:
    if os.name == "nt":
        candidate = ENGINE_DIR / ".venv310" / "Scripts" / "python.exe"
    else:
        candidate = ENGINE_DIR / ".venv310" / "bin" / "python"
    return str(candidate if candidate.exists() else Path(sys.executable))


def discover_bots() -> list[str]:
    discovered = []
    if BOT_DIR.exists():
        for child in BOT_DIR.iterdir():
            if (child / "bot.py").is_file():
                discovered.append(child.name)
    ordered = []
    for bot in REQUIRED_POOL + sorted(discovered):
        if bot not in ordered:
            ordered.append(bot)
    return ordered


def validate_bots(bot_names: list[str]) -> None:
    missing = [bot for bot in bot_names if not (BOT_DIR / bot / "bot.py").is_file()]
    if missing:
        raise SystemExit("Missing bot.py for: " + ", ".join(missing))


def make_tables(standings: dict[str, int], tie_break: dict[str, int], table_size: int) -> list[list[str]]:
    ordered = sorted(standings, key=lambda b: (-standings[b], tie_break[b], b))
    tables = [ordered[i : i + table_size] for i in range(0, len(ordered), table_size)]
    if len(tables) > 1 and len(tables[-1]) == 1:
        tables[-1].insert(0, tables[-2].pop())
    return tables


def run_match(match_python: str, table: list[str], hands: int, seed: int) -> dict:
    cmd = [
        match_python,
        str(MATCH_PATH),
        *[str(BOT_DIR / bot / "bot.py") for bot in table],
        "--hands",
        str(hands),
        "--seed",
        str(seed),
        "--json",
    ]
    env = {**os.environ, "PYTHONUTF8": "1"}
    completed = subprocess.run(
        cmd,
        cwd=str(ENGINE_DIR),
        capture_output=True,
        text=True,
        timeout=max(120, hands),
        env=env,
    )
    if completed.returncode != 0:
        return {
            "ok": False,
            "returncode": completed.returncode,
            "stdout_tail": completed.stdout[-1200:],
            "stderr_tail": completed.stderr[-1200:],
        }
    try:
        payload = json.loads(completed.stdout.strip().splitlines()[-1])
    except Exception as exc:
        return {
            "ok": False,
            "parse_error": str(exc),
            "stdout_tail": completed.stdout[-1200:],
            "stderr_tail": completed.stderr[-1200:],
        }
    return {"ok": True, "payload": payload}


def metric_summary(values: list[int]) -> dict:
    if not values:
        return {
            "matches": 0,
            "cumulative_delta": 0,
            "average_delta": 0,
            "median_delta": 0,
            "positive_rate": 0,
            "bust_count": 0,
            "worst_match": 0,
            "best_match": 0,
            "worst_3_average": 0,
        }
    worst3 = sorted(values)[:3]
    return {
        "matches": len(values),
        "cumulative_delta": sum(values),
        "average_delta": round(sum(values) / len(values), 2),
        "median_delta": statistics.median(values),
        "positive_rate": round(sum(1 for value in values if value > 0) / len(values), 3),
        "bust_count": sum(1 for value in values if value <= -10000),
        "worst_match": min(values),
        "best_match": max(values),
        "worst_3_average": round(sum(worst3) / len(worst3), 2),
    }


def ranking_from_cumulative(cumulative: dict[str, int]) -> dict[str, int]:
    ordered = sorted(cumulative, key=lambda b: (-cumulative[b], b))
    return {bot: index + 1 for index, bot in enumerate(ordered)}


def simulate(args: argparse.Namespace) -> dict:
    bot_names = args.bots if args.bots else discover_bots()
    validate_bots(bot_names)
    match_python = args.match_python or default_match_python()

    rng = random.Random(args.seed)
    shuffled = list(bot_names)
    rng.shuffle(shuffled)
    tie_break = {bot: index for index, bot in enumerate(shuffled)}

    cumulative = {bot: 0 for bot in bot_names}
    match_deltas = {bot: [] for bot in bot_names}
    table_history = {bot: [] for bot in bot_names}
    rank_history = {bot: [ranking_from_cumulative(cumulative)[bot]] for bot in bot_names}
    errors = {bot: [] for bot in bot_names}
    rounds = []

    for round_number in range(1, args.rounds + 1):
        tables = make_tables(cumulative, tie_break, args.table_size)
        round_record = {"round": round_number, "tables": []}
        for table_index, table in enumerate(tables, start=1):
            match_seed = args.seed + round_number * 1000 + table_index
            result = run_match(match_python, table, args.hands, match_seed)
            table_record = {
                "table_index": table_index,
                "seed": match_seed,
                "bots": table,
                "ok": result["ok"],
            }
            if not result["ok"]:
                table_record["error"] = {k: v for k, v in result.items() if k != "ok"}
                for bot in table:
                    errors[bot].append({"round": round_number, "table": table_index, **table_record["error"]})
                round_record["tables"].append(table_record)
                continue

            payload = result["payload"]
            deltas = payload.get("chip_delta", {})
            bot_errors = payload.get("bot_errors", {})
            table_record["match_id"] = payload.get("match_id")
            table_record["duration_s"] = payload.get("duration_s")
            table_record["deltas"] = deltas
            round_record["tables"].append(table_record)

            for bot in table:
                delta = int(deltas.get(bot, 0))
                cumulative[bot] += delta
                match_deltas[bot].append(delta)
                table_history[bot].append(
                    {
                        "round": round_number,
                        "table_index": table_index,
                        "seed": match_seed,
                        "opponents": [other for other in table if other != bot],
                        "delta": delta,
                        "cumulative_after": cumulative[bot],
                    }
                )
                if bot_errors.get(bot):
                    errors[bot].append(
                        {
                            "round": round_number,
                            "table_index": table_index,
                            "seed": match_seed,
                            "errors": bot_errors[bot],
                        }
                    )

        ranks = ranking_from_cumulative(cumulative)
        for bot in bot_names:
            rank_history[bot].append(ranks[bot])
        round_record["ranking_after_round"] = ranks
        rounds.append(round_record)

    final_ranks = ranking_from_cumulative(cumulative)
    bots = {}
    for bot in bot_names:
        summary = metric_summary(match_deltas[bot])
        summary["final_rank"] = final_ranks[bot]
        summary["rank_history"] = rank_history[bot]
        summary["table_history"] = table_history[bot]
        summary["errors"] = errors[bot]
        bots[bot] = summary

    ranking = sorted(
        (
            {
                "bot": bot,
                **{k: v for k, v in bots[bot].items() if k not in ("table_history", "errors", "rank_history")},
            }
            for bot in bot_names
        ),
        key=lambda row: row["final_rank"],
    )
    return {
        "config": {
            "table_size": args.table_size,
            "rounds": args.rounds,
            "hands": args.hands,
            "seed": args.seed,
            "match_python": match_python,
            "bot_count": len(bot_names),
        },
        "ranking": ranking,
        "bots": bots,
        "rounds": rounds,
    }


def print_human(result: dict) -> None:
    config = result["config"]
    print(
        f"Swiss qualifier: {config['bot_count']} bots, "
        f"{config['rounds']} rounds, {config['table_size']}-max, "
        f"{config['hands']} hands, seed {config['seed']}"
    )
    print("rank bot cumulative avg median pos_rate bust worst3")
    for row in result["ranking"]:
        print(
            row["final_rank"],
            row["bot"],
            row["cumulative_delta"],
            row["average_delta"],
            row["median_delta"],
            row["positive_rate"],
            row["bust_count"],
            row["worst_3_average"],
        )


def main() -> None:
    args = parse_args()
    result = simulate(args)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_human(result)


if __name__ == "__main__":
    main()
