"""Fullhouse bot: stable rule-based + equity-based baseline."""

import eval7

BOT_NAME = "MYBOT_3_0_HYBRID_C"

RANK_VALUE = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8,
    "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14,
}
RANKS = "23456789TJQKA"
SUITS = "shdc"
FULL_DECK_STRS = [r + s for r in RANKS for s in SUITS]
FULL_DECK = [eval7.Card(c) for c in FULL_DECK_STRS]
HANDTYPE_VALUE = {
    "High Card": 0,
    "Pair": 1,
    "Two Pair": 2,
    "Trips": 3,
    "Straight": 4,
    "Flush": 5,
    "Full House": 6,
    "Quads": 7,
    "Straight Flush": 8,
}


def _baseline_decide(game_state: dict) -> dict:
    """Return one legal action dict within the sandbox time limit."""
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        street = game_state.get("street", "preflop")
        if street == "preflop":
            return _preflop(game_state)
        return _postflop(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}


def _preflop(state):
    cards = state.get("your_cards", [])
    if len(cards) != 2:
        return _safe_passive(state)

    score, group = _preflop_score(cards)
    position = _position_score(state)
    owed = _num(state, "amount_owed")
    pot = max(1, _num(state, "pot"))
    stack = _num(state, "your_stack")
    already = _num(state, "your_bet_this_street")
    total_available = stack + already
    pressure = _preflop_pressure(state)
    call_pressure = owed / max(1, stack)
    pair_rank = _pair_rank_value(cards)

    if stack <= owed:
        if _pair_rank_value(cards) >= 12:
            return {"action": "all_in"}
        return _safe_passive(state)

    if owed > 0 and (pressure >= 2 or call_pressure >= 0.18 or owed > pot * 1.20):
        if not (group == "premium" and (pair_rank >= 12 or score >= 92)):
            return _safe_passive(state)

    if group == "premium":
        if pair_rank == 0 and _preflop_raises(state) >= 1 and owed > 0:
            if owed <= pot * 0.58 and call_pressure <= 0.13:
                return {"action": "call"}
            return _safe_passive(state)
        target = max(_num(state, "min_raise_to") * (3 if pressure else 2), _num(state, "current_bet") * 3)
        if pressure >= 2:
            cap = 3600 if pair_rank >= 13 else 1800
            target = min(target, cap)
        if stack < 1800 and (pair_rank >= 12 or score >= 88):
            return _raise_or_all_in(state, target)
        return _raise_or_call(state, target)

    if group == "strong":
        if pressure >= 2 and score < 84 and call_pressure > 0.11:
            return _safe_passive(state)
        if owed == 0 or state.get("can_check", False):
            target = _open_size(state, 3.2 + position)
            return _raise_or_check(state, target)
        if owed <= pot * (0.66 + position * 0.28) or call_pressure <= 0.10:
            if pressure == 0 and position > 0.55 and score >= 78:
                return _raise_or_call(state, _num(state, "min_raise_to") * 2)
            return {"action": "call"}
        return _safe_passive(state)

    if group == "playable":
        if owed == 0:
            if position > 0.55 and score >= 56:
                return _raise_or_check(state, _open_size(state, 2.6 + position))
            return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}
        cheap = owed <= pot * (0.35 + position * 0.25) or call_pressure <= 0.07
        if cheap and (position > 0.35 or _is_pair(cards)):
            return {"action": "call"}
        return _safe_passive(state)

    if owed == 0:
        if position > 0.78 and score >= 45 and _mix(state, 31):
            return _raise_or_check(state, _open_size(state, 2.4))
        return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}

    if owed <= pot * 0.16 and position > 0.7 and score >= 42:
        return {"action": "call"}
    return {"action": "fold"}


