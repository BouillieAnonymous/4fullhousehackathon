"""Fullhouse bot: Bot 7.5 — escalation cap 40 v1 (extends v4 frequency-band preflop with turn/river call cap)."""

import eval7

BOT_NAME = "Bot7_5_EscalationCap40V1"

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

# --- v4: position-aware preflop frequency bands ---
# Each entry [open%, call%, raise%, jam%] maps to pos_band 0/1/2 (EP/MP/LP).
# Frequencies are percentage chances that drive deterministic _mix decisions.
_PF_BAND = {
    "premium":  {0: [88, 90, 82, 56], 1: [91, 92, 86, 62], 2: [93, 94, 89, 66]},
    "strong":   {0: [63, 55, 52, 28], 1: [72, 64, 61, 36], 2: [80, 72, 68, 43]},
    "playable": {0: [18, 16, 10,  3], 1: [30, 26, 20,  8], 2: [42, 38, 28, 14]},
    "weak":     {0: [ 3,  2,  1,  0], 1: [ 6,  5,  2,  0], 2: [12, 11,  4,  0]},
}

# Risk-gate discounts applied to frequency bands per stack / pot-pressure tier.
# Higher discount = more cautious. Applied before the _mix check.
_RISK_DISCOUNT = {
    "call_pct":    0.12,   # call_pct_stack threshold for applying discount
    "call_severe": 0.20,   # severe call_pct_stack threshold
    "pot_mult":    1.15,   # owed exceeds pot * this -> extra discount
    "short_stack": 2200,   # stack below this -> discount for playable/weak
}


def decide(game_state: dict) -> dict:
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


# ---------------------------------------------------------------------------
# v4 preflop pipeline — deterministic frequency bands + risk gates
# ---------------------------------------------------------------------------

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
    pair_rank = _pair_rank_value(cards)
    pressure = _preflop_pressure(state)
    call_pct_stack = owed / max(1, stack)
    pos_band = _pos_band(position)
    band = _PF_BAND[group][pos_band]

    # --- risk gates: must-call when stack committed ---
    if stack <= owed:
        if pair_rank >= 12:
            return {"action": "all_in"}
        return _safe_passive(state)

    # --- risk gates: fold marginal hands into heavy pressure ---
    if owed > 0:
        discount = _risk_discount(group, call_pct_stack, owed, pot, stack, pressure)
        if group == "weak" and (call_pct_stack >= 0.12 or owed > pot * 0.65):
            return _safe_passive(state)
        if group == "playable" and call_pct_stack >= 0.18:
            return _safe_passive(state)
        if group == "strong" and call_pct_stack >= 0.30 and pressure >= 3:
            return _safe_passive(state)

    # --- unopened pot (or can check) ---
    if owed == 0 or state.get("can_check", False):
        return _pf_unopened(state, band, position, score, group, stack)

    # --- facing a bet ---
    return _pf_facing_bet(state, band, position, score, group, stack, pressure,
                          pair_rank, call_pct_stack, owed, pot)


def _pf_unopened(state, band, position, score, group, stack):
    """Unopened or can-check: open at frequency, else check/fold."""
    if _mix(state, band[0]):  # open frequency
        size = _pf_open_size(position, group, score)
        return _raise_or_check(state, _open_size(state, size))
    return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}


def _pf_facing_bet(state, band, position, score, group, stack, pressure,
                   pair_rank, call_pct_stack, owed, pot):
    """Facing a bet: decide fold/call/raise/jam using frequency bands + risk gates."""
    can_raise = _can_raise(state)
    r = _pf_rnd(state, 1)

    # Jam gate: only when pair_rank or very high score
    jam_ok = band[3] > 0 and (
        pair_rank >= 12 or score >= 88 or (group == "strong" and score >= 78)
    )

    # Raise gate: don't 3-bet light into large pressure
    raise_ok = band[2] > 0 and not (
        group in ("playable", "weak") and (pressure >= 2 or call_pct_stack >= 0.14)
    )

    # Try jam
    if jam_ok and r < band[3] and _jam_gate_ok(state, group, pair_rank, stack, owed, pot):
        if can_raise:
            return {"action": "all_in"}
        return {"action": "call"}

    # Try raise / 3-bet
    if raise_ok and r < band[3] + band[2]:
        if can_raise:
            target = _pf_raise_size(state, position, score, group, pressure)
            return _raise_or_all_in(state, target)
        return {"action": "call"}

    # Try call
    if r < band[3] + band[2] + band[1]:
        if _call_gate_ok(group, call_pct_stack, owed, pot, stack, pressure):
            return {"action": "call"}
        return _safe_passive(state)

    # Fold
    return _safe_passive(state)


# ---------------------------------------------------------------------------
# v4 helpers: frequency / risk-gate utilities
# ---------------------------------------------------------------------------

def _pos_band(position):
    if position <= 0.33:
        return 0
    if position <= 0.66:
        return 1
    return 2


def _risk_discount(group, call_pct, owed, pot, stack, pressure):
    """Return an effective frequency discount (percentage points) for risk."""
    d = 0
    if group == "weak":
        if call_pct >= 0.08:
            d += 8
        if owed > pot * 0.5:
            d += 5
    elif group == "playable":
        if call_pct >= 0.12:
            d += 6
        if owed > pot * 0.85:
            d += 4
    if stack < 1800 and group in ("playable", "weak"):
        d += 10
    if pressure >= 3 and group in ("playable", "weak"):
        d += 5
    return min(d, 30)  # cap discount


