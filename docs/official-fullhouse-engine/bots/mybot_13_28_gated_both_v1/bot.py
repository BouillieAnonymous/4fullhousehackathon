"""Fullhouse bot: stable rule-based + equity-based baseline."""

import eval7

BOT_NAME = "GatedBothV1_13_28"

# v11: Preflop range templates for range-aware equity (adapted from rank12 approach)
_RANGE_DEFS = {
    "WIDE":    "22+, A2+, K5s+, K8o+, Q8s+, Q9o+, J8s+, J9o+, T8s+, T9o, 97s+, 86s+, 75s+, 64s+, 53s+, 43s",
    "OPEN":    "22+, A2s+, K9s+, Q9s+, J9s+, T9s, 98s, 87s, 76s, 65s, 54s, A9o+, KTo+, QTo+, JTo",
    "OPEN_E":  "66+, ATs+, KQs, AQo+",
    "OPEN_M":  "44+, A7s+, KTs+, QTs+, JTs, T9s, ATo+, KQo",
    "OPEN_L":  "22+, A2s+, K7s+, Q8s+, J8s+, T8s+, 97s+, A8o+, KTo+, QTo+, JTo",
    "THREEBET": "JJ+, AQs+, AKo, A5s, A4s, KQs",
    "NUTTED":  "JJ+, AKs, AKo",
}
_RANGES = {}
for _k, _v in _RANGE_DEFS.items():
    try: _RANGES[_k] = eval7.HandRange(_v)
    except Exception: _RANGES[_k] = None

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

    opp = _opponent_profile(state)
    raiser = _raiser_seat(state)
    raiser_agg = (raiser is not None and raiser in opp
                  and opp[raiser]["confidence"] > 0.3 and opp[raiser]["pfr"] > 0.25)

    # v17: Big stack pressure — if we're the chip leader, lean on short stacks
    our_stack = stack
    others = [int(p.get("stack", 10000) or 10000) for p in state.get("players", [])
              if int(p.get("seat", -1)) != _num(state, "seat_to_act")]
    avg_other = sum(others) / max(1, len(others)) if others else 10000
    big_stack = our_stack > avg_other * 1.5 and our_stack > 15000

    # v7: Dynamic field adaptation — scale aggression to table composition
    live_seats = [int(p.get("seat", -1)) for p in state.get("players", [])
                  if int(p.get("seat", -1)) != _num(state, "seat_to_act")
                  and not p.get("is_folded", False)]
    table_vpip = [opp[s]["vpip"] for s in live_seats if s in opp and opp[s]["confidence"] > 0.2]
    table_pfr = [opp[s]["pfr"] for s in live_seats if s in opp and opp[s]["confidence"] > 0.2]
    table_tight = len(table_vpip) >= 2 and sum(table_vpip) / len(table_vpip) < 0.18
    table_agg = len(table_pfr) >= 2 and sum(table_pfr) / len(table_pfr) > 0.25

    # Adjust position thresholds based on table composition
    if table_tight:
        position += 0.12  # Play looser vs tight table
    elif table_agg:
        position -= 0.05  # Tighten up vs aggressive table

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
        if owed <= pot * (0.66 + position * 0.28 + (0.12 if raiser_agg else 0)) or call_pressure <= (0.13 if raiser_agg else 0.10):
            if pressure == 0 and position > 0.55 and score >= 78:
                return _raise_or_call(state, _num(state, "min_raise_to") * 2)
            return {"action": "call"}
        return _safe_passive(state)

    if group == "playable":
        if owed == 0:
            if position > 0.55 and score >= 56:
                return _raise_or_check(state, _open_size(state, 2.6 + position))
            return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}
        cheap = owed <= pot * (0.42 + position * 0.28 + (0.12 if raiser_agg else 0)) or call_pressure <= (0.12 if raiser_agg else 0.09)
        if cheap and (position > 0.30 or _is_pair(cards)):
            return {"action": "call"}
        return _safe_passive(state)

    if owed == 0:
        # Check if remaining opponents are tight (low VPIP) → steal wider
        live_seats = [int(p.get("seat", -1)) for p in state.get("players", [])
                      if int(p.get("seat", -1)) != _num(state, "seat_to_act")
                      and not p.get("is_folded", False)]
        opp_vpips = [opp[s]["vpip"] for s in live_seats if s in opp and opp[s]["confidence"] > 0.2]
        avg_vpip = sum(opp_vpips) / max(1, len(opp_vpips))
        tight_table = len(opp_vpips) >= 2 and avg_vpip < 0.25

        # v26: Fold-to-raise aware stealing
        opp_f2r = [opp[s]["f2r"] for s in live_seats if s in opp and opp[s]["confidence"] > 0.2]
        high_f2r = len(opp_f2r) >= 2 and sum(opp_f2r) / len(opp_f2r) > 0.60

        steal_pos = (0.48 if big_stack else 0.55) if tight_table else (0.58 if big_stack else 0.65)
        steal_score = (30 if big_stack else 35) if tight_table else (35 if big_stack else 40)
        steal_freq = (55 if big_stack else 48) if tight_table else (48 if big_stack else 40)
        if high_f2r:
            steal_pos -= 0.06
            steal_score -= 5
            steal_freq += 10
        if position > steal_pos and score >= steal_score and _mix(state, steal_freq):
            return _raise_or_check(state, _open_size(state, 2.4))
        return {"action": "check"} if state.get("can_check", False) else {"action": "fold"}

    if owed <= pot * 0.22 and position > 0.65 and score >= 38:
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
    equity = _estimate_range_equity(state, opponents)
    made_rank = _made_rank(cards, board)
    private_pair = _has_private_pair(cards, board)
    draw_score = _draw_score(cards, board)
    value_grade = _value_grade(cards, board, made_rank)
    fragile_made = _fragile_made_hand(board, made_rank)
    street = state.get("street", "flop")

    # v29: Field-gated big-stack features
    others_stacks = [int(p.get("stack", 10000) or 10000) for p in state.get("players", [])
                     if int(p.get("seat", -1)) != _num(state, "seat_to_act")]
    avg_other = sum(others_stacks) / max(1, len(others_stacks)) if others_stacks else 10000
    big_stack = stack > avg_other * 1.5 and stack > 15000
    opp = _opponent_profile(state)
    table_has_agg = False
    for p in state.get("players", []):
        s = int(p.get("seat", -1))
        if s != _num(state, "seat_to_act") and s in opp and opp[s]["confidence"] > 0.3:
            if opp[s]["pfr"] > 0.25:
                table_has_agg = True
                break
    pot_control = big_stack and table_has_agg       # v29: protect lead vs agg
    scoop_mode = big_stack and not table_has_agg     # v29: push vs passive

    if owed > 0:
        required = owed / max(1, pot + owed)
        pressure = owed / max(1, pot)
        aggression_tax = 0.04 * max(0, opponents - 1) + 0.035 * wetness
        if street == "turn":
            aggression_tax += 0.02
        if street == "river":
            aggression_tax += 0.06
        adjusted_required = required + aggression_tax

        # v25: Field-gated raise-range discount + anti-maniac
        # Only activate when opponent pool matches — pure logic thresholds
        opp = _opponent_profile(state)
        raiser = _raiser_seat(state)
        table_has_agg = False
        for p in state.get("players", []):
            s = int(p.get("seat", -1))
            if s != _num(state, "seat_to_act") and s in opp and opp[s]["confidence"] > 0.3:
                if opp[s]["pfr"] > 0.25:
                    table_has_agg = True
                    break
        if raiser is not None and raiser in opp and opp[raiser]["confidence"] > 0.3 and table_has_agg:
            raiser_pfr = opp[raiser]["pfr"]
            if raiser_pfr > 0.40 and street in ("flop", "turn") and pressure < 0.55 and opponents <= 2:
                adjusted_required -= 0.03
            elif raiser_pfr > 0.25 and street in ("flop", "turn") and pressure < 0.50 and opponents <= 2:
                adjusted_required -= 0.02

        if street == "flop" and _street_raise_count(state) >= 1:
            if made_rank < 4 and equity < 0.70:
                if owed <= pot * 0.25 and equity >= required:
                    return {"action": "call"}
                return {"action": "fold"}

        if stack <= owed:
            if equity >= adjusted_required + 0.10 or made_rank >= 4:
                return {"action": "call"}
            return {"action": "fold"}

        thin_showdown = made_rank <= 1 and not private_pair and draw_score == 0
        if fragile_made and pressure >= 0.20 and (opponents >= 3 or wetness >= 2 or street in ("turn", "river")):
            return {"action": "fold"}
        if thin_showdown and pressure >= 0.42:
            return {"action": "fold"}
        if thin_showdown and street in ("turn", "river") and pressure >= 0.26:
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

        river_raise_ok = True
        if street == "river":
            our_river_raises = _street_raise_count(state)
            if our_river_raises >= 2:
                river_raise_ok = False
            elif our_river_raises >= 1 and not _is_effective_nuts(cards, board, made_rank):
                river_raise_ok = False
            if _hero_board_two_pair(cards, board, made_rank):
                river_raise_ok = False

        if river_raise_ok and (made_rank >= 5 or (made_rank >= 3 and equity >= 0.78)) and pressure < 0.9:
            frac = 0.90 + 0.09 * wetness
            if made_rank >= 6:
                frac = 1.30  # Full house+ overbet raise
            return _raise_or_call(state, _bet_size(state, frac))

        if river_raise_ok and (made_rank >= 3 or value_grade >= 2 or (made_rank == 2 and not _straight_risk(board))) and equity >= adjusted_required + 0.12 and pressure < 0.58 and not pot_control:
            return _raise_or_call(state, _bet_size(state, 0.70 + 0.08 * wetness))

        if value_grade >= 1 and opponents <= 2 and wetness <= 1 and equity >= adjusted_required + 0.07:
            cap = 0.22 if street == "river" else 0.30
            if pressure <= cap:
                return {"action": "call"}

        # v25: Field-gated call more — only vs moderate opponents
        # Gate: table has non-maniac, non-nit opponents who bet moderately
        table_moderate = False
        for p in state.get("players", []):
            s = int(p.get("seat", -1))
            if s != _num(state, "seat_to_act") and s in opp and opp[s]["confidence"] > 0.3:
                if 0.15 < opp[s]["vpip"] < 0.50:
                    table_moderate = True
                    break
        if table_moderate and equity >= adjusted_required - 0.010 and pressure < 0.30 and opponents <= 2 and street in ("flop", "turn"):
            if equity >= 0.30:
                return {"action": "call"}

        if equity >= adjusted_required + 0.035:
            return {"action": "call"}

        if street in ("flop", "turn") and draw_score >= 2 and equity >= required - 0.010 and pressure <= 0.32:
            if opponents <= 2 or (street == "flop" and position > 0.55):
                return {"action": "call"}
            return {"action": "fold"}

        if street == "turn" and draw_score >= 2 and (pressure >= 0.28 or opponents >= 3):
            if made_rank < 2 and equity < adjusted_required + 0.08:
                return {"action": "fold"}

        if street == "river" and draw_score > 0 and made_rank < 2 and pressure > 0:
            return {"action": "fold"}

        if street == "flop" and draw_score >= 3 and equity >= required and pressure <= 0.26 and opponents <= 2:
            return {"action": "call"}

        if street == "river" and made_rank >= 2 and pressure <= 0.23:
            return {"action": "call"}

        return {"action": "fold"}

    if not state.get("can_check", False):
        return {"action": "fold"}

    if stack <= 0:
        return {"action": "check"}

    river_bet_ok = True
    if street == "river":
        our_river_raises = _street_raise_count(state)
        if our_river_raises >= 1 and not _is_effective_nuts(cards, board, made_rank):
            river_bet_ok = False
        if _hero_board_two_pair(cards, board, made_rank):
            river_bet_ok = False

    if river_bet_ok and (made_rank >= 5 or equity >= 0.80):
        # v17: SPR-aware geometric sizing for scoop
        spr = stack / max(1, pot)
        frac = 0.75 + 0.08 * wetness
        if made_rank >= 6 or (equity >= 0.88 and spr < 3.0):
            allin_spr = 3.0 if scoop_mode else 1.5  # v29: push vs passive
            if spr < allin_spr:
                return {"action": "all_in"}
            frac = max(0.90, spr * 0.45)
        return _raise_or_check(state, _bet_size(state, frac))

    if river_bet_ok and (made_rank >= 3 or value_grade >= 2 or equity >= 0.70):
        if pot_control:
            return {"action": "check"}  # v29: protect lead
        if opponents <= 2 or (wetness >= 2 and made_rank >= 4):
            return _raise_or_check(state, _bet_size(state, 0.80 + 0.09 * wetness))
        return {"action": "check"}

    if value_grade >= 1 and opponents <= 2 and wetness <= 1 and equity >= (0.45 if street == "river" else 0.50):
        if pot_control:
            return {"action": "check"}  # v29: protect lead
        fraction = 0.35 if street == "river" else 0.46 + 0.04 * wetness
        return _raise_or_check(state, _bet_size(state, fraction))

    if street in ("flop", "turn") and draw_score >= 2 and equity >= 0.36:
        if position > 0.45 or wetness <= 1:
            return _raise_or_check(state, _bet_size(state, 0.36 + 0.08 * draw_score))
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