def _postflop(state):
    cards = state.get("your_cards", [])
    board = state.get("community_cards", [])
    if len(cards) != 2 or len(board) < 3:
        return _safe_passive(state)

    owed = _num(state, "amount_owed")
    pot = max(1, _num(state, "pot"))
    stack = _num(state, "your_stack")
    current_bet = _num(state, "current_bet")
    position = _position_score(state)
    opponents = max(1, _live_opponents(state))
    wetness = _board_wetness(board)
    equity = _estimate_equity(state, opponents)
    made_rank = _made_rank(cards, board)
    private_pair = _has_private_pair(cards, board)
    draw_score = _draw_score(cards, board)
    value_grade = _value_grade(cards, board, made_rank)
    fragile_made = _fragile_made_hand(board, made_rank)
    strong_draw = _strong_draw_grade(cards, board)
    street = state.get("street", "flop")

    if owed > 0:
        required = owed / max(1, pot + owed)
        pressure = owed / max(1, pot)
        aggression_tax = 0.04 * max(0, opponents - 1) + 0.035 * wetness
        if street == "turn":
            aggression_tax += 0.02
        if street == "river":
            aggression_tax += 0.06
        adjusted_required = required + aggression_tax

        if stack <= owed:
            if equity >= adjusted_required + 0.10 or made_rank >= 4:
                return {"action": "call"}
            return {"action": "fold"}

        thin_showdown = made_rank <= 1 and not private_pair and draw_score == 0
        if fragile_made and pressure >= 0.20 and (opponents >= 3 or wetness >= 2 or street in ("turn", "river")):
            return {"action": "fold"}
        if thin_showdown and pressure >= 0.38:
            return {"action": "fold"}
        if thin_showdown and street in ("turn", "river") and pressure >= 0.22:
            return {"action": "fold"}
        if _board_is_paired(board) and made_rank <= 1 and draw_score == 0 and pressure >= 0.28:
            return {"action": "fold"}
        if _underpair_to_board(cards, board) and pressure >= 0.30:
            return {"action": "fold"}
        if _board_is_paired(board) and made_rank == 2 and pressure >= 0.42 and equity < 0.68:
            return {"action": "fold"}
        if pressure >= 0.55 and made_rank < 3 and draw_score < 3:
            if equity >= adjusted_required + 0.09 and pressure <= 0.72:
                return {"action": "call"}
            return {"action": "fold"}
        if made_rank == 2 and (_board_is_paired(board) or _straight_risk(board)):
            if equity >= adjusted_required + 0.04:
                return {"action": "call"}
            return {"action": "fold"}

        if (made_rank >= 5 or (made_rank >= 3 and equity >= 0.78)) and pressure < 0.9:
            return _raise_or_call(state, _bet_size(state, 0.78 + 0.09 * wetness))

        if (made_rank >= 3 or value_grade >= 2 or (made_rank == 2 and not _straight_risk(board))) and equity >= adjusted_required + 0.12 and pressure < 0.58:
            return _raise_or_call(state, _bet_size(state, 0.58 + 0.08 * wetness))

        if value_grade >= 1 and opponents <= 2 and wetness <= 1 and equity >= adjusted_required + 0.07:
            cap = 0.22 if street == "river" else 0.30
            if pressure <= cap:
                return {"action": "call"}

        if equity >= adjusted_required + 0.035:
            return {"action": "call"}

        if street in ("flop", "turn") and draw_score >= 2 and equity >= required - 0.025 and pressure <= 0.42:
            return {"action": "call"}

        if street in ("flop", "turn") and strong_draw >= 3 and opponents <= 2 and pressure <= 0.28:
            if equity >= adjusted_required + 0.04:
                return {"action": "call"}

        if street == "river" and made_rank >= 2 and pressure <= 0.23:
            return {"action": "call"}

        return {"action": "fold"}

    if not state.get("can_check", False):
        return {"action": "fold"}

    if stack <= 0:
        return {"action": "check"}

    if made_rank >= 5 or equity >= 0.75:
        return _raise_or_check(state, _bet_size(state, 0.74 + 0.10 * wetness))

    if made_rank >= 3 or value_grade >= 2 or equity >= 0.65:
        if opponents <= 2 or (wetness >= 2 and made_rank >= 4):
            return _raise_or_check(state, _bet_size(state, 0.56 + 0.09 * wetness))
        return {"action": "check"}

    if value_grade >= 1 and opponents <= 2 and wetness <= 1 and equity >= (0.48 if street == "river" else 0.53):
        fraction = 0.30 if street == "river" else 0.40 + 0.04 * wetness
        return _raise_or_check(state, _bet_size(state, fraction))

    if street in ("flop", "turn") and draw_score >= 2 and equity >= 0.36:
        if position > 0.45 or wetness <= 1:
            return _raise_or_check(state, _bet_size(state, 0.36 + 0.08 * draw_score))
        return {"action": "check"}

    if street in ("flop", "turn") and strong_draw >= 3 and equity >= 0.34 and opponents <= 2 and position > 0.55:
        if wetness <= 1 and _mix(state, 18):
            return _raise_or_check(state, _bet_size(state, 0.36))
        return {"action": "check"}

    if _good_bluff_spot(state, equity, wetness, opponents, position):
        return _raise_or_check(state, _bet_size(state, 0.32))

    return {"action": "check"}


