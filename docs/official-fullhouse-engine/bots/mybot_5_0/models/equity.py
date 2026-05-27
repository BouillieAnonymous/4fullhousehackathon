"""EquityModel: Monte Carlo equity estimation vs opponent ranges.

5.0 principle: equity is computed against weighted opponent ranges,
not against random hands. The model supports:
- Single opponent with weighted range
- Multiple opponents (with random fallback)
- Caching to avoid recomputation
- Per-street simulation control (more sims on river)

Does NOT: select bet sizes, judge lead protection, or change actions
based on style labels.
"""

import random
import zlib
from typing import Dict, List, Optional, Tuple

import eval7

from config import Config

RANKS = "23456789TJQKA"
SUITS = "shdc"


def rng_for_state(state):
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    return random.Random(zlib.crc32(text.encode("utf-8")))


class EquityModel:
    """Monte Carlo equity calculator with per-street simulation budgets."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.cache: Dict[tuple, float] = {}

    def estimate(self, ctx, villain_range: Optional[Dict[str, float]] = None) -> float:
        sims = {"flop": self.cfg.sims_flop, "turn": self.cfg.sims_turn,
                "river": self.cfg.sims_river}.get(ctx.street, self.cfg.sims_flop)

        if villain_range and ctx.active_opponents == 1:
            return self._vs_range(ctx, villain_range, sims)

        return self._vs_random(ctx, sims)

    def fold_equity(self, ctx, signals: dict) -> float:
        """Estimate probability opponent folds to a bet/raise."""
        if ctx.active_opponents != 1:
            return 0.05

        if ctx.street == "flop":
            base = 1.0 - signals.get("fold_to_cbet", 0.50)
        elif ctx.street == "turn":
            base = 1.0 - signals.get("fold_to_2nd_barrel", 0.50)
        else:
            base = 1.0 - signals.get("fold_to_3rd_barrel", 0.40)

        bw = ctx.board_texture.get("wetness", 0)
        base -= 0.05 * bw
        return max(0.05, min(0.70, base))

    def _vs_random(self, ctx, sims: int) -> float:
        opps = min(ctx.active_opponents, 5)
        key = (tuple(ctx.cards), tuple(ctx.board), opps, "random")
        if key in self.cache:
            return self.cache[key]

        known = set(ctx.cards + ctx.board)
        deck = [eval7.Card(r + s) for r in RANKS for s in SUITS if r + s not in known]
        hero = [eval7.Card(c) for c in ctx.cards]
        board = [eval7.Card(c) for c in ctx.board]
        missing = 5 - len(board)
        rng = rng_for_state(ctx.state)
        wins = 0.0

        for _ in range(sims):
            sample = rng.sample(deck, opps * 2 + missing)
            full_board = board + sample[opps * 2:]
            hs = eval7.evaluate(hero + full_board)
            vs = [eval7.evaluate(sample[i:i + 2] + full_board) for i in range(0, opps * 2, 2)]
            if hs > max(vs):
                wins += 1.0
            elif hs == max(vs):
                wins += 0.5

        result = wins / float(sims)
        self.cache[key] = result
        return result

    def _vs_range(self, ctx, villain_range: Dict[str, float], sims: int) -> float:
        known = set(ctx.cards + ctx.board)
        weighted = []
        for hand, freq in villain_range.items():
            for combo in _combinations_for_hand(hand, known):
                weighted.append((combo, freq))

        if not weighted:
            return self._vs_random(ctx, sims)

        rng = rng_for_state(ctx.state)
        hero = [eval7.Card(c) for c in ctx.cards]
        board = [eval7.Card(c) for c in ctx.board]
        full_deck = [r + s for r in RANKS for s in SUITS if r + s not in known]
        weights = [e[1] for e in weighted]
        missing = 5 - len(board)
        wins = 0.0

        for _ in range(sims):
            villain, _ = rng.choices(weighted, weights=weights, k=1)[0]
            remaining = [c for c in full_deck if c not in villain]
            runout = rng.sample(remaining, missing)
            fboard = board + [eval7.Card(c) for c in runout]
            hs = eval7.evaluate(hero + fboard)
            vs_val = eval7.evaluate([eval7.Card(c) for c in villain] + fboard)
            if hs > vs_val:
                wins += 1.0
            elif hs == vs_val:
                wins += 0.5

        return wins / float(sims)

    def multiway_equity(self, ctx, ranges: List[Dict[str, float]]) -> float:
        """Estimate equity against multiple weighted opponent ranges."""
        if not ranges:
            return self._vs_random(ctx, self.cfg.sims_flop)
        if len(ranges) == 1:
            return self._vs_range(ctx, ranges[0], self.cfg.sims_flop)
        # For multiway, approximate with all-vs-random at higher sim count
        return self._vs_random(ctx, max(self.cfg.sims_flop, 150))


def _combinations_for_hand(hand: str, unavailable: set) -> List[Tuple[str, str]]:
    """Expand a hand key to specific combos, removing blocked cards.

    Supports three key formats:
    - Class (2-char): 'AA' → ['AsAh', 'AsAd', ...] (6 combos, minus blocked)
    - Class (3-char): 'AKs' → ['AsKs', 'AhKh', ...] (4 combos)
                        'AKo' → ['AsKh', 'AsKd', ...] (12 combos)
    - Combo (4-char): 'AhKh' → [('Ah','Kh')] if neither card is blocked
    """
    combos = []
    if len(hand) == 2:
        for i in range(4):
            for j in range(i + 1, 4):
                c1, c2 = hand[0] + SUITS[i], hand[0] + SUITS[j]
                if c1 not in unavailable and c2 not in unavailable:
                    combos.append((c1, c2))
    elif len(hand) == 3:
        suitedness = hand[2]
        if suitedness == "s":
            for suit in SUITS:
                c1, c2 = hand[0] + suit, hand[1] + suit
                if c1 not in unavailable and c2 not in unavailable:
                    combos.append((c1, c2))
        else:
            for s1 in SUITS:
                for s2 in SUITS:
                    if s1 == s2:
                        continue
                    c1, c2 = hand[0] + s1, hand[1] + s2
                    if c1 not in unavailable and c2 not in unavailable:
                        combos.append((c1, c2))
    elif len(hand) == 4:
        # P0 fix: combo-level key like 'AhKh'
        c1, c2 = hand[0:2], hand[2:4]
        if c1 not in unavailable and c2 not in unavailable:
            combos.append((c1, c2))
    return combos