def _villain_range_key(state, villain_seat):
    """Determine range bucket from match_action_log VPIP — not per-hand actions.
    Stable data-driven approach avoids small-sample action inference noise.
    Returns key into _RANGES, or None for random."""
    opp = _opponent_profile(state)
    if villain_seat not in opp:
        return None
    p = opp[villain_seat]
    if p["confidence"] < 0.3:
        return None
    vpip = p["vpip"]
    if vpip < 0.12:   return "NUTTED"
    if vpip < 0.20:   return "THREEBET"
    if vpip < 0.32:   return "OPEN"
    if vpip < 0.50:   return "WIDE"
    return None


def _board_connects(card1, card2, board_strs):
    """Pure combinatorial check: does hole hand connect with board?
    No opponent data — just math. True if pair/draw/overcards/pocket."""
    if len(board_strs) < 3:
        return True  # Preflop, no filter
    r1, s1 = card1[0], card1[1]
    r2, s2 = card2[0], card2[1]
    v1, v2 = RANK_VALUE.get(r1, 0), RANK_VALUE.get(r2, 0)
    board_ranks = {c[0] for c in board_strs}
    board_suits = {}
    for c in board_strs:
        board_suits[c[1]] = board_suits.get(c[1], 0) + 1

    # 1. Pair: any hole card matches a board rank
    if r1 in board_ranks or r2 in board_ranks:
        return True
    # 2. Pocket pair always has showdown value
    if r1 == r2:
        return True
    # 3. Overcards: both hole cards higher than board high
    board_high_v = max(RANK_VALUE.get(r, 0) for r in board_ranks)
    if v1 > board_high_v and v2 > board_high_v:
        return True
    # 4. Flush draw: board 2+ of a suit AND hero has that suit
    for suit, count in board_suits.items():
        if count >= 2 and (s1 == suit or s2 == suit):
            return True
    # 5. Straight draw: combined 7 cards, any 5-card window has 4+
    all_vals = {v1, v2} | {RANK_VALUE.get(r, 0) for r in board_ranks}
    if 14 in all_vals:
        all_vals.add(1)
    for start in range(1, 11):
        window = set(range(start, start + 5))
        if len(all_vals & window) >= 4:
            return True
    # 6. Gutshot/backdoor minimum: one overcard + board not paired-heavy
    if (v1 > board_high_v or v2 > board_high_v) and len(board_ranks) >= 3:
        return True
    return False


