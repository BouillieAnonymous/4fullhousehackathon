"""Board-texture focused bot: dry-board pressure, wet-board protection."""

import eval7

BOT_NAME = "LogicTexture"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
HT = {"High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3, "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7, "Straight Flush": 8}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        if s.get("street") == "preflop":
            return preflop(s)
        board = s.get("community_cards", [])
        wet = wetness(board)
        rank = made_rank(s.get("your_cards", []) + board)
        draw = has_draw(s.get("your_cards", []), board)
        owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
        if owed > 0:
            pressure = owed / pot
            if rank >= 4:
                return raise_to(s, int(num(s, "current_bet") + pot * (0.6 + 0.12 * wet)))
            if rank >= 2 and pressure <= 0.35 and wet < 3:
                return {"action": "call"}
            if draw and pressure <= 0.32 and s.get("street") != "river":
                return {"action": "call"}
            return {"action": "fold"}
        if rank >= 4:
            return raise_to(s, int(pot * (0.6 + 0.12 * wet)))
        if rank >= 2 and wet >= 2:
            return raise_to(s, int(pot * 0.65))
        if draw and wet <= 2 and s.get("street") != "river":
            return raise_to(s, int(pot * 0.42))
        if wet == 0:
            return raise_to(s, int(pot * 0.30))
        return {"action": "check"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def preflop(s):
    score = pf_score(s.get("your_cards", []))
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    if score >= 78:
        return raise_to(s, max(400, num(s, "min_raise_to") * 2))
    if owed == 0:
        return raise_to(s, 300) if score >= 56 else {"action": "check"}
    return {"action": "call"} if score >= 58 and owed <= pot * 0.45 else {"action": "fold"}


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.4 + (8 if cards[0][1] == cards[1][1] else 0) + (5 if hi - lo <= 2 else 0)


def wetness(board):
    if len(board) < 3:
        return 0
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    wet = 0
    if max(suits.values()) >= 3:
        wet += 2
    elif max(suits.values()) == 2:
        wet += 1
    vals = sorted(set(vals))
    for i, v in enumerate(vals):
        if any(0 < w - v <= 4 for w in vals[i + 1:]):
            wet += 1
            break
    if len(vals) < len(board):
        wet -= 1
    return max(0, min(3, wet))


def has_draw(cards, board):
    allc = cards + board
    suits = {}
    vals = {R[c[0]] for c in allc}
    if 14 in vals:
        vals.add(1)
    for c in allc:
        suits[c[1]] = suits.get(c[1], 0) + 1
    if suits and max(suits.values()) >= 4:
        return True
    return any(len(vals & set(range(x, x + 5))) >= 4 for x in range(1, 11))


def made_rank(cards):
    try:
        return HT.get(str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards]))), 0)
    except Exception:
        return 0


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
