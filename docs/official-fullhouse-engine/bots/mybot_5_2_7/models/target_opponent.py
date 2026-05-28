"""TargetOpponentResolver: identifies the primary opponent(s) for the current hand.

5.0 principle: 4.3 only reads opponent profiles when facing a preflop aggressor.
This module fixes that — it identifies the main opponent regardless of who
initiated the action, handling hero-open/opponent-call scenarios correctly.

Each opponent range must be tagged with the opponent it belongs to.
Multiway pots maintain multiple ranges rather than collapsing to one.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from core.context import _position_label


@dataclass
class TargetOpponent:
    """A resolved opponent with their position, role, and profile reference."""
    seat: int
    bot_id: str
    position: str = "LJ"
    role: str = "unknown"  # preflop_aggressor, caller, raiser, unknown
    is_primary: bool = False


class TargetOpponentResolver:
    """Identifies primary opponent(s) for equity and range computation.

    Priority rules (from plan section 8):
    1. Opponent who opened → main when facing open
    2. Opponent who called hero's open → main when hero is PFA
    3. Opponent who 3bet → main when facing 3bet
    4. Postflop raiser → main on later streets
    5. Multiway with no aggression → maintain all ranges
    """

    def resolve(self, ctx) -> List[TargetOpponent]:
        """Return all target opponents, with the primary one marked."""
        opponents = self._active_opponents(ctx)
        if not opponents:
            return []

        if len(opponents) == 1:
            opp = opponents[0]
            opp.is_primary = True
            opp.role = self._determine_role(ctx, opp)
            return [opp]

        # Multi-opponent: determine primary by aggression
        primary = self._find_primary(ctx, opponents)
        return opponents

    def primary(self, ctx) -> Optional[TargetOpponent]:
        resolved = self.resolve(ctx)
        for r in resolved:
            if r.is_primary:
                return r
        return resolved[0] if resolved else None

    def _active_opponents(self, ctx) -> List[TargetOpponent]:
        result = []
        for p in ctx.players:
            seat = int(p.get("seat", -1))
            if seat == ctx.hero_seat:
                continue
            if p.get("is_folded", False):
                continue
            bot_id = p.get("bot_id", f"opponent_{seat}")
            pos = _position_label(ctx.players, ctx.action_log, seat)
            result.append(TargetOpponent(seat=seat, bot_id=bot_id, position=pos))
        return result

    def _find_primary(self, ctx, opponents) -> Optional[TargetOpponent]:
        """Find the primary opponent using aggression hierarchy."""
        seats = {o.seat for o in opponents}

        # Rule 1: Postflop raiser (most recent raise on this street)
        if ctx.street != "preflop":
            street_actions = self._street_actions(ctx)
            for entry in reversed(street_actions):
                seat = int(entry.get("seat", -1))
                if seat in seats and entry.get("action") == "raise":
                    return self._mark_primary(opponents, seat, "raiser")

        # Rule 2: Last preflop aggressor
        if ctx.last_aggressor_seat and ctx.last_aggressor_seat in seats:
            role = "preflop_aggressor"
            return self._mark_primary(opponents, ctx.last_aggressor_seat, role)

        # Rule 3: Single caller when hero opened
        if ctx.scenario == "open" and ctx.is_preflop_aggressor:
            callers = [o for o in opponents if self._did_call_preflop(ctx, o)]
            if len(callers) == 1:
                return self._mark_primary(opponents, callers[0].seat, "caller")

        # Rule 4: First active opponent (fallback)
        if opponents:
            opponents[0].is_primary = True
            opponents[0].role = "first_active"
            return opponents[0]
        return None

    def _mark_primary(self, opponents, seat, role):
        for o in opponents:
            if o.seat == seat:
                o.is_primary = True
                o.role = role
            else:
                o.is_primary = False
        return next((o for o in opponents if o.seat == seat), None)

    def _determine_role(self, ctx, opponent):
        if ctx.last_aggressor_seat == opponent.seat:
            return "preflop_aggressor"
        if ctx.is_preflop_aggressor:
            return "caller"
        return "active"

    def _did_call_preflop(self, ctx, opponent) -> bool:
        for entry in ctx.preflop_log:
            if int(entry.get("seat", -1)) == opponent.seat:
                return entry.get("action") == "call"
        return False

    def _street_actions(self, ctx) -> List[dict]:
        """Extract actions for the current street only."""
        if ctx.street == "preflop":
            return ctx.preflop_log
        pf_end = len(ctx.preflop_log)
        return ctx.action_log[pf_end:]
