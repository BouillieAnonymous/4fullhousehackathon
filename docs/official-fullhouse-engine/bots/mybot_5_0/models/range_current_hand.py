"""CurrentHandRangeUpdater: dynamic range narrowing by street action.

Range is tracked at combo level (e.g. 'AsKs') with proper card removal.
EquityModel._combinations_for_hand supports 4-char combo keys directly.
"""

from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"

# Fixed combo counts per hand class type
COMBOS_PER_CLASS = {
    2: 6,   # pocket pair: 6 combos
    "s": 4,  # suited: 4 combos
    "o": 12, # offsuit: 12 combos
}


@dataclass
class RangeUpdateEvent:
    street: str
    action: str
    description: str
    strength_impact: float


@dataclass
class OpponentRange:
    primary_opponent_id: str = ""
    base_range: Dict[str, float] = field(default_factory=dict)
    weighted_combos: Dict[str, float] = field(default_factory=dict)
    update_events: List[RangeUpdateEvent] = field(default_factory=list)
    range_strength_summary: str = "unknown"
    confidence: str = "low"
    _is_combo_level: bool = False

    @property
    def is_empty(self) -> bool:
        return len(self.weighted_combos) == 0

    @property
    def total_weight(self) -> float:
        return sum(self.weighted_combos.values())


