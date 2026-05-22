"""Range-aware bot: adjust decisions by inferred opponent range strength."""

import eval7

BOT_NAME = "LogicRange"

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
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    p = position(s)
    range_strength = inferred_range_strength(s)
    if score >= 86:
        return raise_to(s, max(500, num(s, "current_bet") * 3, num(s, "min_raise_to") * 2))
    if owed == 0:
        open_threshold = 60 - int(p * 12)
        if score >= open_threshold:
            return raise_to(s, 280 + int(120 * p))
        return {"action": "check"} if s.get("can_check") else {"action": "fold"}
    call_threshold = 53 + int(range_strength * 34) - int(p * 6)
    price_ok = owed <= pot * (0.30 + p * 0.18)
    if score >= call_threshold and price_ok:
        return {"action": "call"}
    if score >= 80 and owed <= pot * 0.75:
        return {"action": "call"}
    return {"action": "fold"}


def postflop(s):
    cards, board = s.get("your_cards", []), s.get("community_cards", [])
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    rank = made_rank(cards + board)
    draw = drawish(cards, board)
    wet = wetness(board)
    opponents = live_opponents(s)
    range_strength = inferred_range_strength(s)
    rough = rough_equity(rank, draw, wet, opponents, range_strength, s.get("street"))
    if owed > 0:
        required = owed / max(1, pot + owed)
        pressure = owed / pot
        margin = 0.04 + range_strength * 0.10 + wet * 0.025 + max(0, opponents - 1) * 0.03
        if s.get("street") == "river":
            margin += 0.04
        if rank >= 5 and pressure <= 1.2:
            return raise_to(s, int(num(s, "current_bet") + pot * (0.55 + wet * 0.08)))
        if rank >= 3 and rough >= required + margin + 0.08 and pressure <= 0.75:
            return raise_to(s, int(num(s, "current_bet") + pot * 0.48))
        if rough >= required + margin:
            return {"action": "call"}
        return {"action": "fold"}
    if rank >= 5:
        return raise_to(s, int(pot * (0.62 + wet * 0.08)))
    if rank >= 3 and range_strength <= 0.68:
        return raise_to(s, int(pot * (0.48 + wet * 0.06)))
    if rank >= 2 and range_strength <= 0.42 and live_opponents(s) <= 2:
        return raise_to(s, int(pot * 0.38))
    if draw and s.get("street") != "river" and range_strength <= 0.48:
        return raise_to(s, int(pot * 0.36))
    if dry_board(board) and opponents <= 2 and range_strength <= 0.30 and mix(s, 28):
        return raise_to(s, int(pot * 0.30))
    return {"action": "check"}


def inferred_range_strength(s):
    owed, pot = num(s, "amount_owed"), max(1, num(s, "pot"))
    street = s.get("street", "preflop")
    raises = [a for a in s.get("action_log", []) if a.get("action") in ("raise", "all_in")]
    strength = 0.24 + min(0.24, 0.08 * len(raises))
    if raises:
        seat = raises[-1].get("seat")
        pos = seat_position(s, seat)
        strength += (1.0 - pos) * 0.12
    pressure = owed / pot if owed > 0 else 0.0
    strength += min(0.30, pressure * 0.22)
    if street == "turn":
        strength += 0.05 if pressure >= 0.35 else 0.0
    if street == "river":
        strength += 0.10 if pressure >= 0.35 else 0.03
    if passive_last_aggressor(s):
        strength += 0.12
    if frequent_aggressor(s):
        strength -= 0.05
    return max(0.05, min(0.95, strength))


def passive_last_aggressor(s):
    bot_id = last_aggressor_id(s)
    if not bot_id:
        return False
    total, aggro = action_counts(s, bot_id)
    return total >= 8 and aggro / max(1, total) <= 0.18


def frequent_aggressor(s):
    bot_id = last_aggressor_id(s)
    if not bot_id:
        return False
    total, aggro = action_counts(s, bot_id)
    return total >= 8 and aggro / max(1, total) >= 0.50


def action_counts(s, bot_id):
    total, aggro = 0, 0
    for a in s.get("match_action_log", []):
        if a.get("bot_id") == bot_id:
            act = a.get("action")
            if act in ("fold", "call", "check", "raise", "all_in"):
                total += 1
            if act in ("raise", "all_in"):
                aggro += 1
    return total, aggro


def last_aggressor_id(s):
    players = {p.get("seat"): p.get("bot_id") for p in s.get("players", [])}
    for a in reversed(s.get("action_log", [])):
        if a.get("action") in ("raise", "all_in"):
            return players.get(a.get("seat"))
    return None


def rough_equity(rank, draw, wet, opponents, range_strength, street):
    base = [0.16, 0.34, 0.52, 0.66, 0.75, 0.83, 0.90, 0.96, 0.99][max(0, min(8, rank))]
    if draw and street != "river":
        base += 0.10
    base -= wet * 0.025
    base -= max(0, opponents - 1) * 0.04
    base -= range_strength * 0.16
    return max(0.02, min(0.96, base))


def pf_score(cards):
    if len(cards) != 2:
        return 0
    a, b = R[cards[0][0]], R[cards[1][0]]
    hi, lo = max(a, b), min(a, b)
    suited = cards[0][1] == cards[1][1]
    if hi == lo:
        return 42 + hi * 4
    return hi * 3 + lo * 1.45 + (7 if suited else 0) + (5 if hi - lo <= 2 else 0) + (6 if hi == 14 else 0)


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
    wet = 1 if max(suits.values()) >= 2 else 0
    if max(vals) - min(vals) <= 5:
        wet += 1
    if len(set(vals)) < len(vals):
        wet -= 1
    return max(0, min(3, wet))


def dry_board(board):
    if len(board) < 3:
        return False
    suits, vals = {}, []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        vals.append(R[c[0]])
    return max(suits.values()) == 1 and max(vals) - min(vals) > 5 and len(set(vals)) == len(vals)


def live_opponents(s):
    seat = num(s, "seat_to_act")
    return sum(1 for p in s.get("players", []) if int(p.get("seat", -1)) != seat and not p.get("is_folded", False))


def position(s):
    n = max(1, len(s.get("players", [])))
    return num(s, "seat_to_act") / max(1, n - 1)


def seat_position(s, seat):
    n = max(1, len(s.get("players", [])))
    try:
        return int(seat) / max(1, n - 1)
    except Exception:
        return 0.5


def mix(s, pct):
    return stable_seed(s) % 100 < pct


def stable_seed(s):
    v = 2166136261
    for ch in str(s.get("hand_id", "")) + str(len(s.get("action_log", []))):
        v = ((v ^ ord(ch)) * 16777619) & 0xffffffff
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
