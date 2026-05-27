"""CurrentHandRangeUpdater: dynamic range narrowing by street action.

5.0's most important structural difference from 4.3. Instead of using the
same wide preflop range on the river, this module updates opponent ranges
based on their actions on each street.

The model:
- Start with preflop base range from RangePreflopModel
- Apply weight updates per street action
- Track range_strength and confidence
- Provide trace for diagnostics
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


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
        """P0-2: Clear all ranges at the start of a new hand."""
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
        """P0-2: Process all current-hand opponent actions to narrow their range.

        Iterates through ctx.action_log and calls update_from_action() for
        each opponent action. Preflop actions set the base range; postflop
        actions narrow it based on street and action type.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return

        pf_end = len(ctx.preflop_log)

        for i, entry in enumerate(ctx.action_log):
            seat = int(entry.get("seat", -1))
            action = entry.get("action", "")

            # Skip hero actions and non-actions
            if seat == ctx.hero_seat:
                continue
            if action in ("small_blind", "big_blind"):
                continue

            # Determine street for this action
            if i < pf_end:
                street = "preflop"
            else:
                # Postflop: use current street as approximation
                # A more precise implementation would track street transitions
                street = ctx.street

            # Map engine action names to range update categories
            mapped_action = action
            if action == "bet":
                mapped_action = "bet"

            if action in ("fold",):
                continue  # folds don't narrow range further

            self.update_from_action(opponent_id, street, mapped_action,
                                     ctx.board_texture, profile_confidence, ctx)

    def update_from_action(self, opponent_id: str, street: str, action: str,
                           board_texture: dict, profile_confidence: str,
                           ctx) -> Optional[OpponentRange]:
        """Apply a single action observation to narrow the opponent's range.

        Returns the updated range, or None if no range exists for this opponent.
        """
        r = self._ranges.get(opponent_id)
        if not r or r.is_empty:
            return None

        event = self._build_event(street, action, board_texture)
        r.update_events.append(event)

        # Apply weight multipliers based on action type
        multiplier_map = self._action_multipliers(street, action, board_texture)
        if multiplier_map:
            r.weighted_combos = self._apply_multipliers(
                r.weighted_combos, multiplier_map
            )

        # Update strength summary
        r.range_strength_summary = self._classify_strength(r, street)

        # Update confidence
        r.confidence = self._compute_confidence(r, profile_confidence, street, action)

        # Normalize weights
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

        Categories are: made_hands, strong_draws, weak_draws, air, premium
        """
        wetness = board_texture.get("wetness", 0)

        if action == "check":
            return {"premium": 0.7, "made_hands": 0.85}
        elif action == "bet":
            return {"air": 0.5, "weak_draws": 0.8, "made_hands": 1.1, "strong_draws": 1.15}
        elif action == "raise":
            return {"air": 0.2, "weak_draws": 0.4, "made_hands": 1.2, "strong_draws": 1.3,
                    "premium": 1.4}
        elif action == "all_in":
            if street == "turn":
                return {"air": 0.05, "weak_draws": 0.15, "made_hands": 1.3,
                        "strong_draws": 1.4, "premium": 1.5}
            else:  # river
                return {"air": 0.02, "weak_draws": 0.1, "made_hands": 1.3,
                        "premium": 1.5}
        return {}

    def _apply_multipliers(self, combos: Dict[str, float],
                           multipliers: Dict[str, float]) -> Dict[str, float]:
        """Apply category multipliers to combo weights."""
        result = {}
        for hand, weight in combos.items():
            category = _hand_category(hand)
            mult = multipliers.get(category, 1.0)
            new_weight = weight * mult
            if new_weight > 0.001:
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
        """Range confidence = f(history sample, current action strength, street).

        Strong current-hand signals (e.g., turn all-in) raise confidence
        even when historical profile is thin.
        """
        strong_actions = {"raise", "all_in"}
        if action in strong_actions and street in ("turn", "river"):
            # Strong signal → high confidence in range narrowness
            if profile_confidence in ("medium", "high"):
                return "high"
            return "medium"

        if profile_confidence == "high":
            return "high"
        elif profile_confidence == "medium":
            return "medium"
        return "low"


def _hand_category(hand: str) -> str:
    """Classify a hand string into a category for range updating.

    Uses PREFLOP_HAND_STRENGTH as a heuristic for hand quality.
    """
    from models.range_preflop import PREFLOP_HAND_STRENGTH
    strength = PREFLOP_HAND_STRENGTH.get(hand, 0.35)

    if strength >= 0.75:
        return "premium"
    elif strength >= 0.60:
        return "made_hands"
    elif strength >= 0.45:
        return "strong_draws"
    elif strength >= 0.30:
        return "weak_draws"
    return "air"
