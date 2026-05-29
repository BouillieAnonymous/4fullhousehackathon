"""Analyze saved match hand histories to find why mybot_5_2_1 loses to pav."""
import json
import os
from collections import defaultdict, Counter

ANALYSIS_DIR = os.path.join(os.path.dirname(__file__), "analysis_output")
MYBOT = "mybot_5_2_1"
PAV = "pav_7_9"

def load_match(filename):
    with open(os.path.join(ANALYSIS_DIR, filename)) as f:
        return json.load(f)

def get_seat_map(hand):
    """Map seat number -> bot_id from winners info (best available)."""
    seat_map = {}
    # From winners
    for w in hand.get("winners", []):
        seat_map[w["seat"]] = w["bot_id"]
    # From revealed cards
    for bot_id, cards in hand.get("revealed_cards", {}).items():
        # can't get seat from this directly
        pass
    # From action_log: blinds tell us seat assignment per hand
    # We'll figure it out from context
    return seat_map

def get_active_bots(hand):
    """Get {seat: bot_id} mapping from hand data, using action_log context."""
    # The first actions are always blinds. In HU:
    # seat 0 posts SB, seat 1 posts BB
    # The dealer rotates, so we need to figure out who is who per hand.
    # Best approach: look at winners to infer bot-seat mapping
    seat_map = {}
    for w in hand.get("winners", []):
        seat_map[w["seat"]] = w["bot_id"]
    return seat_map

