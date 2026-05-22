"""Pot-odds and equity focused bot."""

import eval7

BOT_NAME = "LogicPotOdds"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
DECK_STRS = [r + s for r in "23456789TJQKA" for s in "shdc"]
DECK = [eval7.Card(c) for c in DECK_STRS]
HT = {"High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3, "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7, "Straight Flush": 8}


def decide(state):
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}
        if state.get("street") == "preflop":
            return preflop(state)
        return postflop(state)
    except Exception:
        return {"action": "check"} if state.get("can_check") else {"action": "fold"}


def preflop(s):
    cards = s.get("your_cards", [])
    score = hand_score(cards)
    owed, pot, stack = num(s, "amount_owed"), max(1, num(s, "pot")), num(s, "your_stack")
    if score >= 82:
        return raise_to(s, max(num(s, "min_raise_to") * 2, num(s, "current_bet") * 3))
    if owed == 0:
        return raise_to(s, 300) if score >= 58 and pos(s) > 0.45 else {"action": "check"}
    required = owed / max(1, pot + owed)
    approx_equity = min(0.88, max(0.18, score / 105))
    if approx_equity >= required + 0.08 and owed <= stack:
        return {"action": "call"}
    return {"action": "fold"}


def postflop(s):
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    equity = estimate_equity(s)
    made = made_rank(s.get("your_cards", []) + s.get("community_cards", []))
    if owed > 0:
        required = owed / max(1, pot + owed)
        margin = 0.04 + 0.03 * max(0, live_opponents(s) - 1)
        if made >= 4 and equity > 0.55:
            return raise_to(s, int(num(s, "current_bet") + pot * 0.65))
        if equity >= required + margin:
            return {"action": "call"}
        return {"action": "fold"}
    if equity >= 0.72 or made >= 4:
        return raise_to(s, int(pot * 0.65))
    if equity >= 0.58 and pos(s) > 0.45:
        return raise_to(s, int(pot * 0.42))
    return {"action": "check"}


def estimate_equity(s):
    cards, board = s.get("your_cards", []), s.get("community_cards", [])
    known = set(cards + board)
    deck = [c for name, c in zip(DECK_STRS, DECK) if name not in known]
    hero = [eval7.Card(c) for c in cards]
    board_cards = [eval7.Card(c) for c in board]
    opps = max(1, live_opponents(s))
    need = 2 * opps + 5 - len(board_cards)
    if len(cards) != 2 or len(deck) < need:
        return 0.0
    samples = 48 if len(board) == 3 else 64
    seed = stable_seed(s)
    total = 0.0
    for i in range(samples):
        avail = list(deck)
        z = (seed + i * 7919) & 0x7fffffff
        opp = []
        for _ in range(opps):
            hand = []
            for _ in range(2):
                z = lcg(z)
                hand.append(avail.pop(z % len(avail)))
            opp.append(hand)
        b = list(board_cards)
        while len(b) < 5:
            z = lcg(z)
            b.append(avail.pop(z % len(avail)))
        hs = eval7.evaluate(hero + b)
        os = [eval7.evaluate(h + b) for h in opp]
        best = max(os)
        if hs > best:
            total += 1
        elif hs == best:
            total += 1 / (1 + sum(1 for x in os if x == hs))
    return total / samples


def hand_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    suited = cards[0][1] == cards[1][1]
    if hi == lo:
        return 42 + hi * 4
    score = hi * 3 + lo * 1.5 + (7 if suited else 0)
    if hi - lo == 1:
        score += 4
    if hi == 14:
        score += 6
    return score


def made_rank(cards):
    try:
        return HT.get(str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards]))), 0)
    except Exception:
        return 0


def raise_to(s, amount):
    stack, already = num(s, "your_stack"), num(s, "your_bet_this_street")
    if stack <= 0 or stack + already <= num(s, "min_raise_to"):
        return {"action": "check"} if s.get("can_check") else {"action": "call"}
    target = max(num(s, "min_raise_to"), int(amount))
    return {"action": "all_in"} if target >= stack + already else {"action": "raise", "amount": target}


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


def pos(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def stable_seed(s):
    v = 2166136261
    for ch in str(s.get("hand_id", "")) + str(len(s.get("action_log", []))):
        v = ((v ^ ord(ch)) * 16777619) & 0xffffffff
    return v & 0x7fffffff


def lcg(v):
    return (1103515245 * v + 12345) & 0x7fffffff


def num(s, k):
    try:
        return int(s.get(k, 0) or 0)
    except Exception:
        return 0
