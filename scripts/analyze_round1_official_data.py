#!/usr/bin/env python3
"""Analyze organizer-provided Fullhouse Round 1 portal exports."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean, median
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"
OUT_DIR = ROOT / "docs" / "research-runs" / "_artifacts" / "round-1-official-field-analysis"
LARGE_POT_THRESHOLD = 5_000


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


def int_or_none(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def parse_delta(text: str) -> int | None:
    cleaned = text.strip().replace(",", "").replace("+", "")
    try:
        return int(cleaned)
    except ValueError:
        return None


class PortalRowParser(HTMLParser):
    """Collect leaderboard-looking grid rows and visible page text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.visible_text: list[str] = []
        self.rows: list[list[str]] = []
        self._row_depth = 0
        self._row_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "div":
            return
        attrs_map = dict(attrs)
        classes = attrs_map.get("class", "") or ""
        if self._row_depth:
            self._row_depth += 1
        elif "grid-cols-12" in classes and "items-center" in classes and "px-6" in classes:
            self._row_depth = 1
            self._row_text = []

    def handle_endtag(self, tag: str) -> None:
        if tag != "div" or not self._row_depth:
            return
        self._row_depth -= 1
        if not self._row_depth:
            tokens = [re.sub(r"\s+", " ", token).strip() for token in self._row_text]
            tokens = [token for token in tokens if token]
            if tokens:
                self.rows.append(tokens)
            self._row_text = []

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", data).strip()
        if not text:
            return
        self.visible_text.append(text)
        if self._row_depth:
            self._row_text.append(text)


def decode_mhtml(path: Path) -> tuple[str, str]:
    message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    for part in message.walk():
        if part.get_content_type() != "text/html":
            continue
        raw = part.get_payload(decode=True) or b""
        charset = part.get_content_charset() or "utf-8"
        location = part.get("Content-Location", "")
        return raw.decode(charset, errors="replace"), location
    return "", ""


def portal_snapshots(mhtml_files: list[Path]) -> dict[str, Any]:
    snapshots: list[dict[str, Any]] = []
    leaderboard_rows: list[dict[str, Any]] = []
    your_bot_summary_rows: list[dict[str, Any]] = []
    your_match_bot_names: list[str] = []

    for path in mhtml_files:
        html, location = decode_mhtml(path)
        parser = PortalRowParser()
        parser.feed(html)
        text = " ".join(parser.visible_text)
        snapshots.append(
            {
                "file": path.name,
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
                "content_location": location,
                "visible_text_chars": len(text),
            }
        )

        if location.endswith("/leaderboard"):
            inferred_rank = 0
            for tokens in parser.rows:
                percent_indexes = [i for i, token in enumerate(tokens) if re.fullmatch(r"\d+(?:\.\d+)?%", token)]
                if not percent_indexes:
                    continue
                win_idx = percent_indexes[0]
                if len(tokens) <= win_idx + 2:
                    continue
                avg_delta = parse_delta(tokens[win_idx - 1])
                total_delta = parse_delta(tokens[win_idx + 1])
                matches = int_or_none(tokens[win_idx + 2])
                if avg_delta is None or total_delta is None or matches is None:
                    continue
                if tokens[0].startswith("#") and win_idx >= 3:
                    your_bot_summary_rows.append(
                        {
                            "rank": int_or_none(tokens[0].lstrip("#")),
                            "bot_name": tokens[1],
                            "avg_delta_per_match": avg_delta,
                            "win_pct": float(tokens[win_idx].rstrip("%")),
                            "total_delta": total_delta,
                            "matches": matches,
                            "source_file": path.name,
                        }
                    )
                    continue
                if not (tokens[0].isdigit() or tokens[0] in {"🥇", "🥈", "🥉"}):
                    continue
                inferred_rank += 1
                rank_token = tokens[0]
                rank = int(rank_token) if rank_token.isdigit() else inferred_rank
                bot_name = tokens[win_idx - 3] if win_idx >= 4 else None
                player = tokens[win_idx - 2] if win_idx >= 4 else None
                leaderboard_rows.append(
                    {
                        "rank": rank,
                        "bot_name": bot_name,
                        "player": player,
                        "avg_delta_per_match": avg_delta,
                        "win_pct": float(tokens[win_idx].rstrip("%")),
                        "total_delta": total_delta,
                        "matches": matches,
                        "source_file": path.name,
                    }
                )

        if location.endswith("/matches"):
            match = re.search(r"Match history across \d+ bots [—-] (.*?) Your matches", text)
            if match:
                your_match_bot_names = [name.strip() for name in match.group(1).split(",") if name.strip()]

    ranked_rows = sorted(leaderboard_rows, key=lambda row: row["rank"])
    cutoff = next((row for row in ranked_rows if row["rank"] == 64), None)
    yunfei_rows = [
        row
        for row in ranked_rows
        if "yunfei" in (row["bot_name"] or "").lower() or "yunfei" in (row["player"] or "").lower()
    ]
    return {
        "snapshots": snapshots,
        "leaderboard_rows": ranked_rows,
        "leaderboard_row_count": len(ranked_rows),
        "top64_cutoff": cutoff,
        "yunfei_rows": yunfei_rows,
        "your_bot_summary_rows": your_bot_summary_rows,
        "your_match_bot_names": your_match_bot_names,
        "your_match_bot_name_count": len(your_match_bot_names),
        "leaderboard_notes": {
            "ranking_metric": "average chip delta per match",
            "minimum_matches_to_rank": 5,
            "portal_copy": "Top 64 advance to finals",
        },
    }


