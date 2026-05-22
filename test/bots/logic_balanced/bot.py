"""GTO-ish balanced bot: value/bluff mixture with deterministic mixing."""

import eval7

BOT_NAME = "LogicBalanced"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
HT = {"High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3, "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7, "Straight Flush": 8}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        score = pf_score(s.get("your_cards", []))
        owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
        if s.get("street") == "preflop":
            p = pos(s)
            if score >= 82:
                return raise_to(s, max(500, num(s, "current_bet") * 3, num(s, "min_raise_to") * 2))
            if owed == 0:
                if score >= 58 or (p > 0.65 and score >= 45 and mix(s, 55)):
                    return raise_to(s, 260 + int(120 * p))
                return {"action": "check"}
            if score >= 55 and owed <= pot * (0.35 + p * 0.20):
                return {"action": "call"}
            return {"action": "fold"}
        cards = s.get("your_cards", [])
        board = s.get("community_cards", [])
        rank = made_rank(cards + board)
        draw = drawish(cards, board)
        wet = wetness(board)
        if owed > 0:
            required = owed / max(1, pot + owed)
            rough = rough_equity(rank, draw, wet, s)
            if rank >= 4:
                return raise_to(s, int(num(s, "current_bet") + pot * 0.65))
            if rough >= required + 0.06:
                return {"action": "call"}
            return {"action": "fold"}
        if rank >= 4:
            return raise_to(s, int(pot * 0.65))
        if rank >= 2:
            return raise_to(s, int(pot * 0.45)) if mix(s, 70) else {"action": "check"}
        if draw and s.get("street") != "river":
            return raise_to(s, int(pot * 0.38)) if mix(s, 55) else {"action": "check"}
        if wet == 0 and live_opponents(s) <= 2 and mix(s, 25):
            return raise_to(s, int(pot * 0.30))
        return {"action": "check"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.4 + (7 if cards[0][1] == cards[1][1] else 0) + (5 if hi - lo <= 2 else 0) + (6 if hi == 14 else 0)


def rough_equity(rank, draw, wet, s):
    base = [0.18, 0.38, 0.55, 0.68, 0.76, 0.84, 0.90, 0.96, 0.99][max(0, min(8, rank))]
    if draw and s.get("street") != "river":
        base += 0.12
    base -= 0.04 * max(0, live_opponents(s) - 1)
    base -= 0.03 * wet
    return base


def made_rank(cards):
    try:
        return HT.get(str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards]))), 0)
    except Exception:
        return 0


def drawish(cards, board):
    allc = cards + board
    suits, vals = {}, {R[c[0]] for c in allc}
    if 14 in vals:
        vals.add(1)
    for c in allc:
        suits[c[1]] = suits.get(c[1], 0) + 1
    return (suits and max(suits.values()) >= 4) or any(len(vals & set(range(x, x + 5))) >= 4 for x in range(1, 11))


def wetness(board):
    if len(board) < 3:
        return 0
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    return (1 if max(suits.values()) >= 2 else 0) + (1 if max(vals) - min(vals) <= 5 else 0)


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


def pos(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def mix(s, pct):
    v = sum(ord(c) for c in str(s.get("hand_id", ""))) + len(s.get("action_log", [])) * 17
    return v % 100 < pct


def raise_to(s, amount):
    stack, already = num(s, "your_stack"), num(s, "your_bet_this_street")
    if stack + already <= num(s, "min_raise_to"):
        return {"action": "check"} if s.get("can_check") else {"action": "call"}
    target = max(num(s, "min_raise_to"), int(amount))
    return {"action": "all_in"} if target >= stack + already else {"action": "raise", "amount": target}


def num(s, k):
    try:
        return int(s.get(k, 0) or 0)
    except Exception:
        return 0
