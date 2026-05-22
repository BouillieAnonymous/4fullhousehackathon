"""Risk-control bot: conservative thresholds and pot control."""

BOT_NAME = "LogicRisk"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        owed, pot, stack = num(s, "amount_owed"), max(1, num(s, "pot")), num(s, "your_stack")
        score = pf_score(s.get("your_cards", []))
        if s.get("street") == "preflop":
            if owed >= stack:
                return {"action": "all_in"} if pocket_rank(s) >= 12 else {"action": "fold"}
            if score >= 86:
                return raise_to(s, min(1200, max(500, num(s, "min_raise_to") * 2)))
            if owed == 0:
                return raise_to(s, 300) if score >= 65 else {"action": "check"}
            if score >= 62 and owed <= pot * 0.32 and owed <= stack * 0.08:
                return {"action": "call"}
            return {"action": "fold"}
        pair = made_pair(s)
        strong = trips_or_better(s)
        if owed > 0:
            pressure = owed / pot
            if strong and pressure <= 0.7:
                return {"action": "call"}
            if pair and pressure <= 0.18:
                return {"action": "call"}
            return {"action": "fold"}
        if strong:
            return raise_to(s, int(pot * 0.50))
        return {"action": "check"}
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    if hi == lo:
        return 44 + hi * 4
    return hi * 3 + lo * 1.2 + (5 if cards[0][1] == cards[1][1] else 0) + (8 if hi == 14 and lo >= 12 else 0)


def pocket_rank(s):
    cards = s.get("your_cards", [])
    if len(cards) == 2 and cards[0][0] == cards[1][0]:
        return R[cards[0][0]]
    return 0


def made_pair(s):
    ranks = [c[0] for c in s.get("your_cards", []) + s.get("community_cards", [])]
    return len(ranks) != len(set(ranks))


def trips_or_better(s):
    ranks = {}
    for c in s.get("your_cards", []) + s.get("community_cards", []):
        ranks[c[0]] = ranks.get(c[0], 0) + 1
    return any(v >= 3 for v in ranks.values())


def raise_to(s, amount):
    stack, already = num(s, "your_stack"), num(s, "your_bet_this_street")
    if stack + already <= num(s, "min_raise_to"):
        return {"action": "check"} if s.get("can_check") else {"action": "call"}
    target = max(num(s, "min_raise_to"), int(amount))
    if target >= stack + already:
        target = max(num(s, "min_raise_to"), int((stack + already) * 0.55))
    return {"action": "raise", "amount": target} if target < stack + already else {"action": "call"}


def num(s, k):
    try:
        return int(s.get(k, 0) or 0)
    except Exception:
        return 0
