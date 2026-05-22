"""Position focused bot: tight early, wider and more aggressive late."""

BOT_NAME = "LogicPosition"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        street = s.get("street", "preflop")
        p = position(s)
        strength = preflop_score(s.get("your_cards", []))
        owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
        if street == "preflop":
            open_threshold = 62 - int(p * 18)
            call_threshold = 58 - int(p * 12)
            if owed == 0:
                if strength >= open_threshold:
                    return raise_to(s, 260 + int(140 * p))
                return {"action": "check"} if s.get("can_check") else {"action": "fold"}
            if strength >= 80 and owed <= pot * (0.9 + p * 0.5):
                return raise_to(s, num(s, "min_raise_to") * 2)
            if strength >= call_threshold and owed <= pot * (0.35 + p * 0.35):
                return {"action": "call"}
            return {"action": "fold"}
        if owed == 0:
            if p > 0.62 and (strength >= 54 or dry_board(s)):
                return raise_to(s, int(pot * 0.35))
            if p > 0.45 and made_pair(s):
                return raise_to(s, int(pot * 0.45))
            return {"action": "check"}
        if p > 0.55 and owed <= pot * 0.32:
            return {"action": "call"}
        if made_pair(s) and owed <= pot * (0.28 + p * 0.18):
            return {"action": "call"}
        return {"action": "fold"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def preflop_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    suited = cards[0][1] == cards[1][1]
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.5 + (7 if suited else 0) + (5 if hi - lo <= 1 else 0) + (6 if hi == 14 else 0)


def position(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def made_pair(s):
    ranks = [c[0] for c in s.get("your_cards", []) + s.get("community_cards", [])]
    return len(ranks) != len(set(ranks))


def dry_board(s):
    board = s.get("community_cards", [])
    if len(board) < 3:
        return True
    suits = {}
    vals = []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    two_tone = max(suits.values()) >= 2
    connected = max(vals) - min(vals) <= 5
    return not two_tone and not connected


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
