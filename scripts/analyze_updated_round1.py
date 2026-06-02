#!/usr/bin/env python3
"""Extract and analyze updated tournament data from round1data directory.

Task 1: Portal Ranking
Task 2: New Opponents in Rounds 3-5
Task 3: Overall Field Summary
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from email import policy
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def int_or_none(value):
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


# ---------------------------------------------------------------------------
# Improved portal parsing: extract leaderboard from visible text using regex
# The MHTML may have quoted-printable encoding that breaks row-level HTML parsing,
# so we fall back to regex on the visible text stream.
# ---------------------------------------------------------------------------

class VisibleTextParser(HTMLParser):
    """Collect ALL visible text, preserving order."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text_parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.text_parts.append(text)


def parse_portal_leaderboard_from_text(text: str) -> list[dict]:
    """
    Parse leaderboard rows from visible text using regex.
    The pattern: <rank> <bot_name> <player> <avg_delta> <chip_delta_per_100h> <win_pct>% <matches>
    Example: "1 final Emile Andrieu +12,691 +1,622 30.8% 13"
    """
    rows = []
    # Pattern: number or medal, then bot name, then player name, then +/-delta, then +/-delta, then X%, then number
    # We match rank (digit or medal emoji), then capture bot name and player name, then values
    pattern = re.compile(
        r'(?:^|\s)'
        r'(\d{1,3}|🥇|🥈|🥉)\s+'           # rank
        r'(\S+(?:\s+\S+)?)\s+'              # bot name (greedy but flexible)
        r'(\S+(?:\s+\S+)?)\s+'              # player name
        r'([+-]?[\d,]+)\s+'                 # avg delta
        r'([+-]?[\d,]+)\s+'                 # chip delta / 100h
        r'(\d+(?:\.\d+)?)%\s+'              # win %
        r'(\d+)'                            # matches
    )

    for match in pattern.finditer(text):
        rank_str = match.group(1)
        if rank_str in ('🥇', '🥈', '🥉'):
            rank = {'🥇': 1, '🥈': 2, '🥉': 3}[rank_str]
        else:
            rank = int(rank_str)

        bot_name = match.group(2).strip()
        player = match.group(3).strip()
        avg_delta = parse_delta(match.group(4))
        chip_delta_100h = parse_delta(match.group(5))
        win_pct = float(match.group(6))
        matches = int(match.group(7))

        if avg_delta is not None and matches > 0:
            rows.append({
                "rank": rank,
                "bot_name": bot_name,
                "player": player,
                "avg_delta_per_match": avg_delta,
                "chip_delta_per_100h": chip_delta_100h,
                "win_pct": win_pct,
                "matches": matches,
            })

    return rows


def analyze_portal() -> dict:
    mhtml_files = sorted(SOURCE_DIR.glob("*.mhtml"))
    leaderboard_rows: list[dict] = []

    for path in mhtml_files:
        html, location = decode_mhtml(path)

        if not location.endswith("/leaderboard"):
            continue

        parser = VisibleTextParser()
        parser.feed(html)
        full_text = " ".join(parser.text_parts)

        rows = parse_portal_leaderboard_from_text(full_text)
        if rows:
            leaderboard_rows = rows
            break  # Use the first (most recent) leaderboard snapshot

    ranked_rows = sorted(leaderboard_rows, key=lambda row: row["rank"])
    cutoff = next((row for row in ranked_rows if row["rank"] == 64), None)

    # Find all Yunfei variants
    yunfei_rows = [
        row for row in ranked_rows
        if "yunfei" in (row["bot_name"] or "").lower() or "yunfei" in (row["player"] or "").lower()
    ]

    # Total field stats
    total_ranked = len(ranked_rows)
    deltas = [r["avg_delta_per_match"] for r in ranked_rows]
    avg_field_delta = round(mean(deltas), 2) if deltas else None

    return {
        "total_ranked_bots": total_ranked,
        "max_rank": max((r["rank"] for r in ranked_rows), default=0),
        "avg_field_delta_portal": avg_field_delta,
        "top64_cutoff": cutoff,
        "yunfei_rows": yunfei_rows,
        "all_rows": ranked_rows,
    }


