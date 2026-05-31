"""Analyze Bot 7.6 facing-bet losses on turn/river from full action logs.

Correctly detects facing-bet by checking full event sequence (not just hero actions).
"""

import json
import sys
import os
from collections import defaultdict

BOT_ID = "mybot_7_6_barrel_control_v1"
STARTING_STACK = 10000

RANK_VALUE = {
    "2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8,"9":9,"T":10,"J":11,"Q":12,"K":13,"A":14,
}

def board_is_paired(board):
    return len({c[0] for c in board}) < len(board)

def board_has_flush(board):
    suits = {}
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
    return max(suits.values()) >= 3 if suits else False

def board_has_straight(board):
    vals = {RANK_VALUE.get(c[0],0) for c in board}
    if 14 in vals:
        vals.add(1)
    for start in range(1, 11):
        if len(vals & set(range(start, start+5))) >= 4:
            return "made"
    for start in range(1, 11):
        if len(vals & set(range(start, start+5))) >= 3:
            return "draw"
    return None


def analyze_full_log(path, label):
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    hands = data.get("hands", [])
    findings = []

    for hand in hands:
        hnum = hand.get("hand_num", "?")
        events = hand.get("events", [])
        final_stacks = hand.get("final_stacks", {})
        board = hand.get("community_cards", [])
        revealed = hand.get("revealed_cards", {})
        winners = hand.get("winners", [])

        # Find hero seat
        hero_seat = None
        for e in events:
            if BOT_ID in str(e.get("bot_id", "")):
                hero_seat = e.get("seat")
                break
        if hero_seat is None:
            continue

        hero_final = None
        for k, v in final_stacks.items():
            if BOT_ID in k:
                hero_final = v
                break
        if hero_final is None:
            continue

        hero_delta = hero_final - STARTING_STACK

        # Parse all events with street tracking
        street = "preflop"
        board_state = []
        hero_committed = 0
        all_parsed = []  # (seat, is_hero, street, action, amount, pot, board)

        for e in events:
            etype = e.get("type", "")
            if etype == "street_start":
                street = e.get("street", street)
                if street == "flop" and len(board) >= 3:
                    board_state = board[:3]
                elif street == "turn" and len(board) >= 4:
                    board_state = board[:4]
                elif street == "river" and len(board) >= 5:
                    board_state = board[:5]
                continue

            if etype not in ("action", "blind"):
                continue

            seat = e.get("seat")
            act = e.get("action", "")
            amt = e.get("amount", 0) or 0
            pot = e.get("pot", 0) or 0
            is_hero = (seat == hero_seat)

            if is_hero and act not in ("small_blind", "big_blind"):
                hero_committed += amt

            all_parsed.append({
                "seat": seat,
                "is_hero": is_hero,
                "street": street,
                "action": act,
                "amount": amt,
                "pot": pot,
                "board": list(board_state),
            })

        # Now find hero's turn/river calls/raises/jams and check if facing bet
        for i, p in enumerate(all_parsed):
            if not p["is_hero"]:
                continue
            if p["street"] not in ("turn", "river"):
                continue
            if p["action"] not in ("call", "raise", "all_in"):
                continue
            b = p["board"]
            if len(b) < 3:
                continue

            # Check if any opponent bet/raised on this street BEFORE this hero action
            facing_bet = False
            for j in range(i):
                prev = all_parsed[j]
                if prev["street"] == p["street"] and not prev["is_hero"]:
                    if prev["action"] in ("raise", "all_in", "call"):
                        # Actually a "call" from an opponent doesn't mean hero is facing a bet
                        # Hero faces a bet if opponent raised/bet on this street
                        if prev["action"] in ("raise", "all_in"):
                            facing_bet = True
                            break
                # Also check blinds (which are forced bets)
                if prev["street"] == "preflop" and prev["action"] == "big_blind" and not prev["is_hero"]:
                    pass  # BB is a blind, not a bet into hero postflop

            # Also check if hero has already acted on this street
            hero_prior_same_street = 0
            for j in range(i):
                prev = all_parsed[j]
                if prev["is_hero"] and prev["street"] == p["street"]:
                    hero_prior_same_street += 1

            # Hero is facing a bet if opponent raised/all_in on this street before hero's action
            # AND hero hasn't already acted (it's hero's first response to the bet)
            # OR hero bet and got raised

            paired = board_is_paired(b)
            flush_danger = board_has_flush(b)
            straight_danger = board_has_straight(b)

            # Calculate pressure: amount hero must call relative to pot
            pressure = p["amount"] / max(1, p["pot"]) if p["action"] == "call" else 0.0

            # Determine if hero won any pots this hand
            hero_won = 0
            for w in winners:
                if BOT_ID in str(w.get("bot_id", "")):
                    hero_won += w.get("amount", 0)

            findings.append({
                "hand": hnum,
                "label": label,
                "street": p["street"],
                "action": p["action"],
                "amount": p["amount"],
                "pot": p["pot"],
                "board": " ".join(b),
                "paired": paired,
                "flush_danger": flush_danger,
                "straight_danger": straight_danger,
                "hero_delta": hero_delta,
                "hero_committed": hero_committed,
                "hero_won": hero_won,
                "facing_bet": facing_bet,
                "is_first_action": hero_prior_same_street == 0,
                "pressure": round(pressure, 3),
            })

    return findings


