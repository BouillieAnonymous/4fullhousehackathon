#!/usr/bin/env python3
"""Analyze real opponent profiles from Qualification match data.

Extract VPIP/PFR/aggression for every opponent Yunfei_8 faced.
Determine if v4's opponent-aware adjustments would have triggered
in the real tournament field.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"


def load_opponent_stats():
    """Extract per-opponent VPIP/PFR/aggression from all match logs."""
    seen = set()
    opp_stats = defaultdict(lambda: {"vpip_o": 0, "vpip_a": 0, "pfr_o": 0, "pfr_a": 0,
                                       "agg_o": 0, "agg_a": 0, "matches": set(), "names": set()})
    yunfei_matches = []

    for path in sorted(SOURCE_DIR.glob("match-*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        mid = d["match_id"]
        if mid in seen:
            continue
        seen.add(mid)
        if d.get("status") != "complete":
            continue

        yf_seat = None
        yf_name = None
        for b in d["bots"]:
            if (b.get("bot_name") or "").startswith("Yunfei"):
                yf_seat = b["seat"]
                yf_name = b.get("bot_name", "?")
                break
        if yf_seat is None:
            continue

        yunfei_matches.append(mid[:8])

        for hand in d.get("hands", []):
            community = hand.get("community_cards", [])
            for action in hand.get("action_log", []):
                seat = action.get("seat")
                if seat == yf_seat:
                    continue  # Don't count hero's own stats
                act = action.get("action", "")
                amt = action.get("amount", 0)
                street = "preflop" if not community else "postflop"

                # Map seat to bot_id/name
                bot_info = None
                for b in d["bots"]:
                    if b["seat"] == seat:
                        bot_info = b
                        break

                bot_key = bot_info.get("bot_id", f"seat{seat}") if bot_info else f"seat{seat}"
                s = opp_stats[bot_key]
                if bot_info and bot_info.get("bot_name"):
                    s["names"].add(bot_info["bot_name"])
                s["matches"].add(mid[:8])

                if street == "preflop" and act not in ("small_blind", "big_blind"):
                    s["vpip_o"] += 1
                    s["pfr_o"] += 1  # Same opportunities as VPIP
                    if act in ("call", "raise", "all_in"):
                        s["vpip_a"] += 1
                    if act in ("raise", "all_in"):
                        s["pfr_a"] += 1
                elif street == "postflop":
                    if act in ("raise", "all_in"):
                        s["agg_o"] += 1
                        s["agg_a"] += 1
                    elif act in ("check", "call", "fold"):
                        s["agg_o"] += 1

    # Convert to rates
    profiles = {}
    for bot_id, s in opp_stats.items():
        name = sorted(s["names"])[0] if s["names"] else bot_id[:12]
        vpip = s["vpip_a"] / max(1, s["vpip_o"])
        pfr = s["pfr_a"] / max(1, s["pfr_o"])
        agg = s["agg_a"] / max(1, s["agg_o"])
        confidence = min(1.0, s["vpip_o"] / 15.0)
        profiles[name] = {
            "bot_id": bot_id[:12],
            "vpip": vpip,
            "pfr": pfr,
            "agg": agg,
            "confidence": confidence,
            "samples": s["vpip_o"],
            "matches": len(s["matches"]),
        }

    return profiles, len(yunfei_matches)


def classify_opponent(prof):
    """Classify opponent based on stats."""
    if prof["confidence"] < 0.3:
        return "unknown"
    vpip, pfr, agg = prof["vpip"], prof["pfr"], prof["agg"]
    if vpip > 0.50:
        return "loose"
    if vpip < 0.15:
        return "tight"
    if pfr > 0.30:
        return "aggressive"
    if agg > 0.40:
        return "postflop_agg"
    return "balanced"


def main():
    profiles, n_matches = load_opponent_stats()

    # Classify
    cats = defaultdict(list)
    for name, prof in profiles.items():
        cat = classify_opponent(prof)
        cats[cat].append((name, prof))

    print(f"Analyzed {n_matches} matches with Yunfei bots")
    print(f"Unique opponents: {len(profiles)}")
    print()

    # v4 activation checks
    high_pfr = sum(1 for p in profiles.values() if p["confidence"] > 0.3 and p["pfr"] > 0.25)
    high_vpip = sum(1 for p in profiles.values() if p["confidence"] > 0.3 and p["vpip"] > 0.40)
    low_vpip = sum(1 for p in profiles.values() if p["confidence"] > 0.3 and p["vpip"] < 0.20)
    high_agg = sum(1 for p in profiles.values() if p["confidence"] > 0.3 and p["agg"] > 0.30)

    print(f"=== v4 Trigger Analysis ===")
    print(f"High PFR (>0.25, confidence>0.3): {high_pfr}/{len(profiles)} → v4 defends wider vs these")
    print(f"High VPIP (>0.40, confidence>0.3): {high_vpip}/{len(profiles)} → v4 disables bluffs vs these")
    print(f"Low VPIP (<0.20, confidence>0.3): {low_vpip}/{len(profiles)} → v4 steals more vs these")
    print(f"High postflop agg (>0.30, confidence>0.3): {high_agg}/{len(profiles)}")
    print()

    # Show each category
    for cat in ["aggressive", "loose", "tight", "postflop_agg", "balanced", "unknown"]:
        items = cats.get(cat, [])
        if not items:
            continue
        items.sort(key=lambda x: -x[1]["samples"])
        print(f"--- {cat.upper()} ({len(items)} opponents) ---")
        for name, prof in items[:10]:
            print(f"  {name:<30} VPIP={prof['vpip']:.2f} PFR={prof['pfr']:.2f} "
                  f"AGG={prof['agg']:.2f} conf={prof['confidence']:.2f} "
                  f"samples={prof['samples']} matches={prof['matches']}")
        if len(items) > 10:
            print(f"  ... and {len(items)-10} more")
        print()

    # Top opponents by match count (most frequent opponents)
    print("=== Most Frequent Opponents (5+ matches) ===")
    frequent = [(n, p) for n, p in profiles.items() if p["matches"] >= 5]
    frequent.sort(key=lambda x: -x[1]["matches"])
    for name, prof in frequent:
        print(f"  {name:<30} VPIP={prof['vpip']:.2f} PFR={prof['pfr']:.2f} "
              f"AGG={prof['agg']:.2f} matches={prof['matches']} cat={classify_opponent(prof)}")

    # Conclusion
    print()
    print("=== Verdict ===")
    meaningful = sum(1 for p in profiles.values() if p["confidence"] > 0.3)
    print(f"Opponents with meaningful sample: {meaningful}/{len(profiles)}")
    print(f"v4 adjustments would activate against {high_pfr + high_vpip + low_vpip} opponents")
    if high_pfr > 0:
        print("→ Preflop defense widening WOULD trigger in this field")
    if high_vpip > 0:
        print("→ Bluff suppression WOULD trigger in this field")
    if low_vpip > 0:
        print("→ Extra steals WOULD trigger in this field")
    if high_pfr == high_vpip == low_vpip == 0:
        print("→ NO v4 triggers in this field — opponent model not useful here")


if __name__ == "__main__":
    main()
