"""CurrentHandRangeUpdater: dynamic range narrowing by street action.

Range is tracked at combo level (e.g. 'AsKs') with proper card removal.
EquityModel._combinations_for_hand supports 4-char combo keys directly.
"""

import os
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from config import Config

# Module-level config reference for re-raise freq blending threshold
_RERAISE_CFG = Config()

RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"

# Fixed combo counts per hand class type
COMBOS_PER_CLASS = {
    2: 6,   # pocket pair: 6 combos
    "s": 4,  # suited: 4 combos
    "o": 12, # offsuit: 12 combos
}

# Hand categories used in all multiplier tables
HAND_CATEGORIES = [
    "nuts", "flush", "premium", "strong_made", "made_hands", "one_pair",
    "nut_flush_draw", "strong_draws", "weak_draws", "air",
]

# ---------------------------------------------------------------------------
# Default action multipliers (hand-tuned, overridable via data/ .npz)
# ---------------------------------------------------------------------------

DEFAULT_ACTION_MULTIPLIERS = {
    # check: strong hands slow-play → lower weight for strong categories
    "check": {
        "nuts": 0.5, "premium": 0.7, "flush": 0.8,
        "strong_made": 0.75, "made_hands": 0.85, "one_pair": 0.9,
    },

    # bet (normal pot): air/weak less likely, made hands more likely
    "bet": {
        "air": 0.5, "weak_draws": 0.8, "one_pair": 1.0,
        "made_hands": 1.1, "strong_draws": 1.15,
        "nut_flush_draw": 1.2, "strong_made": 1.2,
        "premium": 1.05, "flush": 1.0, "nuts": 0.9,
    },

    # bet in limp pot: aggression more informative
    "bet_limp": {
        "air": 0.25, "weak_draws": 0.5, "one_pair": 1.0,
        "made_hands": 1.15, "strong_draws": 1.2,
        "nut_flush_draw": 1.25, "strong_made": 1.3,
        "premium": 1.1, "flush": 1.05, "nuts": 0.9,
    },

    # raise (normal): strongly weights toward stronger hands
    "raise": {
        "air": 0.2, "weak_draws": 0.4, "one_pair": 0.8,
        "made_hands": 1.2, "strong_draws": 1.3,
        "nut_flush_draw": 1.35, "strong_made": 1.35,
        "premium": 1.4, "flush": 1.5, "nuts": 1.6,
    },

    # raise in limp pot: even more informative
    "raise_limp": {
        "air": 0.08, "weak_draws": 0.2, "one_pair": 0.5,
        "made_hands": 1.3, "strong_draws": 1.4,
        "nut_flush_draw": 1.45, "strong_made": 1.5,
        "premium": 1.6, "flush": 1.7, "nuts": 1.8,
    },

    # all_in on turn
    "all_in_turn": {
        "air": 0.05, "weak_draws": 0.15, "one_pair": 0.5,
        "made_hands": 1.3, "strong_draws": 1.4,
        "nut_flush_draw": 1.45, "strong_made": 1.4,
        "premium": 1.5, "flush": 1.6, "nuts": 1.7,
    },

    # all_in on river/default
    "all_in_default": {
        "air": 0.02, "weak_draws": 0.1, "one_pair": 0.4,
        "made_hands": 1.3, "nut_flush_draw": 1.35,
        "strong_made": 1.4, "premium": 1.5,
        "flush": 1.6, "nuts": 1.7,
    },

    # all_in in limp pot
    "all_in_limp": {
        "air": 0.01, "weak_draws": 0.05, "one_pair": 0.3,
        "made_hands": 1.5, "strong_draws": 1.5,
        "nut_flush_draw": 1.6, "strong_made": 1.6,
        "premium": 1.8, "flush": 2.0, "nuts": 2.2,
    },

    # Post-raise multipliers (opponent raises after hero's action)
    "post_raise": {
        "air": 0.03, "weak_draws": 0.06, "one_pair": 0.15,
        "made_hands": 1.0, "strong_draws": 1.1,
        "nut_flush_draw": 1.2, "strong_made": 1.5,
        "premium": 2.0, "flush": 2.2, "nuts": 2.5,
    },

    # Post-raise in limp pot
    "post_raise_limp": {
        "air": 0.02, "weak_draws": 0.04, "one_pair": 0.12,
        "made_hands": 1.1, "strong_draws": 1.2,
        "nut_flush_draw": 1.3, "strong_made": 1.7,
        "premium": 2.5, "flush": 2.8, "nuts": 3.0,
    },
}