def _preflop_score(cards):
    r1, r2 = cards[0][0], cards[1][0]
    v1, v2 = RANK_VALUE.get(r1, 0), RANK_VALUE.get(r2, 0)
    hi, lo = max(v1, v2), min(v1, v2)
    suited = cards[0][1] == cards[1][1]
    gap = hi - lo

    if hi == lo:
        score = 45 + hi * 4
        if hi >= 12:
            return score + 18, "premium"
        if hi >= 10:
            return score + 10, "strong"
        return score, "playable"

    score = hi * 3 + lo * 1.7
    if suited:
        score += 7
    if gap == 1:
        score += 5
    elif gap == 2:
        score += 2
    elif gap >= 5:
        score -= 6
    if hi == 14:
        score += 5
    if hi >= 12 and lo >= 10:
        score += 7

    if hi == 14 and lo >= 13:
        return score + 20, "premium"
    if (hi == 14 and lo >= 11) or (hi == 13 and lo >= 12) or (hi >= 12 and lo >= 11 and suited):
        return score + 10, "strong"
    if score >= 50 or (suited and gap <= 3 and hi >= 8) or (hi >= 11 and lo >= 10):
        return score, "playable"
    return score, "weak"


def _estimate_equity(state, opponents):
    cards = state.get("your_cards", [])
    board = state.get("community_cards", [])
    known = set(cards + board)
    deck = [card for s, card in zip(FULL_DECK_STRS, FULL_DECK) if s not in known]
    hero = [eval7.Card(c) for c in cards]
    board_cards = [eval7.Card(c) for c in board]
    missing_board = 5 - len(board_cards)

    if not deck or len(hero) != 2:
        return 0.0

    street = state.get("street", "flop")
    if street == "flop":
        samples = 72
    elif street == "turn":
        samples = 88
    elif street == "river":
        samples = 96
    else:
        samples = 36
    if opponents >= 3:
        samples = max(36, samples - 20)

    seed = _stable_seed(state)
    score = 0.0
    used_samples = 0
    cards_needed = opponents * 2 + missing_board
    if cards_needed > len(deck):
        return 0.0

    for sample in range(samples):
        available = list(deck)
        local_seed = (seed + sample * 7919 + opponents * 104729) & 0x7fffffff
        opp_hands = []
        for _ in range(opponents):
            hand = []
            for _ in range(2):
                local_seed = _lcg(local_seed)
                hand.append(available.pop(local_seed % len(available)))
            opp_hands.append(hand)

        sim_board = list(board_cards)
        for _ in range(missing_board):
            local_seed = _lcg(local_seed)
            sim_board.append(available.pop(local_seed % len(available)))

        hero_score = eval7.evaluate(hero + sim_board)
        opp_scores = [eval7.evaluate(hand + sim_board) for hand in opp_hands]
        best_opp = max(opp_scores)
        if hero_score > best_opp:
            score += 1.0
        elif hero_score == best_opp:
            ties = 1 + sum(1 for s in opp_scores if s == hero_score)
            score += 1.0 / ties
        used_samples += 1

    return score / max(1, used_samples)