# ---------------------------------------------------------------------------
# Task 2 & 3: Match analysis
# ---------------------------------------------------------------------------

def analyze_matches():
    json_files = sorted(SOURCE_DIR.glob("match-*.json"))

    # Deduplicate by match_id (keep best version: most hands, then largest file)
    by_match_id: dict[str, dict] = {}
    for path in json_files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        match_id = str(payload.get("match_id") or path.stem)
        hands = len(payload.get("hands") or [])
        size = path.stat().st_size
        key = (hands, size, path.name)
        if match_id not in by_match_id:
            by_match_id[match_id] = {"path": path, "payload": payload, "hands": hands, "_key": key}
        else:
            existing = by_match_id[match_id]
            if key > existing["_key"]:
                by_match_id[match_id] = {"path": path, "payload": payload, "hands": hands, "_key": key}

    canonical = []
    for match_id, rec in sorted(by_match_id.items()):
        payload = rec["payload"]
        canonical.append({
            "match_id": match_id,
            "source_file": rec["path"].name,
            "tournament": payload.get("tournament"),
            "round": payload.get("round"),
            "status": payload.get("status"),
            "n_hands_target": payload.get("n_hands_target"),
            "hands_logged": rec["hands"],
            "bots": payload.get("bots") or [],
        })

    # Build bot data
    bots: dict[str, dict] = {}
    yunfei_bot_ids: set[str] = set()

    for match in canonical:
        match_round = match["round"]
        match_status = match["status"]
        for bot in match["bots"]:
            bot_id = str(bot.get("bot_id") or "")
            bot_name = str(bot.get("bot_name") or "")
            if not bot_id:
                continue

            if "yunfei" in bot_name.lower():
                yunfei_bot_ids.add(bot_id)

            delta = int_or_none(bot.get("chip_delta"))

            entry = bots.setdefault(bot_id, {
                "bot_id": bot_id,
                "bot_names": set(),
                "rounds_seen": set(),
                "deltas_complete": [],
                "deltas_all": [],
                "busts": 0,
                "total_matches": 0,
                "failed_matches": 0,
                "matches_by_round": defaultdict(list),
            })
            if bot_name:
                entry["bot_names"].add(bot_name)
            entry["rounds_seen"].add(match_round)
            entry["total_matches"] += 1
            entry["matches_by_round"][match_round].append({
                "match_id": match["match_id"],
                "status": match_status,
                "delta": delta,
                "bot_name": bot_name,
            })

            if match_status == "complete" and delta is not None:
                entry["deltas_complete"].append(delta)
                if delta == -10000:
                    entry["busts"] += 1
            if delta is not None:
                entry["deltas_all"].append(delta)
            if match_status == "failed":
                entry["failed_matches"] += 1

    # Rounds with Yunfei
    yunfei_rounds_seen = defaultdict(set)
    for match in canonical:
        match_round = match["round"]
        for bot in match["bots"]:
            bot_name = str(bot.get("bot_name") or "")
            if "yunfei" in bot_name.lower():
                yunfei_rounds_seen[match_round].add(bot_name)

    # Task 2: New opponents R3-5 vs R1-2
    bots_r12: set[str] = set()
    bots_r35: set[str] = set()

    for match in canonical:
        match_round = match["round"]
        for bot in match["bots"]:
            bot_id = str(bot.get("bot_id") or "")
            if not bot_id:
                continue
            if match_round in (1, 2):
                bots_r12.add(bot_id)
            if match_round in (3, 4, 5):
                bots_r35.add(bot_id)

    new_in_r35 = bots_r35 - bots_r12

    new_opponents = []
    for bot_id in new_in_r35:
        if bot_id in yunfei_bot_ids:
            continue
        entry = bots[bot_id]
        primary_name = sorted(entry["bot_names"])[0] if entry["bot_names"] else "unknown"
        avg_delta = round(mean(entry["deltas_complete"]), 2) if entry["deltas_complete"] else None
        new_opponents.append({
            "bot_id": bot_id,
            "bot_name": primary_name,
            "all_names": sorted(entry["bot_names"]),
            "rounds_seen": sorted(entry["rounds_seen"]),
            "avg_delta_complete": avg_delta,
            "total_delta": sum(entry["deltas_complete"]) if entry["deltas_complete"] else None,
            "matches_complete": len(entry["deltas_complete"]),
            "total_matches": entry["total_matches"],
            "busts": entry["busts"],
        })
    new_opponents.sort(key=lambda x: -(x["avg_delta_complete"] or -99999))

    # Yunfei opponents per round
    yunfei_opponents_by_round: dict[int, list[dict]] = defaultdict(list)
    for match in canonical:
        match_round = match["round"]
        has_yunfei = any("yunfei" in str(b.get("bot_name") or "").lower() for b in match["bots"])
        if not has_yunfei:
            continue
        yunfei_name = next(str(b.get("bot_name")) for b in match["bots"] if "yunfei" in str(b.get("bot_name") or "").lower())
        for bot in match["bots"]:
            bot_name = str(bot.get("bot_name") or "")
            if "yunfei" in bot_name.lower():
                continue
            bot_id = str(bot.get("bot_id") or "")
            delta = int_or_none(bot.get("chip_delta"))
            yunfei_opponents_by_round[match_round].append({
                "bot_name": bot_name or "unknown",
                "bot_id": bot_id,
                "delta": delta,
                "match_status": match["status"],
                "yunfei_name": yunfei_name,
                "match_id": match["match_id"],
            })

    # All-bot ranking (1+ complete match)
    all_ranked = []
    for bot_id, entry in bots.items():
        if not entry["deltas_complete"]:
            continue
        primary_name = sorted(entry["bot_names"])[0] if entry["bot_names"] else "unknown"
        avg_d = round(mean(entry["deltas_complete"]), 2)
        all_ranked.append({
            "bot_id": bot_id,
            "bot_name": primary_name,
            "avg_delta": avg_d,
            "matches": len(entry["deltas_complete"]),
            "total_delta": sum(entry["deltas_complete"]),
            "busts": entry["busts"],
            "bust_rate_pct": round(100 * entry["busts"] / len(entry["deltas_complete"]), 1),
            "is_yunfei": bot_id in yunfei_bot_ids,
            "rounds_seen": sorted(entry["rounds_seen"]),
        })
    all_ranked.sort(key=lambda x: -x["avg_delta"])

    # Top 5 with 3+ matches
    top5_3plus = [bot for bot in all_ranked if bot["matches"] >= 3][:5]

    # Yunfei ranking
    yunfei_ranked = [(i, bot) for i, bot in enumerate(all_ranked, start=1) if bot["is_yunfei"]]

    # Field stats
    all_complete_deltas = []
    total_busts = 0
    total_complete_results = 0
    for entry in bots.values():
        all_complete_deltas.extend(entry["deltas_complete"])
        total_busts += entry["busts"]
        total_complete_results += len(entry["deltas_complete"])

    avg_field_bust_rate = round(100 * total_busts / total_complete_results, 2) if total_complete_results else 0
    if all_complete_deltas:
        nonzero_deltas = [d for d in all_complete_deltas if d != -10000 and d != 50000]
        bust_pct = round(100 * sum(1 for d in all_complete_deltas if d == -10000) / len(all_complete_deltas), 2)

    # Rounds present
    all_rounds = sorted(set(m["round"] for m in canonical if m["round"] is not None))

    return {
        "total_json_files": len(json_files),
        "unique_match_ids": len(canonical),
        "total_unique_bots": len(bots),
        "all_rounds": all_rounds,
        "matches_by_round": {
            r: sum(1 for m in canonical if m["round"] == r)
            for r in all_rounds
        },
        "match_statuses": {
            s: sum(1 for m in canonical if m["status"] == s)
            for s in sorted(set(m["status"] for m in canonical))
        },
        "yunfei_bot_ids": sorted(yunfei_bot_ids),
        "yunfei_bot_names": sorted({
            name for bot_id in yunfei_bot_ids
            for name in bots[bot_id]["bot_names"]
        }),
        "rounds_with_yunfei": sorted(yunfei_rounds_seen.keys()),
        "yunfei_rounds_seen": {r: sorted(names) for r, names in sorted(yunfei_rounds_seen.items())},
        "new_opponents_rounds3to5": new_opponents,
        "new_opponent_count": len(new_opponents),
        "yunfei_opponents_by_round": {r: opps for r, opps in sorted(yunfei_opponents_by_round.items())},
        "all_ranked": all_ranked,
        "top5_3plus": top5_3plus,
        "yunfei_ranked": yunfei_ranked,
        "field_stats": {
            "total_complete_match_results": total_complete_results,
            "total_busts": total_busts,
            "avg_field_bust_rate_pct": avg_field_bust_rate,
            "avg_field_delta_local": round(mean(all_complete_deltas), 2) if all_complete_deltas else None,
            "nonzero_deltas_avg": round(mean(nonzero_deltas) if 'nonzero_deltas' in dir() else all_complete_deltas, 2),
        },
    }


