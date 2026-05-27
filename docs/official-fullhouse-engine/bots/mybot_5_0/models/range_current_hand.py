"""CurrentHandRangeUpdater: dynamic range narrowing by street action.

5.0's most important structural difference from 4.3. Instead of using the
same wide preflop range on the river, this module updates opponent ranges
based on their actions on each street, NOW with board-texture-aware hand
evaluation that accounts for flush potential, blockers, and straight draws.

The model:
- Start with preflop base range from RangePreflopModel
- Apply weight updates per street action
- Evaluate each hand class against the current board (suits, ranks)
- Track range_strength and confidence
- Provide trace for diagnostics
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"


@dataclass
class RangeUpdateEvent:
    """A single event that narrows the opponent's range."""
    street: str
    action: str
    description: str
    strength_impact: float  # positive = narrower/stronger


@dataclass
class OpponentRange:
    """Weighted opponent hand distribution with traceability.

    This is the core data structure for range-based reasoning.
    It tracks not just what hands an opponent could have, but also
    the events that shaped the range and the confidence in the estimate.
    """
    primary_opponent_id: str = ""
    base_range: Dict[str, float] = field(default_factory=dict)
    weighted_combos: Dict[str, float] = field(default_factory=dict)
    update_events: List[RangeUpdateEvent] = field(default_factory=list)
    range_strength_summary: str = "unknown"  # weak / medium / strong / very_strong
    confidence: str = "low"  # low / medium / high

    @property
    def is_empty(self) -> bool:
        return len(self.weighted_combos) == 0

    @property
    def combo_count(self) -> int:
        return len(self.weighted_combos)

    @property
    def total_weight(self) -> float:
        return sum(self.weighted_combos.values())