def summarize(findings, label):
    print(f"\n{'='*70}")
    print(f"  {label}")
    print(f"{'='*70}")

    facing = [f for f in findings if f["facing_bet"]]
    opening = [f for f in findings if not f["facing_bet"]]

    print(f"  Total turn/river calls/raises/jams: {len(findings)}")
    print(f"    Facing opponent bet: {len(facing)}")
    print(f"    Opening (checked to hero): {len(opening)}")

    # Show all actions
    print(f"\n  All actions:")
    for f in findings:
        fb = "FACING" if f["facing_bet"] else "open"
        danger = []
        if f["paired"]: danger.append("PAIRED")
        if f["flush_danger"]: danger.append("FLUSH")
        if f["straight_danger"]: danger.append(f"STR({f['straight_danger']})")
        d = "+".join(danger) if danger else "CLEAN"
        print(f"    [{fb:>6}] H{f['hand']:>4} {f['street']:>5} {f['action']:>6} amt={f['amount']:>5} "
              f"pot={f['pot']:>5} delta={f['hero_delta']:>6} won={f['hero_won']:>5} "
              f"committed={f['hero_committed']:>6} press={f['pressure']:.3f} danger=[{d}] board=[{f['board']}]")

    if facing:
        print(f"\n  FACING-BET details:")
        for f in facing:
            print(f"    H{f['hand']} {f['street']} {f['action']} amt={f['amount']} pot={f['pot']} "
                  f"delta={f['hero_delta']} pressure={f['pressure']:.3f} board=[{f['board']}]")

    print()


def main():
    logs = [
        (r"REPO_ROOT\docs\research-runs\_artifacts\bot-7-7-direction\ref_seed7823_full.json", "Seed 7823 (Ref)"),
        (r"REPO_ROOT\docs\research-runs\_artifacts\bot-7-7-direction\strong_seed7703_full.json", "Seed 7703 (Strong)"),
    ]

    all_facing = []
    all_opening = []

    for path, label in logs:
        if not os.path.exists(path):
            print(f"MISSING: {path}")
            continue
        findings = analyze_full_log(path, label)
        all_facing.extend([f for f in findings if f["facing_bet"]])
        all_opening.extend([f for f in findings if not f["facing_bet"]])
        summarize(findings, label)

    # COMBINED
    print(f"\n{'='*70}")
    print(f"  COMBINED SUMMARY (2 seeds)")
    print(f"{'='*70}")
    print(f"  Facing-bet actions: {len(all_facing)}")
    print(f"  Opening (unopened pot) actions: {len(all_opening)}")

    # Facing-bet in losing hands
    fb_lose = [f for f in all_facing if f["hero_delta"] < -2000]
    print(f"  Facing-bet in significant losing hands (delta < -2k): {len(fb_lose)}")

    # Opening in losing hands
    op_lose = [f for f in all_opening if f["hero_delta"] < -2000]
    op_lose_paired = [f for f in op_lose if f["paired"]]
    op_lose_flush = [f for f in op_lose if f["flush_danger"]]
    op_lose_straight = [f for f in op_lose if f["straight_danger"]]
    print(f"  Opening in significant losing hands: {len(op_lose)}")
    print(f"    On paired boards: {len(op_lose_paired)}")
    print(f"    On flush-danger boards: {len(op_lose_flush)}")
    print(f"    On straight-danger boards: {len(op_lose_straight)}")

    if op_lose:
        print(f"\n  Opening actions in losing hands:")
        for f in sorted(op_lose, key=lambda x: x["hero_delta"]):
            danger = []
            if f["paired"]: danger.append("PAIRED")
            if f["flush_danger"]: danger.append("FLUSH")
            if f["straight_danger"]: danger.append(f"STR({f['straight_danger']})")
            d = "+".join(danger) if danger else "CLEAN"
            print(f"    H{f['hand']:>4} {f['street']:>5} {f['action']:>6} amt={f['amount']:>5} "
                  f"pot={f['pot']:>5} delta={f['hero_delta']:>6} won={f['hero_won']:>5} "
                  f"committed={f['hero_committed']:>6} danger=[{d}] board=[{f['board']}]")

    # Summary for decision
    print(f"\n{'='*70}")
    print(f"  DECISION EVIDENCE")
    print(f"{'='*70}")
    print(f"  Total hands analyzed: 800 (2 seeds x 400)")
    print(f"  Turn/river facing-bet calls/raises/jams: {len(all_facing)}")
    print(f"  Turn/river unopened-pot calls/raises/jams: {len(all_opening)}")
    print(f"")
    if len(all_facing) == 0:
        print(f"  KEY FINDING: Bot 7.6 NEVER calls/raises/jams when facing a bet on turn/river.")
        print(f"  All turn/river aggression is in unopened pots (checked to hero).")
        print(f"  The facing-bet fold code (lines 274-331) is already maximally conservative.")
        print(f"  Adding more fold conditions would have ZERO effect on observed losses.")
        print(f"")
        print(f"  => Mechanism D (no change) is strongly indicated.")
        print(f"  => Mechanisms A-C (facing-bet fold variants) would not address any observed loss.")
    else:
        print(f"  Found {len(all_facing)} facing-bet actions to investigate further.")

if __name__ == "__main__":
    main()
