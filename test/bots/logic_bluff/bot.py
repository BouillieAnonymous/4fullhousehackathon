"""Fold-equity and semi-bluff focused bot."""

BOT_NAME = "LogicBluff"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        if s.get("street") == "preflop":
            return preflop(s)
        owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
        opponents = live_opponents(s)
        p = pos(s)
        dry = dry_board(s)
        draw = draw_score(s.get("your_cards", []), s.get("community_cards", []))
        pair = made_pair(s)
        if owed > 0:
            pressure = owed / pot
            if pair and pressure <= 0.35:
                return {"action": "call"}
            if draw >= 2 and pressure <= 0.38 and s.get("street") != "river":
                if p > 0.45 and opponents <= 2:
                    return raise_to(s, int(num(s, "current_bet") + pot * 0.55))
                return {"action": "call"}
            return {"action": "fold"}
        if pair:
            return raise_to(s, int(pot * 0.45))
        if draw >= 2 and s.get("street") != "river":
            return raise_to(s, int(pot * 0.50))
        if dry and opponents <= 2 and p > 0.45 and mix(s, 45):
            return raise_to(s, int(pot * 0.33))
        return {"action": "check"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def preflop(s):
    score = score_hand(s.get("your_cards", []))
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    p = pos(s)
    if owed == 0:
        if score >= 54 or (p > 0.65 and score >= 42):
            return raise_to(s, 260 + int(120 * p))
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}
    if score >= 75:
        return raise_to(s, num(s, "min_raise_to") * 2)
    if score >= 48 and p > 0.55 and owed <= pot * 0.35:
        return {"action": "call"}
    return {"action": "fold"}


def score_hand(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.3 + (8 if cards[0][1] == cards[1][1] else 0) + (6 if hi - lo <= 2 else 0)


def draw_score(cards, board):
    allc = cards + board
    suits, vals = {}, {R[c[0]] for c in allc}
    if 14 in vals:
        vals.add(1)
    for c in allc:
        suits[c[1]] = suits.get(c[1], 0) + 1
    score = 0
    if suits and max(suits.values()) >= 4:
        score += 2
    if any(len(vals & set(range(x, x + 5))) >= 4 for x in range(1, 11)):
        score += 2
    return score


def dry_board(s):
    board = s.get("community_cards", [])
    if len(board) < 3:
        return False
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    return max(suits.values()) == 1 and max(vals) - min(vals) > 5 and len(set(vals)) == len(vals)


def made_pair(s):
    ranks = [c[0] for c in s.get("your_cards", []) + s.get("community_cards", [])]
    return len(ranks) != len(set(ranks))


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


def pos(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def mix(s, pct):
    return stable_seed(s) % 100 < pct


def stable_seed(s):
    v = 0
    for ch in str(s.get("hand_id", "")) + str(len(s.get("action_log", []))):
        v = (v * 131 + ord(ch)) & 0xffffffff
    return v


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