def _made_rank(cards, board):
    try:
        handtype = str(eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards + board])))
        return HANDTYPE_VALUE.get(handtype, 0)
    except Exception:
        return 0


def _draw_score(cards, board):
    all_cards = cards + board
    suits = {}
    for c in all_cards:
        suits[c[1]] = suits.get(c[1], 0) + 1
    flush_draw = max(suits.values()) >= 4 if suits else False
    straight_draw = _straight_draw(all_cards)
    overcards = _overcards(cards, board)
    score = 0
    if flush_draw:
        score += 2
    if straight_draw:
        score += 2
    if overcards >= 2 and len(board) <= 3:
        score += 1
    return score


def _straight_draw(cards):
    values = {RANK_VALUE.get(c[0], 0) for c in cards}
    if 14 in values:
        values.add(1)
    for start in range(1, 11):
        window = set(range(start, start + 5))
        have = len(values & window)
        if have >= 4:
            return True
    return False


def _overcards(cards, board):
    if not board:
        return 0
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return sum(1 for c in cards if RANK_VALUE.get(c[0], 0) > board_high)


def _board_wetness(board):
    if len(board) < 3:
        return 0
    suits = {}
    ranks = []
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
        ranks.append(RANK_VALUE.get(c[0], 0))
    wet = 0
    if max(suits.values()) >= 3:
        wet += 2
    elif max(suits.values()) == 2:
        wet += 1
    unique = sorted(set(ranks))
    for i, v in enumerate(unique):
        if any(0 < w - v <= 4 for w in unique[i + 1:]):
            wet += 1
            break
    if len(unique) < len(ranks):
        wet -= 1
    return max(0, min(3, wet))


def _board_is_paired(board):
    ranks = [c[0] for c in board]
    return len(set(ranks)) < len(ranks)


def _straight_risk(board):
    values = {RANK_VALUE.get(c[0], 0) for c in board}
    if 14 in values:
        values.add(1)
    for start in range(1, 11):
        if len(values & set(range(start, start + 5))) >= 3:
            return True
    return False


def _has_private_pair(cards, board):
    if len(cards) != 2:
        return False
    if cards[0][0] == cards[1][0]:
        return True
    board_ranks = {c[0] for c in board}
    return cards[0][0] in board_ranks or cards[1][0] in board_ranks


def _underpair_to_board(cards, board):
    if len(cards) != 2 or cards[0][0] != cards[1][0] or not board:
        return False
    pair_value = RANK_VALUE.get(cards[0][0], 0)
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return board_high > pair_value


def _value_grade(cards, board, made_rank):
    if not board:
        return 0
    if made_rank >= 4:
        return 4
    if made_rank >= 3:
        return 3
    if made_rank == 2:
        return 2
    if made_rank == 1:
        if _overpair(cards, board):
            return 2
        if _top_pair_good_kicker(cards, board):
            return 1
    return 0


def _top_pair_good_kicker(cards, board):
    if len(cards) != 2 or not board:
        return False
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    hero_values = [RANK_VALUE.get(c[0], 0) for c in cards]
    if board_high not in hero_values:
        return False
    kickers = [v for v in hero_values if v != board_high]
    kicker = max(kickers) if kickers else board_high
    return board_high >= 13 or kicker >= 11