def _load_multipliers(data_dir: str) -> Dict[str, Dict[str, float]]:
    """Try to load optimized multipliers from data/action_multipliers.npz.

    Falls back to DEFAULT_ACTION_MULTIPLIERS if the file doesn't exist.
    """
    path = os.path.join(data_dir, "action_multipliers.npz")
    if not os.path.exists(path):
        return dict(DEFAULT_ACTION_MULTIPLIERS)

    try:
        import numpy as np
        data = dict(np.load(path))
        result = {}
        for table_name, defaults in DEFAULT_ACTION_MULTIPLIERS.items():
            table = {}
            for cat in HAND_CATEGORIES:
                key = f"{table_name}_{cat}"
                table[cat] = float(data.get(key, defaults.get(cat, 1.0)))
            result[table_name] = table
        return result
    except Exception:
        return dict(DEFAULT_ACTION_MULTIPLIERS)


DATA_DIR = os.environ.get("BOT_DATA_DIR",
                          os.path.join(os.path.dirname(__file__), "..", "data"))
ACTION_MULTIPLIERS = _load_multipliers(DATA_DIR)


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

    def reset_all(self):
        self._ranges.clear()
        self._cursor.clear()
        self._last_board_len.clear()

    def init_range(self, opponent_id: str, base_range: Dict[str, float]) -> OpponentRange:
        r = OpponentRange(
            primary_opponent_id=opponent_id,
            base_range=dict(base_range),
            weighted_combos=dict(base_range),
        )
        self._ranges[opponent_id] = r
        self._cursor[opponent_id] = 0
        self._last_board_len[opponent_id] = 0
        return r

    def get_range(self, opponent_id: str) -> Optional[OpponentRange]:
        return self._ranges.get(opponent_id)

    def apply_action_log(self, opponent_id: str, ctx, profile_confidence: str,
                          re_raise_freq: float = 0.15):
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

        # P1 fix: build street boundaries from betting-round reconstruction
        street_map = _build_street_map(ctx.action_log, ctx.players, pf_end)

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

            if i < pf_end:
                street = "preflop"
            else:
                street = street_map.get(i, ctx.street)

            new_actions.append((street, action, i))

        # Fix 5.1-10a: Detect limp pot (no preflop raiser).
        # In limp pots, postflop aggression is more informative because
        # no one showed strength preflop — range must narrow faster.
        is_limp = getattr(ctx, 'last_aggressor_seat', None) is None

        # --- Process new actions ---
        for street, action, idx in new_actions:
            self.update_from_action(opponent_id, street, action,
                                     ctx.board_texture, profile_confidence, ctx,
                                     is_limp=is_limp, re_raise_freq=re_raise_freq)

        self._cursor[opponent_id] = len(ctx.action_log)

    def update_from_action(self, opponent_id: str, street: str, action: str,
                           board_texture: dict, profile_confidence: str,
                           ctx, is_limp: bool = False,
                           re_raise_freq: float = 0.15) -> Optional[OpponentRange]:
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return None

        event = self._build_event(street, action, board_texture)
        r.update_events.append(event)

        # 5.3.0: Snapshot pre-action combos for re-raise freq blending
        pre_action_combos = dict(r.weighted_combos) if r.weighted_combos else {}

        multiplier_map = self._action_multipliers(street, action, board_texture,
                                                    is_limp=is_limp)
        if multiplier_map:
            if r._is_combo_level:
                r.weighted_combos = self._apply_combo_multipliers(
                    r.weighted_combos, multiplier_map, ctx.board
                )
            else:
                r.weighted_combos = self._apply_class_multipliers(
                    r.weighted_combos, multiplier_map, ctx.board
                )

        # 5.2.8: When opponent raises on any postflop street, it signals
        # significant strength. Narrow range to avoid escalation traps.
        # Previously only applied to turn/river — now includes flop.
        if action == "raise" and street in ("flop", "turn", "river"):
            tight_mult = self._post_raise_multipliers(is_limp)
            if r._is_combo_level:
                r.weighted_combos = self._apply_combo_multipliers(
                    r.weighted_combos, tight_mult, ctx.board
                )
            else:
                r.weighted_combos = self._apply_class_multipliers(
                    r.weighted_combos, tight_mult, ctx.board
                )

        r.range_strength_summary = self._classify_strength(r, street)
        r.confidence = self._compute_confidence(r, profile_confidence, street, action)
        self._normalize(r)

        # 5.3.0: Re-raise frequency-aware blending (Pav v7.7 Phase 2a)
        # A 100%-raiser's raise signals nothing => keep base_range (no narrowing).
        # A normal raiser (<=15%) => full narrowing preserved.
        if (_RERAISE_CFG.enable_reraise_freq_blending and
                action in ("raise", "all_in") and street in ("flop", "turn", "river") and
                r.weighted_combos and pre_action_combos):
            excess = max(0.0, re_raise_freq - _RERAISE_CFG.reraise_normal_threshold)
            w = max(0.0, 1.0 - excess / (1.0 - _RERAISE_CFG.reraise_normal_threshold))
            if w < 0.999:
                all_combos = set(r.weighted_combos) | set(pre_action_combos)
                blended = {}
                for combo in all_combos:
                    post_w = r.weighted_combos.get(combo, 0.0)
                    pre_w = pre_action_combos.get(combo, 0.0)
                    blended[combo] = post_w * w + pre_w * (1.0 - w)
                r.weighted_combos = blended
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

    def _action_multipliers(self, street, action, board_texture,
                            is_limp: bool = False) -> Dict[str, float]:
        """Return multipliers from loaded table (or defaults if no override).

        Table keys: check, bet, bet_limp, raise, raise_limp,
                    all_in_turn, all_in_default, all_in_limp
        """
        M = ACTION_MULTIPLIERS

        if action == "check":
            return M.get("check", {})

        if action == "bet":
            return M.get("bet_limp", {}) if is_limp else M.get("bet", {})

        if action == "raise":
            return M.get("raise_limp", {}) if is_limp else M.get("raise", {})

        if action == "all_in":
            if is_limp:
                return M.get("all_in_limp", {})
            if street == "turn":
                return M.get("all_in_turn", {})
            return M.get("all_in_default", {})

        return {}

    def _post_raise_multipliers(self, is_limp: bool = False) -> Dict[str, float]:
        """When opponent re-raises after hero's action, heavily weight toward strength."""
        M = ACTION_MULTIPLIERS
        if is_limp:
            return M.get("post_raise_limp", M.get("post_raise", {}))
        return M.get("post_raise", {})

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

