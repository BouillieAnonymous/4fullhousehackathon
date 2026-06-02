#!/usr/bin/env python3
"""Analyze organizer-exported Fullhouse Qualification 1 failed records."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"
OUT_DIR = ROOT / "docs" / "research-runs" / "_artifacts" / "round-1-failure-analysis"


def write_json(path: Path, payload: Any) -> None:
    path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.write_text(
        "".join(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n" for record in records),
        encoding="utf-8",
    )


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def classify_failed_record(bots: list[dict[str, Any]]) -> str:
    populated_delta_count = sum(bot.get("chip_delta") is not None for bot in bots)
    if populated_delta_count == 0:
        return "failed_unscored_placeholder"
    if populated_delta_count < len(bots):
        return "failed_partial_result_record"
    return "failed_fully_populated_result_record"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_files = sorted(SOURCE_DIR.glob("match-*.json"))
    seen_match_ids: set[str] = set()
    failed_records: list[dict[str, Any]] = []
    bot_exposures: dict[str, dict[str, Any]] = {}
    error_counts: Counter[str] = Counter()

    for path in json_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        match_id = str(payload.get("match_id") or path.stem)
        if match_id in seen_match_ids:
            continue
        seen_match_ids.add(match_id)
        if payload.get("status") != "failed":
            continue

        bots = payload.get("bots") or []
        bot_results: list[dict[str, Any]] = []
        for bot in bots:
            bot_id = str(bot.get("bot_id") or "")
            errors = [str(error) for error in (bot.get("bot_errors") or [])]
            error_counts.update(errors)
            bot_results.append(
                {
                    "bot_id": bot_id or None,
                    "bot_name": bot.get("bot_name"),
                    "seat": bot.get("seat"),
                    "final_stack": bot.get("final_stack"),
                    "chip_delta": bot.get("chip_delta"),
                    "has_bot_errors_field": "bot_errors" in bot,
                    "bot_errors": errors,
                }
            )
            if not bot_id:
                continue
            exposure = bot_exposures.setdefault(
                bot_id,
                {
                    "bot_id": bot_id,
                    "bot_names": set(),
                    "failed_match_exposures": 0,
                    "numeric_delta_results_in_failed_matches": 0,
                    "missing_delta_results_in_failed_matches": 0,
                    "bot_errors_field_exposures": 0,
                    "nonempty_bot_error_exposures": 0,
                    "bot_errors": Counter(),
                },
            )
            if bot.get("bot_name"):
                exposure["bot_names"].add(str(bot["bot_name"]))
            exposure["failed_match_exposures"] += 1
            if bot.get("chip_delta") is None:
                exposure["missing_delta_results_in_failed_matches"] += 1
            else:
                exposure["numeric_delta_results_in_failed_matches"] += 1
            if "bot_errors" in bot:
                exposure["bot_errors_field_exposures"] += 1
            if errors:
                exposure["nonempty_bot_error_exposures"] += 1
                exposure["bot_errors"].update(errors)

        seats = [bot.get("seat") for bot in bots]
        failed_records.append(
            {
                "match_id": match_id,
                "source_file": path.name,
                "source_sha256": sha256(path),
                "classification": classify_failed_record(bots),
                "tournament": payload.get("tournament"),
                "round": payload.get("round"),
                "seed": payload.get("seed"),
                "started_at": payload.get("started_at"),
                "completed_at": payload.get("completed_at"),
                "n_hands_target": payload.get("n_hands_target"),
                "hands_logged": len(payload.get("hands") or []),
                "bot_entry_count": len(bots),
                "populated_delta_count": sum(bot.get("chip_delta") is not None for bot in bots),
                "missing_delta_count": sum(bot.get("chip_delta") is None for bot in bots),
                "has_reused_seat_indexes": len(set(seats)) < len(seats),
                "bot_results": bot_results,
            }
        )

    exposure_records: list[dict[str, Any]] = []
    for exposure in bot_exposures.values():
        exposure["bot_names"] = sorted(exposure["bot_names"])
        exposure["bot_errors"] = dict(sorted(exposure["bot_errors"].items()))
        exposure_records.append(exposure)
    exposure_records.sort(key=lambda record: (record["bot_names"], record["bot_id"]))

    classification_counts = Counter(record["classification"] for record in failed_records)
    hero = next(
        (
            record
            for record in exposure_records
            if "Yunfei_8" in record["bot_names"]
        ),
        None,
    )
    summary = {
        "source_dir": str(SOURCE_DIR.relative_to(ROOT)),
        "downloaded_json_file_count": len(json_files),
        "unique_match_id_count": len(seen_match_ids),
        "failed_unique_match_count": len(failed_records),
        "classification_counts": dict(sorted(classification_counts.items())),
        "failed_records_with_hands_logged": sum(bool(record["hands_logged"]) for record in failed_records),
        "failed_records_with_seed": sum(record["seed"] is not None for record in failed_records),
        "failed_records_with_started_at": sum(record["started_at"] is not None for record in failed_records),
        "failed_records_with_completed_at": sum(record["completed_at"] is not None for record in failed_records),
        "failed_records_with_tournament": sum(record["tournament"] is not None for record in failed_records),
        "failed_records_with_reused_seat_indexes": sum(record["has_reused_seat_indexes"] for record in failed_records),
        "failed_bot_entry_count": sum(record["bot_entry_count"] for record in failed_records),
        "failed_bot_entry_populated_delta_count": sum(record["populated_delta_count"] for record in failed_records),
        "failed_bot_entry_missing_delta_count": sum(record["missing_delta_count"] for record in failed_records),
        "nonempty_bot_error_counts": dict(sorted(error_counts.items())),
        "yunfei_8_failed_exposure": hero,
        "limitations": [
            "All downloaded failed records have empty hands arrays, so action-level causes cannot be reconstructed.",
            "All downloaded failed records omit seeds and started_at values, so original execution states cannot be replayed.",
            "Only Yunfei_8 entries expose bot_errors fields. Missing opponent bot_errors fields must not be interpreted as proof that opponents had no errors.",
            "Failed records with 12 bot entries reuse seat indexes. The export does not document the aggregation semantics, so this report does not infer them.",
        ],
    }

    write_json(OUT_DIR / "failure_summary.json", summary)
    write_jsonl(OUT_DIR / "failed_match_summary.jsonl", failed_records)
    write_jsonl(OUT_DIR / "bot_failure_exposure.jsonl", exposure_records)

    print(f"json_files={len(json_files)}")
    print(f"unique_match_ids={len(seen_match_ids)}")
    print(f"failed_unique_matches={len(failed_records)}")
    print(f"failed_classes={dict(sorted(classification_counts.items()))}")
    print(f"nonempty_bot_errors={dict(sorted(error_counts.items()))}")


if __name__ == "__main__":
    main()