def canonical_matches(json_files: list[Path]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_records: list[dict[str, Any]] = []
    hash_groups: dict[str, list[str]] = defaultdict(list)

    for path in json_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        digest = sha256(path)
        hash_groups[digest].append(path.name)
        hands = payload.get("hands") or []
        raw_records.append(
            {
                "path": path,
                "payload": payload,
                "sha256": digest,
                "bytes": path.stat().st_size,
                "hands": len(hands),
            }
        )

    by_match_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in raw_records:
        match_id = str(record["payload"].get("match_id") or record["path"].stem)
        by_match_id[match_id].append(record)

    canonical: list[dict[str, Any]] = []
    for match_id, records in sorted(by_match_id.items()):
        best = max(records, key=lambda item: (item["hands"], item["bytes"], item["path"].name))
        payload = best["payload"]
        bots = payload.get("bots") or []
        canonical.append(
            {
                "match_id": match_id,
                "source_file": best["path"].name,
                "source_aliases": sorted(record["path"].name for record in records),
                "sha256": best["sha256"],
                "bytes": best["bytes"],
                "record_type": "full_hand_log" if best["hands"] else "compact_result",
                "tournament": payload.get("tournament"),
                "round": payload.get("round"),
                "status": payload.get("status"),
                "n_hands_target": payload.get("n_hands_target"),
                "hands_logged": best["hands"],
                "bot_count": len(bots),
                "bots": bots,
                "payload": payload,
            }
        )

    exact_duplicate_groups = [
        {"sha256": digest, "files": sorted(files)}
        for digest, files in sorted(hash_groups.items())
        if len(files) > 1
    ]
    manifest = {
        "source_dir": str(SOURCE_DIR.relative_to(ROOT)),
        "json_file_count": len(json_files),
        "unique_match_id_count": len(canonical),
        "unique_content_hash_count": len(hash_groups),
        "exact_duplicate_groups": exact_duplicate_groups,
        "json_files": [
            {
                "file": record["path"].name,
                "sha256": record["sha256"],
                "bytes": record["bytes"],
                "match_id": record["payload"].get("match_id"),
                "tournament": record["payload"].get("tournament"),
                "round": record["payload"].get("round"),
                "status": record["payload"].get("status"),
                "record_type": "full_hand_log" if record["hands"] else "compact_result",
                "hands_logged": record["hands"],
                "bot_count": len(record["payload"].get("bots") or []),
            }
            for record in sorted(raw_records, key=lambda item: item["path"].name)
        ],
    }
    return canonical, manifest


def compact_match_summaries(canonical: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for match in canonical:
        bots = match["bots"]
        summaries.append(
            {
                key: match[key]
                for key in (
                    "match_id",
                    "source_file",
                    "source_aliases",
                    "sha256",
                    "bytes",
                    "record_type",
                    "tournament",
                    "round",
                    "status",
                    "n_hands_target",
                    "hands_logged",
                    "bot_count",
                )
            }
            | {
                "bot_results": [
                    {
                        "bot_id": bot.get("bot_id"),
                        "bot_name": bot.get("bot_name"),
                        "seat": bot.get("seat"),
                        "final_stack": bot.get("final_stack"),
                        "chip_delta": bot.get("chip_delta"),
                        "has_bot_errors_field": "bot_errors" in bot,
                        "bot_error_count": len(bot.get("bot_errors") or []),
                    }
                    for bot in bots
                ]
            }
        )
    return summaries


def bot_round1_summaries(canonical: list[dict[str, Any]]) -> list[dict[str, Any]]:
    bots: dict[str, dict[str, Any]] = {}
    for match in canonical:
        for bot in match["bots"]:
            bot_id = str(bot.get("bot_id") or "")
            if not bot_id:
                continue
            entry = bots.setdefault(
                bot_id,
                {
                    "bot_id": bot_id,
                    "bot_names": set(),
                    "matches_seen": 0,
                    "complete_match_results": 0,
                    "failed_match_exposures": 0,
                    "failed_match_numeric_delta_results": 0,
                    "missing_delta_results": 0,
                    "complete_match_chip_deltas": [],
                    "portal_owner_candidate": False,
                    "bot_error_count": 0,
                },
            )
            if bot.get("bot_name"):
                entry["bot_names"].add(str(bot["bot_name"]))
            entry["matches_seen"] += 1
            delta = int_or_none(bot.get("chip_delta"))
            if match["status"] == "complete" and delta is not None:
                entry["complete_match_results"] += 1
                entry["complete_match_chip_deltas"].append(delta)
            else:
                if match["status"] == "failed":
                    entry["failed_match_exposures"] += 1
                    if delta is not None:
                        entry["failed_match_numeric_delta_results"] += 1
                if delta is None:
                    entry["missing_delta_results"] += 1
            if "bot_errors" in bot:
                entry["portal_owner_candidate"] = True
                entry["bot_error_count"] += len(bot.get("bot_errors") or [])

    records: list[dict[str, Any]] = []
    for entry in bots.values():
        deltas = entry.pop("complete_match_chip_deltas")
        entry["bot_names"] = sorted(entry["bot_names"])
        entry["primary_name"] = entry["bot_names"][0] if entry["bot_names"] else None
        entry["aggregate_complete_match_chip_delta"] = sum(deltas) if deltas else None
        entry["avg_complete_match_chip_delta"] = round(mean(deltas), 2) if deltas else None
        entry["positive_complete_match_results"] = sum(delta > 0 for delta in deltas)
        entry["bust_complete_match_results"] = sum(delta == -10_000 for delta in deltas)
        records.append(entry)

    ranked = sorted(
        [record for record in records if record["avg_complete_match_chip_delta"] is not None],
        key=lambda record: (
            -record["avg_complete_match_chip_delta"],
            record["primary_name"] or "",
            record["bot_id"],
        ),
    )
    for rank, record in enumerate(ranked, start=1):
        record["observed_subset_rank_by_avg"] = rank
    return sorted(
        records,
        key=lambda record: (
            record.get("observed_subset_rank_by_avg", 10**9),
            record["primary_name"] or "",
            record["bot_id"],
        ),
    )


def behavior_profile(canonical: list[dict[str, Any]]) -> dict[str, Any]:
    full_matches = [match for match in canonical if match["hands_logged"]]
    action_counts: Counter[str] = Counter()
    street_action_counts: dict[str, Counter[str]] = defaultdict(Counter)
    street_ended_counts: Counter[str] = Counter()
    pot_values: list[int] = []
    revealed_hands = 0
    street_labeled_actions = 0
    street_unlabeled_actions = 0
    hands_with_any_raise = 0
    hands_with_any_allin = 0
    bot_profiles: dict[str, dict[str, Any]] = {}

    for match in full_matches:
        seat_to_bot = {
            int(bot["seat"]): (str(bot.get("bot_id") or ""), bot.get("bot_name"))
            for bot in match["bots"]
            if bot.get("seat") is not None
        }
        for hand in match["payload"].get("hands") or []:
            street_ended_counts[str(hand.get("street_ended") or "unknown")] += 1
            pot_values.append(int_or_none(hand.get("pot")) or 0)
            if hand.get("revealed_cards"):
                revealed_hands += 1
            actions = hand.get("action_log") or []
            if any(action.get("action") == "raise" for action in actions):
                hands_with_any_raise += 1
            if any(action.get("action") == "all_in" for action in actions):
                hands_with_any_allin += 1

            for action in actions:
                street = str(action.get("street") or "unlabeled")
                if action.get("street"):
                    street_labeled_actions += 1
                else:
                    street_unlabeled_actions += 1
                action_name = str(action.get("action") or "unknown")
                action_counts[action_name] += 1
                street_action_counts[street][action_name] += 1
                seat = int_or_none(action.get("seat"))
                if seat is None or seat not in seat_to_bot:
                    continue
                bot_id, bot_name = seat_to_bot[seat]
                if not bot_id:
                    continue
                profile = bot_profiles.setdefault(
                    bot_id,
                    {
                        "bot_id": bot_id,
                        "bot_names": set(),
                        "actions": Counter(),
                        "street_actions": defaultdict(Counter),
                    },
                )
                if bot_name:
                    profile["bot_names"].add(str(bot_name))
                profile["actions"][action_name] += 1
                profile["street_actions"][street][action_name] += 1

    bot_action_profiles: list[dict[str, Any]] = []
    for profile in bot_profiles.values():
        actions = profile["actions"]
        preflop = profile["street_actions"].get("preflop", Counter())
        postflop_labeled = sum(
            (counts for street, counts in profile["street_actions"].items() if street not in {"preflop", "unlabeled"}),
            Counter(),
        )
        bot_action_profiles.append(
            {
                "bot_id": profile["bot_id"],
                "bot_names": sorted(profile["bot_names"]),
                "actions": dict(sorted(actions.items())),
                "decision_actions": sum(actions.get(name, 0) for name in ("call", "check", "fold", "raise", "all_in")),
                "preflop_actions": dict(sorted(preflop.items())),
                "postflop_labeled_actions": dict(sorted(postflop_labeled.items())),
                "aggressive_actions_all_streets": actions.get("raise", 0) + actions.get("all_in", 0),
                "aggressive_action_pct_all_streets": round(
                    100
                    * (actions.get("raise", 0) + actions.get("all_in", 0))
                    / max(1, sum(actions.get(name, 0) for name in ("call", "check", "fold", "raise", "all_in"))),
                    2,
                ),
                "preflop_aggressive_actions": preflop.get("raise", 0) + preflop.get("all_in", 0),
                "postflop_labeled_aggressive_actions": postflop_labeled.get("raise", 0)
                + postflop_labeled.get("all_in", 0),
            }
        )

    total_hands = sum(match["hands_logged"] for match in full_matches)
    completed_matches = [match for match in canonical if match["status"] == "complete"]
    completed_bots = [bot for match in completed_matches for bot in match["bots"]]
    decision_actions = sum(action_counts.get(name, 0) for name in ("call", "check", "fold", "raise", "all_in"))
    aggressive_actions = action_counts.get("raise", 0) + action_counts.get("all_in", 0)
    return {
        "full_hand_log_match_count": len(full_matches),
        "full_hand_log_match_ids": [match["match_id"] for match in full_matches],
        "total_logged_hands": total_hands,
        "street_ended_counts": dict(sorted(street_ended_counts.items())),
        "action_counts": dict(sorted(action_counts.items())),
        "decision_action_count": decision_actions,
        "aggressive_action_count_all_streets": aggressive_actions,
        "aggressive_action_pct_all_streets": round(100 * aggressive_actions / decision_actions, 2)
        if decision_actions
        else None,
        "street_action_counts": {
            street: dict(sorted(counts.items())) for street, counts in sorted(street_action_counts.items())
        },
        "street_labeled_action_count": street_labeled_actions,
        "street_unlabeled_action_count": street_unlabeled_actions,
        "preflop_raise_frequency_available": bool(street_labeled_actions),
        "hands_with_any_raise": hands_with_any_raise,
        "hands_with_any_raise_pct": round(100 * hands_with_any_raise / total_hands, 2) if total_hands else None,
        "hands_with_any_allin": hands_with_any_allin,
        "hands_with_any_allin_pct": round(100 * hands_with_any_allin / total_hands, 2) if total_hands else None,
        "hands_with_revealed_cards": revealed_hands,
        "hands_with_revealed_cards_pct": round(100 * revealed_hands / total_hands, 2) if total_hands else None,
        "pot_summary": {
            "count": len(pot_values),
            "mean": round(mean(pot_values), 2) if pot_values else None,
            "median": round(median(pot_values), 2) if pot_values else None,
            "max": max(pot_values) if pot_values else None,
            "large_pot_threshold": LARGE_POT_THRESHOLD,
            "large_pot_count": sum(pot >= LARGE_POT_THRESHOLD for pot in pot_values),
            "large_pot_pct": round(100 * sum(pot >= LARGE_POT_THRESHOLD for pot in pot_values) / len(pot_values), 2)
            if pot_values
            else None,
            "pot_at_least_10000_count": sum(pot >= 10_000 for pot in pot_values),
        },
        "completed_match_count": len(completed_matches),
        "completed_result_bot_count": len(completed_bots),
        "completed_result_bust_count": sum(int_or_none(bot.get("chip_delta")) == -10_000 for bot in completed_bots),
        "bot_action_profiles": sorted(
            bot_action_profiles,
            key=lambda profile: (profile["bot_names"], profile["bot_id"]),
        ),
        "limitations": [
            "Only locally downloaded matches with full hands contribute to action-level behavior metrics.",
            "Compact and failed JSON records do not contain hand histories.",
            "Exported action logs omit street labels and street-boundary events, so reliable preflop versus postflop aggression splits are unavailable.",
        ],
    }


def qualification2_static_cutoff_scenarios(portal: dict[str, Any]) -> dict[str, Any]:
    """Calculate illustrative Q2 averages against the current Q1 cutoff."""
    cutoff = portal.get("top64_cutoff")
    your_rows = portal.get("your_bot_summary_rows") or []
    if not cutoff or not your_rows:
        return {
            "available": False,
            "limitations": ["Portal cutoff or your-bot summary row is unavailable."],
        }

    hero = your_rows[0]
    cutoff_avg = hero_cutoff_avg = cutoff["avg_delta_per_match"]
    current_total = hero["total_delta"]
    current_matches = hero["matches"]
    q2_match_counts = (12, 13, 15)
    required = []
    for q2_matches in q2_match_counts:
        q2_avg = (hero_cutoff_avg * (current_matches + q2_matches) - current_total) / q2_matches
        required.append(
            {
                "q2_matches": q2_matches,
                "required_q2_avg_to_exceed_static_q1_cutoff": round(q2_avg, 2),
            }
        )

    assumed_q2_matches = 12
    projections = []
    for q2_avg in (-10_000, 0, 2_000, 5_000, 10_000):
        combined_avg = (current_total + assumed_q2_matches * q2_avg) / (current_matches + assumed_q2_matches)
        projections.append(
            {
                "q2_avg": q2_avg,
                "combined_avg": round(combined_avg, 2),
                "margin_vs_static_q1_cutoff": round(combined_avg - cutoff_avg, 2),
            }
        )
    return {
        "available": True,
        "hero_bot_name": hero["bot_name"],
        "hero_q1_total_delta": current_total,
        "hero_q1_matches": current_matches,
        "hero_q1_avg_delta_per_match": hero["avg_delta_per_match"],
        "q1_top64_cutoff_avg_delta_per_match": cutoff_avg,
        "q1_margin_vs_top64_cutoff_avg_delta_per_match": hero["avg_delta_per_match"] - cutoff_avg,
        "required_q2_avg_scenarios": required,
        "projection_assumed_q2_matches": assumed_q2_matches,
        "projection_scenarios": projections,
        "limitations": [
            "User-provided competition context says Qualification 1 and Qualification 2 results will be combined for Top 64 advancement.",
            "These are static-cutoff illustrations only. The Qualification 2 field, match count, leaderboard distribution, and final cutoff may change.",
            "The portal displays ranking by average chip delta per match. Final organizer aggregation rules should be rechecked when Qualification 2 opens.",
        ],
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    json_files = sorted(SOURCE_DIR.glob("match-*.json"))
    mhtml_files = sorted(SOURCE_DIR.glob("*.mhtml"))
    canonical, manifest = canonical_matches(json_files)
    manifest["mhtml_file_count"] = len(mhtml_files)
    portal = portal_snapshots(mhtml_files)
    manifest["portal_snapshots"] = portal["snapshots"]

    compact_matches = compact_match_summaries(canonical)
    bot_summaries = bot_round1_summaries(canonical)
    behavior = behavior_profile(canonical)
    qualification2_scenarios = qualification2_static_cutoff_scenarios(portal)

    write_json(OUT_DIR / "source_manifest.json", manifest)
    write_jsonl(OUT_DIR / "unique_match_summary.jsonl", compact_matches)
    write_jsonl(OUT_DIR / "bot_round1_summary.jsonl", bot_summaries)
    write_json(OUT_DIR / "standings_round1.json", portal)
    write_json(OUT_DIR / "behavior_profile.json", behavior)
    write_json(OUT_DIR / "qualification2_static_cutoff_scenarios.json", qualification2_scenarios)

    print(f"json_files={len(json_files)}")
    print(f"unique_match_ids={len(canonical)}")
    print(f"exact_duplicate_groups={len(manifest['exact_duplicate_groups'])}")
    print(f"leaderboard_rows={portal['leaderboard_row_count']}")
    print(f"full_hand_log_matches={behavior['full_hand_log_match_count']}")
    print(f"logged_hands={behavior['total_logged_hands']}")
    print(f"portal_owner_candidates={sum(record['portal_owner_candidate'] for record in bot_summaries)}")


if __name__ == "__main__":
    main()