class CurrentHandRangeUpdater:

    def __init__(self):
        self._ranges: Dict[str, OpponentRange] = {}
        self._cursor: Dict[str, int] = {}
        self._last_board_len: Dict[str, int] = {}   # P1 fix: track board growth
        self._last_street: Dict[str, str] = {}       # P1 fix: track street transitions

    def reset_all(self):
        self._ranges.clear()
        self._cursor.clear()
        self._last_board_len.clear()
        self._last_street.clear()

    def init_range(self, opponent_id: str, base_range: Dict[str, float]) -> OpponentRange:
        r = OpponentRange(
            primary_opponent_id=opponent_id,
            base_range=dict(base_range),
            weighted_combos=dict(base_range),
        )
        self._ranges[opponent_id] = r
        self._cursor[opponent_id] = 0
        self._last_board_len[opponent_id] = 0
        self._last_street[opponent_id] = "preflop"
        return r

    def get_range(self, opponent_id: str) -> Optional[OpponentRange]:
        return self._ranges.get(opponent_id)

    def apply_action_log(self, opponent_id: str, ctx, profile_confidence: str):
        """Process only NEW opponent actions since last call.

        P0-1: cursor-based action tracking (no double-counting).
        P1-1: filters by opponent seat (no multiway pollution).
        P1-3: re-filters combos when board grows (turn/river card removal).
        P1-5: detects street transitions for correct street labeling.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return

        cursor = self._cursor.get(opponent_id, 0)
        pf_end = len(ctx.preflop_log)
        current_board_len = len(ctx.board)

        # Find opponent seat
        opp_seat = None
        for p in ctx.players:
            if p.get("bot_id") == opponent_id:
                opp_seat = int(p.get("seat", -1))
                break
        if opp_seat is None:
            return

        # --- P1 fix: Expand/re-filter combos on board changes ---
        unavailable = set(ctx.cards + ctx.board)
        prev_board_len = self._last_board_len.get(opponent_id, 0)

        if not r._is_combo_level and current_board_len >= 3:
            r.weighted_combos = _expand_to_combos(r.weighted_combos, unavailable)
            r._is_combo_level = True
            self._last_board_len[opponent_id] = current_board_len
        elif r._is_combo_level and current_board_len > prev_board_len:
            # P1-3 fix: board grew (turn/river), remove now-impossible combos
            r.weighted_combos = _filter_combos(r.weighted_combos, unavailable)
            self._normalize(r)
            self._last_board_len[opponent_id] = current_board_len

        # --- P1 fix: detect street transition ---
        prev_street = self._last_street.get(opponent_id, "preflop")
        street_changed = ctx.street != prev_street
        self._last_street[opponent_id] = ctx.street

        # --- Collect new actions ---
        new_actions = []
        for i in range(cursor, len(ctx.action_log)):
            entry = ctx.action_log[i]
            seat = int(entry.get("seat", -1))
            action = entry.get("action", "")

            if seat != opp_seat:
                continue
            if action in ("small_blind", "big_blind", "fold"):
                continue

            # P1-5 fix: street labeling with transition awareness
            if i < pf_end:
                street = "preflop"
            elif street_changed and i == cursor:
                # First new postflop action after street change → previous street
                street = _prev_street(ctx.street)
            else:
                street = ctx.street

            new_actions.append((street, action, i))

        # --- Process new actions ---
        for street, action, idx in new_actions:
            self.update_from_action(opponent_id, street, action,
                                     ctx.board_texture, profile_confidence, ctx)

        self._cursor[opponent_id] = len(ctx.action_log)

    def update_from_action(self, opponent_id: str, street: str, action: str,
                           board_texture: dict, profile_confidence: str,
                           ctx) -> Optional[OpponentRange]:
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
            ("river", "check"): -0.05, ("river", "bet"): 0.10,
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
        result = {}
        for hand, weight in combos.items():
            category, _ = _class_board_aware_category(hand, board)
            base_mult = multipliers.get(category, 1.0)
            new_weight = weight * max(0.01, base_mult)
            if new_weight > 0.0001:
                result[hand] = new_weight
        return result

    def _apply_combo_multipliers(self, combos, multipliers, board):
        if len(board) < 3:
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

    def _classify_strength(self, r, street):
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
# Combo expansion & filtering
# ---------------------------------------------------------------------------

def _expand_to_combos(class_range: Dict[str, float],
                       unavailable: Set[str]) -> Dict[str, float]:
    """Expand hand classes to specific combos with CORRECT card removal.

    P0 fix: per_combo = weight / TOTAL_COMBOS_IN_CLASS (not remaining).
    Blocked combos get zero weight → class total weight decreases.
    Example: AA has 6 total combos. Hero holds AA → only 1 combo remains.
    Each combo gets weight = 1.0 / 6 (not 1.0 / 1).
    Total AA weight = 1/6 ≈ 0.167 (correctly reduced).
    """
    result: Dict[str, float] = {}
    for hand_class, weight in class_range.items():
        total_combos = _class_total_combos(hand_class)
        if total_combos == 0:
            continue
        per_combo_weight = weight / total_combos

        combos = _class_to_combo_strings(hand_class, unavailable)
        for c in combos:
            result[c] = result.get(c, 0.0) + per_combo_weight
    return result


def _class_total_combos(hand_class: str) -> int:
    """Total possible combos for a hand class before card removal."""
    if len(hand_class) == 2:
        return 6  # pocket pair
    if len(hand_class) == 3:
        return 4 if hand_class[2] == "s" else 12
    return 0


def _filter_combos(combos: Dict[str, float],
                    unavailable: Set[str]) -> Dict[str, float]:
    """P1 fix: remove combos that are now impossible given new board cards."""
    result = {}
    for combo, weight in combos.items():
        if len(combo) >= 4:
            c1, c2 = combo[0:2], combo[2:4]
            if c1 not in unavailable and c2 not in unavailable:
                result[combo] = weight
        else:
            result[combo] = weight  # class-level, not filtered
    return result


def _class_to_combo_strings(hand_class: str, unavailable: Set[str]) -> List[str]:
    if len(hand_class) == 2:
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
        else:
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
    result: Dict[str, float] = {}
    for combo, weight in combos.items():
        cls = _combo_to_class(combo)
        result[cls] = result.get(cls, 0.0) + weight
    return result


def _combo_to_class(combo: str) -> str:
    if len(combo) != 4:
        return combo
    r1, s1, r2, s2 = combo[0], combo[1], combo[2], combo[3]
    if r1 == r2:
        return r1 + r2
    if RANK_INDEX.get(r1, -1) < RANK_INDEX.get(r2, -1):
        r1, r2, s1, s2 = r2, r1, s2, s1
    suited = "s" if s1 == s2 else "o"
    return r1 + r2 + suited


# ---------------------------------------------------------------------------
# Board-aware evaluation
# ---------------------------------------------------------------------------

def _class_board_aware_category(hand: str, board: List[str]) -> Tuple[str, float]:
    from models.range_preflop import PREFLOP_HAND_STRENGTH
    base_strength = PREFLOP_HAND_STRENGTH.get(hand, 0.35)
    if base_strength >= 0.75:
        return ("premium", 0.0)
    elif base_strength >= 0.60:
        return ("made_hands", 0.0)
    elif base_strength >= 0.45:
        return ("strong_draws", 0.0)
    elif base_strength >= 0.30:
        return ("weak_draws", 0.0)
    return ("air", 0.0)


def _combo_board_category(combo: str, board: List[str]) -> str:
    """Evaluate a specific combo against the board.

    P1 fix: uses correct flush detection logic.
    - 4+ board cards of suit X + 1 matching hole card = flush
    - 3 board cards of suit X + 2 matching hole cards = flush
    - 3 board cards of suit X + 1 matching hole card = flush draw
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

    s1, s2 = combo[1], combo[3]
    board_suits = [c[1] for c in board]
    suit_counts = Counter(board_suits)
    dominant_suit, dominant_count = suit_counts.most_common(1)[0]
    hero_matches = (1 if s1 == dominant_suit else 0) + (1 if s2 == dominant_suit else 0)

    # P1 fix: correct flush detection
    made_flush = False
    flush_draw = False
    nut_flush_blocker = (s1 == dominant_suit and combo[0] == "A") or \
                        (s2 == dominant_suit and combo[2] == "A")

    if dominant_count >= 4:
        # 4+ board cards of same suit: 1 matching hole card = flush
        made_flush = hero_matches >= 1
    elif dominant_count >= 3:
        # 3 board cards: 2 matching hole cards = flush, 1 = draw
        made_flush = hero_matches >= 2
        flush_draw = hero_matches == 1

    if made_flush:
        return "flush"

    if flush_draw:
        if nut_flush_blocker or (base_strength >= 0.55):
            return "nut_flush_draw"
        return "strong_draws"

    # 2-flush board: both hole cards matching = flush draw
    if dominant_count == 2 and hero_matches == 2:
        if base_strength >= 0.45:
            return "nut_flush_draw"
        return "strong_draws"

    # Straight potential
    if _combo_straight_potential(combo, board):
        if base_strength >= 0.50:
            return "strong_draws"
        return "weak_draws"

    # Default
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


def _prev_street(street: str) -> str:
    """Map: turn → flop, river → turn, flop/preflop → preflop."""
    if street == "river":
        return "turn"
    if street == "turn":
        return "flop"
    return "preflop"