def _build_street_map(action_log, players, pf_end):
    """Reconstruct postflop betting-round boundaries.

    Handles short all-in (doesn't reopen action) and players who folded
    in earlier rounds. A round ends when all participating players have
    responded to the last full raise/bet.

    Returns dict mapping action_log index → street name.
    """
    # Use ALL original players (including currently folded ones) so
    # their earlier actions still count toward round structure.
    all_seats = {int(p["seat"]) for p in players}
    folded = set()
    all_in = set()
    current_bet = 0
    last_full_raise = 100  # BB = minimum raise size

    # Process preflop
    for j in range(pf_end):
        entry = action_log[j]
        seat = int(entry.get("seat", -1))
        action = entry.get("action", "")
        amount = entry.get("amount", 0) or 0
        if action == "fold":
            folded.add(seat)
        elif action == "all_in":
            all_in.add(seat)
            if amount > current_bet:
                actual_raise = amount - current_bet
                if actual_raise >= last_full_raise:
                    last_full_raise = actual_raise
                current_bet = amount
        elif action in ("raise", "bet"):
            if amount > current_bet:
                actual_raise = amount - current_bet
                if actual_raise >= last_full_raise:
                    last_full_raise = max(last_full_raise, actual_raise)
                current_bet = amount

    # P1 fix: reset bet state for new street (engine resets per street)
    current_bet = 0
    last_full_raise = 100
    participating = all_seats - all_in
    pending = set(participating - folded)
    street_names = ["flop", "turn", "river"]
    street_idx = 0
    result = {}

    for j in range(pf_end, len(action_log)):
        entry = action_log[j]
        seat = int(entry.get("seat", -1))
        action = entry.get("action", "")
        amount = entry.get("amount", 0) or 0

        # Players not in original hand: skip
        if seat not in all_seats:
            continue
        # Players who already folded: skip (their seat remains in
        # 'participating' for round structure but they don't act)
        if seat in folded:
            continue

        result[j] = street_names[min(street_idx, 2)]

        if action == "fold":
            folded.add(seat)
            # Remove from pending, but their future absences don't block
        elif action in ("check", "call"):
            # Consume their obligation in this round
            pass
        elif action in ("raise", "bet"):
            if amount > current_bet:
                actual_raise = amount - current_bet
                if actual_raise >= last_full_raise:
                    # Full raise: reopens action for non-folded, non-all-in players
                    last_full_raise = actual_raise
                    pending = set(participating - folded - all_in - {seat})
                current_bet = amount
        elif action == "all_in":
            if amount > current_bet:
                actual_raise = amount - current_bet
                if actual_raise >= last_full_raise:
                    # Full all-in: reopens action
                    last_full_raise = actual_raise
                    pending = set(participating - folded - all_in - {seat})
                # Short all-in: does NOT reopen.
                # all_in player is removed from pending below.
                current_bet = amount
            all_in.add(seat)

        # Remove this player from pending (they've acted)
        pending.discard(seat)

        if not pending:
            street_idx += 1
            pending = set(participating - folded - all_in)
            current_bet = 0
            last_full_raise = 100

    return result


