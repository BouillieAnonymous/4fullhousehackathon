#!/usr/bin/env python
"""Collect Swiss loss data for MyBot 2.1 Patch 1.

The output is data-only: raw JSON, extracted JSON/CSV, and a Markdown table
report without strategic interpretation.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOT_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOT_DIR / "mybot_2_1" / "swiss-loss-analysis"
RAW_DIR = OUT_DIR / "raw"
EXTRACTED_DIR = OUT_DIR / "extracted"
REPORT_MD = OUT_DIR / "swiss-loss-analysis-patch1.md"
REPORT_JSON = OUT_DIR / "swiss-loss-analysis-patch1.json"
REPORT_CSV = OUT_DIR / "swiss-loss-analysis-patch1.csv"
SWISS_SCRIPT = ROOT / "scripts" / "run_swiss_qualifier.py"
MATCH_SCRIPT = ENGINE_DIR / "sandbox" / "match.py"
BOT_NAMES = [
    "mybot_2_1",
    "mybot_2_0",
    "mybot_v_final",
    "mybot_value_risk_v3",
    "shark",
    "aggressor",
    "mathematician",
    "template",
]
TARGET = "mybot_2_1"
SEEDS = [3201, 3202, 3203, 3204, 3205]
ROUNDS = 2
HANDS = 100
TABLE_SIZE = 6


def python_executable() -> str:
    if os.name == "nt":
        candidate = ENGINE_DIR / ".venv310" / "Scripts" / "python.exe"
    else:
        candidate = ENGINE_DIR / ".venv310" / "bin" / "python"
    return str(candidate if candidate.exists() else Path(sys.executable))


def run_json(cmd: list[str], cwd: Path) -> dict:
    env = {**os.environ, "PYTHONUTF8": "1"}
    completed = subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=180,
        env=env,
    )
    if completed.returncode != 0:
        return {
            "ok": False,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
        }
    stdout = completed.stdout.strip()
    try:
        return json.loads(stdout)
    except Exception:
        try:
            return json.loads(stdout.splitlines()[-1])
        except Exception as exc:
            return {
                "ok": False,
                "parse_error": str(exc),
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }


def write_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_swiss(seed: int) -> dict:
    cmd = [
        python_executable(),
        str(SWISS_SCRIPT),
        "--table-size",
        str(TABLE_SIZE),
        "--rounds",
        str(ROUNDS),
        "--hands",
        str(HANDS),
        "--seed",
        str(seed),
        "--bots",
        *BOT_NAMES,
        "--json",
    ]
    payload = run_json(cmd, ROOT)
    write_json(RAW_DIR / f"swiss_{seed}_r{ROUNDS}_h{HANDS}.json", payload)
    return payload


def find_target_tables(swiss: dict) -> list[dict]:
    rows = []
    for round_record in swiss.get("rounds", []):
        round_number = round_record.get("round")
        for table in round_record.get("tables", []):
            if TARGET in table.get("bots", []):
                rows.append({"round": round_number, **table})
    return rows


def extract_seed_summary(seed: int, swiss: dict) -> dict:
    target = swiss.get("bots", {}).get(TARGET, {})
    return {
        "seed": seed,
        "cumulative_delta": target.get("cumulative_delta"),
        "average_delta": target.get("average_delta"),
        "median_delta": target.get("median_delta"),
        "positive_rate": target.get("positive_rate"),
        "bust_count": target.get("bust_count"),
        "worst_match": target.get("worst_match"),
        "best_match": target.get("best_match"),
        "worst_3_average": target.get("worst_3_average"),
        "final_rank": target.get("final_rank"),
        "rank_history": target.get("rank_history"),
        "table_history": target.get("table_history"),
        "errors": target.get("errors"),
    }


def table_rank(delta: int | None, deltas: dict) -> int | None:
    if delta is None or not deltas:
        return None
    ordered = sorted(deltas.items(), key=lambda item: item[1], reverse=True)
    for index, (_bot, value) in enumerate(ordered, start=1):
        if value == delta:
            return index
    return None


def run_match_for_table(table: dict) -> dict:
    bots = table.get("bots", [])
    cmd = [
        python_executable(),
        str(MATCH_SCRIPT),
        *[str(BOT_DIR / bot / "bot.py") for bot in bots],
        "--hands",
        str(HANDS),
        "--seed",
        str(table.get("seed")),
        "--json",
    ]
    payload = run_json(cmd, ENGINE_DIR)
    out_path = RAW_DIR / (
        f"match_round_{table.get('round')}_table_{table.get('table_index')}_seed_{table.get('seed')}.json"
    )
    write_json(out_path, payload)
    return payload


def summarize_match(table: dict, match: dict) -> dict:
    deltas = match.get("chip_delta", {}) if isinstance(match, dict) else {}
    stacks = match.get("final_stacks", {}) if isinstance(match, dict) else {}
    delta = deltas.get(TARGET)
    final_stack = stacks.get(TARGET)
    keys = sorted(match.keys()) if isinstance(match, dict) else []
    per_hand_keys = [
        key for key in ("hands", "hand_history", "action_log_by_hand", "hand_results", "hand_summaries", "action_log")
        if key in match
    ]
    rank = table_rank(delta, deltas)
    busted = bool(final_stack is not None and final_stack <= 0)
    is_last = bool(rank is not None and rank == len(deltas))
    big_loss = bool(
        (delta is not None and delta <= -5000)
        or busted
        or (delta is not None and delta <= -10000)
        or is_last
    )
    return {
        "round": table.get("round"),
        "table_index": table.get("table_index"),
        "seed": table.get("seed"),
        "table_bots": table.get("bots", []),
        "opponents": [bot for bot in table.get("bots", []) if bot != TARGET],
        "mybot_2_1_delta": delta,
        "mybot_2_1_final_stack": final_stack,
        "rank_at_table": rank,
        "busted": busted,
        "bot_errors": match.get("bot_errors", {}).get(TARGET, []) if isinstance(match, dict) else [],
        "all_deltas": deltas,
        "all_final_stacks": stacks,
        "per_hand_log_available": bool(per_hand_keys),
        "available_json_keys": keys,
        "per_hand_keys": per_hand_keys,
        "big_loss": big_loss,
    }


def extract_big_hands(match_summaries: list[dict], raw_matches: list[dict]) -> tuple[list[dict], list[dict]]:
    metadata = []
    hands = []
    for summary, match in zip(match_summaries, raw_matches):
        available = summary["per_hand_log_available"]
        metadata.append(
            {
                "round": summary["round"],
                "table_index": summary["table_index"],
                "seed": summary["seed"],
                "per_hand_log_available": available,
                "unable_to_extract_big_hands": not available,
                "available_json_keys": summary["available_json_keys"],
            }
        )
        if not available:
            continue
        for key in summary["per_hand_keys"]:
            raw_hands = match.get(key, [])
            if not isinstance(raw_hands, list):
                continue
            for hand in raw_hands:
                if not isinstance(hand, dict):
                    continue
                delta = hand.get("chip_delta", {}).get(TARGET) if isinstance(hand.get("chip_delta"), dict) else hand.get(f"{TARGET}_delta")
                pot = hand.get("pot") or hand.get("final_pot")
                all_in = bool(hand.get("all_in") or "all_in" in json.dumps(hand, ensure_ascii=False).lower())
                lost_big_pot = bool(pot is not None and isinstance(pot, (int, float)) and pot >= 3000 and delta is not None and delta < 0)
                final_bust = bool(hand.get("final_stacks", {}).get(TARGET) == 0) if isinstance(hand.get("final_stacks"), dict) else False
                if not (
                    (delta is not None and delta <= -1000)
                    or (delta is not None and delta <= -2000)
                    or all_in
                    or final_bust
                    or lost_big_pot
                ):
                    continue
                actions = hand.get("actions") or hand.get("action_log") or []
                my_actions = []
                opp_actions = []
                if isinstance(actions, list):
                    for action in actions:
                        if isinstance(action, dict) and action.get("bot_id") == TARGET:
                            my_actions.append(action)
                        elif isinstance(action, dict):
                            opp_actions.append(action)
                hands.append(
                    {
                        "round": summary["round"],
                        "table_index": summary["table_index"],
                        "seed": summary["seed"],
                        "hand_index": hand.get("hand_num") or hand.get("hand_index"),
                        "hand_id": hand.get("hand_id"),
                        "mybot_2_1_hole_cards": hand.get("hole_cards", {}).get(TARGET) if isinstance(hand.get("hole_cards"), dict) else None,
                        "board": hand.get("board") or hand.get("community_cards"),
                        "street_reached": hand.get("street") or hand.get("street_reached"),
                        "pot": pot,
                        "mybot_2_1_delta": delta,
                        "mybot_2_1_final_stack_after_hand": hand.get("final_stacks", {}).get(TARGET) if isinstance(hand.get("final_stacks"), dict) else None,
                        "winner": hand.get("winner") or hand.get("winners"),
                        "showdown_cards_if_available": hand.get("showdown_cards") or hand.get("showdown"),
                        "all_in": all_in,
                        "actions": actions,
                        "mybot_2_1_actions": my_actions,
                        "opponent_actions": opp_actions,
                        "available_fields": sorted(hand.keys()),
                    }
                )
    return metadata, hands


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def render_table(headers: list[str], rows: list[list[object]]) -> str:
    out = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        out.append("| " + " | ".join(format_cell(cell) for cell in row) + " |")
    return "\n".join(out)


def format_cell(value: object) -> str:
    if isinstance(value, (dict, list)):
        return "`" + json.dumps(value, ensure_ascii=False) + "`"
    return str(value)


def render_markdown(payload: dict) -> str:
    reproduced = payload["reproduced_3201"]["mybot_2_1"]
    config = payload["reproduced_3201"]["config"]
    table_history = reproduced.get("table_history", [])
    target_tables = payload["reproduced_3201"]["target_tables"]
    big_matches = payload["big_loss_matches"]
    big_hands = payload["big_loss_hands"]
    per_hand_meta = payload["per_hand_metadata"]
    multi = payload["multi_seed_summary"]
    raw_files = payload["raw_files"]
    extracted_files = payload["extracted_files"]
    lines = [
        "# MyBot 2.1 Patch 1 Swiss Loss Data Report",
        "",
        "## Scope",
        "- bot: mybot_2_1",
        "- patch: Patch 1",
        "- purpose: data extraction only",
        "- no strategy analysis included",
        "",
        "## Reproduced Swiss 3201",
        render_table(
            ["seed", "rounds", "hands", "table_size", "bot_count", "mybot_2_1 cumulative_delta", "final_rank", "bust_count", "errors"],
            [[3201, config.get("rounds"), config.get("hands"), config.get("table_size"), config.get("bot_count"), reproduced.get("cumulative_delta"), reproduced.get("final_rank"), reproduced.get("bust_count"), reproduced.get("errors")]],
        ),
        "",
        "## MyBot 2.1 Table History",
        render_table(
            ["round", "table_index", "seed", "opponents", "delta", "cumulative_after"],
            [[r.get("round"), r.get("table_index"), r.get("seed"), r.get("opponents"), r.get("delta"), r.get("cumulative_after")] for r in table_history],
        ),
        "",
        "## Round Table Deltas",
        render_table(
            ["round", "table_index", "seed", "bots", "deltas for all bots"],
            [[r.get("round"), r.get("table_index"), r.get("seed"), r.get("bots"), r.get("deltas")] for r in target_tables],
        ),
        "",
        "## Big Loss Matches",
        render_table(
            ["round", "table_index", "seed", "mybot_2_1_delta", "final_stack", "busted", "table_bots", "all_deltas", "errors", "per_hand_log_available"],
            [[r.get("round"), r.get("table_index"), r.get("seed"), r.get("mybot_2_1_delta"), r.get("mybot_2_1_final_stack"), r.get("busted"), r.get("table_bots"), r.get("all_deltas"), r.get("bot_errors"), r.get("per_hand_log_available")] for r in big_matches],
        ),
        "",
        "## Big Loss Hands",
    ]
    if big_hands:
        lines.append(
            render_table(
                ["round", "seed", "hand_id", "hole_cards", "board", "mybot_2_1_delta", "pot", "all_in", "mybot_2_1_actions", "final_stack_after_hand"],
                [[r.get("round"), r.get("seed"), r.get("hand_id"), r.get("mybot_2_1_hole_cards"), r.get("board"), r.get("mybot_2_1_delta"), r.get("pot"), r.get("all_in"), r.get("mybot_2_1_actions"), r.get("mybot_2_1_final_stack_after_hand")] for r in big_hands],
            )
        )
    else:
        keys = per_hand_meta[0].get("available_json_keys", []) if per_hand_meta else []
        lines.extend([
            "- per-hand logs were not available in match JSON",
            f"- available JSON keys: `{json.dumps(keys, ensure_ascii=False)}`",
            "- no hand-level extraction performed",
        ])
    lines.extend([
        "",
        "## Multi-Seed Swiss Aggregate",
        render_table(
            ["seed", "cumulative_delta", "final_rank", "bust_count", "worst_match", "best_match", "positive_rate", "errors"],
            [[r.get("seed"), r.get("cumulative_delta"), r.get("final_rank"), r.get("bust_count"), r.get("worst_match"), r.get("best_match"), r.get("positive_rate"), r.get("errors")] for r in multi],
        ),
        "",
        "## Raw Files",
        *[f"- {path}" for path in raw_files],
        *[f"- {path}" for path in extracted_files],
        "",
        "## Data-Only Notes",
        "- This report contains data only.",
        "- No strategic analysis is included.",
        "- Use the extracted files for manual review.",
        "",
        "## Unresolved Questions",
        "- Which raw source should be used for manual table review: Swiss table records or separately reproduced match JSON files?",
        "- Should a future data-only run use a non-JSON match mode or direct match module import to collect hand-level fields?",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

    swiss_payloads = {seed: run_swiss(seed) for seed in SEEDS}
    reproduced = swiss_payloads[3201]
    target_tables = find_target_tables(reproduced)
    summary_3201 = {
        "config": reproduced.get("config", {}),
        "ranking": reproduced.get("ranking", []),
        "mybot_2_1": reproduced.get("bots", {}).get(TARGET, {}),
        "table_history": reproduced.get("bots", {}).get(TARGET, {}).get("table_history", []),
        "target_tables": target_tables,
    }
    summary_path = EXTRACTED_DIR / "mybot_2_1_swiss_3201_summary.json"
    write_json(summary_path, summary_3201)

    raw_matches = []
    match_summaries = []
    for table in target_tables:
        match = run_match_for_table(table)
        raw_matches.append(match)
        match_summaries.append(summarize_match(table, match))

    big_loss_matches = [row for row in match_summaries if row["big_loss"]]
    big_loss_path = EXTRACTED_DIR / "big_loss_matches.json"
    write_json(big_loss_path, big_loss_matches)

    per_hand_metadata, big_loss_hands = extract_big_hands(match_summaries, raw_matches)
    big_hands_path = EXTRACTED_DIR / "big_loss_hands.json"
    write_json(big_hands_path, big_loss_hands)
    big_hands_csv = EXTRACTED_DIR / "big_loss_hands.csv"
    write_csv(
        big_hands_csv,
        big_loss_hands,
        ["round", "table_index", "seed", "hand_index", "hand_id", "mybot_2_1_hole_cards", "board", "street_reached", "pot", "mybot_2_1_delta", "mybot_2_1_final_stack_after_hand", "winner", "all_in", "available_fields"],
    )

    multi_seed_summary = [extract_seed_summary(seed, swiss_payloads[seed]) for seed in SEEDS]
    multi_json = EXTRACTED_DIR / "swiss_multi_seed_summary.json"
    multi_csv = EXTRACTED_DIR / "swiss_multi_seed_summary.csv"
    write_json(multi_json, multi_seed_summary)
    write_csv(
        multi_csv,
        multi_seed_summary,
        ["seed", "cumulative_delta", "average_delta", "median_delta", "positive_rate", "bust_count", "worst_match", "best_match", "worst_3_average", "final_rank", "rank_history", "table_history", "errors"],
    )

    root_csv_rows = [
        {
            "seed": row["seed"],
            "cumulative_delta": row["cumulative_delta"],
            "final_rank": row["final_rank"],
            "bust_count": row["bust_count"],
            "worst_match": row["worst_match"],
            "best_match": row["best_match"],
            "positive_rate": row["positive_rate"],
        }
        for row in multi_seed_summary
    ]
    write_csv(REPORT_CSV, root_csv_rows, ["seed", "cumulative_delta", "final_rank", "bust_count", "worst_match", "best_match", "positive_rate"])

    raw_files = sorted(str(path.relative_to(ROOT)) for path in RAW_DIR.glob("*.json"))
    extracted_files = sorted(str(path.relative_to(ROOT)) for path in EXTRACTED_DIR.glob("*"))
    payload = {
        "reproduced_3201": summary_3201,
        "match_level_summary": match_summaries,
        "big_loss_matches": big_loss_matches,
        "per_hand_metadata": per_hand_metadata,
        "big_loss_hands": big_loss_hands,
        "multi_seed_summary": multi_seed_summary,
        "raw_files": raw_files,
        "extracted_files": extracted_files + [str(REPORT_CSV.relative_to(ROOT))],
    }
    write_json(REPORT_JSON, payload)
    REPORT_MD.write_text(render_markdown(payload), encoding="utf-8")

    print(f"raw files written count: {len(raw_files)}")
    print(f"extracted files written count: {len(extracted_files) + 3}")
    print("mybot_2_1 aggregate table:")
    print("seed,cumulative_delta,final_rank,bust_count,worst_match")
    for row in multi_seed_summary:
        print(f"{row['seed']},{row['cumulative_delta']},{row['final_rank']},{row['bust_count']},{row['worst_match']}")
    print(f"path to markdown report: {REPORT_MD.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
