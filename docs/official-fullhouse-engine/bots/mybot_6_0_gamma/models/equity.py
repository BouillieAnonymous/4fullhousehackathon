"""eval7 Monte Carlo equity estimation.

Deterministic LCG-based sampling for reproducibility.
Sample counts from anti_balanced_v1 (#1 at +155k).
"""

import eval7

RANKS = "23456789TJQKA"
SUITS = "shdc"
FULL_DECK_STRS = [r + s for r in RANKS for s in SUITS]
FULL_DECK = [eval7.Card(c) for c in FULL_DECK_STRS]


def _stable_seed(state):
    """Deterministic seed from hand_id + seat + pot + action count."""
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    value = 2166136261
    for ch in text:
        value ^= ord(ch)
        value = (value * 16777619) & 0xffffffff
    value ^= int(state.get("pot", 0) or 0) * 97
    value ^= len(state.get("action_log", [])) * 193
    return value & 0x7fffffff


def _lcg(value):
    """Linear congruential generator."""
    return (1103515245 * value + 12345) & 0x7fffffff


def estimate(state, cfg):
    """Estimate equity via Monte Carlo vs random opponents.

    Returns float in [0.0, 1.0].
    """
    cards = state.get("your_cards", [])
    board = state.get("community_cards", [])
    street = state.get("street", "flop")
    opponents = _live_opponents(state)

    known = set(cards + board)
    deck = [card for s, card in zip(FULL_DECK_STRS, FULL_DECK) if s not in known]
    hero = [eval7.Card(c) for c in cards]
    board_cards = [eval7.Card(c) for c in board]
    missing_board = 5 - len(board_cards)

    if not deck or len(hero) != 2:
        return 0.0

    if street == "flop":
        samples = cfg.sims_flop
    elif street == "turn":
        samples = cfg.sims_turn
    elif street == "river":
        samples = cfg.sims_river
    else:
        samples = 36

    if opponents >= 3:
        samples = max(36, samples - 20)

    seed = _stable_seed(state)
    score = 0.0
    used = 0
    needed = opponents * 2 + missing_board
    if needed > len(deck):
        return 0.0

    for s in range(samples):
        available = list(deck)
        local_seed = (seed + s * 7919 + opponents * 104729) & 0x7fffffff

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
        opp_scores = [eval7.evaluate(h + sim_board) for h in opp_hands]
        best_opp = max(opp_scores)

        if hero_score > best_opp:
            score += 1.0
        elif hero_score == best_opp:
            ties = 1 + sum(1 for s in opp_scores if s == hero_score)
            score += 1.0 / ties
        used += 1

    return score / max(1, used)


def _live_opponents(state):
    seat = int(state.get("seat_to_act", 0) or 0)
    count = 0
    for p in state.get("players", []):
        if int(p.get("seat", -1)) == seat:
            continue
        if not p.get("is_folded", False) and p.get("state", "active") != "folded":
            count += 1
    return count