def _expand_to_combos(class_range: Dict[str, float],
                       unavailable: Set[str]) -> Dict[str, float]:
    """Expand hand classes to specific combos preserving equity model semantics.

    Each legal combo inherits the class frequency directly (not divided).
    This matches EquityModel._vs_range behavior where each combo in a class
    gets the full class weight. Blocked combos are silently removed,
    reducing the class's total probability mass — card removal works
    because blocked combos simply don't exist.

    Example: {"AA": 1.0, "AKo": 1.0} with no card removal →
      AA: 6 combos × 1.0, AKo: 12 combos × 1.0.
      After normalization: AA = 6/18 = 1/3, AKo = 12/18 = 2/3.
      Ratio AA:AKo = 1:2 (same as equity model).

    With hero holding AsAh (card removal):
      AA: 1 combo × 1.0, AKo: ~4 combos × 1.0.
      After normalization: AA = 1/5 = 0.2, AKo = 4/5 = 0.8.
      Ratio AA:AKo = 1:4 (card removal correctly de-emphasizes AA).
    """
    result: Dict[str, float] = {}
    for hand_class, weight in class_range.items():
        combos = _class_to_combo_strings(hand_class, unavailable)
        for c in combos:
            result[c] = result.get(c, 0.0) + weight
    return result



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
    """Evaluate a specific combo against the board using eval7.

    P1 fix: uses actual 7-card hand evaluation (eval7.evaluate), not
    heuristic suit counting. Correctly identifies two pair, straight,
    flush, full house, etc. on ALL streets.
    Draw classification only applied on flop/turn (board < 5 cards).
    On river, classification is purely based on made hand strength.
    """
    from models.range_preflop import PREFLOP_HAND_STRENGTH

    combo_class = _combo_to_class(combo)
    base_strength = PREFLOP_HAND_STRENGTH.get(combo_class, 0.35)

    if len(board) < 3:
        return _base_category(base_strength)

    is_river = len(board) >= 5

    # Evaluate actual made hand via eval7
    try:
        import eval7
        combo_cards = [eval7.Card(combo[0:2]), eval7.Card(combo[2:4])]
        board_cards = [eval7.Card(c) for c in board]
        score = eval7.evaluate(combo_cards + board_cards)
        hand_type_str = str(eval7.handtype(score))
    except Exception:
        return _base_category(base_strength)

    HAND_VALUE = {
        "High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3,
        "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7,
        "Straight Flush": 8,
    }
    made_rank = HAND_VALUE.get(hand_type_str, 0)

    # ---- Compute draw potential (before board-only check) ----
    s1, s2 = combo[1], combo[3]
    board_suits_list = [c[1] for c in board]
    suit_counts = Counter(board_suits_list)
    dominant_suit, dominant_count = suit_counts.most_common(1)[0]
    hero_matches = (1 if s1 == dominant_suit else 0) + (1 if s2 == dominant_suit else 0)

    has_flush_draw = (dominant_count >= 3 and hero_matches == 1) or \
                     (dominant_count >= 2 and hero_matches == 2)
    nut_blocker = (s1 == dominant_suit and combo[0] == "A") or \
                  (s2 == dominant_suit and combo[2] == "A")
    flush_draw_cat = "nut_flush_draw" if (nut_blocker or base_strength >= 0.55) else "strong_draws"
    has_straight_draw = _combo_straight_draw(combo, board)
    straight_draw_cat = "strong_draws" if base_strength >= 0.50 else "weak_draws"

    # ---- P1 fix: board-only contribution check for ALL made hands ----
    # On river, kicker-only improvements to paired board hands are still air
    # for range bucketing. Pocket pairs or cards paired with the board must
    # improve the score to count; straights and flushes can improve by rank.
    hole_improves = True
    if is_river:
        try:
            board_only_cards = [eval7.Card(c) for c in board]
            board_score = eval7.evaluate(board_only_cards)
            board_type_str = str(eval7.handtype(board_score))
            if hand_type_str != board_type_str:
                hole_improves = True
            elif made_rank in (4, 5, 8):
                hole_improves = score > board_score
            else:
                board_ranks = set(c[0] for c in board)
                contributes_to_group = (
                    combo[0] == combo[2] or
                    combo[0] in board_ranks or
                    combo[2] in board_ranks
                )
                hole_improves = contributes_to_group and score > board_score
        except Exception:
            hole_improves = True

    if not hole_improves:
        return "air"

    # On flop/turn: check if the board already has the same hand strength
    # without hole cards. Use rank-count heuristic for < 5 card boards.
    if not is_river:
        board_rank_counts = Counter(c[0] for c in board)
        board_max = max(board_rank_counts.values()) if board_rank_counts else 0
        if board_max >= 4:
            board_only_rank = 7  # quads
        elif board_max == 3:
            board_only_rank = 3  # trips
        elif board_max == 2:
            pairs = sum(1 for c in board_rank_counts.values() if c == 2)
            board_only_rank = 2 if pairs >= 2 else 1  # two pair or pair
        else:
            board_only_rank = 0  # high card

        if made_rank == board_only_rank:
            # Same rank: check if hole cards improve within the category
            board_ranks = set(c[0] for c in board)
            if combo[0] == combo[2]:
                # P1 fix: pocket pair only helps if its rank improves the board
                pair_idx = RANK_INDEX.get(combo[0], -1)
                if made_rank >= 3:
                    hole_contributes = False  # trips+: pocket pair can't help
                elif made_rank == 2:
                    # Two pair: pocket pair improves if > board's lower pair
                    board_pairs = sorted(
                        [RANK_INDEX.get(r, -1) for r, c in board_rank_counts.items() if c >= 2],
                        reverse=True
                    )
                    lower_pair = min(board_pairs) if len(board_pairs) >= 2 else max(board_pairs) if board_pairs else -1
                    hole_contributes = pair_idx > lower_pair
                else:
                    hole_contributes = True  # pair: pocket pair always contributes
            else:
                hole_contributes = (combo[0] in board_ranks or
                                    combo[2] in board_ranks)
            if not hole_contributes:
                # P1 fix: return actual draw category, not hardcoded weak_draws
                if has_flush_draw:
                    return flush_draw_cat
                if has_straight_draw:
                    return straight_draw_cat
                return "air"

    # ---- Granular made-hand classification ----
    # Categories: nuts (FH+), flush (flush), premium (straight+),
    #   strong_made (trips), made_hands (two pair), one_pair (pair)
    # Draws: nut_flush_draw, strong_draws, weak_draws. Air: nothing.

    if made_rank >= 6:
        return "nuts"
    if made_rank >= 5:
        return "flush"

    # Board-only check already handled above → all remaining hands
    # have genuine hole-card contribution.

    # River: no draws; made hand only
    if is_river:
        if made_rank >= 4:
            return "premium"
        elif made_rank >= 3:
            return "strong_made"
        elif made_rank >= 2:
            return "made_hands"
        elif made_rank >= 1:
            return "one_pair"
        return "air"

    # Flop/turn: made hand + possible draw
    if made_rank >= 4:
        return "premium"
    if made_rank >= 3:
        return "strong_made"
    if made_rank >= 2:
        if has_flush_draw or has_straight_draw:
            return "strong_made"
        return "made_hands"
    if made_rank >= 1:
        if has_flush_draw:
            return flush_draw_cat
        if has_straight_draw:
            return straight_draw_cat
        return "one_pair"

    # High card only → check for draws
    if has_flush_draw:
        return flush_draw_cat
    if has_straight_draw:
        return straight_draw_cat
    return _base_category(base_strength)