def _jam_gate_ok(state, group, pair_rank, stack, owed, pot):
    """Return True if a jam/all-in action passes risk gates."""
    # Never jam weak hands
    if group == "weak":
        return False
    # Don't overbet-jam into tiny pots with marginal hands
    if group == "playable" and pair_rank == 0 and (owed > pot * 1.2 or stack < 1500):
        return False
    # Don't jam deep stack > 50 BB into modest pot
    if stack > 5000 and owed < pot * 0.8 and group in ("playable", "strong"):
        return False
    return True


def _call_gate_ok(group, call_pct, owed, pot, stack, pressure):
    """Return True if calling passes stack/risk constraints."""
    if group == "weak" and call_pct >= 0.10:
        return False
    if group == "playable" and call_pct >= 0.16:
        return False
    if group == "strong" and call_pct >= 0.28:
        return False
    return True


def _pf_open_size(position, group, score):
    """Open raise size in big blinds (base 100 chips = 1 BB in standard config)."""
    base = 2.5 + position * 0.6
    if group == "premium":
        base += 0.2
    elif group == "strong":
        base += 0.1
    elif group == "playable":
        base -= 0.1
    if score >= 85:
        base += 0.3
    return max(2.0, min(base, 5.5))


def _pf_raise_size(state, position, score, group, pressure):
    """3-bet / raise size when facing a bet."""
    pot = max(1, _num(state, "pot"))
    current = _num(state, "current_bet")
    min_raise = _num(state, "min_raise_to")

    if group == "premium":
        mult = 3.2 if pressure >= 2 else 2.8
    elif group == "strong":
        mult = 2.8 if pressure >= 2 else 2.4
    else:
        mult = 2.4

    mult += position * 0.3
    return max(min_raise, int(current * mult))


def _pf_rnd(state, offset=0):
    """Deterministic 0-99 value per (state + offset), stable across runs."""
    return ((_stable_seed(state) ^ (offset * 7919 + 1)) * 1103515245 + 12345) % 100


# ===================================================================
# Postflop (v4 base + Bot 7.5 turn/river escalating-call cap at 40%)
# ===================================================================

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

        # Escalation cap: on turn/river, fold if calling would commit too much of pre-hand stack
        if street in ("turn", "river") and owed > 0:
            invested = _hand_investment(state)
            pre_hand = stack + invested
            if invested + owed > pre_hand * 0.40 and made_rank < 5:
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

        if value_grade >= 1 and opponents <= 2 and equity >= adjusted_required + 0.06:
            cap = 0.24 if street == "river" else 0.34
            if pressure <= cap:
                return {"action": "call"}

        if equity >= adjusted_required + 0.035:
            return {"action": "call"}

        if street in ("flop", "turn") and draw_score >= 2 and equity >= required - 0.025 and pressure <= 0.42:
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

    if value_grade >= 1 and opponents <= 2 and equity >= (0.46 if street == "river" else 0.50):
        fraction = 0.34 if street == "river" else 0.44 + 0.06 * wetness
        return _raise_or_check(state, _bet_size(state, fraction))

    if street in ("flop", "turn") and draw_score >= 2 and equity >= 0.36:
        if position > 0.45 or wetness <= 1:
            return _raise_or_check(state, _bet_size(state, 0.36 + 0.08 * draw_score))
        return {"action": "check"}

    if _good_bluff_spot(state, equity, wetness, opponents, position):
        return _raise_or_check(state, _bet_size(state, 0.32))

    return {"action": "check"}


# ===================================================================
# Shared helpers (hand eval, equity, board, actions — unchanged from v3/v4)
# ===================================================================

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


# ===================================================================
# Bot 7.5: hand-investment tracker for escalating-call cap
# ===================================================================

def _hand_investment(state):
    """Sum our chips put into the pot this hand by walking the action_log.
    Reconstructs per-street bet totals by simulating the betting-round state.
    """
    seat = _num(state, "seat_to_act")
    total = 0
    my_bet = 0

    active = set()
    for p in state.get("players", []):
        if not p.get("is_folded", False):
            active.add(int(p.get("seat", -1)))

    to_act = set(active)
    is_blind = True

    for action in state.get("action_log", []):
        act_seat = int(action.get("seat", -1))
        act = action.get("action", "")
        amt = int(action.get("amount", 0) or 0)

        if is_blind:
            if act_seat == seat:
                total += amt
                my_bet += amt
            if act == "big_blind":
                is_blind = False
            continue

        if not to_act:
            my_bet = 0
            to_act = set(active)

        to_act.discard(act_seat)

        if act == "raise":
            to_act = {s for s in active if s != act_seat}
        elif act == "all_in":
            to_act = {s for s in active if s != act_seat}
        elif act == "fold":
            active.discard(act_seat)
            to_act.discard(act_seat)

        if act_seat == seat:
            if act in ("call",):
                total += amt
                my_bet += amt
            elif act in ("raise", "all_in"):
                increment = amt - my_bet
                total += increment
                my_bet = amt

    return total
