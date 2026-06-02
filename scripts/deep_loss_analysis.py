#!/usr/bin/env python3
"""Deep loss analysis: reconstruct Yunfei_8 losing hands from all busted matches."""

from __future__ import annotations
import json, hashlib
from collections import defaultdict, Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"
OUT_DIR = ROOT / "docs" / "research-runs" / "_artifacts" / "deep-loss-analysis"
YUNFEI_NAME = "Yunfei_8"

LARGE_LOSS = 500
MASSIVE_LOSS = 2000

def load_matches():
    """Load all unique busted matches with full hand logs."""
    seen = set()
    matches = []
    for path in sorted(SOURCE_DIR.glob("match-*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        mid = d["match_id"]
        if mid in seen:
            continue
        seen.add(mid)
        if d.get("status") != "complete":
            continue
        # find Yunfei_8
        yf = None
        seats = {}
        for b in d["bots"]:
            if b.get("bot_name") == YUNFEI_NAME:
                yf = b
            seats[b["seat"]] = b
        if yf is None:
            continue
        if yf.get("chip_delta", 0) >= -5000:  # not a bust or near-bust
            continue
        matches.append({
            "match_id": mid,
            "source": path.name,
            "seat": yf["seat"],
            "chip_delta": yf["chip_delta"],
            "final_stack": yf.get("final_stack"),
            "hands": d["hands"],
            "seats": seats,
            "n_hands_target": d.get("n_hands_target"),
        })
    return matches


def yunfei_actions(hand, seat):
    """Extract Yunfei_8's actions from a hand."""
    actions = []
    for a in hand.get("action_log", []):
        if a["seat"] == seat:
            actions.append(a)
    return actions


def hand_pnl(yunfei_actions_list, hand, seat):
    """Calculate approximate PnL for Yunfei in a hand."""
    # Negative = loss (chips put in, not returned)
    invested = sum(a["amount"] for a in yunfei_actions_list if a["action"] not in ("small_blind", "big_blind"))
    won = 0
    for w in hand.get("winners", []):
        if w["bot_id"] == seat:  # won't match by bot_id, need to map
            won += w["amount"]
    # Map seat->bot_id from winners
    return -invested  # simplified: if not winner, lost all invested

def classify_loss(hand, yf_actions, yf_seat, match_seats):
    """Classify a losing hand for Yunfei_8."""
    street = hand.get("street_ended", "unknown")
    pot = hand.get("pot", 0)
    community = hand.get("community_cards", [])

    # Total invested by Yunfei
    invested = sum(a["amount"] for a in yf_actions if a["action"] not in ("small_blind", "big_blind"))
    blinds = sum(a["amount"] for a in yf_actions if a["action"] in ("small_blind", "big_blind"))

    # Determine if Yunfei won
    winner_ids = [w["bot_id"] for w in hand.get("winners", [])]

    # Map seat->bot_id
    seat_to_bot = {int(b["seat"]): b.get("bot_id") for b in match_seats.values()}
    yf_bot_id = seat_to_bot.get(yf_seat)
    yunfei_won = yf_bot_id in winner_ids

    # Yunfei's decision actions
    decision_actions = [a["action"] for a in yf_actions]
    deal_actions = [a for a in decision_actions if a in ("raise", "call", "all_in", "check", "fold")]

    # Last action
    last_action = decision_actions[-1] if decision_actions else "none"

    # Did opponent(s) show cards?
    revealed = hand.get("revealed_cards", {})

    result = {
        "hand_num": hand["hand_num"],
        "street_ended": street,
        "pot": pot,
        "community_cards": community,
        "yunfei_actions": yf_actions,
        "invested": invested,
        "blinds": blinds,
        "total_cost": invested + blinds,
        "yunfei_won": yunfei_won,
        "last_action": last_action,
        "n_actions": len(yf_actions),
        "revealed_cards": revealed,
        "opponents_remaining": sum(1 for a in hand.get("action_log", []) if a["action"] != "fold"),
    }

    # Categorize
    if yunfei_won:
        result["outcome"] = "won"
    elif invested == 0 and blinds <= 150:
        result["outcome"] = "folded_pre"
    elif invested > 0:
        if last_action == "call" and community:
            result["outcome"] = "called_down_lost"
        elif last_action == "raise":
            result["outcome"] = "raised_lost"
        elif last_action == "all_in":
            result["outcome"] = "all_in_lost"
        elif last_action == "call" and not community:
            result["outcome"] = "called_pre_lost"
        elif last_action == "fold":
            result["outcome"] = "invested_then_folded"
        else:
            result["outcome"] = "other_loss"
    else:
        result["outcome"] = "other"

    return result


def format_card(card_str):
    """Format card string like 'Ah' to readable 'A♥'"""
    if not card_str:
        return ""
    suit_map = {'h': 'h', 'd': 'd', 'c': 'c', 's': 's'}
    rank = card_str[0]
    suit = card_str[1] if len(card_str) > 1 else ''
    return f"{rank}{suit_map.get(suit, suit)}"


def hand_narrative(hand_info, match_seats):
    """Generate a readable narrative of a hand."""
    hand = hand_info
    lines = []
    lines.append(f"Hand #{hand['hand_num']} | Street: {hand['street_ended']} | Pot: {hand['pot']}")
    if hand['community_cards']:
        cards = ' '.join(format_card(c) for c in hand['community_cards'])
        lines.append(f"Board: {cards}")

    seat_names = {}
    for s, b in match_seats.items():
        name = b.get("bot_name", f"Seat{s}") or f"Seat{s}"
        seat_names[s] = name

    # Show action log
    for a in hand.get("action_log", []):
        seat = a["seat"]
        name = seat_names.get(seat, f"Seat{seat}")
        action = a["action"]
        amount = a["amount"]
        marker = " [YUNFEI]" if name == YUNFEI_NAME else ""
        if amount > 0:
            lines.append(f"  {name}(S{seat}): {action} {amount}{marker}")
        else:
            lines.append(f"  {name}(S{seat}): {action}{marker}")

    # Winners
    for w in hand.get("winners", []):
        wid = w["bot_id"]
        winner_name = "Unknown"
        for s, b in match_seats.items():
            if b.get("bot_id") == wid:
                winner_name = b.get("bot_name", f"Seat{s}") or f"Seat{s}"
        lines.append(f"  WINNER: {winner_name} +{w['amount']}")

    # Revealed cards
    if hand.get("revealed_cards"):
        lines.append("  Revealed:")
        # revealed_cards keys could be seat numbers or bot_ids
        bot_to_seat = {}
        for s, b in match_seats.items():
            if b.get("bot_id"):
                bot_to_seat[b["bot_id"]] = s
        for key, cards in hand["revealed_cards"].items():
            seat = int(key) if key.isdigit() else bot_to_seat.get(key)
            if seat is None:
                name = f"Bot({key[:8]})"
                s_str = "?"
            else:
                name = seat_names.get(seat, f"Seat{seat}")
                s_str = str(seat)
            cards_fmt = ', '.join(format_card(c) for c in cards)
            lines.append(f"    {name}(S{s_str}): {cards_fmt}")

    return '\n'.join(lines)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    matches = load_matches()
    print(f"Loaded {len(matches)} busted/near-bust matches")

    all_hands = []
    per_match = {}

    for m in matches:
        match_hands = []
        for hand in m["hands"]:
            yf_acts = yunfei_actions(hand, m["seat"])
            if not yf_acts:
                continue  # folded without being in blinds (walk)
            info = classify_loss(hand, yf_acts, m["seat"], m["seats"])
            info["match_id"] = m["match_id"][:8]
            info["source_file"] = m["source"]
            match_hands.append(info)
            all_hands.append(info)
        per_match[m["match_id"][:8]] = match_hands

    # Overall stats
    n_total = len(all_hands)
    outcomes = Counter(h["outcome"] for h in all_hands)
    losses = [h for h in all_hands if not h["yunfei_won"]]
    non_fold_losses = [h for h in losses if h["outcome"] not in ("folded_pre", "other")]

    print(f"\n=== OVERALL STATS ===")
    print(f"Total hands with Yunfei action: {n_total}")
    print(f"\nOutcome distribution:")
    for k, v in outcomes.most_common():
        print(f"  {k}: {v} ({100*v/n_total:.1f}%)")

    print(f"\nHands where Yunfei invested chips and lost: {len(non_fold_losses)}")

    # Categorize losses by size
    small_losses = [(h, h["total_cost"]) for h in non_fold_losses if h["total_cost"] < LARGE_LOSS]
    large_losses = [(h, h["total_cost"]) for h in non_fold_losses if LARGE_LOSS <= h["total_cost"] < MASSIVE_LOSS]
    massive_losses = [(h, h["total_cost"]) for h in non_fold_losses if h["total_cost"] >= MASSIVE_LOSS]

    print(f"\nLoss size breakdown (non-fold):")
    print(f"  Small (< {LARGE_LOSS}): {len(small_losses)} hands, total cost={sum(c for _,c in small_losses):,}")
    print(f"  Large ({LARGE_LOSS}-{MASSIVE_LOSS-1}): {len(large_losses)} hands, total cost={sum(c for _,c in large_losses):,}")
    print(f"  Massive (>={MASSIVE_LOSS}): {len(massive_losses)} hands, total cost={sum(c for _,c in massive_losses):,}")

    # Street where losses occur
    street_losses = Counter()
    for h in non_fold_losses:
        street_losses[h["street_ended"]] += h["total_cost"]
    print(f"\nLosses by street (total cost):")
    for street, total in street_losses.most_common():
        count = sum(1 for h in non_fold_losses if h["street_ended"] == street)
        print(f"  {street}: {count} hands, {total:,} chips lost")

    # Print top 20 massive losses with narrative
    massive_losses.sort(key=lambda x: -x[1])
    print(f"\n=== TOP 30 MASSIVE LOSSES (>={MASSIVE_LOSS}) ===")

    # Save full analysis
    massive_report = []
    for hand, cost in massive_losses[:30]:
        match_md = next((m for m in matches if m["match_id"][:8] == hand["match_id"]), None)
        seats = match_md["seats"] if match_md else {}
        print(f"\n--- {hand['match_id']} Hand #{hand['hand_num']} | Cost: {cost:,} | Street: {hand['street_ended']} ---")
        # Find the original hand data
        orig = None
        for m in matches:
            if m["match_id"][:8] == hand["match_id"]:
                orig = m["hands"][hand["hand_num"]]
                break
        if orig:
            narrative = hand_narrative(orig, seats)
            print(narrative)
            massive_report.append({"hand": hand, "narrative": narrative, "cost": cost})

    # Per match summary
    print(f"\n=== PER-MATCH SUMMARY ===")
    for mid, hands in per_match.items():
        non_fold_lost = [h for h in hands if h["outcome"] not in ("folded_pre", "other", "won")]
        total_lost = sum(h["total_cost"] for h in non_fold_lost)
        n_lost = len(non_fold_lost)
        busts = [h for h in non_fold_lost if h["total_cost"] >= MASSIVE_LOSS]
        print(f"{mid}: {n_lost} hands with loss, total={total_lost:,}, massive_losses={len(busts)}")

    # All-in analysis
    allin_hands = [h for h in all_hands if any(a["action"] == "all_in" for a in h["yunfei_actions"])]
    print(f"\n=== ALL-IN ANALYSIS ===")
    print(f"Total all-in hands: {len(allin_hands)}")
    allin_won = sum(1 for h in allin_hands if h["yunfei_won"])
    allin_lost = sum(1 for h in allin_hands if not h["yunfei_won"])
    print(f"  Won: {allin_won}, Lost: {allin_lost}")

    # Save artifacts
    write_json(OUT_DIR / "loss_summary.json", {
        "matches_analyzed": len(matches),
        "total_hands": n_total,
        "outcome_distribution": dict(outcomes),
        "street_losses": dict(street_losses),
        "loss_size": {
            "small": {"count": len(small_losses), "total_cost": sum(c for _,c in small_losses)},
            "large": {"count": len(large_losses), "total_cost": sum(c for _,c in large_losses)},
            "massive": {"count": len(massive_losses), "total_cost": sum(c for _,c in massive_losses)},
        },
        "allin": {"total": len(allin_hands), "won": allin_won, "lost": allin_lost},
        "match_ids": [m["match_id"][:8] for m in matches],
    })

    # Save detailed hand records
    detailed = []
    for hand in all_hands:
        entry = {
            "match_id": hand["match_id"],
            "hand_num": hand["hand_num"],
            "street_ended": hand["street_ended"],
            "pot": hand["pot"],
            "community_cards": hand["community_cards"],
            "outcome": hand["outcome"],
            "invested": hand["invested"],
            "total_cost": hand["total_cost"],
            "last_action": hand["last_action"],
            "yunfei_won": hand["yunfei_won"],
            "action_sequence": [f"{a['action']} {a['amount']}" for a in hand["yunfei_actions"]],
        }
        detailed.append(entry)
    write_json(OUT_DIR / "all_hands_detail.json", detailed)

    # Save massive losses with narratives
    write_json(OUT_DIR / "massive_losses.json", massive_report)

    # Write massive loss narrative text file (UTF-8)
    narrative_lines = []
    for idx, item in enumerate(massive_report):
        narrative_lines.append(f"\n{'='*80}")
        narrative_lines.append(f"MASSIVE LOSS #{idx+1} | {item['hand']['match_id']} | Hand #{item['hand']['hand_num']} | Cost: {item['cost']:,}")
        narrative_lines.append(f"{'='*80}")
        narrative_lines.append(item['narrative'])
    (OUT_DIR / "massive_losses_narrative.txt").write_text('\n'.join(narrative_lines), encoding='utf-8')
    print(f"Wrote massive loss narratives")


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