def _estimate_range_equity(state, opponents):
    """Range-aware equity: sample opponent hands from preflop ranges."""
    if opponents == 0:
        return 1.0
    cards = state.get("your_cards", [])
    board = state.get("community_cards", [])
    if len(cards) != 2:
        return _estimate_equity(state, opponents)

    hero = [eval7.Card(c) for c in cards]
    board_cards = [eval7.Card(c) for c in board]
    missing_board = 5 - len(board_cards)

    known = set(cards + board)
    deck = [eval7.Card(s) for s in FULL_DECK_STRS if s not in known]

    # Get ranges for active opponents
    live_seats = []
    for p in state.get("players", []):
        s = int(p.get("seat", -1))
        if s == _num(state, "seat_to_act"):
            continue
        if not p.get("is_folded", False) and p.get("state", "active") != "folded":
            live_seats.append(s)

    if not live_seats:
        return 1.0

    ranges = []
    for s in live_seats[:opponents]:
        rk = _villain_range_key(state, s)
        if rk and rk in _RANGES and _RANGES[rk] is not None:
            ranges.append(_RANGES[rk])
        else:
            ranges.append(None)  # fallback to random

    # Fast path: heads-up with range
    if len(ranges) == 1 and ranges[0] is not None:
        try:
            eq = eval7.py_hand_vs_range_monte_carlo(hero, ranges[0], board_cards, 60)
            return eq
        except Exception:
            return _estimate_equity(state, opponents)

    # Multi-way: sample from ranges
    seed = _stable_seed(state)
    samples = 48 if opponents >= 3 else 60
    score = 0.0
    used = 0

    for _ in range(samples):
        available = list(deck)
        local_seed = (seed + _ * 7919) & 0x7fffffff
        opp_hands = []

        for rng in ranges:
            if rng is not None:
                try:
                    local_seed = _lcg(local_seed)
                    combo_list = rng.hands if hasattr(rng, 'hands') else []
                    if combo_list:
                        idx = local_seed % len(combo_list)
                        cards_tuple, _ = combo_list[idx]
                        c1_str = str(cards_tuple[0])
                        c2_str = str(cards_tuple[1])
                        # v18: Postflop board filter — skip air that missed board
                        if missing_board < 2 and not _board_connects(c1_str, c2_str, board):
                            continue  # Pure air, resample
                        c1 = eval7.Card(c1_str)
                        c2 = eval7.Card(c2_str)
                        if c1 in available and c2 in available:
                            available.remove(c1)
                            available.remove(c2)
                            opp_hands.append([c1, c2])
                        else:
                            opp_hands = None
                            break
                    else:
                        opp_hands = None
                        break
                except Exception:
                    opp_hands = None
                    break
            else:
                # Random: pick 2 cards, postflop filter air
                try:
                    for _retry in range(5):
                        temp_avail = list(available)
                        local_seed = _lcg(local_seed)
                        c1_idx = local_seed % len(temp_avail)
                        c1_r = temp_avail.pop(c1_idx)
                        local_seed = _lcg(local_seed)
                        c2_idx = local_seed % len(temp_avail)
                        c2_r = temp_avail.pop(c2_idx)
                        c1s, c2s = str(c1_r), str(c2_r)
                        if missing_board >= 2 or _board_connects(c1s, c2s, board):
                            available = temp_avail
                            opp_hands.append([c1_r, c2_r])
                            break
                    else:
                        # 5 retries failed, accept any
                        h = []
                        for __ in range(2):
                            local_seed = _lcg(local_seed)
                            h.append(available.pop(local_seed % len(available)))
                    opp_hands.append(h)
                except Exception:
                    opp_hands = None
                    break

        if opp_hands is None or len(opp_hands) != len(ranges):
            continue

        sim_board = list(board_cards)
        for __ in range(missing_board):
            local_seed = _lcg(local_seed)
            sim_board.append(available.pop(local_seed % len(available)))

        try:
            hero_score = eval7.evaluate(hero + sim_board)
            opp_scores = [eval7.evaluate(h + sim_board) for h in opp_hands]
            best = max(opp_scores)
            if hero_score > best:
                score += 1.0
            elif hero_score == best:
                ties = 1 + sum(1 for s in opp_scores if s == hero_score)
                score += 1.0 / ties
            used += 1
        except Exception:
            continue

    if used < 8:
        return _estimate_equity(state, opponents)

    return score / used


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


