"""HeroHandAnalyzer: analyzes hero's holding and board interaction.

5.0 principle: hand analysis is a separate step that feeds into equity
and decision making, but does NOT directly select actions. Strong cards
support value actions; weak cards reduce willingness to continue. But
the final action comes from EV, range, and risk assessment.

Outputs HeroHandFeatures consumed by EquityModel and ActionEVEngine.
"""

from dataclasses import dataclass
from typing import List, Optional, Set

import eval7

RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}

HAND_VALUE = {
    "High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3,
    "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7,
    "Straight Flush": 8,
}


@dataclass
class HeroHandFeatures:
    """Structured analysis of hero's current hand on this board.

    All fields are derived from cards + board and do not depend on
    opponent range or game state.
    """
    made_hand_rank: int = 0       # 0-8 from HAND_VALUE
    made_hand_name: str = "High Card"
    draw_type: str = "none"       # none / flush / straight / combo / gutshot
    draw_strength: float = 0.0    # 0.0 - 1.0
    nut_potential: float = 0.0    # likelihood of improving to near-nuts
    blocker_features: List[str] = None  # e.g., ["flush_blocker", "straight_blocker"]

    # Board interaction
    board_interaction: str = "none"  # none / pair / two_pair / trips / etc.
    showdown_strength_hint: str = "weak"  # weak / medium / strong / very_strong

    # Raw evaluation
    raw_score: int = 0

    def __post_init__(self):
        if self.blocker_features is None:
            self.blocker_features = []