def _overpair(cards, board):
    if len(cards) != 2 or cards[0][0] != cards[1][0] or not board:
        return False
    pair_value = RANK_VALUE.get(cards[0][0], 0)
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return pair_value > board_high


def _fragile_made_hand(board, made_rank):
    if made_rank > 2 or not board:
        return False
    if made_rank <= 1:
        return True
    return _board_is_paired(board) or _straight_risk(board) or _monotone_board(board)


def _monotone_board(board):
    if len(board) < 3:
        return False
    suits = {}
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
    return max(suits.values()) >= 3


def _strong_draw_grade(cards, board):
    if len(board) < 3:
        return 0
    all_cards = cards + board
    suits = {}
    values = {RANK_VALUE.get(c[0], 0) for c in all_cards}
    if 14 in values:
        values.add(1)
    for c in all_cards:
        suits[c[1]] = suits.get(c[1], 0) + 1
    flush_draw = any(count >= 4 for count in suits.values())
    straight_draw = any(len(values & set(range(start, start + 5))) >= 4 for start in range(1, 11))
    return (2 if flush_draw else 0) + (2 if straight_draw else 0) + (1 if flush_draw and straight_draw else 0)


def _position_score(state):
    players = state.get("players", [])
    n = max(1, len(players))
    seat = _num(state, "seat_to_act")
    sb = None
    bb = None
    for action in state.get("action_log", [])[:4]:
        if action.get("action") == "small_blind":
            sb = int(action.get("seat", 0))
        elif action.get("action") == "big_blind":
            bb = int(action.get("seat", 0))
    if bb is None:
        return seat / max(1, n - 1)
    if state.get("street") == "preflop":
        first = sb if n == 2 and sb is not None else (bb + 1) % n
    else:
        if n == 2:
            first = bb
        else:
            dealer = (sb - 1) % n if sb is not None else 0
            first = (dealer + 1) % n
    distance = (seat - first) % n
    return distance / max(1, n - 1)


def _preflop_pressure(state):
    raises = 0
    for action in state.get("action_log", []):
        if action.get("action") in ("raise", "all_in"):
            raises += 1
    owed = _num(state, "amount_owed")
    pot = max(1, _num(state, "pot"))
    if owed > pot * 0.55:
        raises += 1
    return raises


def _preflop_raises(state):
    return sum(1 for action in state.get("action_log", []) if action.get("action") in ("raise", "all_in"))


def _live_opponents(state):
    seat = _num(state, "seat_to_act")
    count = 0
    for p in state.get("players", []):
        if int(p.get("seat", -1)) == seat:
            continue
        if not p.get("is_folded", False) and p.get("state", "active") != "folded":
            count += 1
    return count


def _good_bluff_spot(state, equity, wetness, opponents, position):
    if state.get("street") not in ("flop", "turn"):
        return False
    if opponents > 2 or wetness >= 2 or equity < 0.24:
        return False
    if position < 0.55:
        return False
    return _mix(state, 18)


def _bet_size(state, fraction):
    pot = max(1, _num(state, "pot"))
    current = _num(state, "current_bet")
    raw = current + int(pot * fraction)
    return max(_num(state, "min_raise_to"), raw)


def _open_size(state, big_blinds):
    min_raise = max(100, _num(state, "min_raise_to"))
    return max(min_raise, int(100 * big_blinds))


def _raise_or_check(state, amount):
    if _can_raise(state):
        return _raise_or_all_in(state, amount)
    return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}


def _raise_or_call(state, amount):
    if _can_raise(state):
        return _raise_or_all_in(state, amount)
    if _num(state, "amount_owed") > 0:
        return {"action": "call"}
    return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}


def _raise_or_all_in(state, amount):
    stack = _num(state, "your_stack")
    already = _num(state, "your_bet_this_street")
    max_total = stack + already
    if stack <= 0:
        return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}
    target = max(_num(state, "min_raise_to"), int(amount))
    if target >= max_total:
        return {"action": "all_in"}
    return {"action": "raise", "amount": target}


