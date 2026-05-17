"""Value-bet and protection focused bot."""

import eval7

BOT_NAME = "LogicValue"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
HT = {"High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3, "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7, "Straight Flush": 8}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        if s.get("street") == "preflop":
            return preflop(s)
        cards = s.get("your_cards", [])
        board = s.get("community_cards", [])
        rank = made_rank(cards + board)
        wet = wetness(board)
        owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
        if owed > 0:
            pressure = owed / pot
            if rank >= 4:
                return raise_to(s, int(num(s, "current_bet") + pot * 0.75))
            if rank >= 2 and pressure <= 0.28:
                return {"action": "call"}
            if rank == 1 and pressure <= 0.16 and top_pair(cards, board):
                return {"action": "call"}
            return {"action": "fold"}
        if rank >= 4:
            return raise_to(s, int(pot * (0.70 + wet * 0.08)))
        if rank >= 2:
            return raise_to(s, int(pot * (0.50 + wet * 0.08)))
        if rank == 1 and top_pair(cards, board) and live_opponents(s) <= 2:
            return raise_to(s, int(pot * 0.42))
        return {"action": "check"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def preflop(s):
    cards = s.get("your_cards", [])
    score = pf_score(cards)
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    if score >= 80:
        return raise_to(s, max(500, num(s, "current_bet") * 3, num(s, "min_raise_to") * 2))
    if owed == 0:
        return raise_to(s, 300) if score >= 62 else {"action": "check"}
    if score >= 65 and owed <= pot * 0.45:
        return {"action": "call"}
    return {"action": "fold"}


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.5 + (5 if cards[0][1] == cards[1][1] else 0) + (6 if hi == 14 else 0)


def top_pair(cards, board):
    if not board:
        return False
    high = max(R[c[0]] for c in board)
    return any(R[c[0]] == high for c in cards)


def wetness(board):
    if len(board) < 3:
        return 0
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    return (1 if max(suits.values()) >= 2 else 0) + (1 if max(vals) - min(vals) <= 5 else 0)


def made_rank(cards):
    try:
        return HT.get(str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards]))), 0)
    except Exception:
        return 0


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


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