# ---------------------------------------------------------------------------
# Print report
# ---------------------------------------------------------------------------

def main():
    # ------------------------------------------------------------------
    # TASK 1
    # ------------------------------------------------------------------
    print("=" * 80)
    print("TASK 1: PORTAL RANKING (from MHTML leaderboard)")
    print("=" * 80)
    portal = analyze_portal()

    print(f"\nTotal leaderboard rows: {portal['total_ranked_bots']}")
    print(f"Max rank: {portal['max_rank']}")
    print(f"Average field delta (portal): {portal['avg_field_delta_portal']}")

    print(f"\n--- Top 64 Cutoff ---")
    cutoff = portal["top64_cutoff"]
    if cutoff:
        print(f"  Rank {cutoff['rank']}: {cutoff['bot_name']} (player: {cutoff['player']})")
        print(f"  Avg delta: {cutoff['avg_delta_per_match']:+,} | Win%: {cutoff['win_pct']}% | Matches: {cutoff['matches']}")
        # Show cutoff neighborhood
        nearby = [r for r in portal["all_rows"] if abs(r["rank"] - 64) <= 3]
        print(f"\n  Cutoff neighborhood (ranks 61-67):")
        for r in sorted(nearby, key=lambda x: x["rank"]):
            marker = " <-- CUTOFF" if r["rank"] == 64 else ""
            print(f"    #{r['rank']}: {r['bot_name']} ({r['player']}) avg={r['avg_delta_per_match']:+,} win%={r['win_pct']}% matches={r['matches']}{marker}")
    else:
        print("  NOT FOUND")

    print(f"\n--- Yunfei Bot Variants in Portal ---")
    yunfei_rows = portal["yunfei_rows"]
    if yunfei_rows:
        for row in yunfei_rows:
            print(f"  Rank #{row['rank']}: {row['bot_name']} (player: {row['player']})")
            print(f"    Avg delta: {row['avg_delta_per_match']:+,} | Win%: {row['win_pct']}% | "
                  f"Chip delta/100h: {row['chip_delta_per_100h']:+,} | Matches: {row['matches']}")

            # Margin to cutoff
            if cutoff:
                margin = row["avg_delta_per_match"] - cutoff["avg_delta_per_match"]
                rank_gap = row["rank"] - 64
                print(f"    Margin vs cutoff: {margin:+,} avg delta | Rank gap: {rank_gap:+d}")
    else:
        print("  NONE FOUND in leaderboard rows")

    # Show top 10 for context
    print(f"\n--- Top 10 Portal Leaderboard ---")
    for row in portal["all_rows"][:10]:
        print(f"  #{row['rank']}: {row['bot_name']} ({row['player']}) avg={row['avg_delta_per_match']:+,} win%={row['win_pct']}% matches={row['matches']}")

    # Show ranks around Yunfei_8
    if yunfei_rows:
        yunfei_rank = yunfei_rows[0]["rank"]
        nearby_yunfei = [r for r in portal["all_rows"] if abs(r["rank"] - yunfei_rank) <= 3]
        print(f"\n--- Ranks around Yunfei_8 (#{yunfei_rank}) ---")
        for r in sorted(nearby_yunfei, key=lambda x: x["rank"]):
            marker = " <-- Yunfei_8" if r["rank"] == yunfei_rank else ""
            print(f"  #{r['rank']}: {r['bot_name']} ({r['player']}) avg={r['avg_delta_per_match']:+,} win%={r['win_pct']}% matches={r['matches']}{marker}")

    # ------------------------------------------------------------------
    # TASK 2 & 3
    # ------------------------------------------------------------------
    print("\n")
    print("=" * 80)
    print("TASK 2 & 3: MATCH ANALYSIS (from JSON match files)")
    print("=" * 80)
    results = analyze_matches()

    print(f"\nTotal JSON files: {results['total_json_files']}")
    print(f"Unique match IDs (deduplicated): {results['unique_match_ids']}")
    print(f"Rounds present: {results['all_rounds']}")
    print(f"Matches by round: {results['matches_by_round']}")
    print(f"Match statuses: {results['match_statuses']}")

    print(f"\n--- Yunfei Bots Detected ---")
    print(f"  Bot IDs: {results['yunfei_bot_ids']}")
    print(f"  Bot names: {results['yunfei_bot_names']}")
    for r in sorted(results["rounds_with_yunfei"]):
        names = results["yunfei_rounds_seen"].get(r, [])
        print(f"    Round {r}: {names}")

    # ------------------------------------------------------------------
    # TASK 2
    # ------------------------------------------------------------------
    print(f"\n--- TASK 2: New Opponents in Rounds 3-5 (not in Rounds 1-2) ---")
    print(f"  Bots in Rounds 1-2: {len(bots_r12 := set())} (will be calculated)")
    # Recalculate for display
    json_files = sorted(SOURCE_DIR.glob("match-*.json"))
    by_mid = {}
    for p in json_files:
        pl = json.loads(p.read_text(encoding="utf-8"))
        mid = str(pl.get("match_id") or p.stem)
        h = len(pl.get("hands") or [])
        if mid not in by_mid or h > by_mid[mid][1]:
            by_mid[mid] = (pl, h)
    b12 = set()
    b35 = set()
    for mid, (pl, _) in by_mid.items():
        r = pl.get("round")
        for bot in pl.get("bots") or []:
            bid = str(bot.get("bot_id") or "")
            if not bid:
                continue
            if r in (1, 2):
                b12.add(bid)
            if r in (3, 4, 5):
                b35.add(bid)

    print(f"  Bots in Rounds 1-2: {len(b12)}")
    print(f"  Bots in Rounds 3-5: {len(b35)}")
    print(f"  New bots in R3-5 (not in R1-2): {results['new_opponent_count']}")

    new_opps = results["new_opponents_rounds3to5"]
    print(f"\n  All new opponents by avg delta:")
    for opp in new_opps:
        bust_info = f"busts={opp['busts']}/{opp['matches_complete']}" if opp['busts'] > 0 else "no busts"
        print(f"    {opp['bot_name']:30s} avg={str(opp['avg_delta_complete']):>8s}  "
              f"matches={opp['matches_complete']:2d}  rounds={opp['rounds_seen']}  {bust_info}")

    # Strong bots faced in R3-5 by Yunfei
    print(f"\n--- TASK 2: Strong bots Yunfei faced in Rounds 3-5 (delta > 5000) ---")
    yunfei_opps = results["yunfei_opponents_by_round"]
    strong_r35 = []
    for r in (3, 4, 5):
        for opp in yunfei_opps.get(r, []):
            if opp.get("delta") is not None and opp["delta"] > 5000:
                strong_r35.append((r, opp))
    strong_r35.sort(key=lambda x: -(x[1].get("delta") or 0))
    if strong_r35:
        for r, opp in strong_r35:
            print(f"    Round {r}: {opp['bot_name']} (delta={opp['delta']:+,}, status={opp['match_status']})")
    else:
        print("    None found")

    # ------------------------------------------------------------------
    # TASK 3
    # ------------------------------------------------------------------
    fs = results["field_stats"]
    print(f"\n--- TASK 3: Overall Field Summary ---")
    print(f"  Total unique bots in data: {results['total_unique_bots']}")
    print(f"  Total complete match results (bot x match): {fs['total_complete_match_results']}")
    print(f"  Total busts (delta=-10000): {fs['total_busts']}")
    print(f"  Average field bust rate: {fs['avg_field_bust_rate_pct']}%")
    print(f"  Average field delta (all complete): {fs['avg_field_delta_local']:+,}")

    # Non-bust averages
    all_deltas_raw = []
    for mid, (pl, _) in by_mid.items():
        for bot in pl.get("bots") or []:
            d = int_or_none(bot.get("chip_delta"))
            if d is not None and pl.get("status") == "complete":
                all_deltas_raw.append(d)
    non_bust = [d for d in all_deltas_raw if d not in (-10000, 50000)]
    busts = sum(1 for d in all_deltas_raw if d == -10000)
    five_ohs = sum(1 for d in all_deltas_raw if d == 50000)
    print(f"  Non-edge-case results (not -10000, not +50000): {len(non_bust)}")
    print(f"  Average non-edge delta: {round(mean(non_bust), 2):+,}" if non_bust else "  N/A")
    print(f"  +50000 (likely buy-in limit) results: {five_ohs} ({round(100*five_ohs/len(all_deltas_raw),1)}% of complete results)")

    print(f"\n--- TASK 3: Top 5 Bots by Average Delta (3+ complete matches) ---")
    for bot in results["top5_3plus"]:
        tag = " [YUNFEI]" if bot["is_yunfei"] else ""
        print(f"  #{bot['rank'] if 'rank' in bot else ''}: {bot['bot_name']}{tag} — "
              f"avg_delta={bot['avg_delta']:+,}, matches={bot['matches']}, "
              f"total_delta={bot['total_delta']:+,}, bust_rate={bot['bust_rate_pct']}%, "
              f"rounds={bot['rounds_seen']}")

    print(f"\n--- TASK 3: Full Top 10 (1+ complete match) ---")
    for i, bot in enumerate(results["all_ranked"][:10], start=1):
        tag = " [YUNFEI]" if bot["is_yunfei"] else ""
        print(f"  #{i}: {bot['bot_name']:30s}{tag} avg={bot['avg_delta']:>+8,}  "
              f"matches={bot['matches']:2d}  total={bot['total_delta']:>+10,}  "
              f"bust_rate={bot['bust_rate_pct']:5.1f}%  rounds={bot['rounds_seen']}")

    print(f"\n--- TASK 3: Yunfei Local Ranking (all {len(results['all_ranked'])} ranked bots) ---")
    for rank, bot in results["yunfei_ranked"]:
        print(f"  Rank #{rank}: {bot['bot_name']} — avg_delta={bot['avg_delta']:+,}, "
              f"matches={bot['matches']}, total_delta={bot['total_delta']:+,}, "
              f"bust_rate={bot['bust_rate_pct']}%, rounds={bot['rounds_seen']}")

    # Additional: matches per round detail for Yunfei_8
    print(f"\n--- Bonus: Yunfei_8 per-round performance ---")
    yunfei8_id = None
    for bid in results["yunfei_bot_ids"]:
        for mid, (pl, _) in by_mid.items():
            for bot in pl.get("bots") or []:
                if str(bot.get("bot_id")) == bid and str(bot.get("bot_name")) == "Yunfei_8":
                    yunfei8_id = bid
                    break
            if yunfei8_id:
                break
        if yunfei8_id:
            break

    if yunfei8_id:
        # Rebuild per-round for Yunfei_8
        y8_by_round = defaultdict(list)
        for mid, (pl, _) in by_mid.items():
            r = pl.get("round")
            for bot in pl.get("bots") or []:
                if str(bot.get("bot_id")) == yunfei8_id:
                    d = int_or_none(bot.get("chip_delta"))
                    y8_by_round[r].append({
                        "match_id": mid,
                        "delta": d,
                        "status": pl.get("status"),
                    })

        for r in sorted(y8_by_round):
            results_r = y8_by_round[r]
            deltas = [x["delta"] for x in results_r if x["delta"] is not None and x["status"] == "complete"]
            busts_r = sum(1 for x in results_r if x["delta"] == -10000 and x["status"] == "complete")
            avg = round(mean(deltas), 2) if deltas else None
            total = sum(deltas) if deltas else 0
            print(f"  Round {r}: {len(results_r)} matches, "
                  f"complete_deltas={deltas}, avg={avg}, total={total}, busts={busts_r}")


if __name__ == "__main__":
    main()