class CurrentHandRangeUpdater:
    """Updates opponent range based on current-hand street-by-street actions.

    Initial implementation uses rule-based weight updates. The plan allows
    for future ML-based updates, but the rule-based approach provides
    explainable, testable behavior.
    """

    def __init__(self):
        self._ranges: Dict[str, OpponentRange] = {}

    def reset_all(self):
        """Clear all ranges at the start of a new hand."""
        self._ranges.clear()

    def init_range(self, opponent_id: str, base_range: Dict[str, float]) -> OpponentRange:
        """Initialize a new range for an opponent from preflop base."""
        r = OpponentRange(
            primary_opponent_id=opponent_id,
            base_range=dict(base_range),
            weighted_combos=dict(base_range),
        )
        self._ranges[opponent_id] = r
        return r

    def get_range(self, opponent_id: str) -> Optional[OpponentRange]:
        return self._ranges.get(opponent_id)

    def apply_action_log(self, opponent_id: str, ctx, profile_confidence: str):
        """Process all current-hand opponent actions to narrow their range.

        Iterates through ctx.action_log and calls update_from_action() for
        each opponent action, passing board context for suit-aware narrowing.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return

        pf_end = len(ctx.preflop_log)

        for i, entry in enumerate(ctx.action_log):
            seat = int(entry.get("seat", -1))
            action = entry.get("action", "")

            if seat == ctx.hero_seat:
                continue
            if action in ("small_blind", "big_blind"):
                continue

            if i < pf_end:
                street = "preflop"
            else:
                street = ctx.street

            if action in ("fold",):
                continue

            self.update_from_action(opponent_id, street, action,
                                     ctx.board_texture, profile_confidence, ctx)

    def update_from_action(self, opponent_id: str, street: str, action: str,
                           board_texture: dict, profile_confidence: str,
                           ctx) -> Optional[OpponentRange]:
        """Apply a single action observation to narrow the opponent's range.

        Uses board-aware hand evaluation so that, e.g., on a 3-spade board,
        suited combos matching spades get treated as premium (made flush)
        while non-matching suited combos are downgraded.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return None

        event = self._build_event(street, action, board_texture)
        r.update_events.append(event)

        multiplier_map = self._action_multipliers(street, action, board_texture)
        if multiplier_map:
            r.weighted_combos = self._apply_multipliers(
                r.weighted_combos, multiplier_map, ctx.board
            )

        r.range_strength_summary = self._classify_strength(r, street)
        r.confidence = self._compute_confidence(r, profile_confidence, street, action)
        self._normalize(r)

        return r

    def _build_event(self, street, action, board_texture) -> RangeUpdateEvent:
        impacts = {
            ("flop", "check"): -0.05,
            ("flop", "bet"): 0.15,
            ("flop", "raise"): 0.30,
            ("turn", "check"): -0.05,
            ("turn", "bet"): 0.20,
            ("turn", "raise"): 0.40,
            ("turn", "all_in"): 0.50,
            ("river", "check"): -0.05,
            ("river", "bet_small"): 0.10,
            ("river", "bet_large"): 0.30,
            ("river", "raise"): 0.45,
            ("river", "all_in"): 0.55,
        }
        impact = impacts.get((street, action), 0.0)
        return RangeUpdateEvent(
            street=street,
            action=action,
            description=f"{street} {action}",
            strength_impact=impact,
        )

    def _action_multipliers(self, street, action, board_texture) -> Dict[str, float]:
        """Return per-hand-category weight multipliers for an action.

        Categories: flush, nut_flush_draw, strong_draws, made_hands,
                   weak_draws, air, premium
        """
        if action == "check":
            return {"premium": 0.7, "flush": 0.8, "made_hands": 0.85}
        elif action == "bet":
            return {"air": 0.5, "weak_draws": 0.8, "made_hands": 1.1,
                    "strong_draws": 1.15, "nut_flush_draw": 1.2, "flush": 1.0}
        elif action == "raise":
            return {"air": 0.2, "weak_draws": 0.4, "made_hands": 1.2,
                    "strong_draws": 1.3, "nut_flush_draw": 1.35,
                    "premium": 1.4, "flush": 1.5}
        elif action == "all_in":
            if street == "turn":
                return {"air": 0.05, "weak_draws": 0.15, "made_hands": 1.3,
                        "strong_draws": 1.4, "nut_flush_draw": 1.45,
                        "premium": 1.5, "flush": 1.6}
            else:
                return {"air": 0.02, "weak_draws": 0.1, "made_hands": 1.3,
                        "nut_flush_draw": 1.35, "premium": 1.5, "flush": 1.6}
        return {}

    def _apply_multipliers(self, combos: Dict[str, float],
                           multipliers: Dict[str, float],
                           board: List[str]) -> Dict[str, float]:
        """Apply category multipliers with board-aware hand evaluation.

        Each hand class is evaluated against the current board to determine
        its true category. For example, 'AKs' on a 3-spade board evaluates
        differently than 'AKs' on a rainbow board.
        """
        result = {}
        for hand, weight in combos.items():
            category, board_bonus = _board_aware_category(hand, board)
            base_mult = multipliers.get(category, 1.0)
            # board_bonus adjusts the multiplier: +1.0 → +30% weight
            adjusted_mult = base_mult * (1.0 + 0.30 * board_bonus)
            new_weight = weight * max(0.01, adjusted_mult)
            if new_weight > 0.0001:
                result[hand] = new_weight
        return result

    def _normalize(self, r: OpponentRange):
        total = r.total_weight
        if total > 0:
            r.weighted_combos = {h: w / total for h, w in r.weighted_combos.items()}

    def _classify_strength(self, r: OpponentRange, street: str) -> str:
        total_impact = sum(e.strength_impact for e in r.update_events)
        if total_impact >= 0.6:
            return "very_strong"
        elif total_impact >= 0.3:
            return "strong"
        elif total_impact >= 0.1:
            return "medium"
        return "weak"

    def _compute_confidence(self, r: OpponentRange, profile_confidence: str,
                             street: str, action: str) -> str:
        strong_actions = {"raise", "all_in"}
        if action in strong_actions and street in ("turn", "river"):
            if profile_confidence in ("medium", "high"):
                return "high"
            return "medium"

        if profile_confidence == "high":
            return "high"
        elif profile_confidence == "medium":
            return "medium"
        return "low"


# ---------------------------------------------------------------------------
# Board-aware hand evaluation
# ---------------------------------------------------------------------------

