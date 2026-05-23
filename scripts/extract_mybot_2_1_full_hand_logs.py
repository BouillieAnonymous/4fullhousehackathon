#!/usr/bin/env python
"""Extract full hand logs for MyBot 2.1 from Swiss table records."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
BASE_DIR = BOT_DIR / "mybot_2_1" / "swiss-loss-analysis"
RAW_DIR = BASE_DIR / "raw"
FULL_LOG_DIR = BASE_DIR / "full_logs"
EXTRACT_DIR = BASE_DIR / "extracted" / "full_hand_logs"
REPORT_MD = BASE_DIR / "full-hand-log-report-patch1.md"
DEFAULT_SEEDS = [3201, 3202, 3203, 3204, 3205]
DEFAULT_BOT = "mybot_2_1"
STARTING_STACK = 10000


def load_run_match():
    sys.path.insert(0, str(ENGINE_DIR))
    from sandbox.match import run_match

    return run_match


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="*", type=int, default=DEFAULT_SEEDS)
    parser.add_argument("--hands", type=int, default=100)
    parser.add_argument("--bot", default=DEFAULT_BOT)
    return parser.parse_args()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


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


def swiss_path(seed: int) -> Path:
    return RAW_DIR / f"swiss_{seed}_r2_h100.json"


def target_tables(swiss: dict, outer_seed: int, bot: str) -> list[dict]:
    rows = []
    config = swiss.get("config", {})
    for round_record in swiss.get("rounds", []):
        for table in round_record.get("tables", []):
            if bot in table.get("bots", []):
                rows.append(
                    {
                        "outer_swiss_seed": outer_seed,
                        "swiss_config": config,
                        "round": round_record.get("round"),
                        "table_index": table.get("table_index"),
                        "table_seed": table.get("seed"),
                        "match_id": table.get("match_id"),
                        "bots": table.get("bots", []),
                        "deltas": table.get("deltas", {}),
                    }
                )
    return rows


def run_full_match(run_match, table: dict, hands: int) -> dict:
    bot_paths = {
        bot_name: str(BOT_DIR / bot_name / "bot.py")
        for bot_name in table["bots"]
    }
    cwd = Path.cwd()
    os.chdir(str(ENGINE_DIR))
    try:
        return run_match(
            match_id=table["match_id"],
            bot_paths=bot_paths,
            n_hands=hands,
            verbose=False,
            seed=table["table_seed"],
        )
    finally:
        os.chdir(str(cwd))


def full_log_path(table: dict) -> Path:
    return FULL_LOG_DIR / (
        f"swiss_{table['outer_swiss_seed']}_round_{table['round']}"
        f"_table_{table['table_index']}_seed_{table['table_seed']}_full.json"
    )


def reproduction_row(table: dict, result: dict, bot: str) -> dict:
    expected = table.get("deltas", {})
    actual = result.get("chip_delta", {})
    expected_delta = expected.get(bot)
    actual_delta = actual.get(bot)
    return {
        "outer_swiss_seed": table["outer_swiss_seed"],
        "round": table["round"],
        "table_index": table["table_index"],
        "table_seed": table["table_seed"],
        "match_id": table["match_id"],
        "bots": table["bots"],
        "expected_deltas": expected,
        "actual_deltas": actual,
        "delta_match_exact": expected == actual,
        "mybot_expected_delta": expected_delta,
        "mybot_actual_delta": actual_delta,
        "mybot_delta_diff": None if expected_delta is None or actual_delta is None else actual_delta - expected_delta,
        "hands_available": isinstance(result.get("hands"), list),
        "hand_count": len(result.get("hands", [])) if isinstance(result.get("hands"), list) else 0,
    }


def extract_actions_from_events(hand: dict, bot: str) -> list[dict]:
    actions = []
    for event in hand.get("events", []) or []:
        if not isinstance(event, dict):
            continue
        if event.get("type") != "action" or event.get("bot_id") != bot:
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
    return actions


def extract_actions_from_action_log(hand: dict, bot: str) -> list[dict]:
    actions = []
    for event in hand.get("action_log", []) or []:
        if not isinstance(event, dict):
            continue
        if event.get("bot_id") != bot:
            continue
        actions.append(dict(event))
    return actions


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


def winners_amount(hand: dict, bot: str) -> int:
    total = 0
    winners = hand.get("winners", [])
    if isinstance(winners, dict):
        winners = [winners]
    for winner in winners or []:
        if not isinstance(winner, dict):
            continue
        if winner.get("bot_id") == bot or winner.get("player") == bot or winner.get("bot") == bot:
            try:
                total += int(winner.get("amount", 0) or 0)
            except Exception:
                pass
    return total


def revealed_for_bot(hand: dict, bot: str):
    revealed = hand.get("revealed_cards")
    if isinstance(revealed, dict):
        return revealed.get(bot)
    return None


def strength_for_bot(hand: dict, bot: str):
    strengths = hand.get("hand_strengths")
    if isinstance(strengths, dict):
        return strengths.get(bot)
    return None


def ledger_rows_for_match(table: dict, result: dict, bot: str) -> list[dict]:
    rows = []
    previous_stack = STARTING_STACK
    for hand in result.get("hands", []) or []:
        if not isinstance(hand, dict):
            continue
        final_stacks = hand.get("final_stacks", {}) if isinstance(hand.get("final_stacks"), dict) else {}
        end_stack = final_stacks.get(bot, previous_stack)
        start_stack = previous_stack
        hand_delta = end_stack - start_stack
        previous_stack = end_stack

        event_actions = extract_actions_from_events(hand, bot)
        log_actions = extract_actions_from_action_log(hand, bot)
        my_actions = event_actions if event_actions else log_actions
        action_names = [action_name(action) for action in my_actions]
        mybot_all_in = any(name == "all_in" for name in action_names)
        mybot_all_in = mybot_all_in or any(action.get("stack_after") == 0 for action in my_actions)
        mybot_folded = any(name == "fold" for name in action_names)
        invested = sum(
            action_amount(action)
            for action in my_actions
            if action_name(action) in ("call", "raise", "bet", "all_in", "small_blind", "big_blind")
        )

        rows.append(
            {
                "outer_swiss_seed": table["outer_swiss_seed"],
                "round": table["round"],
                "table_index": table["table_index"],
                "table_seed": table["table_seed"],
                "match_id": table["match_id"],
                "table_bots": table["bots"],
                "hand_num": hand.get("hand_num"),
                "hand_id": hand.get("hand_id"),
                "start_stack": start_stack,
                "end_stack": end_stack,
                "hand_delta": hand_delta,
                "board": hand.get("community_cards"),
                "street_ended": hand.get("street"),
                "pot": hand.get("pot"),
                "showdown": hand.get("showdown"),
                "revealed_cards": revealed_for_bot(hand, bot),
                "hand_strength": strength_for_bot(hand, bot),
                "winners": hand.get("winners"),
                "mybot_won_amount": winners_amount(hand, bot),
                "mybot_invested_total": invested,
                "mybot_all_in": bool(mybot_all_in),
                "mybot_folded": bool(mybot_folded),
                "action_count_mybot": len(my_actions),
                "final_stack_after_hand": end_stack,
                "mybot_2_1_actions": my_actions,
                "raw_action_log": hand.get("action_log"),
                "events": hand.get("events"),
            }
        )
    return rows


def big_loss_flags(row: dict) -> dict:
    delta = row["hand_delta"]
    pot = row.get("pot") or 0
    return {
        "loss_1000": delta <= -1000,
        "loss_2000": delta <= -2000,
        "all_in_loss": bool(row["mybot_all_in"] and delta < 0),
        "bust_hand": row["final_stack_after_hand"] == 0,
        "large_pot_loss": bool(pot >= 3000 and delta < 0),
    }


def big_win_flags(row: dict) -> dict:
    delta = row["hand_delta"]
    pot = row.get("pot") or 0
    return {
        "win_1000": delta >= 1000,
        "win_2000": delta >= 2000,
        "large_pot_win": bool(pot >= 3000 and delta > 0),
    }


def with_loss_flags(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        flags = big_loss_flags(row)
        if any(flags.values()):
            item = dict(row)
            item["big_loss_flags"] = flags
            out.append(item)
    return out


def with_win_flags(rows: list[dict]) -> list[dict]:
    out = []
    for row in rows:
        flags = big_win_flags(row)
        if any(flags.values()):
            item = dict(row)
            item["big_win_flags"] = flags
            out.append(item)
    return out


def aggregate_rows(rows: list[dict], reproduction: list[dict]) -> tuple[list[dict], list[dict]]:
    by_seed = {}
    by_table = {}
    for row in rows:
        by_seed.setdefault(row["outer_swiss_seed"], []).append(row)
        key = (row["outer_swiss_seed"], row["round"], row["table_index"], row["table_seed"], row["match_id"])
        by_table.setdefault(key, []).append(row)

    seed_rows = []
    for seed, items in sorted(by_seed.items()):
        seed_rows.append(aggregate_common({"outer_swiss_seed": seed}, items))

    repro_by_table = {
        (r["outer_swiss_seed"], r["round"], r["table_index"], r["table_seed"], r["match_id"]): r
        for r in reproduction
    }
    table_rows = []
    for key, items in sorted(by_table.items()):
        repro = repro_by_table.get(key, {})
        prefix = {
            "outer_swiss_seed": key[0],
            "round": key[1],
            "table_index": key[2],
            "table_seed": key[3],
            "match_id": key[4],
            "expected_delta": repro.get("mybot_expected_delta"),
            "actual_delta": repro.get("mybot_actual_delta"),
            "delta_match_exact": repro.get("delta_match_exact"),
        }
        table_rows.append(aggregate_common(prefix, items))
    return seed_rows, table_rows


def aggregate_common(prefix: dict, items: list[dict]) -> dict:
    deltas = [row["hand_delta"] for row in items]
    loss_flags = [big_loss_flags(row) for row in items]
    win_flags = [big_win_flags(row) for row in items]
    return {
        **prefix,
        "total_hands": len(items),
        "sum_delta": sum(deltas),
        "min_hand_delta": min(deltas) if deltas else 0,
        "max_hand_delta": max(deltas) if deltas else 0,
        "count_loss_1000": sum(1 for flags in loss_flags if flags["loss_1000"]),
        "count_loss_2000": sum(1 for flags in loss_flags if flags["loss_2000"]),
        "count_win_1000": sum(1 for flags in win_flags if flags["win_1000"]),
        "count_win_2000": sum(1 for flags in win_flags if flags["win_2000"]),
        "count_all_in": sum(1 for row in items if row["mybot_all_in"]),
        "count_all_in_loss": sum(1 for flags in loss_flags if flags["all_in_loss"]),
        "count_bust_hand": sum(1 for flags in loss_flags if flags["bust_hand"]),
        "count_showdown": sum(1 for row in items if bool(row.get("showdown"))),
        "count_showdown_loss": sum(1 for row in items if bool(row.get("showdown")) and row["hand_delta"] < 0),
        "count_fold": sum(1 for row in items if any(action_name(a) == "fold" for a in row["mybot_2_1_actions"])),
        "count_call": sum(1 for row in items if any(action_name(a) == "call" for a in row["mybot_2_1_actions"])),
        "count_raise": sum(1 for row in items if any(action_name(a) == "raise" for a in row["mybot_2_1_actions"])),
        "count_all_in_action": sum(1 for row in items if any(action_name(a) == "all_in" for a in row["mybot_2_1_actions"])),
        "largest_pot_lost": max([row.get("pot") or 0 for row in items if row["hand_delta"] < 0] or [0]),
        "largest_pot_won": max([row.get("pot") or 0 for row in items if row["hand_delta"] > 0] or [0]),
    }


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


def flat_hand_row(row: dict) -> dict:
    return {
        "outer_swiss_seed": row["outer_swiss_seed"],
        "round": row["round"],
        "table_index": row["table_index"],
        "table_seed": row["table_seed"],
        "match_id": row["match_id"],
        "hand_num": row["hand_num"],
        "hand_id": row["hand_id"],
        "start_stack": row["start_stack"],
        "end_stack": row["end_stack"],
        "hand_delta": row["hand_delta"],
        "pot": row.get("pot"),
        "board": row.get("board"),
        "street_ended": row.get("street_ended"),
        "showdown": row.get("showdown"),
        "revealed_cards": row.get("revealed_cards"),
        "hand_strength": row.get("hand_strength"),
        "winners": row.get("winners"),
        "mybot_won_amount": row.get("mybot_won_amount"),
        "mybot_invested_total": row.get("mybot_invested_total"),
        "mybot_all_in": row.get("mybot_all_in"),
        "mybot_folded": row.get("mybot_folded"),
        "action_count_mybot": row.get("action_count_mybot"),
        "mybot_actions_summary": action_summary(row.get("mybot_2_1_actions")),
        "final_stack_after_hand": row.get("final_stack_after_hand"),
    }


HAND_CSV_FIELDS = [
    "outer_swiss_seed",
    "round",
    "table_index",
    "table_seed",
    "match_id",
    "hand_num",
    "hand_id",
    "start_stack",
    "end_stack",
    "hand_delta",
    "pot",
    "board",
    "street_ended",
    "showdown",
    "revealed_cards",
    "hand_strength",
    "winners",
    "mybot_won_amount",
    "mybot_invested_total",
    "mybot_all_in",
    "mybot_folded",
    "action_count_mybot",
    "mybot_actions_summary",
    "final_stack_after_hand",
]


def render_table(headers: list[str], rows: list[list[object]]) -> str:
    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        out.append("| " + " | ".join(md_value(value) for value in row) + " |")
    return "\n".join(out)


def md_value(value) -> str:
    if isinstance(value, (list, dict)):
        return "`" + json.dumps(value, ensure_ascii=False) + "`"
    if value is None:
        return ""
    return str(value)


def top_hand_rows(rows: list[dict]) -> list[list[object]]:
    return [
        [
            row["outer_swiss_seed"],
            row["round"],
            row["table_seed"],
            row["hand_num"],
            row["hand_id"],
            row["hand_delta"],
            row["start_stack"],
            row["end_stack"],
            row.get("pot"),
            row.get("board"),
            row.get("revealed_cards"),
            row.get("hand_strength"),
            row.get("showdown"),
            action_summary(row.get("mybot_2_1_actions")),
            row.get("winners"),
            row.get("big_loss_flags") or row.get("big_win_flags"),
        ]
        for row in rows
    ]


def render_report(
    reproduction: list[dict],
    aggregate_by_seed: list[dict],
    aggregate_by_table: list[dict],
    big_loss: list[dict],
    big_win: list[dict],
    files_written: list[str],
) -> str:
    loss_top = sorted(big_loss, key=lambda row: row["hand_delta"])[:20]
    win_top = sorted(big_win, key=lambda row: row["hand_delta"], reverse=True)[:20]
    lines = [
        "# MyBot 2.1 Patch 1 Full Hand Log Data Report",
        "",
        "## Scope",
        "- bot: mybot_2_1",
        "- source: direct run_match() import",
        "- purpose: full hand log extraction only",
        "- no strategy analysis included",
        "",
        "## Reproduction Check",
        render_table(
            ["outer_swiss_seed", "round", "table_index", "table_seed", "match_id", "expected_mybot_delta", "actual_mybot_delta", "diff", "delta_match_exact", "hand_count"],
            [
                [r["outer_swiss_seed"], r["round"], r["table_index"], r["table_seed"], r["match_id"], r["mybot_expected_delta"], r["mybot_actual_delta"], r["mybot_delta_diff"], r["delta_match_exact"], r["hand_count"]]
                for r in reproduction
            ],
        ),
        "",
        "## Aggregate By Seed",
        render_table(
            ["outer_swiss_seed", "total_hands", "sum_delta", "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000", "count_all_in_loss", "count_bust_hand", "count_win_1000", "count_win_2000"],
            [
                [r["outer_swiss_seed"], r["total_hands"], r["sum_delta"], r["min_hand_delta"], r["max_hand_delta"], r["count_loss_1000"], r["count_loss_2000"], r["count_all_in_loss"], r["count_bust_hand"], r["count_win_1000"], r["count_win_2000"]]
                for r in aggregate_by_seed
            ],
        ),
        "",
        "## Aggregate By Table",
        render_table(
            ["outer_swiss_seed", "round", "table_index", "table_seed", "expected_delta", "actual_delta", "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000", "count_all_in_loss", "count_bust_hand"],
            [
                [r["outer_swiss_seed"], r["round"], r["table_index"], r["table_seed"], r["expected_delta"], r["actual_delta"], r["min_hand_delta"], r["max_hand_delta"], r["count_loss_1000"], r["count_loss_2000"], r["count_all_in_loss"], r["count_bust_hand"]]
                for r in aggregate_by_table
            ],
        ),
        "",
        "## Top 20 Biggest Loss Hands",
        render_table(
            ["outer_swiss_seed", "round", "table_seed", "hand_num", "hand_id", "hand_delta", "start_stack", "end_stack", "pot", "board", "revealed_cards", "hand_strength", "showdown", "mybot_actions", "winners", "flags"],
            top_hand_rows(loss_top),
        ),
        "",
        "## Top 20 Biggest Win Hands",
        render_table(
            ["outer_swiss_seed", "round", "table_seed", "hand_num", "hand_id", "hand_delta", "start_stack", "end_stack", "pot", "board", "revealed_cards", "hand_strength", "showdown", "mybot_actions", "winners", "flags"],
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


def ensure_raw_swiss(seeds: list[int]) -> None:
    missing = [seed for seed in seeds if not swiss_path(seed).exists()]
    if missing:
        script = ROOT / "scripts" / "analyze_mybot_2_1_swiss_losses.py"
        if not script.exists():
            raise SystemExit("Missing Swiss raw JSON and analyze script.")
        import subprocess

        completed = subprocess.run([sys.executable, str(script)], cwd=str(ROOT), text=True)
        if completed.returncode != 0:
            raise SystemExit("Unable to generate Swiss raw JSON.")


def main() -> int:
    args = parse_args()
    FULL_LOG_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    ensure_raw_swiss(args.seeds)
    run_match = load_run_match()

    reproduction = []
    ledger = []
    files_written = []
    for seed in args.seeds:
        swiss = read_json(swiss_path(seed))
        for table in target_tables(swiss, seed, args.bot):
            result = run_full_match(run_match, table, args.hands)
            path = full_log_path(table)
            write_json(path, result)
            files_written.append(str(path.relative_to(ROOT)))
            reproduction.append(reproduction_row(table, result, args.bot))
            ledger.extend(ledger_rows_for_match(table, result, args.bot))

    big_loss = with_loss_flags(ledger)
    big_win = with_win_flags(ledger)
    aggregate_by_seed, aggregate_by_table = aggregate_rows(ledger, reproduction)

    outputs = [
        (EXTRACT_DIR / "reproduction_check.json", reproduction),
        (EXTRACT_DIR / "mybot_2_1_hand_ledger.json", ledger),
        (EXTRACT_DIR / "big_loss_hands_full.json", big_loss),
        (EXTRACT_DIR / "big_win_hands_full.json", big_win),
        (EXTRACT_DIR / "hand_log_aggregate_by_seed.json", aggregate_by_seed),
        (EXTRACT_DIR / "hand_log_aggregate_by_table.json", aggregate_by_table),
    ]
    for path, payload in outputs:
        write_json(path, payload)
        files_written.append(str(path.relative_to(ROOT)))

    write_csv(
        EXTRACT_DIR / "reproduction_check.csv",
        reproduction,
        ["outer_swiss_seed", "round", "table_index", "table_seed", "match_id", "bots", "expected_deltas", "actual_deltas", "delta_match_exact", "mybot_expected_delta", "mybot_actual_delta", "mybot_delta_diff", "hands_available", "hand_count"],
    )
    files_written.append(str((EXTRACT_DIR / "reproduction_check.csv").relative_to(ROOT)))

    flat_ledger = [flat_hand_row(row) for row in ledger]
    flat_loss = [flat_hand_row(row) | {"big_loss_flags": row.get("big_loss_flags")} for row in big_loss]
    flat_win = [flat_hand_row(row) | {"big_win_flags": row.get("big_win_flags")} for row in big_win]
    write_csv(EXTRACT_DIR / "mybot_2_1_hand_ledger.csv", flat_ledger, HAND_CSV_FIELDS)
    write_csv(EXTRACT_DIR / "big_loss_hands_full.csv", flat_loss, HAND_CSV_FIELDS + ["big_loss_flags"])
    write_csv(EXTRACT_DIR / "big_win_hands_full.csv", flat_win, HAND_CSV_FIELDS + ["big_win_flags"])
    files_written.extend([
        str((EXTRACT_DIR / "mybot_2_1_hand_ledger.csv").relative_to(ROOT)),
        str((EXTRACT_DIR / "big_loss_hands_full.csv").relative_to(ROOT)),
        str((EXTRACT_DIR / "big_win_hands_full.csv").relative_to(ROOT)),
    ])

    seed_fields = [
        "outer_swiss_seed", "total_hands", "sum_delta", "min_hand_delta", "max_hand_delta",
        "count_loss_1000", "count_loss_2000", "count_win_1000", "count_win_2000",
        "count_all_in", "count_all_in_loss", "count_bust_hand", "count_showdown",
        "count_showdown_loss", "count_fold", "count_call", "count_raise",
        "count_all_in_action", "largest_pot_lost", "largest_pot_won",
    ]
    table_fields = [
        "outer_swiss_seed", "round", "table_index", "table_seed", "match_id",
        "expected_delta", "actual_delta", "delta_match_exact", "total_hands",
        "min_hand_delta", "max_hand_delta", "count_loss_1000", "count_loss_2000",
        "count_all_in_loss", "count_bust_hand",
    ]
    write_csv(EXTRACT_DIR / "hand_log_aggregate_by_seed.csv", aggregate_by_seed, seed_fields)
    write_csv(EXTRACT_DIR / "hand_log_aggregate_by_table.csv", aggregate_by_table, table_fields)
    files_written.extend([
        str((EXTRACT_DIR / "hand_log_aggregate_by_seed.csv").relative_to(ROOT)),
        str((EXTRACT_DIR / "hand_log_aggregate_by_table.csv").relative_to(ROOT)),
    ])

    REPORT_MD.write_text(
        render_report(reproduction, aggregate_by_seed, aggregate_by_table, big_loss, big_win, files_written),
        encoding="utf-8",
    )
    files_written.append(str(REPORT_MD.relative_to(ROOT)))

    exact_count = sum(1 for row in reproduction if row["delta_match_exact"])
    print(f"full match logs written: {len([p for p in files_written if '/full_logs/' in p.replace(chr(92), '/')])}")
    print(f"hand ledger rows: {len(ledger)}")
    print(f"reproduction exact matches: {exact_count}/{len(reproduction)}")
    print(f"seeds processed: {','.join(str(seed) for seed in args.seeds)}")
    print(f"report: {REPORT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
