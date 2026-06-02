#!/usr/bin/env python3
"""Backtest v4 on showdown hands where Yunfei_8's cards are known."""

import json, sys, glob, os
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "round1data"
BOT_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots"

# Import v4
sys.path.insert(0, str(BOT_DIR / "mybot_13_3_opponent_aware_v1"))
import importlib.util
spec = importlib.util.spec_from_file_location("v4", BOT_DIR / "mybot_13_3_opponent_aware_v1" / "bot.py")
v4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v4)


def _num(d, key):
    try: return int(d.get(key, 0) or 0)
    except: return 0


def build_state_from_hand(hand, seat, bot_id, match_action_log):
    """Reconstruct game state at the point of Yunfei_8's FIRST postflop/preflop decision."""
    action_log = hand.get("action_log", [])
    board = hand.get("community_cards", [])
    revealed = hand.get("revealed_cards", {})

    # Get Yunfei's cards from revealed
    cards = []
    if str(seat) in revealed:
        cards = revealed[str(seat)]
    elif bot_id in revealed:
        cards = revealed[bot_id]

    if len(cards) != 2:
        return None  # Can't replay without cards

    # Find the first decision point for Yunfei
    # Reconstruct bets, pot, etc.
    pot = 150  # Start with blinds
    our_bet_street = 0
    current_bet = 0
    amount_owed = 100  # BB
    players = []
    seats_seen = {}
    street = "preflop"

    for i, a in enumerate(action_log):
        s = a["seat"]
        if s not in seats_seen:
            seats_seen[s] = len(players)
            players.append({"seat": s, "is_folded": False, "state": "active"})

        if a["action"] == "small_blind":
            pot += 50
        elif a["action"] == "big_blind":
            pot += 100
            current_bet = 100
        elif a["action"] in ("raise", "all_in"):
            amt = a.get("amount", 0)
            current_bet = max(current_bet, amt)
        elif a["action"] == "call":
            current_bet = max(current_bet, a.get("amount", 0))
        elif a["action"] == "fold":
            for p in players:
                if p["seat"] == s:
                    p["is_folded"] = True

        if s == seat:
            if a["action"] == "small_blind":
                our_bet_street = 50
            elif a["action"] == "big_blind":
                our_bet_street = 100
            elif a["action"] in ("call", "raise", "all_in"):
                our_bet_street = max(our_bet_street, a.get("amount", 0))

    amount_owed = max(0, current_bet - our_bet_street)

    # Determine street
    if not board:
        street = "preflop"
    elif len(board) == 3:
        street = "flop"
    elif len(board) == 4:
        street = "turn"
    else:
        street = "river"

    state = {
        "type": "decision",
        "street": street,
        "your_cards": cards,
        "community_cards": board,
        "pot": pot,
        "your_stack": 10000,
        "your_bet_this_street": our_bet_street,
        "current_bet": current_bet,
        "amount_owed": amount_owed,
        "min_raise_to": max(100, current_bet),
        "can_check": amount_owed == 0,
        "seat_to_act": seat,
        "players": players,
        "action_log": action_log,
        "match_action_log": match_action_log,
        "hand_id": hand.get("hand_num", 0),
    }
    return state


def main():
    files = sorted(glob.glob(str(SOURCE_DIR / "match-*.json")))
    seen = set()

    v4_differs = []
    total_showdown = 0

    for fpath in files:
        d = json.load(open(fpath, encoding="utf-8"))
        mid = d["match_id"]
        if mid in seen: continue
        seen.add(mid)
        if d.get("status") != "complete": continue

        yf = None
        for b in d["bots"]:
            if b.get("bot_name") == "Yunfei_8":
                yf = b
                break
        if yf is None: continue

        seat = yf["seat"]
        bot_id = yf["bot_id"]
        match_history = []

        for hand in d.get("hands", []):
            revealed = hand.get("revealed_cards", {})
            yf_cards = revealed.get(str(seat)) or revealed.get(bot_id, [])

            # Accumulate history for opponent profiling
            for a in hand.get("action_log", []):
                st = "preflop" if not hand.get("community_cards") else "flop"
                match_history.append({
                    "hand_num": hand.get("hand_num", 0),
                    "seat": a["seat"],
                    "action": a["action"],
                    "street": st,
                    "amount": a.get("amount", 0),
                })

            if len(yf_cards) != 2:
                continue

            total_showdown += 1
            state = build_state_from_hand(hand, seat, bot_id, match_history)
            if state is None:
                continue

            # Get v4's decision
            try:
                v4_action = v4.decide(state)
            except Exception as e:
                v4_action = {"action": "error", "error": str(e)}

            # Find what v1 actually did (first non-blind action)
            v1_actions = [a for a in hand.get("action_log", [])
                         if a["seat"] == seat and a["action"] not in ("small_blind", "big_blind")]
            v1_action = v1_actions[0] if v1_actions else {"action": "no_action"}

            if v4_action.get("action") != v1_action.get("action"):
                # Compute approximate chip impact
                v1_invested = sum(a.get("amount", 0) for a in hand.get("action_log", [])
                                if a["seat"] == seat)
                winners = hand.get("winners", [])
                v1_won = any(w.get("bot_id") == bot_id for w in winners)

                v4_differs.append({
                    "match": mid[:8],
                    "hand": hand.get("hand_num", 0),
                    "board": hand.get("community_cards", []),
                    "cards": yf_cards,
                    "pot": hand.get("pot", 0),
                    "street": state["street"],
                    "v1_action": v1_action.get("action"),
                    "v4_action": v4_action.get("action"),
                    "v1_invested": v1_invested,
                    "v1_won": v1_won,
                })

    print(f"Showdown hands with Yunfei cards: {total_showdown}")
    print(f"Hands where v4 differs from v1: {len(v4_differs)}")
    print()

    if v4_differs:
        # Group by type of difference
        fold_saves = [h for h in v4_differs if h["v4_action"] == "fold" and h["v1_action"] in ("call", "raise", "all_in")]
        bet_more = [h for h in v4_differs if h["v4_action"] in ("raise", "all_in") and h["v1_action"] in ("check", "call")]
        bet_less = [h for h in v4_differs if h["v4_action"] in ("check", "call") and h["v1_action"] in ("raise", "all_in")]

        print(f"v4 folds where v1 called/raised: {len(fold_saves)}")
        for h in fold_saves[:5]:
            print(f"  M={h['match']} H#{h['hand']} {''.join(h['cards'])} on {''.join(h['board'][:3])}... "
                  f"pot={h['pot']} v1:{h['v1_action']}→v4:fold invested={h['v1_invested']} won={h['v1_won']}")

        print(f"\nv4 bets where v1 checked/called: {len(bet_more)}")
        for h in bet_more[:3]:
            print(f"  M={h['match']} H#{h['hand']} {''.join(h['cards'])} pot={h['pot']} v1:{h['v1_action']}→v4:{h['v4_action']}")

        print(f"\nv4 passive where v1 bet/raised: {len(bet_less)}")
        for h in bet_less[:3]:
            print(f"  M={h['match']} H#{h['hand']} {''.join(h['cards'])} pot={h['pot']} v1:{h['v1_action']}→v4:{h['v4_action']}")

        # Chip impact estimate (only measurable for folds)
        saved = sum(h["v1_invested"] for h in fold_saves if not h["v1_won"])
        print(f"\nEstimated chips saved by v4 folds: {saved:,}")
    else:
        print("v4 makes identical decisions to v1 in all showdown hands.")


if __name__ == "__main__":
    main()