class HeroHandAnalyzer:
    """Analyzes hero's cards in relation to the board.

    Produces a HeroHandFeatures struct that downstream modules consume.
    Does NOT make decisions — only provides features.
    """

    def analyze(self, cards: List[str], board: List[str]) -> HeroHandFeatures:
        if not cards or len(cards) != 2:
            return HeroHandFeatures()

        try:
            hero_cards = [eval7.Card(c) for c in cards]
            board_cards = [eval7.Card(c) for c in board]
            all_cards = hero_cards + board_cards

            score = eval7.evaluate(all_cards)
            hand_type = eval7.handtype(score)
            rank = HAND_VALUE.get(str(hand_type), 0)
            rank_name = str(hand_type)

            draw_type, draw_strength = self._analyze_draws(cards, board)
            nut_potential = self._nut_potential(cards, board, rank)
            blockers = self._analyze_blockers(cards, board)
            board_inter = self._board_interaction(cards, board)
            showdown_hint = self._showdown_hint(rank, draw_type, draw_strength)

            return HeroHandFeatures(
                made_hand_rank=rank,
                made_hand_name=rank_name,
                draw_type=draw_type,
                draw_strength=draw_strength,
                nut_potential=nut_potential,
                blocker_features=blockers,
                board_interaction=board_inter,
                showdown_strength_hint=showdown_hint,
                raw_score=score,
            )
        except Exception:
            return HeroHandFeatures()

    def _analyze_draws(self, cards: List[str], board: List[str]) -> tuple:
        """Determine draw type and strength.

        P1 fix: on river (5 cards), there are no more draws.
        """
        if len(board) < 3:
            return "none", 0.0
        if len(board) >= 5:
            return "none", 0.0  # River: no more cards coming

        all_ranks = [c[0] for c in cards + board]
        all_suits = [c[1] for c in cards + board]

        # Flush draw
        suit_counts = {}
        for c in cards + board:
            suit = c[1]
            suit_counts[suit] = suit_counts.get(suit, 0) + 1

        hero_suits = [cards[0][1], cards[1][1]]
        fd_count = max(suit_counts.get(s, 0) for s in hero_suits)
        flush_draw = fd_count >= 4
        flush_draw_strong = fd_count >= 4 and any(
            RANK_INDEX.get(c[0], -1) >= RANK_INDEX.get("T", 8) for c in cards
        )

        # Straight draw
        rank_indices = sorted(set(RANK_INDEX.get(r, -1) for r in all_ranks if r in RANK_INDEX))
        straight_draw = False
        gutshot = False
        if len(rank_indices) >= 3:
            for i in range(len(rank_indices) - 2):
                gap = rank_indices[i + 2] - rank_indices[i]
                if gap <= 4:
                    straight_draw = True
                    break
            if not straight_draw:
                for i in range(len(rank_indices) - 1):
                    gap = rank_indices[i + 1] - rank_indices[i]
                    if 1 <= gap <= 2:
                        gutshot = True
                        break

        if flush_draw and straight_draw:
            draw_str = 0.8 if flush_draw_strong else 0.65
            return "combo", draw_str
        elif flush_draw:
            return "flush", 0.5 if flush_draw_strong else 0.35
        elif straight_draw:
            return "straight", 0.4
        elif gutshot:
            return "gutshot", 0.15

        return "none", 0.0

    def _nut_potential(self, cards: List[str], board: List[str], current_rank: int) -> float:
        """Estimate probability of improving to a very strong hand."""
        if len(board) >= 5:
            return 0.0  # River: no more cards

        remaining = 5 - len(board)
        if remaining == 2:  # flop
            return 0.15
        elif remaining == 1:  # turn
            # Rough heuristic: 4-8 outs = 8-16%
            return 0.12
        return 0.0

    def _analyze_blockers(self, cards: List[str], board: List[str]) -> List[str]:
        """Identify tiered blocker features of hero's hand.

        P1 fix: distinguishes nut_flush_blocker (Ace of flush suit),
        high_flush_blocker (K/Q/J/T of flush suit), and weak_flush_blocker
        (lower cards). Downstream modules use these tiers to adjust fold
        equity and risk penalties proportionally.
        """
        blockers = []
        if len(board) < 3:
            return blockers

        # Flush blocker tiers
        board_suits = [c[1] for c in board]
        suit_counts = {}
        for s in board_suits:
            suit_counts[s] = suit_counts.get(s, 0) + 1

        dominant_suit = max(suit_counts, key=suit_counts.get)
        dominant_count = suit_counts.get(dominant_suit, 0)

        if dominant_count >= 3:
            for card in cards:
                if card[1] != dominant_suit:
                    continue
                rank = card[0]
                rank_idx = RANK_INDEX.get(rank, -1)
                if rank == "A":
                    blockers.append("nut_flush_blocker")
                elif rank_idx >= RANK_INDEX.get("T", 8):
                    blockers.append("high_flush_blocker")
                else:
                    blockers.append("weak_flush_blocker")

        # Straight blocker
        board_ranks = set(RANK_INDEX.get(c[0], -1) for c in board)
        for card in cards:
            rank_idx = RANK_INDEX.get(card[0], -1)
            for br in board_ranks:
                if abs(rank_idx - br) <= 2 and rank_idx != br:
                    blockers.append("straight_blocker")
                    break
            if "straight_blocker" in blockers:
                break

        return blockers

    def _board_interaction(self, cards: List[str], board: List[str]) -> str:
        """How do hero's cards interact with the board?"""
        if len(board) < 3:
            return "none"

        hero_ranks = {c[0] for c in cards}
        board_ranks = [c[0] for c in board]

        matches = sum(1 for r in hero_ranks for br in board_ranks if r == br)

        if matches >= 2:
            return "trips_plus"
        elif matches == 1:
            # Check if pair
            if board_ranks.count(list(hero_ranks)[0]) >= 1 or len(board_ranks) != len(set(board_ranks)):
                return "pair"
            return "high_card_hit"
        elif len(hero_ranks) == 1:  # pocket pair
            return "pocket_pair"
        return "none"

    def _showdown_hint(self, rank, draw_type, draw_strength) -> str:
        if rank >= 6:  # Full house+
            return "very_strong"
        if rank >= 4:  # Straight/Flush
            return "strong"
        if rank >= 2 or draw_strength >= 0.4:  # Two pair+ or strong draw
            return "medium"
        if rank == 1 or draw_strength > 0:  # Pair or any draw
            return "weak"
        return "very_weak"
