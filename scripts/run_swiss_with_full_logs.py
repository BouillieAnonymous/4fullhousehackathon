#!/usr/bin/env python
"""Run Swiss pairings and store full run_match logs with hand-level data."""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import statistics
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = REPO_ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
sys.path.insert(0, str(ENGINE_DIR))

from sandbox.match import run_match


DEFAULT_BOT = "mybot_2_1"
DEFAULT_TABLE_SIZE = 6
DEFAULT_ROUNDS = 2
DEFAULT_HANDS = 100
DEFAULT_SEEDS = [3201, 3202, 3203, 3204, 3205]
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
DEFAULT_OUTPUT_DIR = (
    "docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger"
)
STARTING_STACK = 10000


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bot", default=DEFAULT_BOT)
    parser.add_argument("--table-size", type=int, default=DEFAULT_TABLE_SIZE, choices=(6, 9))
    parser.add_argument("--rounds", type=int, default=DEFAULT_ROUNDS)
    parser.add_argument("--hands", type=int, default=DEFAULT_HANDS)
    parser.add_argument("--seeds", nargs="*", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--bots", nargs="*", default=DEFAULT_BOTS)
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT_DIR)
    return parser.parse_args()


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


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: to_csv_value(row.get(k)) for k in fieldnames})


def to_csv_value(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def action_name(action: dict) -> str:
    value = action.get("action")
    if isinstance(value, dict):
        return str(value.get("action", ""))
    return str(value or "")


def action_amount(action: dict) -> int:
    value = action.get("amount")
    if value is None and isinstance(action.get("action"), dict):
        value = action["action"].get("amount")
    try:
        return int(value or 0)
    except Exception:
        return 0


def extract_my_actions(hand: dict, target_bot: str) -> list[dict]:
    actions = []
    for event in hand.get("events", []) or []:
        if not isinstance(event, dict):
            continue
        if event.get("type") != "action" or event.get("bot_id") != target_bot:
            continue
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
    if actions:
        return actions
    fallback = []
    for event in hand.get("action_log", []) or []:
        if isinstance(event, dict) and event.get("bot_id") == target_bot:
            fallback.append(dict(event))
    return fallback


def winners_amount(winners, target_bot: str) -> int:
    total = 0
    if isinstance(winners, dict):
        winners = [winners]
    for entry in winners or []:
        if not isinstance(entry, dict):
            continue
        if entry.get("bot_id") == target_bot or entry.get("bot") == target_bot or entry.get("player") == target_bot:
            try:
                total += int(entry.get("amount", 0) or 0)
            except Exception:
                pass
    return total


def extract_revealed_cards(hand: dict, target_bot: str):
    revealed = hand.get("revealed_cards")
    if isinstance(revealed, dict):
        return revealed.get(target_bot)
    return None


def extract_hand_strength(hand: dict, target_bot: str):
    strengths = hand.get("hand_strengths")
    if isinstance(strengths, dict):
        return strengths.get(target_bot)
    return None


def action_summary(actions: list[dict]) -> str:
    parts = []
    for action in actions or []:
        name = action_name(action)
        amount = action_amount(action)
        street = action.get("street")
        if amount:
            parts.append(f"{street}:{name}:{amount}")
        else:
            parts.append(f"{street}:{name}")
    return "; ".join(parts)


def build_hand_flags(row: dict) -> dict:
    delta = row["hand_delta"]
    pot = row.get("pot") or 0
    return {
        "mybot_folded": row["mybot_folded"],
        "mybot_all_in": row["mybot_all_in"],
        "mybot_showdown": row["mybot_showdown"],
        "mybot_won_hand": row["mybot_won_hand"],
        "loss_1000": delta <= -1000,
        "loss_2000": delta <= -2000,
        "win_1000": delta >= 1000,
        "win_2000": delta >= 2000,
        "all_in_loss": row["mybot_all_in"] and delta < 0,
        "bust_hand": row["end_stack"] == 0,
        "large_pot_loss": pot >= 3000 and delta < 0,
        "large_pot_win": pot >= 3000 and delta > 0,
    }


def ledger_row_for_hand(
    hand: dict,
    target_bot: str,
    seed: int,
    round_number: int,
    table_index: int,
    match_seed: int,
    match_id: str,
    table_bots: list[str],
    start_stack: int,
) -> tuple[dict, int]:
    final_stacks = hand.get("final_stacks", {}) if isinstance(hand.get("final_stacks"), dict) else {}
    end_stack = final_stacks.get(target_bot, start_stack)
    hand_delta = end_stack - start_stack
    my_actions = extract_my_actions(hand, target_bot)
    names = [action_name(action) for action in my_actions]
    mybot_all_in = any(name == "all_in" for name in names) or any(action.get("stack_after") == 0 for action in my_actions)
    mybot_folded = any(name == "fold" for name in names)
    mybot_showdown = bool(hand.get("showdown"))
    mybot_won_amount = winners_amount(hand.get("winners"), target_bot)
    mybot_won_hand = mybot_won_amount > 0
    invested = sum(
        action_amount(action)
        for action in my_actions
        if action_name(action) in ("call", "raise", "bet", "all_in", "small_blind", "big_blind")
    )
    row = {
        "outer_swiss_seed": seed,
        "round": round_number,
        "table_index": table_index,
        "match_seed": match_seed,
        "match_id": match_id,
        "hand_num": hand.get("hand_num"),
        "hand_id": hand.get("hand_id"),
        "table_bots": table_bots,
        "start_stack": start_stack,
        "end_stack": end_stack,
        "hand_delta": hand_delta,
        "pot": hand.get("pot"),
        "street_ended": hand.get("street"),
        "board": hand.get("community_cards"),
        "showdown": hand.get("showdown"),
        "revealed_cards_mybot": extract_revealed_cards(hand, target_bot),
        "hand_strength_mybot": extract_hand_strength(hand, target_bot),
        "winners": hand.get("winners"),
        "mybot_won_amount": mybot_won_amount,
        "mybot_invested_total": invested,
        "mybot_actions": my_actions,
        "raw_action_log": hand.get("action_log"),
        "events": hand.get("events"),
        "mybot_folded": mybot_folded,
        "mybot_all_in": mybot_all_in,
        "mybot_showdown": mybot_showdown,
        "mybot_won_hand": mybot_won_hand,
    }
    row.update(build_hand_flags(row))
    return row, end_stack


def aggregate_by_seed(rows: list[dict], ranking_rows: list[dict], target_bot: str) -> list[dict]:
    by_seed = {}
    for row in rows:
        by_seed.setdefault(row["outer_swiss_seed"], []).append(row)
    ranking_map = {row["seed"]: row for row in ranking_rows}
    out = []
    for seed, items in sorted(by_seed.items()):
        deltas = [row["hand_delta"] for row in items]
        rank_row = ranking_map.get(seed, {})
        out.append(
            {
                "outer_swiss_seed": seed,
                "total_hands": len(items),
                "sum_delta": sum(deltas),
                "final_rank": rank_row.get("target_final_rank"),
                "bust_count_from_match_summary": rank_row.get("target_bust_count"),
                "min_hand_delta": min(deltas) if deltas else 0,
                "max_hand_delta": max(deltas) if deltas else 0,
                "count_loss_1000": sum(1 for row in items if row["loss_1000"]),
                "count_loss_2000": sum(1 for row in items if row["loss_2000"]),
                "count_win_1000": sum(1 for row in items if row["win_1000"]),
                "count_win_2000": sum(1 for row in items if row["win_2000"]),
                "count_all_in": sum(1 for row in items if row["mybot_all_in"]),
                "count_all_in_loss": sum(1 for row in items if row["all_in_loss"]),
                "count_bust_hand": sum(1 for row in items if row["bust_hand"]),
                "count_showdown": sum(1 for row in items if row["mybot_showdown"]),
                "count_showdown_loss": sum(1 for row in items if row["mybot_showdown"] and row["hand_delta"] < 0),
                "count_fold": sum(1 for row in items if any(action_name(a) == "fold" for a in row["mybot_actions"])),
                "count_call": sum(1 for row in items if any(action_name(a) == "call" for a in row["mybot_actions"])),
                "count_raise": sum(1 for row in items if any(action_name(a) == "raise" for a in row["mybot_actions"])),
                "count_all_in_action": sum(1 for row in items if any(action_name(a) == "all_in" for a in row["mybot_actions"])),
                "largest_pot_lost": max([row.get("pot") or 0 for row in items if row["hand_delta"] < 0] or [0]),
                "largest_pot_won": max([row.get("pot") or 0 for row in items if row["hand_delta"] > 0] or [0]),
            }
        )
    return out


def aggregate_by_table(rows: list[dict], table_summary_rows: list[dict]) -> list[dict]:
    by_table = {}
    for row in rows:
        key = (row["outer_swiss_seed"], row["round"], row["table_index"], row["match_seed"], row["match_id"])
        by_table.setdefault(key, []).append(row)
    summary_map = {
        (row["outer_swiss_seed"], row["round"], row["table_index"], row["match_seed"], row["match_id"]): row
        for row in table_summary_rows
    }
    out = []
    for key, items in sorted(by_table.items()):
        summary = summary_map.get(key, {})
        deltas = [row["hand_delta"] for row in items]
        out.append(
            {
                "outer_swiss_seed": key[0],
                "round": key[1],
                "table_index": key[2],
                "match_seed": key[3],
                "match_id": key[4],
                "table_bots": summary.get("table_bots"),
                "target_delta": summary.get("target_delta"),
                "target_final_stack": summary.get("target_final_stack"),
                "target_busted": summary.get("target_busted"),
                "total_hands": len(items),
                "min_hand_delta": min(deltas) if deltas else 0,
                "max_hand_delta": max(deltas) if deltas else 0,
                "count_loss_1000": sum(1 for row in items if row["loss_1000"]),
                "count_loss_2000": sum(1 for row in items if row["loss_2000"]),
                "count_all_in_loss": sum(1 for row in items if row["all_in_loss"]),
                "count_bust_hand": sum(1 for row in items if row["bust_hand"]),
                "count_win_1000": sum(1 for row in items if row["win_1000"]),
                "count_win_2000": sum(1 for row in items if row["win_2000"]),
            }
        )
    return out


def md_table(headers: list[str], rows: list[list]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(md_value(value) for value in row) + " |")
    return "\n".join(lines)


def md_value(value) -> str:
    if isinstance(value, (list, dict)):
        return "`" + json.dumps(value, ensure_ascii=False) + "`"
    if value is None:
        return ""
    return str(value)


def top_hand_rows(rows: list[dict]) -> list[list]:
    return [
        [
            row["outer_swiss_seed"],
            row["round"],
            row["match_seed"],
            row["hand_num"],
            row["hand_id"],
            row["hand_delta"],
            row["start_stack"],
            row["end_stack"],
            row["pot"],
            row["board"],
            row["revealed_cards_mybot"],
            row["hand_strength_mybot"],
            row["showdown"],
            action_summary(row["mybot_actions"]),
            row["winners"],
            {
                "loss_1000": row["loss_1000"],
                "loss_2000": row["loss_2000"],
                "win_1000": row["win_1000"],
                "win_2000": row["win_2000"],
                "all_in_loss": row["all_in_loss"],
                "bust_hand": row["bust_hand"],
                "large_pot_loss": row["large_pot_loss"],
                "large_pot_win": row["large_pot_win"],
            },
        ]
        for row in rows
    ]


def render_report(
    args: argparse.Namespace,
    ranking_by_seed: list[dict],
    agg_seed_rows: list[dict],
    agg_table_rows: list[dict],
    big_loss: list[dict],
    big_win: list[dict],
    files_written: list[str],
) -> str:
    loss_top = sorted(big_loss, key=lambda row: row["hand_delta"])[:30]
    win_top = sorted(big_win, key=lambda row: row["hand_delta"], reverse=True)[:30]
    lines = [
        "# MyBot 2.1 Full Swiss Logger Data Report",
        "",
        "## Scope",
        f"- bot: {args.bot}",
        "- source: direct Swiss run with run_match()",
        "- purpose: data extraction only",
        "- no strategy analysis included",
        "",
        "## Swiss Config",
        f"- seeds: {args.seeds}",
        f"- rounds: {args.rounds}",
        f"- hands: {args.hands}",
        f"- table_size: {args.table_size}",
        f"- bots: {args.bots}",
        f"- output_dir: {args.output_dir}",
        "",
        "## Ranking By Seed",
        md_table(
            ["seed", "target_delta", "target_final_rank", "target_bust_count", "target_worst_match", "target_best_match", "positive_rate"],
            [
                [row["seed"], row["target_delta"], row["target_final_rank"], row["target_bust_count"], row["target_worst_match"], row["target_best_match"], row["positive_rate"]]
                for row in ranking_by_seed
            ],
        ),
        "",
        "## Aggregate By Seed",
        md_table(
            ["outer_swiss_seed", "total_hands", "sum_delta", "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000", "count_all_in_loss", "count_bust_hand", "count_win_1000", "count_win_2000"],
            [
                [row["outer_swiss_seed"], row["total_hands"], row["sum_delta"], row["min_hand_delta"], row["max_hand_delta"], row["count_loss_1000"], row["count_loss_2000"], row["count_all_in_loss"], row["count_bust_hand"], row["count_win_1000"], row["count_win_2000"]]
                for row in agg_seed_rows
            ],
        ),
        "",
        "## Aggregate By Table",
        md_table(
            ["outer_swiss_seed", "round", "table_index", "match_seed", "target_delta", "target_final_stack", "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000", "count_all_in_loss", "count_bust_hand"],
            [
                [row["outer_swiss_seed"], row["round"], row["table_index"], row["match_seed"], row["target_delta"], row["target_final_stack"], row["min_hand_delta"], row["max_hand_delta"], row["count_loss_1000"], row["count_loss_2000"], row["count_all_in_loss"], row["count_bust_hand"]]
                for row in agg_table_rows
            ],
        ),
        "",
        "## Top 30 Biggest Loss Hands",
        md_table(
            ["outer_swiss_seed", "round", "match_seed", "hand_num", "hand_id", "hand_delta", "start_stack", "end_stack", "pot", "board", "revealed_cards_mybot", "hand_strength_mybot", "showdown", "mybot_actions", "winners", "flags"],
            top_hand_rows(loss_top),
        ),
        "",
        "## Top 30 Biggest Win Hands",
        md_table(
            ["outer_swiss_seed", "round", "match_seed", "hand_num", "hand_id", "hand_delta", "start_stack", "end_stack", "pot", "board", "revealed_cards_mybot", "hand_strength_mybot", "showdown", "mybot_actions", "winners", "flags"],
            top_hand_rows(win_top),
        ),
        "",
        "## Files Written",
        *[f"- {path}" for path in files_written],
        "",
        "## Data-Only Notes",
        "- This report contains data only.",
        "- No strategy analysis is included.",
        "- Use extracted JSON/CSV for manual review.",
        "",
    ]
    return "\n".join(lines)


def run_seed(
    seed: int,
    args: argparse.Namespace,
    output_dir: Path,
    target_bot: str,
) -> tuple[dict, list[dict], list[dict], list[dict], list[str]]:
    rng = random.Random(seed)
    shuffled = list(args.bots)
    rng.shuffle(shuffled)
    tie_break = {bot: index for index, bot in enumerate(shuffled)}

    cumulative = {bot: 0 for bot in args.bots}
    match_deltas = {bot: [] for bot in args.bots}
    table_history = {bot: [] for bot in args.bots}
    rank_history = {bot: [ranking_from_cumulative(cumulative)[bot]] for bot in args.bots}
    errors = {bot: [] for bot in args.bots}
    rounds = []
    files_written = []
    ledger_rows = []
    table_summary_rows = []

    raw_dir = output_dir / "raw"
    for round_number in range(1, args.rounds + 1):
        tables = make_tables(cumulative, tie_break, args.table_size)
        round_record = {"round": round_number, "tables": []}
        for table_index, table in enumerate(tables, start=1):
            match_seed = seed + round_number * 1000 + table_index
            match_id = f"fullswiss_{seed}_r{round_number}_t{table_index}_s{match_seed}"
            bot_paths = {bot: str(BOT_DIR / bot / "bot.py") for bot in table}
            cwd = Path.cwd()
            os.chdir(str(ENGINE_DIR))
            try:
                result = run_match(
                    match_id=match_id,
                    bot_paths=bot_paths,
                    n_hands=args.hands,
                    verbose=False,
                    seed=match_seed,
                )
            finally:
                os.chdir(str(cwd))

            full_path = raw_dir / (
                f"full_match_seed_{seed}_round_{round_number}_table_{table_index}_match_seed_{match_seed}.json"
            )
            write_json(full_path, result)
            files_written.append(str(full_path.relative_to(REPO_ROOT)))

            deltas = result.get("chip_delta", {})
            bot_errors = result.get("bot_errors", {})
            final_stacks = result.get("final_stacks", {})
            table_record = {
                "table_index": table_index,
                "seed": match_seed,
                "bots": table,
                "ok": True,
                "match_id": result.get("match_id"),
                "duration_s": result.get("duration_s"),
                "deltas": deltas,
                "full_match_log_path": str(full_path.relative_to(REPO_ROOT)),
                "hand_count": len(result.get("hands", [])),
                "final_stacks": final_stacks,
                "chip_delta": deltas,
                "bot_errors": bot_errors,
            }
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

            if target_bot in table:
                start_stack = STARTING_STACK
                for hand in result.get("hands", []) or []:
                    row, start_stack = ledger_row_for_hand(
                        hand,
                        target_bot,
                        seed,
                        round_number,
                        table_index,
                        match_seed,
                        match_id,
                        table,
                        start_stack,
                    )
                    ledger_rows.append(row)
                table_summary_rows.append(
                    {
                        "outer_swiss_seed": seed,
                        "round": round_number,
                        "table_index": table_index,
                        "match_seed": match_seed,
                        "match_id": match_id,
                        "table_bots": table,
                        "target_delta": deltas.get(target_bot),
                        "target_final_stack": final_stacks.get(target_bot),
                        "target_busted": bool((final_stacks.get(target_bot) or 0) <= 0),
                    }
                )

        ranks = ranking_from_cumulative(cumulative)
        for bot in args.bots:
            rank_history[bot].append(ranks[bot])
        round_record["ranking_after_round"] = ranks
        rounds.append(round_record)

    final_ranks = ranking_from_cumulative(cumulative)
    bots = {}
    for bot in args.bots:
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
            for bot in args.bots
        ),
        key=lambda row: row["final_rank"],
    )
    swiss_result = {
        "config": {
            "table_size": args.table_size,
            "rounds": args.rounds,
            "hands": args.hands,
            "seed": seed,
            "bot_count": len(args.bots),
            "target_bot": target_bot,
            "output_dir": str(output_dir),
        },
        "ranking": ranking,
        "bots": bots,
        "rounds": rounds,
    }
    full_swiss_path = raw_dir / f"full_swiss_seed_{seed}.json"
    write_json(full_swiss_path, swiss_result)
    files_written.append(str(full_swiss_path.relative_to(REPO_ROOT)))
    ranking_row = {
        "seed": seed,
        "target_delta": bots[target_bot]["cumulative_delta"],
        "target_final_rank": bots[target_bot]["final_rank"],
        "target_bust_count": bots[target_bot]["bust_count"],
        "target_worst_match": bots[target_bot]["worst_match"],
        "target_best_match": bots[target_bot]["best_match"],
        "positive_rate": bots[target_bot]["positive_rate"],
    }
    return swiss_result, ledger_rows, table_summary_rows, [ranking_row], files_written