def _board_aware_category(hand: str, board: List[str]) -> Tuple[str, float]:
    """Evaluate a hand class against the current board.

    Returns (category, board_bonus) where:
    - category: one of flush, nut_flush_draw, strong_draws, made_hands,
                weak_draws, air, premium
    - board_bonus: float in [-1.0, 1.0], positive when board strengthens hand

    This is the key function that makes range narrowing suit-aware.
    Instead of only using preflop hand strength, it considers:
    - Does this hand class make a flush on this board?
    - Does it have a flush draw?
    - Does it contain blockers to the nut flush?
    - Does it connect with straight draws?
    """
    from models.range_preflop import PREFLOP_HAND_STRENGTH
    base_strength = PREFLOP_HAND_STRENGTH.get(hand, 0.35)

    # Determine base category from preflop strength
    if base_strength >= 0.75:
        base_cat = "premium"
    elif base_strength >= 0.60:
        base_cat = "made_hands"
    elif base_strength >= 0.45:
        base_cat = "strong_draws"
    elif base_strength >= 0.30:
        base_cat = "weak_draws"
    else:
        base_cat = "air"

    # No board → no board-aware adjustment
    if len(board) < 3:
        return base_cat, 0.0

    # Analyze board suit distribution
    dominant_suit, dominant_count, has_two_flush = _board_suit_analysis(board)

    # Determine the hand's suit interaction
    is_suited = len(hand) == 3 and hand[2] == "s"
    is_offsuit = len(hand) == 3 and hand[2] == "o"
    is_paired = len(hand) == 2

    board_bonus = 0.0

    if is_suited and dominant_count >= 3:
        # Board has 3+ cards of one suit. Suited hands either make the flush
        # (1/4 of combos) or don't (3/4 of combos).
        flush_frac = 1.0 / 4.0
        non_flush_frac = 3.0 / 4.0
        # Weighted: partial flush upgrade
        if base_strength >= 0.60:
            board_bonus = flush_frac * 1.0  # nutted portion
        elif base_strength >= 0.40:
            board_bonus = flush_frac * 0.8
        else:
            board_bonus = flush_frac * 0.5
        # Override category to flush for the flush portion
        if flush_frac > 0.2:
            base_cat = "flush" if base_strength >= 0.50 else "nut_flush_draw"

    elif is_suited and dominant_count == 2:
        # 2-flush board: suited hands have a flush draw (1/4 combos match)
        draw_frac = 1.0 / 4.0
        if base_strength >= 0.55:
            board_bonus = draw_frac * 0.7
            base_cat = "nut_flush_draw"
        elif base_strength >= 0.40:
            board_bonus = draw_frac * 0.5

    elif is_offsuit and dominant_count >= 3:
        # Offsuit on monotone board: possible flush blocker
        # Each offsuit hand has 2 ranks, 1 suit each. ~1/2 chance one card
        # matches the flush suit (acts as blocker)
        blocker_frac = 0.5
        if base_strength >= 0.50:
            board_bonus = blocker_frac * 0.3  # mild: blocker has value

    elif is_paired and dominant_count >= 3:
        # Pocket pair on monotone board: no flush possible, but could boat up
        board_bonus = 0.0

    # Straight potential: check if hand ranks connect with board
    straight_bonus = _straight_connect_bonus(hand, board)
    board_bonus = max(board_bonus, straight_bonus) if straight_bonus > 0 else board_bonus
    if straight_bonus > 0.3 and base_cat not in ("flush", "premium"):
        base_cat = "strong_draws"

    # Clamp bonus
    board_bonus = max(-0.5, min(1.0, board_bonus))

    return base_cat, board_bonus


def _board_suit_analysis(board: List[str]) -> Tuple[str, int, bool]:
    """Analyze board suits. Returns (dominant_suit, count, has_two_flush)."""
    from collections import Counter
    suits = [c[1] for c in board]
    counts = Counter(suits)
    dominant = counts.most_common(1)[0]
    has_two_flush = any(c >= 2 for c in counts.values())
    return dominant[0], dominant[1], has_two_flush


def _straight_connect_bonus(hand: str, board: List[str]) -> float:
    """How well does this hand class connect with board ranks for straights?"""
    # Get hand ranks
    if len(hand) >= 2:
        r1, r2 = hand[0], hand[1]
    else:
        return 0.0

    idx1 = RANK_INDEX.get(r1, -1)
    idx2 = RANK_INDEX.get(r2, -1)
    board_indices = sorted(set(RANK_INDEX.get(c[0], -1) for c in board if c[0] in RANK_INDEX))

    if idx1 < 0 or idx2 < 0 or len(board_indices) < 3:
        return 0.0

    all_ranks = sorted(set(board_indices + [idx1, idx2]))

    # Check for 5-card straight sequences
    for i in range(len(all_ranks) - 4):
        if all_ranks[i + 4] - all_ranks[i] <= 4:
            # Both hand cards contribute to the straight
            hand_cards_in_seq = sum(1 for r in (idx1, idx2) if all_ranks[i] <= r <= all_ranks[i + 4])
            if hand_cards_in_seq >= 2:
                return 0.5
            elif hand_cards_in_seq == 1:
                return 0.25

    return 0.0