def _can_raise(state):
    stack = _num(state, "your_stack")
    already = _num(state, "your_bet_this_street")
    return stack > 0 and (stack + already) > _num(state, "min_raise_to")


def _safe_passive(state):
    if state.get("can_check", False) or _num(state, "amount_owed") == 0:
        return {"action": "check"}
    return {"action": "fold"}


def _is_pair(cards):
    return len(cards) == 2 and cards[0][0] == cards[1][0]


def _pair_rank_value(cards):
    if not _is_pair(cards):
        return 0
    return RANK_VALUE.get(cards[0][0], 0)


def _stable_seed(state):
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    value = 2166136261
    for ch in text:
        value ^= ord(ch)
        value = (value * 16777619) & 0xffffffff
    value ^= _num(state, "pot") * 97
    value ^= len(state.get("action_log", [])) * 193
    return value & 0x7fffffff


def _mix(state, pct):
    return (_stable_seed(state) % 100) < pct


def _lcg(value):
    return (1103515245 * value + 12345) & 0x7fffffff


def _num(state, key):
    try:
        return int(state.get(key, 0) or 0)
    except Exception:
        return 0


# ===== MyBot 3.0 Phase 3 v0 Safety Veto Wrapper =====
# Inlined from _safety_veto_v0.py

"""Phase 3 v0 Narrow Safety Veto for Hybrid MyBot 3.0.
Only two veto types: raise_fold_disaster + catastrophic_loss.
Uses only raw game_state dict — no dependency on baseline-specific features.
Telemetry: set MYBOT30_VETO_LOG=/path/to/file.jsonl to log veto events.
"""

import os as _os
import json as _json

_VETO_TELEMETRY = []