def main() -> int:
    args = parse_args()
    validate_bots(args.bots)
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = REPO_ROOT / output_dir
    (output_dir / "raw").mkdir(parents=True, exist_ok=True)
    (output_dir / "extracted").mkdir(parents=True, exist_ok=True)

    all_swiss = []
    ledger_rows = []
    table_summary_rows = []
    ranking_rows = []
    files_written = []

    for seed in args.seeds:
        swiss_result, seed_ledger, seed_table_summary, seed_ranking, seed_files = run_seed(
            seed, args, output_dir, args.bot
        )
        all_swiss.append(swiss_result)
        ledger_rows.extend(seed_ledger)
        table_summary_rows.extend(seed_table_summary)
        ranking_rows.extend(seed_ranking)
        files_written.extend(seed_files)

    big_loss_rows = [
        row for row in ledger_rows
        if row["loss_1000"] or row["loss_2000"] or row["all_in_loss"] or row["bust_hand"] or row["large_pot_loss"]
    ]
    big_win_rows = [
        row for row in ledger_rows
        if row["win_1000"] or row["win_2000"] or row["large_pot_win"]
    ]
    agg_seed_rows = aggregate_by_seed(ledger_rows, ranking_rows, args.bot)
    agg_table_rows = aggregate_by_table(ledger_rows, table_summary_rows)

    extracted_dir = output_dir / "extracted"
    paths_payloads = [
        (extracted_dir / f"{args.bot}_hand_ledger.json", ledger_rows),
        (extracted_dir / "big_loss_hands.json", big_loss_rows),
        (extracted_dir / "big_win_hands.json", big_win_rows),
        (extracted_dir / "aggregate_by_seed.json", agg_seed_rows),
        (extracted_dir / "aggregate_by_table.json", agg_table_rows),
        (extracted_dir / "ranking_by_seed.json", ranking_rows),
    ]
    for path, payload in paths_payloads:
        write_json(path, payload)
        files_written.append(str(path.relative_to(REPO_ROOT)))

    hand_fields = [
        "outer_swiss_seed", "round", "table_index", "match_seed", "match_id", "hand_num", "hand_id", "table_bots",
        "start_stack", "end_stack", "hand_delta", "pot", "street_ended", "board", "showdown", "revealed_cards_mybot",
        "hand_strength_mybot", "winners", "mybot_won_amount", "mybot_invested_total", "mybot_folded", "mybot_all_in",
        "mybot_showdown", "mybot_won_hand", "loss_1000", "loss_2000", "win_1000", "win_2000", "all_in_loss",
        "bust_hand", "large_pot_loss", "large_pot_win", "mybot_actions", "raw_action_log", "events",
    ]
    write_csv(extracted_dir / f"{args.bot}_hand_ledger.csv", ledger_rows, hand_fields)
    write_csv(extracted_dir / "big_loss_hands.csv", big_loss_rows, hand_fields)
    write_csv(extracted_dir / "big_win_hands.csv", big_win_rows, hand_fields)
    files_written.extend([
        str((extracted_dir / f"{args.bot}_hand_ledger.csv").relative_to(REPO_ROOT)),
        str((extracted_dir / "big_loss_hands.csv").relative_to(REPO_ROOT)),
        str((extracted_dir / "big_win_hands.csv").relative_to(REPO_ROOT)),
    ])

    seed_fields = [
        "outer_swiss_seed", "total_hands", "sum_delta", "final_rank", "bust_count_from_match_summary", "min_hand_delta",
        "max_hand_delta", "count_loss_1000", "count_loss_2000", "count_win_1000", "count_win_2000", "count_all_in",
        "count_all_in_loss", "count_bust_hand", "count_showdown", "count_showdown_loss", "count_fold", "count_call",
        "count_raise", "count_all_in_action", "largest_pot_lost", "largest_pot_won",
    ]
    table_fields = [
        "outer_swiss_seed", "round", "table_index", "match_seed", "match_id", "table_bots", "target_delta",
        "target_final_stack", "target_busted", "total_hands", "min_hand_delta", "max_hand_delta", "count_loss_1000",
        "count_loss_2000", "count_all_in_loss", "count_bust_hand", "count_win_1000", "count_win_2000",
    ]
    ranking_fields = [
        "seed", "target_delta", "target_final_rank", "target_bust_count", "target_worst_match", "target_best_match", "positive_rate"
    ]
    write_csv(extracted_dir / "aggregate_by_seed.csv", agg_seed_rows, seed_fields)
    write_csv(extracted_dir / "aggregate_by_table.csv", agg_table_rows, table_fields)
    write_csv(extracted_dir / "ranking_by_seed.csv", ranking_rows, ranking_fields)
    files_written.extend([
        str((extracted_dir / "aggregate_by_seed.csv").relative_to(REPO_ROOT)),
        str((extracted_dir / "aggregate_by_table.csv").relative_to(REPO_ROOT)),
        str((extracted_dir / "ranking_by_seed.csv").relative_to(REPO_ROOT)),
    ])

    report_path = output_dir / "full-swiss-log-report.md"
    report_path.write_text(
        render_report(args, ranking_rows, agg_seed_rows, agg_table_rows, big_loss_rows, big_win_rows, files_written),
        encoding="utf-8",
    )
    files_written.append(str(report_path.relative_to(REPO_ROOT)))

    print(f"seeds processed: {args.seeds}")
    print(f"full match logs written: {sum(1 for path in files_written if '/raw/full_match_seed_' in path.replace(chr(92), '/'))}")
    print(f"hand ledger rows: {len(ledger_rows)}")
    print(f"output_dir: {output_dir}")
    print(f"report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
