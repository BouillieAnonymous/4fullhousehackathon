"""DecisionContext: the single source of truth for the current decision point.

5.0 design principle: StateParser does NO value judgment. It only transforms
engine state into typed, pre-computed fields that downstream modules consume.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from config import Config

BIG_BLIND = 100
RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"

PREFLOP_HAND_STRENGTH = {
    "AA": 0.85, "KK": 0.82, "QQ": 0.80, "JJ": 0.77, "TT": 0.75,
    "99": 0.72, "88": 0.69, "77": 0.66, "66": 0.63, "55": 0.60,
    "44": 0.57, "33": 0.54, "22": 0.51,
    "AKs": 0.67, "AQs": 0.66, "AJs": 0.65, "ATs": 0.63, "A9s": 0.60,
    "A8s": 0.58, "A7s": 0.56, "A6s": 0.55, "A5s": 0.60, "A4s": 0.57,
    "A3s": 0.55, "A2s": 0.53,
    "KQs": 0.63, "KJs": 0.61, "KTs": 0.59, "K9s": 0.56,
    "QJs": 0.60, "QTs": 0.58, "JTs": 0.57, "T9s": 0.53, "98s": 0.50,
    "87s": 0.48, "76s": 0.46, "65s": 0.44, "54s": 0.42,
    "AKo": 0.65, "AQo": 0.63, "AJo": 0.60, "ATo": 0.57, "A9o": 0.53,
    "A8o": 0.50, "A7o": 0.48, "A5o": 0.55, "A4o": 0.51,
    "KQo": 0.60, "KJo": 0.57, "KTo": 0.54, "QJo": 0.55, "QTo": 0.52,
    "JTo": 0.53, "T9o": 0.48, "98o": 0.45, "87o": 0.42,
}


@dataclass
class DecisionContext:
    """All parsed information for a single decision point.

    This is the central data structure passed through the entire pipeline.
    No module should read raw engine state — they read from this context.
    """
    # Raw reference (for rng seeding and diagnostics only)
    state: dict = field(repr=False)

    # Core identifiers
    street: str = "preflop"
    hero_seat: int = 0
    hero_id: str = ""

    # Cards
    cards: List[str] = field(default_factory=list)
    board: List[str] = field(default_factory=list)

    # Pot & betting
    pot: int = 0
    current_bet: int = 0
    min_raise_to: int = 0
    owed: int = 0
    can_check: bool = False
    stack: int = 0
    bet_this_street: int = 0

    # Players
    players: List[dict] = field(default_factory=list)
    action_log: List[dict] = field(default_factory=list)
    preflop_log: List[dict] = field(default_factory=list)
    match_action_log: List[dict] = field(default_factory=list)
    active_opponents: int = 1

    # Position & scenario
    position: str = "LJ"
    in_position: bool = False
    hand_key: str = ""
    scenario: str = "open"
    last_aggressor_seat: Optional[int] = None
    last_aggressor_id: Optional[str] = None

    # Derived state (5.0: computed once, consumed everywhere)
    spr: float = 0.0
    effective_stack: int = 0
    stack_regime: str = "mid"
    is_preflop_aggressor: bool = False
    board_texture: dict = field(default_factory=dict)

    # --- Properties ---
    @property
    def stack_bb(self) -> float:
        return self.stack / float(BIG_BLIND)

    @property
    def effective_owed(self) -> int:
        return min(self.owed, self.stack)

    @property
    def pot_odds(self) -> float:
        if self.effective_owed <= 0:
            return 0.0
        callable_pot = self.pot - max(0, self.owed - self.effective_owed)
        return self.effective_owed / float(max(1, callable_pot + self.effective_owed))

    def action_risk_fraction(self, action: dict) -> float:
        """What fraction of effective stack does this action commit?"""
        if action.get("action") == "all_in":
            additional = self.stack
        elif action.get("action") == "raise":
            additional = max(0, int(action.get("amount", 0) or 0) - self.bet_this_street)
            additional = min(additional, self.stack)
        elif action.get("action") == "call":
            additional = self.effective_owed
        else:
            return 0.0
        effective_stack = max(1, self.stack + self.bet_this_street)
        return additional / float(effective_stack)

    def preflop_equity_estimate(self) -> float:
        return PREFLOP_HAND_STRENGTH.get(self.hand_key, 0.35)

    @classmethod
    def from_state(cls, state: dict, cfg: Config) -> "DecisionContext":
        """Parse raw engine state into a DecisionContext."""
        players = list(state.get("players", []))
        hero_seat = int(state.get("seat_to_act", 0) or 0)
        hero_id = next(
            (p.get("bot_id", cfg.bot_name) for p in players
             if int(p.get("seat", -1)) == hero_seat),
            cfg.bot_name,
        )
        cards = list(state.get("your_cards", []))
        board = list(state.get("community_cards", []))
        action_log = list(state.get("action_log", []))
        street = str(state.get("street", "preflop"))
        preflop_log = _extract_preflop_log(players, action_log, street)
        active_opponents = sum(
            1 for p in players
            if int(p.get("seat", -1)) != hero_seat and not p.get("is_folded", False)
        )
        position = _position_label(players, action_log, hero_seat)
        scenario, aggressor_seat = _preflop_scenario(preflop_log, hero_seat)
        aggressor_id = next(
            (p.get("bot_id") for p in players if int(p.get("seat", -1)) == aggressor_seat),
            None,
        )
        stack = int(state.get("your_stack", 0) or 0)
        pot = max(1, int(state.get("pot", 1) or 1))
        spr = stack / float(pot) if pot > 0 else 999.0
        sb = stack / float(BIG_BLIND)
        if sb < 20:
            reg = "short"
        elif sb > 60:
            reg = "deep"
        else:
            reg = "mid"

        # Effective stack: min of hero stack and largest opponent stack
        opp_stacks = [int(p.get("stack", 0) or 0) for p in players
                      if int(p.get("seat", -1)) != hero_seat and not p.get("is_folded", False)]
        effective_stack = min(stack, max(opp_stacks)) if opp_stacks else stack

        pf_raises = [e for e in preflop_log if int(e.get("seat", -1)) == hero_seat
                     and e.get("action") in ("raise", "all_in")]
        is_pfa = bool(pf_raises)

        texture = _board_texture(board)

        return cls(
            state=state, street=street, hero_seat=hero_seat, hero_id=hero_id,
            cards=cards, board=board, pot=pot,
            current_bet=int(state.get("current_bet", 0) or 0),
            min_raise_to=int(state.get("min_raise_to", 0) or 0),
            owed=int(state.get("amount_owed", 0) or 0),
            can_check=bool(state.get("can_check", False)),
            stack=stack,
            bet_this_street=int(state.get("your_bet_this_street", 0) or 0),
            players=players, action_log=action_log, preflop_log=preflop_log,
            match_action_log=list(state.get("match_action_log", [])),
            active_opponents=max(1, active_opponents),
            position=position, in_position=position in ("CO", "BTN"),
            hand_key=_hand_key(cards), scenario=scenario,
            last_aggressor_seat=aggressor_seat, last_aggressor_id=aggressor_id,
            spr=spr, effective_stack=effective_stack, stack_regime=reg,
            is_preflop_aggressor=is_pfa, board_texture=texture,
        )


def _hand_key(cards: List[str]) -> str:
    if len(cards) != 2:
        return ""
    r1, s1 = cards[0][0], cards[0][1]
    r2, s2 = cards[1][0], cards[1][1]
    if r1 == r2:
        return r1 + r2
    if RANK_INDEX.get(r1, -1) < RANK_INDEX.get(r2, -1):
        r1, r2, s1, s2 = r2, r1, s2, s1
    return r1 + r2 + ("s" if s1 == s2 else "o")


def _blind_seats(action_log):
    sb = bb = None
    for entry in action_log:
        act = entry.get("action")
        if act == "small_blind":
            sb = int(entry.get("seat", 0))
        elif act == "big_blind":
            bb = int(entry.get("seat", 0))
        if sb is not None and bb is not None:
            break
    return sb, bb


def _position_label(players, action_log, seat):
    n = max(2, len(players))
    small_blind, big_blind = _blind_seats(action_log)
    if big_blind is None:
        return "BTN" if seat == n - 1 else "LJ"
    if n == 2:
        return "BTN" if seat == small_blind else "BB"
    button = (big_blind - 2) % n
    offset = (seat - button) % n
    labels = {
        6: {0: "BTN", 1: "SB", 2: "BB", 3: "LJ", 4: "HJ", 5: "CO"},
        5: {0: "BTN", 1: "SB", 2: "BB", 3: "HJ", 4: "CO"},
        4: {0: "BTN", 1: "SB", 2: "BB", 3: "CO"},
        3: {0: "BTN", 1: "SB", 2: "BB"},
    }
    return labels.get(min(n, 6), {}).get(offset, "LJ")


def _extract_preflop_log(players, action_log, street):
    if street == "preflop":
        return action_log
    participating = {int(p.get("seat", -1)) for p in players}
    folded: Set[int] = set()
    all_in: Set[int] = set()
    pending = set(participating)
    result = []
    for entry in action_log:
        result.append(entry)
        act = entry.get("action")
        seat = int(entry.get("seat", -1))
        if act in ("small_blind", "big_blind"):
            continue
        if act == "fold":
            folded.add(seat)
            pending.discard(seat)
        elif act in ("check", "call"):
            pending.discard(seat)
        elif act == "all_in":
            all_in.add(seat)
            pending = participating - folded - all_in
        elif act == "raise":
            pending = participating - folded - all_in - {seat}
        if not pending:
            break
    return result


def _preflop_scenario(preflop_log, hero_seat):
    raises = [e for e in preflop_log if e.get("action") in ("raise", "all_in")]
    hero_raises = sum(1 for e in raises if int(e.get("seat", -1)) == hero_seat)
    opp_raises = [e for e in raises if int(e.get("seat", -1)) != hero_seat]
    last_seat = int(opp_raises[-1]["seat"]) if opp_raises else None
    if not opp_raises:
        return "open", None
    if len(opp_raises) == 1 and hero_raises == 0:
        return "face_open", last_seat
    if len(opp_raises) >= 2 and hero_raises == 0:
        return "face_cold_3bet", last_seat
    if len(opp_raises) == 1 and hero_raises >= 1:
        return "face_3bet", last_seat
    return "face_4bet_plus", last_seat


def _board_texture(board):
    if len(board) < 3:
        return {"wetness": 0, "paired": False, "monotone": False, "connected": False}
    sc = defaultdict(int)
    ranks = set()
    for card in board:
        sc[card[1]] += 1
        ranks.add(RANK_INDEX.get(card[0], -1))
    ms = max(sc.values()) if sc else 0
    ordered = sorted(ranks)
    conn = False
    if ordered and len(ordered) >= 3:
        for i in range(len(ordered) - 2):
            if ordered[i + 2] - ordered[i] <= 4:
                conn = True
                break
    wetness = 0
    if ms >= 4:
        wetness = 3
    elif ms == 3:
        wetness = 2
    elif ms == 2:
        wetness = 1
    if conn:
        wetness = min(3, wetness + 1)
    return {
        "wetness": wetness,
        "paired": len(board) >= 2 and len(set(c[0] for c in board)) < len(board),
        "monotone": ms >= 3,
        "connected": conn,
    }