def _log_veto(entry):
    log_path = _os.environ.get("MYBOT30_VETO_LOG", "")
    if log_path:
        try:
            with open(log_path, "a", encoding="utf-8") as _f:
                _f.write(_json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass
    _VETO_TELEMETRY.append(entry)


def reset_telemetry():
    global _VETO_TELEMETRY
    _VETO_TELEMETRY = []


def get_telemetry():
    return list(_VETO_TELEMETRY)


def _gs(state, key, default=0):
    """Safe getter for game_state values."""
    v = state.get(key, default)
    if v is None:
        return default
    return v


def _num(state, key):
    return int(_gs(state, key, 0) or 0)


def _stack(state):
    return _num(state, "your_stack")


def _owed(state):
    return _num(state, "amount_owed")


def _pot(state):
    return max(1, _num(state, "pot"))


def _street(state):
    return _gs(state, "street", "preflop")


def _can_check(state):
    return bool(_gs(state, "can_check", False))


def _opponents(state):
    return max(1, _num(state, "opponents_at_table") - 1)


def _position(state):
    dealer = _num(state, "dealer_seat")
    your_seat = _num(state, "your_seat")
    n = _num(state, "opponents_at_table")
    if n <= 2:
        return 0
    rel = (your_seat - dealer) % n
    if rel == 0:
        return 0  # dealer
    if rel >= n - 2:
        return 2  # late
    if rel <= 1:
        return -2  # early
    return -1  # mid


def _facing_bet(state):
    return _owed(state) > 0


def _bet_pct_pot(state):
    owed = _owed(state)
    pot = _pot(state)
    if pot <= 0:
        return 0.0
    return min(1.0, owed / pot)


def _is_reraise_spot(state):
    """We already bet and now facing another raise."""
    n_raises = _num(state, "n_raises_this_street")
    your_bet = _num(state, "your_bet_this_street")
    owed = _owed(state)
    return owed > 0 and your_bet > 0 and n_raises >= 1


def _stack_risk(state, proposed_action):
    """What fraction of stack would we commit with this action."""
    if proposed_action.get("action") == "all_in":
        return 1.0
    amount = _num(proposed_action, "amount")
    stack = max(1, _stack(state))
    return min(1.0, amount / stack)


def _your_cards_str(state):
    cards = state.get("your_cards", [])
    if not cards:
        return ""
    try:
        return "".join(str(c) for c in cards)
    except Exception:
        try:
            return "".join(c.rank + c.suit for c in cards if hasattr(c, 'rank'))
        except Exception:
            return "unknown"


def _paired_board(state):
    community = state.get("community_cards", []) or []
    ranks = set()
    for c in community:
        try:
            ranks.add(str(c.rank) if hasattr(c, 'rank') else str(c)[0])
        except Exception:
            pass
    return len(ranks) < len(community) if community else False


def safety_veto_v0(game_state, baseline_action):
    """Narrow safety veto for MyBot 3.0 Phase 3 v0.

    Only two veto types:
    1. raise_fold_disaster: demote raise → call when re-raise risk is high
    2. catastrophic_loss: demote to fold/check when proportional loss risk is high

    Returns: (action, veto_triggered, veto_reason)
    """
    global _VETO_TELEMETRY
    action_type = baseline_action.get("action", "fold")

    # Only intercept raise / all_in / call — never modify fold/check
    if action_type in ("check", "fold"):
        return baseline_action, False, ""

    stack = _stack(game_state)
    owed = _owed(game_state)
    pot = _pot(game_state)
    street = _street(game_state)
    stack_risk = _stack_risk(game_state, baseline_action)
    reraise = _is_reraise_spot(game_state)
    bet_pct = _bet_pct_pot(game_state)
    can_check = _can_check(game_state)
    opponents = _opponents(game_state)
    paired = _paired_board(game_state)
    position = _position(game_state)

    # Telemetry context (common to all vetoes in this decision)
    _ctx = {
        "hand_id": _gs(game_state, "hand_id", ""),
        "hand_num": _gs(game_state, "hand_num", -1),
        "street": street,
        "pot": pot,
        "owed": owed,
        "stack": stack,
        "stack_risk": round(stack_risk, 2),
        "bet_pct_pot": round(bet_pct, 2),
        "reraise": reraise,
        "opponents": opponents,
        "paired_board": paired,
        "position": position,
        "can_check": can_check,
        "baseline_action": action_type,
        "baseline_amount": _gs(baseline_action, "amount", 0),
    }

    # ── Veto 1: raise_fold_disaster ──
    # Intercept raise/all_in when we face a likely re-raise that would force us off the hand
    if action_type in ("raise", "all_in"):
        disaster_score = 0.0

        # High bet relative to pot → more risk if re-raised
        if bet_pct > 0.35:
            disaster_score += 0.25
        if bet_pct > 0.60:
            disaster_score += 0.20

        # Reraise spot — we already bet and someone raised us
        if reraise:
            disaster_score += 0.35

        # Late street with already-significant pot → folding after raise costs more
        if street in ("turn", "river"):
            disaster_score += 0.15
        if street == "river":
            disaster_score += 0.10

        # High stack risk — committing large fraction
        if stack_risk > 0.30:
            disaster_score += 0.20
        if stack_risk > 0.50:
            disaster_score += 0.15

        # Multi-way increases re-raise probability
        if opponents >= 3:
            disaster_score += 0.10

        # OOP (out of position) is more dangerous for raises
        if position < 0:
            disaster_score += 0.10

        if disaster_score >= 0.70:
            # Demote raise to call only in extreme conditions
            if owed > 0 and owed <= pot * 0.8 and stack >= owed * 2:
                _log_veto({**_ctx, "veto": "raise_fold_disaster", "original": action_type, "fallback": "call", "score": round(disaster_score, 2), "street": street, "reraise": reraise, "stack_risk": round(stack_risk, 2)})
                return {"action": "call"}, True, f"raise_fold_disaster(score={disaster_score:.2f})"
            # Only fold as last resort when stack risk is enormous
            if stack_risk > 0.60 and street == "river":
                fb = "check" if can_check else "fold"
                _log_veto({**_ctx, "veto": "raise_fold_disaster", "original": action_type, "fallback": fb, "score": round(disaster_score, 2), "street": street, "reraise": reraise, "stack_risk": round(stack_risk, 2)})
                if can_check:
                    return {"action": "check"}, True, f"raise_fold_disaster(score={disaster_score:.2f}, fallback=check)"
                return {"action": "fold"}, True, f"raise_fold_disaster(score={disaster_score:.2f}, fallback=fold)"

    # ── Veto 2: catastrophic_loss ──
    # Intercept large calls or raises when proportional loss risk is extreme
    if action_type in ("call", "raise", "all_in"):
        cata_score = 0.0

        # High call cost relative to stack
        call_cost = owed if action_type == "call" else (_num(baseline_action, "amount") or owed)
        if stack > 0:
            call_pct = call_cost / stack
            if call_pct > 0.25:
                cata_score += 0.30
            if call_pct > 0.40:
                cata_score += 0.25

        # Big bet facing us (polarized / strong)
        if bet_pct > 0.50:
            cata_score += 0.20
        if bet_pct > 0.80:
            cata_score += 0.15

        # Reraise spot in late street — opponent is very strong
        if reraise and street in ("turn", "river"):
            cata_score += 0.25

        # Paired board + facing bet → hidden full house risk
        if paired and _facing_bet(game_state):
            cata_score += 0.10

        # Multi-way + bet → more likely someone has it
        if opponents >= 3 and _facing_bet(game_state):
            cata_score += 0.10

        # High stack risk with investment already in pot
        already_invested = _num(game_state, "your_bet_this_street") + _num(game_state, "your_bet_total")
        if already_invested > pot * 0.3 and _facing_bet(game_state):
            cata_score += 0.10

        if cata_score >= 0.70 and action_type in ("call", "raise"):
            # Only block calls/raises in extreme proportion scenarios
            if owed > 0 and street in ("turn", "river"):
                if can_check and owed == 0:
                    _log_veto({**_ctx, "veto": "catastrophic_loss", "original": action_type, "fallback": "check", "score": round(cata_score, 2), "street": street, "call_pct": round(call_cost/max(1,stack), 2)})
                    return {"action": "check"}, True, f"catastrophic_loss(score={cata_score:.2f}, fallback=check)"
                if stack > owed * 2:
                    _log_veto({**_ctx, "veto": "catastrophic_loss", "original": action_type, "fallback": "fold", "score": round(cata_score, 2), "street": street, "call_pct": round(call_cost/max(1,stack), 2)})
                    return {"action": "fold"}, True, f"catastrophic_loss(score={cata_score:.2f}, fallback=fold)"

        if cata_score >= 0.80 and action_type == "all_in":
            fb = "check" if can_check else "fold"
            _log_veto({**_ctx, "veto": "catastrophic_loss", "original": "all_in", "fallback": fb, "score": round(cata_score, 2), "street": street})
            # Block all-in unless we're very short stacked
            if stack > 15 * (_num(game_state, "big_blind") or 10):
                if can_check:
                    return {"action": "check"}, True, f"catastrophic_loss(score={cata_score:.2f}, all_in_blocked)"
                return {"action": "fold"}, True, f"catastrophic_loss(score={cata_score:.2f}, all_in_blocked)"

    return baseline_action, False, ""



def decide(game_state: dict) -> dict:
    """MyBot 3.0 Hybrid: baseline core + narrow safety veto."""
    try:
        action = _baseline_decide(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}

    # Apply narrow safety veto
    try:
        vetoed_action, triggered, reason = safety_veto_v0(game_state, action)
        return vetoed_action
    except Exception:
        # If veto crashes, return original baseline action
        return action
