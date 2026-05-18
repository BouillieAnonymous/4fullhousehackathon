"""Regret-tuned rule bot: fixed thresholds derived from match observations."""

import eval7

BOT_NAME = "LogicTuning"

R = {"2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8, "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14}
HT = {"High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3, "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7, "Straight Flush": 8}


def decide(s):
    try:
        if s.get("type") == "warmup":
            return {"action": "check"}
        if s.get("street") == "preflop":
            return preflop(s)
        return postflop(s)
    except Exception:
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}


def preflop(s):
    cards = s.get("your_cards", [])
    score = pf_score(cards)
    owed, pot, stack = num(s, "amount_owed"), max(1, num(s, "pot")), num(s, "your_stack")
    p = position(s)
    raises = preflop_raises(s)
    if owed >= stack:
        return {"action": "all_in"} if pocket_rank(cards) >= 12 else {"action": "fold"}
    if score >= 86:
        cap = 1600 if raises >= 2 and pocket_rank(cards) < 13 else stack + num(s, "your_bet_this_street")
        return raise_to(s, min(cap, max(500, num(s, "current_bet") * 3, num(s, "min_raise_to") * 2)))
    if owed == 0:
        threshold = 58 - int(p * 10)
        if score >= threshold or (p > 0.72 and score >= 45 and mix(s, 24)):
            return raise_to(s, 270 + int(120 * p))
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}
    if raises >= 2 and score < 76:
        return {"action": "fold"}
    price_cap = pot * (0.30 + p * 0.22)
    stack_cap = stack * (0.10 + p * 0.04)
    if score >= 58 and owed <= price_cap and owed <= stack_cap:
        return {"action": "call"}
    if score >= 72 and owed <= pot * 0.55:
        return {"action": "call"}
    return {"action": "fold"}


def postflop(s):
    cards, board = s.get("your_cards", []), s.get("community_cards", [])
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    rank = made_rank(cards + board)
    draw = draw_score(cards, board)
    wet = wetness(board)
    opponents = live_opponents(s)
    p = position(s)
    equity = tuned_equity(rank, draw, wet, opponents, s.get("street"))
    if owed > 0:
        required = owed / max(1, pot + owed)
        pressure = owed / pot
        margin = tuned_margin(s, wet, opponents, pressure)
        if rank >= 5 and pressure <= 1.0:
            return raise_to(s, int(num(s, "current_bet") + pot * (0.58 + wet * 0.08)))
        if rank >= 3 and equity >= required + margin + 0.09 and pressure <= 0.65:
            return raise_to(s, int(num(s, "current_bet") + pot * 0.48))
        if equity >= required + margin:
            return {"action": "call"}
        if draw >= 2 and s.get("street") in ("flop", "turn") and pressure <= 0.30 and equity >= required - 0.02:
            return {"action": "call"}
        return {"action": "fold"}
    if rank >= 5:
        return raise_to(s, int(pot * (0.65 + wet * 0.08)))
    if rank >= 3:
        return raise_to(s, int(pot * (0.52 + wet * 0.07)))
    if rank == 2 and wet <= 1 and opponents <= 2:
        return raise_to(s, int(pot * 0.38)) if mix(s, 65) else {"action": "check"}
    if draw >= 2 and s.get("street") != "river" and (p > 0.45 or wet <= 1):
        return raise_to(s, int(pot * 0.36)) if mix(s, 58) else {"action": "check"}
    if dry_board(board) and opponents <= 2 and p > 0.50 and mix(s, 20):
        return raise_to(s, int(pot * 0.30))
    return {"action": "check"}


def tuned_equity(rank, draw, wet, opponents, street):
    base = [0.15, 0.34, 0.52, 0.67, 0.76, 0.84, 0.91, 0.96, 0.99][max(0, min(8, rank))]
    if draw >= 2 and street != "river":
        base += 0.11
    base -= wet * 0.025
    base -= max(0, opponents - 1) * 0.045
    return max(0.02, min(0.96, base))


def tuned_margin(s, wet, opponents, pressure):
    margin = 0.045 + wet * 0.03 + max(0, opponents - 1) * 0.035
    if s.get("street") == "river":
        margin += 0.045
    if pressure >= 0.70:
        margin += 0.05
    if board_is_paired(s.get("community_cards", [])):
        margin += 0.025
    return margin


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    suited = cards[0][1] == cards[1][1]
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.45 + (7 if suited else 0) + (5 if hi - lo <= 2 else 0) + (6 if hi == 14 else 0)


def pocket_rank(cards):
    if len(cards) == 2 and cards[0][0] == cards[1][0]:
        return R[cards[0][0]]
    return 0


def made_rank(cards):
    try:
        return HT.get(str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards]))), 0)
    except Exception:
        return 0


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


def wetness(board):
    if len(board) < 3:
        return 0
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    wet = 2 if max(suits.values()) >= 3 else (1 if max(suits.values()) == 2 else 0)
    if max(vals) - min(vals) <= 5:
        wet += 1
    if len(set(vals)) < len(vals):
        wet -= 1
    return max(0, min(3, wet))


def board_is_paired(board):
    ranks = [c[0] for c in board]
    return len(ranks) != len(set(ranks))


def dry_board(board):
    if len(board) < 3:
        return False
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    return max(suits.values()) == 1 and max(vals) - min(vals) > 5 and len(set(vals)) == len(vals)


def preflop_raises(s):
    return sum(1 for a in s.get("action_log", []) if a.get("action") in ("raise", "all_in"))


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


def position(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def mix(s, pct):
    v = 2166136261
    for ch in str(s.get("hand_id", "")) + str(len(s.get("action_log", []))):
        v = ((v ^ ord(ch)) * 16777619) & 0xffffffff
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
