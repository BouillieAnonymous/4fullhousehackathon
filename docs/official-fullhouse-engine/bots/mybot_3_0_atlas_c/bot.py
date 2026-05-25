"""Fullhouse bot: stable rule-based + equity-based baseline."""

import eval7

BOT_NAME = "ATLAS_C_V1"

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
# ===== Strategy Atlas Guard v1 =====
import os as _os, json as _json

_ATLAS_DIR = _os.environ.get("BOT_DATA_DIR", _os.path.join(_os.path.dirname(__file__), "data"))
with open(_os.path.join(_ATLAS_DIR, "strategy_atlas.json"), encoding="utf-8") as _f:
    _ATLAS = _json.load(_f)
_NON_ALLOW = [r for r in _ATLAS["rules"] if r["decision"] != "allow"]
_ATLAS_TELEMETRY = []
_ATLAS_TELEMETRY_FILE = _os.environ.get("ATLAS_TELEMETRY_LOG", "")

def _wbp_bucket(would_be_pct):
    if would_be_pct < 0.10: return 0
    if would_be_pct < 0.20: return 1
    if would_be_pct < 0.30: return 2
    if would_be_pct < 0.50: return 3
    return 4

def _atlas_guard(state, action):
    action_type = action.get("action", "fold")
    if action_type not in ("raise", "all_in"):
        return action

    street = state.get("street", "preflop")
    stack = state.get("your_stack", 10000)
    cur_bet = state.get("current_bet", 0)
    amount = action.get("amount", 0) or 0

    # Fix 3: better wbp — parse action_log for hero contributions
    total_invested = 0
    action_log = state.get("action_log", []) or []
    for entry in action_log:
        if isinstance(entry, dict) and entry.get("player") == "hero":
            amt = entry.get("amount", 0) or 0
            act = entry.get("action", "")
            if act in ("call", "raise", "bet", "all_in", "post", "small_blind", "big_blind"):
                total_invested += amt
    if total_invested == 0:
        total_invested = max(0, 10000 - stack - cur_bet)

    inc = max(0, amount - cur_bet) if action_type == "raise" else (stack if action_type == "all_in" else 0)
    wbp = (total_invested + inc) / max(1, total_invested + inc + stack)
    wb = _wbp_bucket(wbp)
    opp_count = max(1, state.get("opponents_at_table", 6) - 1)
    opp = "multi" if opp_count >= 3 else ("hu" if opp_count <= 1 else "3way")

    # Phase 5.7: detect aggressive environment
    opp_raises = 0; opp_all_ins = 0
    for entry in action_log:
        if isinstance(entry, dict) and entry.get("player") != "hero":
            act = entry.get("action", "")
            if act == "raise": opp_raises += 1
            if act == "all_in": opp_all_ins += 1
    table_is_aggressive = (opp_raises >= 2 or opp_all_ins >= 1)

    for rule in _NON_ALLOW:
        if (rule["street"] == street and rule["action"] == action_type and
            rule["wbp_bucket"] == wb and rule["opp"] == opp):
            # Phase 5.7: turn rule exempt in aggressive environments
            if "turn" in rule.get("key", "") and table_is_aggressive:
                continue
            decision = rule["decision"]
            # Fix 4: telemetry
            _ATLAS_TELEMETRY.append({
                "hand_id": state.get("hand_id", ""),
                "street": street, "action_type": action_type, "amount": amount,
                "wbp": round(wbp, 3), "wbp_bucket": wb, "rule_key": rule["key"],
                "original": action_type, "decision": decision,
                "total_invested": total_invested, "inc": inc, "stack": stack,
            })
            if _ATLAS_TELEMETRY_FILE:
                try:
                    with open(_ATLAS_TELEMETRY_FILE, "a", encoding="utf-8") as _tf:
                        _tf.write(_json.dumps(_ATLAS_TELEMETRY[-1], ensure_ascii=False, default=str) + "\n")
                except Exception:
                    pass
            if decision == "block":
                if state.get("amount_owed", 0) > 0:
                    return {"action": "call"}
                if state.get("can_check", False):
                    return {"action": "check"}
                return {"action": "fold"}
            elif decision == "downgrade_to_call":
                if state.get("amount_owed", 0) > 0:
                    return {"action": "call"}
                return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}
            elif decision == "cap_raise":
                # Fix 2: use local vars cur_bet, total_invested
                capped = cur_bet + max(0, int(total_invested * 0.4))
                min_r = state.get("min_raise_to", capped)
                if capped >= min_r:
                    return {"action": "raise", "amount": capped}
                return {"action": "call"}
    return action

def decide(game_state: dict) -> dict:
    try:
        action = _baseline_decide(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}
    try:
        action = _atlas_guard(game_state, action)
    except Exception:
        pass
    return action