def _base_category(base_strength: float) -> str:
    if base_strength >= 0.75:
        return "premium"
    elif base_strength >= 0.60:
        return "made_hands"
    elif base_strength >= 0.45:
        return "strong_draws"
    elif base_strength >= 0.30:
        return "weak_draws"
    return "air"


def _combo_straight_draw(combo: str, board: List[str]) -> bool:
    """P1 fix: detect straight DRAWS using unique ranks.

    Checks all 5-rank straight windows. A draw exists when 4+ unique
    ranks from hand+board fall within a 5-consecutive-rank window, with
    at least one hand card contributing. Uses unique ranks to avoid
    false positives from paired cards (e.g., 8s8d on 65K).
    """
    r1_idx = RANK_INDEX.get(combo[0], -1)
    r2_idx = RANK_INDEX.get(combo[2], -1)
    if r1_idx < 0 or r2_idx < 0:
        return False

    # Collect unique rank indices from hand and board
    hand_ranks = {r1_idx, r2_idx}
    board_ranks = set()
    for c in board:
        idx = RANK_INDEX.get(c[0], -1)
        if idx >= 0:
            board_ranks.add(idx)

    if len(board_ranks) < 2:
        return False

    all_unique = hand_ranks | board_ranks

    # Standard windows: 2-6..9-K (rank indices 1-5 .. 8-12)
    for low in range(8):  # window starts at rank index low+1
        window = set(range(low + 1, low + 6))  # e.g., {1,2,3,4,5}
        in_window = all_unique & window
        hand_in = hand_ranks & window
        if len(in_window) >= 4 and len(hand_in) >= 1:
            return True

    # High straight: T-J-Q-K-A (indices 8,9,10,11,12)
    high_window = {8, 9, 10, 11, 12}
    in_high = all_unique & high_window
    hand_in_high = hand_ranks & high_window
    if len(in_high) >= 4 and len(hand_in_high) >= 1:
        return True

    # P1 fix: wheel A-2-3-4-5 (rank indices 12, 0, 1, 2, 3)
    wheel_window = {12, 0, 1, 2, 3}
    in_wheel = all_unique & wheel_window
    hand_in_wheel = hand_ranks & wheel_window
    if len(in_wheel) >= 4 and len(hand_in_wheel) >= 1:
        return True

    return False