def _street_raise_count(state):
    """Estimate how many times we have raised on the current street."""
    street_bet = _num(state, "your_bet_this_street")
    min_raise = _num(state, "min_raise_to")
    if street_bet <= 0 or min_raise <= 0:
        return 0
    return min(street_bet // max(1, min_raise), 10)


def _total_our_raises(state):
    """Count total raise/all_in actions by our seat in the action_log."""
    our_seat = _num(state, "seat_to_act")
    return sum(1 for a in state.get("action_log", [])
               if a.get("seat") == our_seat and a.get("action") in ("raise", "all_in"))


def _dominant_suit(board):
    """Return the suit with the most cards on the board, or None."""
    if len(board) < 3:
        return None
    suits = {}
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
    dominant = max(suits, key=suits.get)
    return dominant if suits[dominant] >= 3 else None


def _is_effective_nuts(cards, board, made_rank):
    """Hands strong enough to continue re-raising on the river when reraised."""
    if made_rank >= 7:
        return True
    if made_rank == 6:
        if _has_private_pair(cards, board) and _overpair(cards, board):
            return True
        board_ranks = [c[0] for c in board]
        board_paired = [r for r in set(board_ranks) if board_ranks.count(r) >= 2]
        if board_paired:
            top_board_pair = max(RANK_VALUE.get(r, 0) for r in board_paired)
            hero_vals = {RANK_VALUE.get(c[0], 0) for c in cards}
            if any(v > top_board_pair for v in hero_vals):
                return True
        return False
    if made_rank == 5:
        flush_suit = _dominant_suit(board)
        if flush_suit:
            hero_has_ace = any(c[0] == "A" and c[1] == flush_suit for c in cards)
            if hero_has_ace:
                return True
        return False
    return False


def _hero_board_two_pair(cards, board, made_rank):
    """True if our two-pair is entirely from the board (anyone has it)."""
    if made_rank != 2 or len(board) < 4:
        return False
    board_ranks = [c[0] for c in board]
    paired_ranks = [r for r in set(board_ranks) if board_ranks.count(r) >= 2]
    if len(paired_ranks) < 2:
        return False
    hero_ranks = {c[0] for c in cards}
    if not hero_ranks.intersection(set(paired_ranks)):
        return True
    return False


def _opponent_profile(state):
    """Extract per-seat VPIP/PFR/aggression/fold_to_raise from match_action_log.
    Returns dict: seat -> {vpip, pfr, agg, f2r, confidence, samples}"""
    log = state.get("match_action_log", [])
    if not log:
        return {}
    stats = {}
    for entry in log:
        seat = entry.get("seat")
        if seat is None:
            continue
        s = stats.setdefault(seat, {"vpip_o": 0, "vpip_a": 0, "pfr_o": 0, "pfr_a": 0,
                                     "agg_o": 0, "agg_a": 0, "f2r_o": 0, "f2r_a": 0})
        action = entry.get("action", "")
        street = entry.get("street", "preflop")
        if street == "preflop":
            if action not in ("small_blind", "big_blind"):
                s["vpip_o"] += 1
                if action in ("call", "raise", "all_in"):
                    s["vpip_a"] += 1
                if action in ("raise", "all_in"):
                    s["pfr_o"] += 1
                    s["pfr_a"] += 1
        else:
            if action in ("bet", "raise", "all_in"):
                s["agg_o"] += 1
                s["agg_a"] += 1
            elif action in ("check", "call", "fold"):
                s["agg_o"] += 1

    # Second pass: fold-to-raise per hand
    # For each hand, detect if opponent folded after someone raised
    prev_hand = None
    hand_raised = False
    for entry in log:
        hand_num = entry.get("hand_num", 0)
        if hand_num != prev_hand:
            hand_raised = False
            prev_hand = hand_num
        seat = entry.get("seat")
        action = entry.get("action", "")
        if action in ("raise", "all_in"):
            hand_raised = True
        if seat is not None and seat in stats:
            if action == "fold" and hand_raised:
                stats[seat]["f2r_o"] += 1
                stats[seat]["f2r_a"] += 1
            elif action in ("call", "raise", "all_in") and hand_raised:
                stats[seat]["f2r_o"] += 1

    result = {}
    for seat, s in stats.items():
        vpip = s["vpip_a"] / max(1, s["vpip_o"])
        pfr = s["pfr_a"] / max(1, s["pfr_o"])
        agg = s["agg_a"] / max(1, s["agg_o"])
        f2r = s["f2r_a"] / max(1, s["f2r_o"])
        conf = min(1.0, max(s["vpip_o"], s["f2r_o"]) / 15.0)
        result[seat] = {"vpip": vpip, "pfr": pfr, "agg": agg, "f2r": f2r,
                        "confidence": conf, "samples": s["vpip_o"]}
    return result


def _raiser_seat(state):
    """Return the seat of the last player who raised, or None."""
    for action in reversed(state.get("action_log", [])):
        if action.get("action") in ("raise", "all_in"):
            return action.get("seat")
    return None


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
    our_raises = _total_our_raises(state)
    if state.get("street") == "turn" and our_raises >= 3:
        return False
    if _street_raise_count(state) >= 1:
        return False
    opp = _opponent_profile(state)
    live_seats = [int(p.get("seat", -1)) for p in state.get("players", [])
                  if int(p.get("seat", -1)) != _num(state, "seat_to_act")
                  and not p.get("is_folded", False)]
    # v26: Fold-to-raise aware bluffing
    for s in live_seats:
        if s in opp and opp[s]["confidence"] > 0.3:
            if opp[s]["vpip"] > 0.40:
                return False  # calling station
            if opp[s]["f2r"] > 0.65:
                return _mix(state, 30)  # high fold-to-raise: bluff more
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
