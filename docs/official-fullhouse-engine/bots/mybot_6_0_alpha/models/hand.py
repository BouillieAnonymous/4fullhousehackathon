"""Hand evaluation: made hand rank, draw potential, value grade, board texture.

Ported from anti_balanced_v1 (#1 at +155k) with exact thresholds.
"""

import eval7

RANK_VALUE = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8,
    "9": 9, "T": 10, "J": 11, "Q": 12, "K": 13, "A": 14,
}

HANDTYPE_VALUE = {
    "High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3,
    "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7,
    "Straight Flush": 8,
}


def made_rank(cards, board):
    """0-8 scale: High Card -> Straight Flush."""
    try:
        all_c = [eval7.Card(c) for c in cards + board]
        ht = str(eval7.handtype(eval7.evaluate(all_c)))
        return HANDTYPE_VALUE.get(ht, 0)
    except Exception:
        return 0


def draw_score(cards, board):
    """0-5 scale: flush draw (+2) + straight draw (+2) + overcards (+1)."""
    all_cards = cards + board
    suits = {}
    for c in all_cards:
        suits[c[1]] = suits.get(c[1], 0) + 1
    flush_draw = max(suits.values()) >= 4 if suits else False

    straight_draw = _has_straight_draw(all_cards)
    overcards = _count_overcards(cards, board)

    score = 0
    if flush_draw:
        score += 2
    if straight_draw:
        score += 2
    if overcards >= 2 and len(board) <= 3:
        score += 1
    return score


def value_grade(cards, board, made):
    """0-4: how strong is our made hand for value betting?"""
    if not board:
        return 0
    if made >= 4:
        return 4
    if made >= 3:
        return 3
    if made == 2:
        return 2
    if made == 1:
        if _is_overpair(cards, board):
            return 2
        if _is_top_pair_good_kicker(cards, board):
            return 1
    return 0


def board_wetness(board):
    """0-3: dry -> very wet."""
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
    for i in range(len(unique)):
        for j in range(i + 1, len(unique)):
            if 0 < unique[j] - unique[i] <= 4:
                wet += 1
                break
        else:
            continue
        break
    if len(unique) < len(ranks):
        wet -= 1  # paired board reduces wetness
    return max(0, min(3, wet))


def board_is_paired(board):
    ranks = [c[0] for c in board]
    return len(set(ranks)) < len(ranks)


def has_straight_risk(board):
    values = {RANK_VALUE.get(c[0], 0) for c in board}
    if 14 in values:
        values.add(1)  # Ace can be low
    for start in range(1, 11):
        if len(values & set(range(start, start + 5))) >= 3:
            return True
    return False


def is_monotone_board(board):
    if len(board) < 3:
        return False
    suits = {}
    for c in board:
        suits[c[1]] = suits.get(c[1], 0) + 1
    return max(suits.values()) >= 3


def is_fragile_made(made, board):
    """Weak made hand vulnerable to board texture."""
    if made > 2 or not board:
        return False
    if made <= 1:
        return True
    return board_is_paired(board) or has_straight_risk(board) or is_monotone_board(board)


def is_thin_showdown(made, draw, has_private_pair):
    """Marginal hand with no improvement potential."""
    return made <= 1 and not has_private_pair and draw == 0


def is_underpair_to_board(cards, board):
    """Pocket pair below all board cards."""
    if len(cards) != 2 or cards[0][0] != cards[1][0] or not board:
        return False
    pv = RANK_VALUE.get(cards[0][0], 0)
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return board_high > pv


def has_private_pair(cards, board):
    if len(cards) != 2:
        return False
    if cards[0][0] == cards[1][0]:
        return True
    board_ranks = {c[0] for c in board}
    return cards[0][0] in board_ranks or cards[1][0] in board_ranks


def position_score(state):
    """Continuous 0-1 position score (0=EP, 1=BTN)."""
    players = state.get("players", [])
    n = max(1, len(players))
    seat = int(state.get("seat_to_act", 0) or 0)
    sb = bb = None
    for a in state.get("action_log", [])[:4]:
        if a.get("action") == "small_blind":
            sb = int(a.get("seat", 0))
        elif a.get("action") == "big_blind":
            bb = int(a.get("seat", 0))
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


def live_opponents(state):
    seat = int(state.get("seat_to_act", 0) or 0)
    count = 0
    for p in state.get("players", []):
        if int(p.get("seat", -1)) == seat:
            continue
        if not p.get("is_folded", False) and p.get("state", "active") != "folded":
            count += 1
    return count


def bluff_spot(state, equity, wetness, opponents, position):
    """Is this a good spot to bluff?"""
    if state.get("street") not in ("flop", "turn"):
        return False
    if opponents > 2 or wetness >= 2 or equity < 0.24:
        return False
    if position < 0.55:
        return False
    rng_val = (hash(str(state.get("hand_id", "")) + str(state.get("seat_to_act", 0))) & 0x7fffffff) / 0x7fffffff
    return rng_val < 0.18


def preflop_pressure(state):
    """Count of preflop raises as pressure indicator."""
    raises = 0
    for a in state.get("action_log", []):
        if a.get("action") in ("raise", "all_in"):
            raises += 1
    owed = int(state.get("amount_owed", 0) or 0)
    pot = max(1, int(state.get("pot", 1) or 1))
    if owed > pot * 0.55:
        raises += 1
    return raises


# ── Internal helpers ──

def _has_straight_draw(cards):
    values = {RANK_VALUE.get(c[0], 0) for c in cards}
    if 14 in values:
        values.add(1)
    for start in range(1, 11):
        if len(values & set(range(start, start + 5))) >= 4:
            return True
    return False


def _count_overcards(cards, board):
    if not board:
        return 0
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return sum(1 for c in cards if RANK_VALUE.get(c[0], 0) > board_high)


def _is_overpair(cards, board):
    if len(cards) != 2 or cards[0][0] != cards[1][0] or not board:
        return False
    pv = RANK_VALUE.get(cards[0][0], 0)
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    return pv > board_high


def _is_top_pair_good_kicker(cards, board):
    if len(cards) != 2 or not board:
        return False
    board_high = max(RANK_VALUE.get(c[0], 0) for c in board)
    hero_vals = [RANK_VALUE.get(c[0], 0) for c in cards]
    if board_high not in hero_vals:
        return False
    kickers = [v for v in hero_vals if v != board_high]
    kicker = max(kickers) if kickers else board_high
    return board_high >= 13 or kicker >= 11