def analyze_match(match, label):
    hands = match["hands"]
    final_stacks = match["final_stacks"]
    chip_delta = match["chip_delta"]

    print(f"\n{'='*80}")
    print(f"  {label} | seed={match['seed']} | {len(hands)} hands")
    print(f"{'='*80}")

    mybot_delta = chip_delta.get(MYBOT, 0)
    pav_delta = chip_delta.get(PAV, 0)
    print(f"  Chip delta: mybot={mybot_delta:+d}, pav={pav_delta:+d}")

    # Global stats
    mybot_pf_stats = Counter()  # action -> count
    pav_pf_stats = Counter()
    mybot_all_stats = Counter()
    pav_all_stats = Counter()

    # Track hands where mybot and pav clash
    clash_hands = []
    mybot_showdown_wins = 0
    mybot_showdown_losses = 0
    mybot_sd_chips_won = 0
    mybot_sd_chips_lost = 0

    for hand in hands:
        actions = hand.get("action_log", [])
        winners = hand.get("winners", [])
        showdown = hand.get("showdown", False)
        revealed = hand.get("revealed_cards", {})

        # Build seat map from winners (most reliable)
        seat_map = {}
        for w in winners:
            seat_map[w["seat"]] = w["bot_id"]

        # If we don't have full mapping, try to infer from context
        if len(seat_map) < 2:
            # In HU: first action is always SB (seat 0), second is BB (seat 1)
            # Winner seat tells us one mapping, the other is the opponent
            known_bots = set(seat_map.values())
            unknown = {MYBOT, PAV} - known_bots
            known_seats = set(seat_map.keys())
            unknown_seats = {0, 1} - known_seats
            if len(unknown) == 1 and len(unknown_seats) == 1:
                seat_map[list(unknown_seats)[0]] = list(unknown)[0]

        # Classify actions
        for a in actions:
            seat = a.get("seat", -1)
            action = a.get("action", "")
            bot = seat_map.get(seat, f"seat{seat}")

            if bot == MYBOT:
                mybot_all_stats[action] += 1
                if a.get("street", "") == "" or hand.get("street", "") == "preflop":
                    mybot_pf_stats[action] += 1
            elif bot == PAV:
                pav_all_stats[action] += 1
                if a.get("street", "") == "" or hand.get("street", "") == "preflop":
                    pav_pf_stats[action] += 1

        # Check if mybot and pav were both in this hand
        mybot_in = any(seat_map.get(a["seat"]) == MYBOT for a in actions)
        pav_in = any(seat_map.get(a["seat"]) == PAV for a in actions)

        if mybot_in and pav_in:
            clash_hands.append({
                "hand": hand,
                "seat_map": seat_map,
            })

            # Showdown analysis
            if showdown and MYBOT in revealed:
                mybot_won = any(w["bot_id"] == MYBOT for w in winners)
                if mybot_won:
                    mybot_showdown_wins += 1
                    mybot_sd_chips_won += sum(w["amount"] for w in winners if w["bot_id"] == MYBOT)
                else:
                    mybot_showdown_losses += 1
                    mybot_sd_chips_lost += hand.get("pot", 0)

    # Print stats
    print(f"\n  MyBot preflop: {dict(mybot_pf_stats)}")
    print(f"  Pav preflop:   {dict(pav_pf_stats)}")
    print(f"  MyBot all actions: {dict(mybot_all_stats)}")
    print(f"  Pav all actions:   {dict(pav_all_stats)}")

    if mybot_showdown_wins + mybot_showdown_losses > 0:
        print(f"\n  MyBot showdowns: W={mybot_showdown_wins} L={mybot_showdown_losses}")
        print(f"  MyBot SD chips: +{mybot_sd_chips_won} / -{mybot_sd_chips_lost}")

    # Top 10 largest pots between mybot and pav
    clash_hands.sort(key=lambda h: h["hand"].get("pot", 0), reverse=True)
    print(f"\n  Top 10 mybot-vs-pav pots:")
    count = 0
    for ch in clash_hands[:10]:
        h = ch["hand"]
        sm = ch["seat_map"]
        pot = h["pot"]
        winners = [w["bot_id"] for w in h["winners"]]
        sd = h["showdown"]
        street = h.get("street", "preflop")
        community = " ".join(h.get("community_cards", [])) or "(preflop)"
        win_str = ",".join(winners)
        print(f"    Pot={pot:5d} | {street:8s} | {'SD' if sd else 'NSD'} | winner={win_str} | [{community}]")

        # Show the action sequence
        for a in h.get("action_log", []):
            bot = sm.get(a["seat"], f"s{a['seat']}")
            amt = a.get("amount", 0)
            print(f"      {bot:8s}: {a['action']:12s} {amt if amt else ''}")
        count += 1

    # Analyze specific patterns: who's more aggressive on each street
    postflop_actions = {"raise": 0, "all_in": 0, "bet": 0, "call": 0, "check": 0, "fold": 0}
    mybot_postflop = Counter()
    pav_postflop = Counter()
    for ch in clash_hands:
        sm = ch["seat_map"]
        for a in ch["hand"].get("action_log", []):
            bot = sm.get(a["seat"], "")
            action = a["action"]
            # postflop actions tend to have no street field, but we can check
            # if blind actions are already done
            if action in ("small_blind", "big_blind"):
                continue
            if bot == MYBOT:
                mybot_postflop[action] += 1
            elif bot == PAV:
                pav_postflop[action] += 1

    print(f"\n  All-street action breakdown (clash hands only):")
    print(f"    MyBot: {dict(mybot_postflop)}")
    print(f"    Pav:   {dict(pav_postflop)}")

    return {
        "label": label,
        "mybot_delta": mybot_delta,
        "pav_delta": pav_delta,
        "clash_hands": len(clash_hands),
    }


def analyze_all_matches():
    files = sorted(os.listdir(ANALYSIS_DIR))
    summaries = []
    all_mybot = 0
    all_pav = 0

    for f in files:
        if not f.endswith(".json"):
            continue
        match = load_match(f)
        label = f.replace("match_", "").replace(".json", "")
        s = analyze_match(match, label)
        summaries.append(s)
        all_mybot += s["mybot_delta"]
        all_pav += s["pav_delta"]

    print(f"\n{'='*80}")
    print(f"  OVERALL ({len(summaries)} matches)")
    print(f"  Total mybot: {all_mybot:+d}  |  Total pav: {all_pav:+d}")
    print(f"{'='*80}")


if __name__ == "__main__":
    analyze_all_matches()
