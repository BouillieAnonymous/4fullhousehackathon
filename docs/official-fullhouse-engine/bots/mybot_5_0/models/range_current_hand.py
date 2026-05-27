"""CurrentHandRangeUpdater: dynamic range narrowing by street action.

5.0's most important structural difference from 4.3. Instead of using the
same wide preflop range on the river, this module updates opponent ranges
based on their actions on each street.

NOW at combo level: ranges are expanded to specific two-card combos
(e.g., 'AsKs' not 'AKs') with proper card removal so that board and
hero cards block impossible holdings.

The model:
- Start with preflop base range (class-level) from RangePreflopModel
- Expand to specific combos with board+hero card removal
- Apply weight updates per street action
- Evaluate each COMBO against the current board (exact suits, ranks)
- Track cursor per opponent to avoid double-processing
- Filter by opponent_id to avoid multiway pollution
"""

from collections import Counter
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
    strength_impact: float


@dataclass
class OpponentRange:
    """Weighted opponent hand distribution with traceability.

    weighted_combos is keyed by SPECIFIC combo strings like 'AsKs',
    not hand classes like 'AKs'.
    """
    primary_opponent_id: str = ""
    base_range: Dict[str, float] = field(default_factory=dict)
    weighted_combos: Dict[str, float] = field(default_factory=dict)
    update_events: List[RangeUpdateEvent] = field(default_factory=list)
    range_strength_summary: str = "unknown"
    confidence: str = "low"
    _is_combo_level: bool = False  # True after first expansion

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

    Tracks a cursor per opponent to avoid re-processing actions.
    Expands class-level ranges to combo-level with card removal.
    Evaluates each combo against the board for suit/rank interaction.
    """

    def __init__(self):
        self._ranges: Dict[str, OpponentRange] = {}
        self._cursor: Dict[str, int] = {}  # opponent_id -> last processed action_log index

    def reset_all(self):
        self._ranges.clear()
        self._cursor.clear()

    def init_range(self, opponent_id: str, base_range: Dict[str, float]) -> OpponentRange:
        r = OpponentRange(
            primary_opponent_id=opponent_id,
            base_range=dict(base_range),
            weighted_combos=dict(base_range),
        )
        self._ranges[opponent_id] = r
        self._cursor[opponent_id] = 0
        return r

    def get_range(self, opponent_id: str) -> Optional[OpponentRange]:
        return self._ranges.get(opponent_id)

    def apply_action_log(self, opponent_id: str, ctx, profile_confidence: str):
        """Process only NEW opponent actions since last call.

        P0-1 fix: uses cursor to avoid double-processing.
        P1-1 fix: only processes actions belonging to opponent_id.
        P0-2 fix: expands to combo level with card removal on first update.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return

        cursor = self._cursor.get(opponent_id, 0)
        pf_end = len(ctx.preflop_log)

        # Find opponent's seat
        opp_seat = None
        for p in ctx.players:
            if p.get("bot_id") == opponent_id:
                opp_seat = int(p.get("seat", -1))
                break

        if opp_seat is None:
            return

        # Expand to combo level on first update
        if not r._is_combo_level and len(ctx.board) >= 3:
            unavailable = set(ctx.cards + ctx.board)
            r.weighted_combos = _expand_to_combos(r.weighted_combos, unavailable)
            r._is_combo_level = True
            self._normalize(r)

        # Only process new actions since cursor
        new_actions = []
        for i in range(cursor, len(ctx.action_log)):
            entry = ctx.action_log[i]
            seat = int(entry.get("seat", -1))
            action = entry.get("action", "")

            # P1-1 fix: only process the tracked opponent's actions
            if seat != opp_seat:
                continue
            if action in ("small_blind", "big_blind", "fold"):
                continue

            # Determine street
            if i < pf_end:
                street = "preflop"
            else:
                # P0-1 fix: for postflop, tag with current street only for
                # the most recent action; older postflop actions get tagged
                # as "flop" if they occurred before more cards appeared.
                # Conservative approximation: use current street for all
                # new postflop actions (the key fix is not double-counting).
                street = ctx.street

            new_actions.append((street, action, i))

        # Process new actions
        for street, action, idx in new_actions:
            self.update_from_action(opponent_id, street, action,
                                     ctx.board_texture, profile_confidence, ctx)

        # Advance cursor
        self._cursor[opponent_id] = len(ctx.action_log)

    def update_from_action(self, opponent_id: str, street: str, action: str,
                           board_texture: dict, profile_confidence: str,
                           ctx) -> Optional[OpponentRange]:
        """Apply a single action observation to narrow the opponent's range.

        At combo level, evaluates each specific combo against the board:
        - 'AsKs' on board with 3 spades → made flush (premium)
        - 'AhKh' on board with 3 spades → no flush (downgraded)
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return None

        event = self._build_event(street, action, board_texture)
        r.update_events.append(event)

        multiplier_map = self._action_multipliers(street, action, board_texture)
        if multiplier_map:
            if r._is_combo_level:
                r.weighted_combos = self._apply_combo_multipliers(
                    r.weighted_combos, multiplier_map, ctx.board
                )
            else:
                r.weighted_combos = self._apply_class_multipliers(
                    r.weighted_combos, multiplier_map, ctx.board
                )

        r.range_strength_summary = self._classify_strength(r, street)
        r.confidence = self._compute_confidence(r, profile_confidence, street, action)
        self._normalize(r)

        return r

    def _build_event(self, street, action, board_texture) -> RangeUpdateEvent:
        impacts = {
            ("flop", "check"): -0.05, ("flop", "bet"): 0.15,
            ("flop", "raise"): 0.30,
            ("turn", "check"): -0.05, ("turn", "bet"): 0.20,
            ("turn", "raise"): 0.40, ("turn", "all_in"): 0.50,
            ("river", "check"): -0.05, ("river", "bet_small"): 0.10,
            ("river", "bet_large"): 0.30, ("river", "raise"): 0.45,
            ("river", "all_in"): 0.55,
        }
        impact = impacts.get((street, action), 0.0)
        return RangeUpdateEvent(street=street, action=action,
                                description=f"{street} {action}",
                                strength_impact=impact)

    def _action_multipliers(self, street, action, board_texture) -> Dict[str, float]:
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

    def _apply_class_multipliers(self, combos, multipliers, board):
        """Fallback: class-level evaluation (used before combo expansion)."""
        result = {}
        for hand, weight in combos.items():
            category, board_bonus = _class_board_aware_category(hand, board)
            base_mult = multipliers.get(category, 1.0)
            adjusted_mult = base_mult * (1.0 + 0.30 * board_bonus)
            new_weight = weight * max(0.01, adjusted_mult)
            if new_weight > 0.0001:
                result[hand] = new_weight
        return result

    def _apply_combo_multipliers(self, combos, multipliers, board):
        """Combo-level: evaluate each specific combo against the board.

        P0-2 fix: 'AsKs' on AsKsQs board → the combo doesn't exist
        (card removal during expansion already removed it).
        'AhKh' on AsKsQs board → no flush (but preflop strength applies).
        'AsKh' on AsKsQs board → nut flush blocker.
        """
        if len(board) < 3:
            # No board yet: use class-level
            return self._apply_class_multipliers(
                _combos_to_classes(combos), multipliers, board
            )

        result = {}
        for combo, weight in combos.items():
            category = _combo_board_category(combo, board)
            base_mult = multipliers.get(category, 1.0)
            new_weight = weight * max(0.01, base_mult)
            if new_weight > 0.0001:
                result[combo] = new_weight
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

    def _compute_confidence(self, r, profile_confidence, street, action):
        if action in ("raise", "all_in") and street in ("turn", "river"):
            if profile_confidence in ("medium", "high"):
                return "high"
            return "medium"
        if profile_confidence == "high":
            return "high"
        elif profile_confidence == "medium":
            return "medium"
        return "low"


# ---------------------------------------------------------------------------
# Combo-level utilities: class ↔ combo expansion with card removal
# ---------------------------------------------------------------------------

def _expand_to_combos(class_range: Dict[str, float],
                       unavailable: Set[str]) -> Dict[str, float]:
    """Expand hand classes to specific combos, removing blocked cards.

    Example: on board ['As','Ks','Qs'], 'AKs' expands to only ['AhKh','AdKd','AcKc']
    because As and Ks are already on the board (card removal).
    """
    result: Dict[str, float] = {}
    for hand_class, weight in class_range.items():
        combos = _class_to_combo_strings(hand_class, unavailable)
        if not combos:
            continue
        per_combo = weight / len(combos)
        for c in combos:
            result[c] = result.get(c, 0.0) + per_combo
    return result


def _class_to_combo_strings(hand_class: str, unavailable: Set[str]) -> List[str]:
    """Convert a hand class to all possible specific combo strings.

    'AKs' → ['AsKs','AhKh','AdKd','AcKc'] (minus unavailable)
    'AKo' → ['AsKh','AsKd','AsKc','AhKs',...] (12 combos, minus unavailable)
    'KK'  → ['KsKh','KsKd','KsKc','KhKd','KhKc','KdKc'] (6 combos)
    """
    if len(hand_class) == 2:
        # Pocket pair
        r = hand_class[0]
        result = []
        for i, s1 in enumerate(SUITS):
            for s2 in SUITS[i + 1:]:
                c1, c2 = r + s1, r + s2
                if c1 not in unavailable and c2 not in unavailable:
                    result.append(c1 + c2)
        return result

    if len(hand_class) == 3:
        r1, r2, suitedness = hand_class[0], hand_class[1], hand_class[2]
        if suitedness == "s":
            result = []
            for s in SUITS:
                c1, c2 = r1 + s, r2 + s
                if c1 not in unavailable and c2 not in unavailable:
                    result.append(c1 + c2)
            return result
        else:  # offsuit
            result = []
            for s1 in SUITS:
                for s2 in SUITS:
                    if s1 == s2:
                        continue
                    c1, c2 = r1 + s1, r2 + s2
                    if c1 not in unavailable and c2 not in unavailable:
                        result.append(c1 + c2)
            return result
    return []


def _combos_to_classes(combos: Dict[str, float]) -> Dict[str, float]:
    """Aggregate combo-level weights back to class-level.

    'AsKs':0.5, 'AhKh':0.5 → 'AKs':1.0
    'AsKh':0.3, 'AhKd':0.7 → 'AKo':1.0
    """
    result: Dict[str, float] = {}
    for combo, weight in combos.items():
        cls = _combo_to_class(combo)
        result[cls] = result.get(cls, 0.0) + weight
    return result


def _combo_to_class(combo: str) -> str:
    """'AsKs' → 'AKs', 'AsKh' → 'AKo', 'KsKh' → 'KK'"""
    if len(combo) != 4:
        return combo
    r1, s1, r2, s2 = combo[0], combo[1], combo[2], combo[3]
    if r1 == r2:
        return r1 + r2
    # Canonical order: higher rank first
    if RANK_INDEX.get(r1, -1) < RANK_INDEX.get(r2, -1):
        r1, r2, s1, s2 = r2, r1, s2, s1
    suited = "s" if s1 == s2 else "o"
    return r1 + r2 + suited


# ---------------------------------------------------------------------------
# Board-aware evaluation (class-level fallback)
# ---------------------------------------------------------------------------

def _class_board_aware_category(hand: str, board: List[str]) -> Tuple[str, float]:
    """Class-level fallback: probabilistic board interaction.

    Returns (category, board_bonus). Used before combo expansion.
    """
    from models.range_preflop import PREFLOP_HAND_STRENGTH
    base_strength = PREFLOP_HAND_STRENGTH.get(hand, 0.35)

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

    if len(board) < 3:
        return base_cat, 0.0

    return base_cat, 0.0  # Minimal adjustment at class level; combo level handles this


# ---------------------------------------------------------------------------
# Combo-level board-aware evaluation (exact suit matching)
# ---------------------------------------------------------------------------

def _combo_board_category(combo: str, board: List[str]) -> str:
    """Evaluate a SPECIFIC combo against the board with exact suit matching.

    P0-2 fix: this replaces the probabilistic class-level approach.
    Each combo is evaluated deterministically — does it make a flush,
    does it have a flush draw, does it block the nut flush?

    Returns one of: flush, nut_flush_draw, strong_draws, made_hands,
                    weak_draws, air, premium
    """
    from models.range_preflop import PREFLOP_HAND_STRENGTH

    combo_class = _combo_to_class(combo)
    base_strength = PREFLOP_HAND_STRENGTH.get(combo_class, 0.35)

    if len(board) < 3:
        if base_strength >= 0.75:
            return "premium"
        elif base_strength >= 0.60:
            return "made_hands"
        elif base_strength >= 0.45:
            return "strong_draws"
        elif base_strength >= 0.30:
            return "weak_draws"
        return "air"

    # Parse combo suits and ranks
    s1, s2 = combo[1], combo[3]
    r1, r2 = combo[0], combo[2]

    # Board suit analysis
    board_suits = [c[1] for c in board]
    suit_counts = Counter(board_suits)
    dominant_suit, dominant_count = suit_counts.most_common(1)[0]

    # --- Flush evaluation ---
    if dominant_count >= 3:
        # Does this specific combo make a flush?
        if s1 == dominant_suit and s2 == dominant_suit:
            # Both cards match the flush suit → made flush
            if base_strength >= 0.45:
                return "flush"
            return "nut_flush_draw"

        # Does this combo have the nut flush blocker?
        if s1 == dominant_suit or s2 == dominant_suit:
            # One card of the flush suit → blocker
            if base_strength >= 0.60:
                return "made_hands"  # Strong made hand + blocker
            if base_strength >= 0.40:
                return "strong_draws"
            return "weak_draws"

        # No flush interaction
        if base_strength >= 0.75:
            return "premium"
        elif base_strength >= 0.60:
            return "made_hands"
        elif base_strength >= 0.45:
            return "strong_draws"
        elif base_strength >= 0.30:
            return "weak_draws"
        return "air"

    elif dominant_count == 2:
        # 2-flush board: flush draw possible
        if s1 == dominant_suit and s2 == dominant_suit:
            if base_strength >= 0.45:
                return "nut_flush_draw"
            return "strong_draws"
        if s1 == dominant_suit or s2 == dominant_suit:
            # One flush card + one off → backdoor or weak draw
            if base_strength >= 0.50:
                return "strong_draws"
            return "weak_draws"

    # --- Straight potential ---
    if _combo_straight_potential(combo, board):
        if base_strength >= 0.50:
            return "strong_draws"
        return "weak_draws"

    # --- Default: preflop strength ---
    if base_strength >= 0.75:
        return "premium"
    elif base_strength >= 0.60:
        return "made_hands"
    elif base_strength >= 0.45:
        return "strong_draws"
    elif base_strength >= 0.30:
        return "weak_draws"
    return "air"


def _combo_straight_potential(combo: str, board: List[str]) -> bool:
    """Check if this combo+board has straight potential."""
    r1_idx = RANK_INDEX.get(combo[0], -1)
    r2_idx = RANK_INDEX.get(combo[2], -1)
    board_indices = [RANK_INDEX.get(c[0], -1) for c in board if c[0] in RANK_INDEX]

    if r1_idx < 0 or r2_idx < 0 or len(board_indices) < 3:
        return False

    all_ranks = sorted(set(board_indices + [r1_idx, r2_idx]))
    for i in range(len(all_ranks) - 4):
        if all_ranks[i + 4] - all_ranks[i] <= 4:
            hand_in = sum(1 for r in (r1_idx, r2_idx)
                         if all_ranks[i] <= r <= all_ranks[i + 4])
            if hand_in >= 1:
                return True
    return False
