"""MyBot 4.1: 5-layer structured decision architecture.

Layers:
  1. Configuration (tunable params, range charts, thresholds)
  2. Context (DecisionContext, stack regime, board texture)
  3. Models (OpponentModel, RangeModel, EquityModel)
  4. Policies (Preflop / Flop / Turn / River)
  5. Modifiers (StrategyMixer, RiskPolicy, TournamentObjective)
  6. Output (Proposal, Actions, decide)
"""

import math
import random
import zlib
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import eval7


BOT_NAME = "MYBOT_4_1"
BOT_AVATAR = "robot_1"

BIG_BLIND = 100
STARTING_STACK = 10000
RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"
HAND_VALUE = {
    "High Card": 0, "Pair": 1, "Two Pair": 2, "Trips": 3,
    "Straight": 4, "Flush": 5, "Full House": 6, "Quads": 7,
    "Straight Flush": 8,
}


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

@dataclass(frozen=True)
class Config:
    # --- Preflop frequency controls ---
    open_frequency: float = 0.93
    threebet_frequency: float = 0.82
    fourbet_frequency: float = 0.90
    short_stack_frequency: float = 0.78
    field_widen_per_missing_player: float = 0.055
    small_open_threshold_bb: float = 2.35
    small_open_defend_boost: float = 1.30

    # --- Preflop sizing ---
    open_size_bb: float = 2.25
    threebet_size_ip: float = 3.35
    threebet_size_oop: float = 3.80
    fourbet_size: float = 2.30
    preflop_call_stack_cap: float = 0.19
    jam_stack_threshold_bb: float = 32.0
    threebet_call_threshold_pct: float = 0.13
    fourbet_commit_threshold: float = 0.25

    # --- Postflop simulation ---
    sims_flop: int = 100
    sims_turn: int = 130
    sims_river: int = 160

    # --- Postflop equity thresholds ---
    value_bet_equity: float = 0.64
    thin_value_equity: float = 0.55
    raise_equity: float = 0.80
    call_buffer: float = 0.045
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018
    risk_tax: float = 0.12

    # --- Postflop sizing ---
    value_size_flop: float = 0.68
    value_size_turn: float = 0.72
    value_size_river: float = 0.78
    thin_value_size: float = 0.38
    cbet_size: float = 0.42
    cbet_frequency: float = 0.54
    bluff_frequency_ip: float = 0.05
    bluff_frequency_oop: float = 0.02
    bluff_size: float = 0.55

    # --- Risk policy ---
    turn_raise_guard_risk: float = 0.30
    river_raise_guard_risk: float = 0.48
    guarded_turn_min_equity: float = 0.72
    guarded_river_min_equity: float = 0.78
    flop_multiway_raise_min_equity: float = 0.78
    preflop_allin_call_min_pair: int = 10  # TT+
    bust_avoidance_stack_fraction: float = 0.50
    cold_4bet_min_equity: float = 0.82
    short_stack_jam_min_rank: int = 3  # Trips+

    # --- Opponent model ---
    style_min_hands: int = 6
    aggressive_pfr_threshold: float = 0.42
    station_vpip_threshold: float = 0.48
    station_pfr_threshold: float = 0.20
    maniac_vpip_threshold: float = 0.52
    maniac_pfr_threshold: float = 0.40
    nit_vpip_threshold: float = 0.18
    nit_pfr_threshold: float = 0.10

    # --- Exploit adjustments ---
    k_value_size_vs_station: float = 1.25
    k_bluff_freq_vs_nit: float = 1.40
    k_fold_to_aggression: float = 0.85
    k_steal_vs_nit: float = 1.30

    # --- Tournament ---
    protect_lead_threshold_bb: float = 80.0
    recover_deficit_threshold_bb: float = 30.0


CONFIG = Config()


# ===========================================================================
# 2. RANGE CHARTS (Pav-level depth)
# ===========================================================================

def _expand_range(text: str) -> Dict[str, float]:
    result: Dict[str, float] = {}
    for token in text.split(","):
        part = token.strip()
        if not part:
            continue
        if len(part) >= 2 and part[0] == part[1]:
            if part.endswith("+"):
                first = RANK_INDEX[part[0]]
                for idx in range(first, len(RANKS)):
                    result[RANKS[idx] * 2] = 1.0
            elif "-" in part:
                ends = part.split("-")
                first = RANK_INDEX.get(ends[0][0], -1)
                last = RANK_INDEX.get(ends[1][0], -1)
                if first >= 0 and last >= 0:
                    for idx in range(min(first, last), max(first, last) + 1):
                        result[RANKS[idx] * 2] = 1.0
            else:
                result[part[:2]] = 1.0
            continue
        if len(part) < 3 or part[2] not in ("s", "o"):
            continue
        r1, r2, suitedness = part[0], part[1], part[2]
        if part.endswith("+"):
            low = RANK_INDEX.get(r2, -1)
            high = RANK_INDEX.get(r1, -1)
            for idx in range(low, high):
                if suitedness == "s":
                    result[r1 + RANKS[idx] + "s"] = 1.0
                else:
                    result[r1 + RANKS[idx] + "o"] = 1.0
        elif "-" in part:
            ends = part.split("-")
            first = RANK_INDEX.get(ends[0][1], -1)
            last = RANK_INDEX.get(ends[1][1], -1)
            if first >= 0 and last >= 0:
                for idx in range(min(first, last), max(first, last) + 1):
                    if suitedness == "s":
                        result[r1 + RANKS[idx] + "s"] = 1.0
                    else:
                        result[r1 + RANKS[idx] + "o"] = 1.0
        else:
            result[part[:3]] = 1.0
    return result


# --- 6-max RFI (first-in) ---
RFI_FREQS: Dict[str, Dict[str, float]] = {
    "LJ":  _expand_range("66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo"),
    "HJ":  _expand_range("55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+"),
    "CO":  _expand_range("33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo"),
    "BTN": _expand_range("22+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o"),
    "SB":  _expand_range("22+,A2s+,K2s+,Q4s+,J6s+,T7s+,96s+,85s+,75s+,64s+,54s,A2o+,K7o+,Q8o+,J8o+,T8o+,98o"),
    "BB":  {},
}

# --- 3-bet by (my_pos, raiser_pos) ---
THREEBET_FREQS: Dict[Tuple[str, str], Dict[str, float]] = {
    ("HJ", "LJ"):  _expand_range("TT+,AKs,AQs,AJs,A5s,KQs,KJs,KTs,AKo,AQo"),
    ("CO", "LJ"):  _expand_range("TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo"),
    ("CO", "HJ"):  _expand_range("TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo,AJo"),
    ("BTN", "LJ"): _expand_range("JJ+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo"),
    ("BTN", "HJ"): _expand_range("QQ+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo"),
    ("BTN", "CO"): _expand_range("TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo,AJo"),
    ("SB", "LJ"):  _expand_range("TT+,AKs,AQs,AJs,A5s,KQs,AKo,AQo"),
    ("SB", "HJ"):  _expand_range("TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo,AJo"),
    ("SB", "CO"):  _expand_range("99+,AKs,AQs,AJs,ATs,A5s,A4s,KQs,KJs,AKo,AQo,AJo"),
    ("SB", "BTN"): _expand_range("88+,A9s+,A5s,A4s,KTs+,QTs+,JTs,AKo,AQo,AJo,KQo"),
    ("BB", "LJ"):  _expand_range("QQ+,AKs,A5s,AKo,AQs"),
    ("BB", "HJ"):  _expand_range("JJ+,AKs,AQs,A5s,A4s,KQs,AKo,AQo"),
    ("BB", "CO"):  _expand_range("TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo"),
    ("BB", "BTN"): _expand_range("99+,AKs,AQs,AJs,ATs,A5s,A4s,A3s,KQs,KJs,AKo,AQo,AJo,KQo"),
}

# --- Call vs open by (my_pos, raiser_pos) ---
CALL_VS_OPEN: Dict[Tuple[str, str], Dict[str, float]] = {
    ("BTN", "LJ"): _expand_range("TT,99,88,77,76s,65s,54s,JTs,T9s,98s,QJs,KJs,KTs,ATs,QTs"),
    ("BTN", "HJ"): _expand_range("JJ-77,T9s,98s,87s,76s,JTs,QJs,KJs,KTs,ATs"),
    ("BTN", "CO"): _expand_range("99-66,T9s,98s,87s,76s,JTs,QJs,KTs"),
    ("BB", "LJ"):  _expand_range("22-JJ,A2s-AJs,K9s-KQs,Q9s+,J9s+,T9s,98s,87s,76s,65s,ATo+,KTo+,QTo+,JTo"),
    ("BB", "HJ"):  _expand_range("22-TT,A2s-AJs,K8s-KJs,Q8s+,J8s+,T8s,97s+,86s+,75s+,65s,54s,A9o+,KTo+,QTo+,JTo"),
    ("BB", "CO"):  _expand_range("22-99,A2s-ATs,K6s-KJs,Q6s+,J7s+,T7s+,96s+,85s+,75s+,65s,54s,43s,A7o+,K9o+,Q9o+,J9o+,T9o"),
    ("BB", "BTN"): _expand_range("22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o"),
}

# --- 4/5-bet ---
FOURBET_VALUE: Dict[str, float] = _expand_range("QQ+,AKs,AKo")
FOURBET_BLUFF: Dict[str, float] = _expand_range("A5s,A4s")
FIVEBET_JAM: Dict[str, float] = _expand_range("KK+,AKs")

# --- HU ranges ---
HU_BTN_OPEN: Dict[str, float] = _expand_range(
    "22+,A2s+,K2s+,Q2s+,J2s+,T2s+,93s+,82s+,72s+,62s+,52s+,42s+,32s,"
    "A2o+,K2o+,Q4o+,J5o+,T6o+,97o+,87o,76o,65o,54o"
)
HU_BB_3BET: Dict[str, float] = _expand_range(
    "TT+,A9s+,A5s,A4s,KQs,KJs,QJs,JTs,AJo+,KQo"
)
HU_BB_CALL_VS_BTN: Dict[str, float] = _expand_range(
    "22-99,A2s-A8s,K2s-KJs,Q2s-QTs,J3s-JTs,T3s-T9s,93s-98s,83s-87s,73s-76s,"
    "63s-65s,53s-54s,A2o-ATo,K2o-KJo,Q4o-QTo,J5o-J9o,T6o-T9o,97o-98o,87o,76o"
)
HU_BTN_4BET: Dict[str, float] = _expand_range("KK+,AKs,AKo")
HU_BB_5BET: Dict[str, float] = _expand_range("KK+,AKs")

TIGHT_MONSTERS = {"AA", "KK", "QQ", "AKs"}
PURE_MONSTERS = {"AA", "KK"}


# ===========================================================================
# 3. DECISION CONTEXT
# ===========================================================================

@dataclass
class DecisionContext:
    state: dict
    street: str
    hero_seat: int
    hero_id: str
    cards: List[str]
    board: List[str]
    pot: int
    current_bet: int
    min_raise_to: int
    owed: int
    can_check: bool
    stack: int
    bet_this_street: int
    players: List[dict]
    action_log: List[dict]
    preflop_log: List[dict]
    match_action_log: List[dict]
    active_opponents: int
    position: str
    in_position: bool
    hand_key: str
    scenario: str
    last_aggressor_seat: Optional[int]
    last_aggressor_id: Optional[str]
    # New 4.1 fields
    spr: float = 0.0
    stack_regime: str = "mid"
    is_preflop_aggressor: bool = False
    board_texture: dict = field(default_factory=dict)

    @classmethod
    def from_state(cls, state: dict) -> "DecisionContext":
        players = list(state.get("players", []))
        hero_seat = int(state.get("seat_to_act", 0) or 0)
        hero_id = next(
            (p.get("bot_id", BOT_NAME) for p in players if int(p.get("seat", -1)) == hero_seat),
            BOT_NAME,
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
        stack_bb = stack / float(BIG_BLIND)

        # Compute SPR
        spr = stack / float(pot) if pot > 0 else 999.0

        # Compute stack regime
        if stack_bb < 20:
            reg = "short"
        elif stack_bb > 60:
            reg = "deep"
        else:
            reg = "mid"

        # Preflop aggressor?
        pf_raises = [e for e in preflop_log if int(e.get("seat", -1)) == hero_seat
                     and e.get("action") in ("raise", "all_in")]
        is_pfa = len(pf_raises) > 0 and (not preflop_log or preflop_log[-1].get("seat") == hero_seat
                                          or any(e.get("action") in ("raise", "all_in")
                                                 and int(e.get("seat", -1)) == hero_seat
                                                 for e in preflop_log[-3:]))

        # Board texture
        texture = _board_texture(board)

        return cls(
            state=state, street=street, hero_seat=hero_seat, hero_id=hero_id,
            cards=cards, board=board, pot=pot, current_bet=int(state.get("current_bet", 0) or 0),
            min_raise_to=int(state.get("min_raise_to", 0) or 0),
            owed=int(state.get("amount_owed", 0) or 0),
            can_check=bool(state.get("can_check", False)),
            stack=stack,
            bet_this_street=int(state.get("your_bet_this_street", 0) or 0),
            players=players, action_log=action_log,
            preflop_log=preflop_log,
            match_action_log=list(state.get("match_action_log", [])),
            active_opponents=max(1, active_opponents),
            position=position, in_position=position in ("CO", "BTN"),
            hand_key=_hand_key(cards), scenario=scenario,
            last_aggressor_seat=aggressor_seat, last_aggressor_id=aggressor_id,
            spr=spr, stack_regime=reg, is_preflop_aggressor=is_pfa,
            board_texture=texture,
        )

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

    def is_facing_aggression(self) -> bool:
        return self.owed > 0 or not self.can_check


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


def _blind_seats(action_log: List[dict]) -> Tuple[Optional[int], Optional[int]]:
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


def _position_label(players: List[dict], action_log: List[dict], seat: int) -> str:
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


def _extract_preflop_log(players: List[dict], action_log: List[dict], street: str) -> List[dict]:
    if street == "preflop":
        return action_log
    participating = {int(p.get("seat", -1)) for p in players}
    folded = set()
    all_in = set()
    pending = set(participating)
    result: List[dict] = []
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


def _preflop_scenario(preflop_log: List[dict], hero_seat: int) -> Tuple[str, Optional[int]]:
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


def _board_texture(board: List[str]) -> dict:
    if len(board) < 3:
        return {"wetness": 0, "paired": False, "monotone": False, "connected": False}
    suit_counts = defaultdict(int)
    ranks = set()
    for card in board:
        suit_counts[card[1]] += 1
        ranks.add(RANK_INDEX.get(card[0], -1))
    max_suit = max(suit_counts.values()) if suit_counts else 0
    ordered = sorted(ranks)
    connected = False
    if ordered and len(ordered) >= 3:
        for i in range(len(ordered) - 2):
            if ordered[i + 2] - ordered[i] <= 4:
                connected = True
                break
    wetness = 0
    if max_suit >= 4:
        wetness = 3
    elif max_suit == 3:
        wetness = 2
    elif max_suit == 2:
        wetness = 1
    if connected:
        wetness = min(3, wetness + 1)
    return {
        "wetness": wetness,
        "paired": len(board) >= 2 and len(set(c[0] for c in board)) < len(board),
        "monotone": max_suit >= 3,
        "connected": connected,
    }


def rng_for_state(state: dict) -> random.Random:
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    return random.Random(zlib.crc32(text.encode("utf-8")))


# ===========================================================================
# 4. OPPONENT MODEL (Bayesian Beta-Binomial)
# ===========================================================================

class OpponentProfile:
    """Bayesian behavioral profile per opponent."""

    PRIORS = {
        "vpip":              (6, 14),
        "pfr":               (4, 16),
        "threebet":          (2, 18),
        "fold_to_3bet":      (12, 8),
        "fold_to_cbet_dry":  (12, 8),
        "fold_to_cbet_wet":  (8, 12),
        "fold_to_2nd_barrel": (10, 10),
        "fold_to_3rd_barrel": (8, 12),
        "donk":              (1, 19),
        "check_raise":       (1, 19),
    }

    def __init__(self, prior_weight: float = 15.0):
        self.n_obs = {k: 0 for k in self.PRIORS}
        self.n_pos = {k: 0 for k in self.PRIORS}
        self.prior_scale = prior_weight / 20.0
        self.postflop_bets = 0
        self.postflop_calls = 0
        self.faced_bet = 0
        self.raised_when_faced = 0
        self.bet_size_pcts: List[float] = []
        self.hands_observed = 0

    def stat(self, name: str) -> float:
        alpha, beta = self.PRIORS[name]
        alpha *= self.prior_scale
        beta *= self.prior_scale
        return (self.n_pos[name] + alpha) / (self.n_obs[name] + alpha + beta)

    def observe(self, name: str, was_positive: bool, count: int = 1):
        self.n_obs[name] += count
        if was_positive:
            self.n_pos[name] += count

    def signals(self, cfg: Config) -> dict:
        vpip = self.stat("vpip")
        pfr = self.stat("pfr")
        return {
            "vpip": vpip,
            "pfr": pfr,
            "threebet": self.stat("threebet"),
            "fold_to_3bet": self.stat("fold_to_3bet"),
            "fold_to_cbet": 0.5 * (self.stat("fold_to_cbet_dry") + self.stat("fold_to_cbet_wet")),
            "fold_to_2nd_barrel": self.stat("fold_to_2nd_barrel"),
            "fold_to_3rd_barrel": self.stat("fold_to_3rd_barrel"),
            "check_raise": self.stat("check_raise"),
            "donk": self.stat("donk"),
            "postflop_aggression": (self.postflop_bets + 1.0) / max(1, self.postflop_bets + self.postflop_calls),
            "raise_when_faced": (self.raised_when_faced + 1.0) / max(1, self.faced_bet + 10.0),
            "avg_bet_size": sum(self.bet_size_pcts) / len(self.bet_size_pcts) if self.bet_size_pcts else 0.55,
            "hands": self.hands_observed,
        }

    def classify(self, cfg: Config) -> str:
        if self.hands_observed < cfg.style_min_hands:
            return "unknown"
        vpip = self.stat("vpip")
        pfr = self.stat("pfr")
        if vpip > cfg.maniac_vpip_threshold and pfr > cfg.maniac_pfr_threshold:
            return "maniac"
        if vpip < cfg.nit_vpip_threshold and pfr < cfg.nit_pfr_threshold:
            return "nit"
        if pfr >= cfg.aggressive_pfr_threshold:
            return "aggressive"
        if vpip >= cfg.station_vpip_threshold and pfr <= cfg.station_pfr_threshold:
            return "station"
        return "regular"


class OpponentModel:
    def __init__(self):
        self.profiles: Dict[str, OpponentProfile] = defaultdict(OpponentProfile)
        self.processed_hands = set()
        self._last_hand_actions: Dict[str, List[dict]] = defaultdict(list)

    def refresh(self, ctx: DecisionContext):
        current_hand = _parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return
        # Group match_action_log by hand
        grouped: Dict[int, List[dict]] = defaultdict(list)
        for entry in ctx.match_action_log:
            hn = entry.get("hand_num")
            if isinstance(hn, int) and hn < current_hand:
                grouped[hn].append(entry)
        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_completed_hand(entries, ctx.hero_id, ctx)
            self.processed_hands.add(hand_num)

    def _consume_completed_hand(self, entries: List[dict], hero_id: str, ctx: DecisionContext):
        # Track per-opponent first action in hand
        first_action: Dict[str, dict] = {}
        raise_count = 0
        faced_raise: Dict[str, bool] = {}
        pf_actions_done = False
        postflop_started = False
        flop_aggressor: Optional[str] = None

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            if not bot_id or bot_id == hero_id:
                if action in ("raise", "all_in"):
                    raise_count += 1
                continue

            profile = self.profiles[bot_id]
            if bot_id not in first_action:
                first_action[bot_id] = entry
                faced_raise[bot_id] = raise_count > 0

            if action in ("raise", "all_in"):
                profile.postflop_bets += 1
                raise_count += 1
                if faced_raise.get(bot_id, False):
                    profile.postflop_bets += 1  # re-raise
            elif action == "call":
                profile.postflop_calls += 1
            elif action == "fold":
                # Determine what they folded to
                pass

            # Track sizing
            amount = entry.get("amount")
            pot = entry.get("pot")
            if isinstance(amount, (int, float)) and isinstance(pot, (int, float)) and amount > 0 and pot > 0:
                profile.bet_size_pcts.append(float(amount) / float(pot))
                if len(profile.bet_size_pcts) > 30:
                    profile.bet_size_pcts.pop(0)

        # Update first-action stats
        for bot_id, entry in first_action.items():
            profile = self.profiles[bot_id]
            action = entry.get("action")
            profile.hands_observed += 1
            if action in ("call", "raise", "all_in"):
                profile.observe("vpip", True)
            if action in ("raise", "all_in"):
                profile.observe("pfr", True)
            if faced_raise.get(bot_id, False):
                if action in ("raise", "all_in"):
                    profile.observe("threebet", True)
                elif action == "fold":
                    profile.observe("fold_to_3bet", True)

    def profile(self, bot_id: Optional[str]) -> Optional[OpponentProfile]:
        return self.profiles.get(bot_id) if bot_id else None

    def signals(self, bot_id: Optional[str], cfg: Config) -> dict:
        p = self.profile(bot_id)
        if p is None:
            return _default_signals()
        return p.signals(cfg)


def _default_signals() -> dict:
    return {
        "vpip": 0.30, "pfr": 0.20, "threebet": 0.10, "fold_to_3bet": 0.60,
        "fold_to_cbet": 0.50, "fold_to_2nd_barrel": 0.50, "fold_to_3rd_barrel": 0.40,
        "check_raise": 0.05, "donk": 0.05,
        "postflop_aggression": 0.50, "raise_when_faced": 0.10,
        "avg_bet_size": 0.55, "hands": 0,
    }


def _parse_hand_number(hand_id: str) -> Optional[int]:
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None


OPPONENT_MODEL = OpponentModel()


# ===========================================================================
# 5. RANGE MODEL
# ===========================================================================

class RangeModel:
    """Position-scenario range lookup with postflop narrowing."""

    @staticmethod
    def open_freq(position: str, hand: str) -> float:
        return RFI_FREQS.get(position, {}).get(hand, 0.0)

    @staticmethod
    def threebet_freq(hero_pos: str, villain_pos: str, hand: str) -> float:
        return THREEBET_FREQS.get((hero_pos, villain_pos), {}).get(hand, 0.0)

    @staticmethod
    def call_vs_open_freq(hero_pos: str, villain_pos: str, hand: str) -> float:
        return CALL_VS_OPEN.get((hero_pos, villain_pos), {}).get(hand, 0.0)

    @staticmethod
    def hu_btn_open_freq(hand: str) -> float:
        return HU_BTN_OPEN.get(hand, 0.0)

    @staticmethod
    def hu_bb_3bet_freq(hand: str) -> float:
        return HU_BB_3BET.get(hand, 0.0)

    @staticmethod
    def hu_bb_call_freq(hand: str) -> float:
        return HU_BB_CALL_VS_BTN.get(hand, 0.0)

    @staticmethod
    def estimate_villain_range(ctx: DecisionContext, signals: dict) -> Optional[Dict[str, float]]:
        """Estimate opponent range from position, scenario, and profile."""
        if ctx.last_aggressor_seat is None:
            return None
        villain_pos = _position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat)
        scenario = ctx.scenario

        if scenario in ("face_3bet", "face_cold_3bet", "face_4bet_plus"):
            base = dict(FOURBET_VALUE)
        elif scenario == "face_open":
            base = dict(RFI_FREQS.get(villain_pos, {}))
        else:
            return None

        # Adjust by profile
        if signals["hands"] > 0:
            if signals["pfr"] > 0.40:
                factor = 1.15
            elif signals["pfr"] < 0.12:
                factor = 0.70
            else:
                factor = 1.0
            if factor != 1.0:
                base = {k: min(1.0, v * factor) for k, v in base.items()}

        return base


# ===========================================================================
# 6. EQUITY MODEL
# ===========================================================================

class EquityModel:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.cache: Dict[tuple, float] = {}

    def estimate(self, ctx: DecisionContext, villain_range: Optional[Dict[str, float]] = None) -> float:
        sims = {"flop": self.cfg.sims_flop, "turn": self.cfg.sims_turn,
                "river": self.cfg.sims_river}.get(ctx.street, self.cfg.sims_flop)
        if villain_range and ctx.active_opponents == 1:
            return self._vs_range(ctx, villain_range, sims)
        return self._vs_random(ctx, sims)

    def fold_equity(self, ctx: DecisionContext, signals: dict) -> float:
        """Estimate probability opponent folds to a bet."""
        if ctx.active_opponents != 1:
            return 0.05
        if ctx.street == "flop":
            base = 0.35
            if signals["hands"] > 0:
                base = 1.0 - signals.get("fold_to_cbet", 0.50)
        elif ctx.street == "turn":
            base = 0.30
            if signals["hands"] > 0:
                base = 1.0 - signals.get("fold_to_2nd_barrel", 0.50)
        else:
            base = 0.25
            if signals["hands"] > 0:
                base = 1.0 - signals.get("fold_to_3rd_barrel", 0.40)
        board_wet = ctx.board_texture.get("wetness", 0)
        base -= 0.05 * board_wet
        return max(0.05, min(0.70, base))

    def _vs_random(self, ctx: DecisionContext, sims: int) -> float:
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
            hero_score = eval7.evaluate(hero + full_board)
            villain_scores = [
                eval7.evaluate(sample[i:i + 2] + full_board) for i in range(0, opps * 2, 2)
            ]
            best = max(villain_scores)
            if hero_score > best:
                wins += 1.0
            elif hero_score == best:
                wins += 0.5
        result = wins / float(sims)
        self.cache[key] = result
        return result

    def _vs_range(self, ctx: DecisionContext, villain_range: Dict[str, float], sims: int) -> float:
        known = set(ctx.cards + ctx.board)
        weighted: List[Tuple[Tuple[str, str], float]] = []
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
            full_board = board + [eval7.Card(c) for c in runout]
            hero_score = eval7.evaluate(hero + full_board)
            villain_score = eval7.evaluate([eval7.Card(c) for c in villain] + full_board)
            if hero_score > villain_score:
                wins += 1.0
            elif hero_score == villain_score:
                wins += 0.5
        return wins / float(sims)


def _combinations_for_hand(hand: str, unavailable: set) -> List[Tuple[str, str]]:
    combos: List[Tuple[str, str]] = []
    if len(hand) == 2:
        for i in range(4):
            for j in range(i + 1, 4):
                c1, c2 = hand[0] + SUITS[i], hand[0] + SUITS[j]
                if c1 not in unavailable and c2 not in unavailable:
                    combos.append((c1, c2))
    elif len(hand) == 3:
        if hand[2] == "s":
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
    return combos


# ===========================================================================
# 7. PROPOSAL + ACTIONS
# ===========================================================================

@dataclass
class Proposal:
    action: dict
    equity: float = 0.0
    intent: str = "none"
    base_frequency: float = 0.0
    adjusted_frequency: float = 0.0
    reason: str = ""


class Actions:
    @staticmethod
    def passive(ctx: DecisionContext) -> dict:
        return {"action": "check"} if ctx.can_check else {"action": "fold"}

    @staticmethod
    def call_or_passive(ctx: DecisionContext) -> dict:
        return {"action": "call"} if ctx.owed > 0 else Actions.passive(ctx)

    @staticmethod
    def raise_to(ctx: DecisionContext, target: int) -> dict:
        maximum = ctx.stack + ctx.bet_this_street
        if maximum <= ctx.current_bet:
            return Actions.call_or_passive(ctx)
        if maximum <= ctx.min_raise_to or target >= maximum:
            return {"action": "all_in"}
        legal_target = min(max(int(target), ctx.min_raise_to), maximum)
        if legal_target >= maximum:
            return {"action": "all_in"}
        return {"action": "raise", "amount": legal_target}

    @staticmethod
    def pot_bet(ctx: DecisionContext, fraction: float) -> dict:
        return Actions.raise_to(ctx, ctx.current_bet + int(ctx.pot * fraction))


# ===========================================================================
# 8. PREFLOOP POLICY
# ===========================================================================

class PreflopPolicy:
    def __init__(self, cfg: Config, opponent_model: OpponentModel):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx: DecisionContext) -> Proposal:
        rng = rng_for_state(ctx.state)
        modifier = self._freq_modifier(ctx)
        signals = self.opponent_model.signals(ctx.last_aggressor_id, self.cfg)

        # Heads-up branch
        if len(ctx.players) == 2:
            return self._decide_hu(ctx, rng, modifier, signals)

        # 6-max branches
        if ctx.scenario == "open":
            return self._decide_open(ctx, rng, modifier)
        elif ctx.scenario == "face_open":
            return self._decide_face_open(ctx, rng, modifier, signals)
        elif ctx.scenario in ("face_3bet", "face_4bet_plus"):
            return self._decide_facing_raise(ctx, rng, modifier)
        elif ctx.scenario == "face_cold_3bet":
            return self._decide_cold(ctx, rng)

        return Proposal(Actions.passive(ctx), reason="preflop_fallback")

    def _freq_modifier(self, ctx: DecisionContext) -> float:
        result = 1.0
        if ctx.stack_bb < self.cfg.jam_stack_threshold_bb:
            result *= self.cfg.short_stack_frequency
        missing = max(0, 5 - ctx.active_opponents)
        result *= 1.0 + missing * self.cfg.field_widen_per_missing_player
        return result

    def _decide_open(self, ctx: DecisionContext, rng: random.Random, mod: float) -> Proposal:
        freq = RangeModel.open_freq(ctx.position, ctx.hand_key)
        freq *= self.cfg.open_frequency * mod
        if freq > 0 and rng.random() <= min(1.0, freq):
            limpers = sum(1 for a in ctx.preflop_log if a.get("action") == "call")
            target = int(BIG_BLIND * (self.cfg.open_size_bb + limpers))
            return Proposal(Actions.raise_to(ctx, target), intent="value",
                            base_frequency=freq, reason="open_range")
        return Proposal(Actions.passive(ctx), reason="outside_open_range")

    def _decide_face_open(self, ctx: DecisionContext, rng: random.Random,
                          mod: float, signals: dict) -> Proposal:
        villain_pos = _position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat or 0)
        boost = (self.cfg.small_open_defend_boost if
                 ctx.current_bet / float(BIG_BLIND) < self.cfg.small_open_threshold_bb else 1.0)

        # 3-bet
        threebet = RangeModel.threebet_freq(ctx.position, villain_pos, ctx.hand_key)
        threebet *= self.cfg.threebet_frequency * mod * boost
        if signals.get("hands", 0) > 0:
            if signals.get("fold_to_3bet", 0.60) > 0.70:
                threebet *= self.cfg.k_steal_vs_nit
            if signals.get("pfr", 0.20) > 0.40:
                threebet *= self.cfg.k_fold_to_aggression
        if threebet > 0 and rng.random() <= min(1.0, threebet):
            mult = self.cfg.threebet_size_ip if ctx.in_position else self.cfg.threebet_size_oop
            return Proposal(Actions.raise_to(ctx, int(ctx.current_bet * mult)),
                            intent="value", base_frequency=threebet, reason="threebet_range")

        # Call
        call_freq = RangeModel.call_vs_open_freq(ctx.position, villain_pos, ctx.hand_key) * boost
        if call_freq > 0 and ctx.effective_owed <= ctx.stack * self.cfg.preflop_call_stack_cap:
            return Proposal({"action": "call"}, base_frequency=call_freq, reason="defend_range")

        return Proposal(Actions.passive(ctx), reason="fold_to_open")

    def _decide_facing_raise(self, ctx: DecisionContext, rng: random.Random, mod: float) -> Proposal:
        hk = ctx.hand_key
        if hk in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", reason="monster_jam")
        if hk in FIVEBET_JAM and ctx.stack_bb <= self.cfg.jam_stack_threshold_bb:
            return Proposal({"action": "all_in"}, intent="value", reason="premium_jam")
        if hk in FOURBET_VALUE:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            risk = target / max(1, ctx.stack + ctx.bet_this_street)
            if risk < self.cfg.fourbet_commit_threshold:
                return Proposal(Actions.raise_to(ctx, target), intent="value",
                                base_frequency=self.cfg.fourbet_frequency, reason="fourbet_value")
            return Proposal({"action": "all_in"}, intent="value", reason="fourbet_commit_jam")
        if hk in ("JJ", "TT", "AQs") and ctx.owed <= ctx.stack * self.cfg.threebet_call_threshold_pct:
            return Proposal({"action": "call"}, reason="controlled_threebet_call")
        return Proposal(Actions.passive(ctx), reason="fold_to_raise")

    def _decide_cold(self, ctx: DecisionContext, rng: random.Random) -> Proposal:
        if ctx.hand_key in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", reason="cold_monster_jam")
        if ctx.hand_key in FOURBET_VALUE and ctx.stack_bb > 40:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            return Proposal(Actions.raise_to(ctx, target), intent="value", reason="cold_fourbet")
        return Proposal(Actions.passive(ctx), reason="cold_fold")

    def _decide_hu(self, ctx: DecisionContext, rng: random.Random,
                   mod: float, signals: dict) -> Proposal:
        if ctx.position == "BTN" and ctx.scenario == "open":
            freq = RangeModel.hu_btn_open_freq(ctx.hand_key) * self.cfg.open_frequency * mod
            if freq > 0 and rng.random() <= min(1.0, freq):
                return Proposal(Actions.raise_to(ctx, int(BIG_BLIND * self.cfg.open_size_bb)),
                                intent="value", base_frequency=freq, reason="hu_btn_open")
            return Proposal(Actions.passive(ctx), reason="hu_btn_fold")

        if ctx.position == "BB" and ctx.scenario == "face_open":
            threebet = RangeModel.hu_bb_3bet_freq(ctx.hand_key) * self.cfg.threebet_frequency * mod
            if threebet > 0 and rng.random() <= min(1.0, threebet):
                return Proposal(Actions.raise_to(ctx, int(ctx.current_bet * self.cfg.threebet_size_oop)),
                                intent="value", base_frequency=threebet, reason="hu_bb_3bet")
            call = RangeModel.hu_bb_call_freq(ctx.hand_key)
            if call > 0:
                return Proposal({"action": "call"}, base_frequency=call, reason="hu_bb_defend")
            return Proposal(Actions.passive(ctx), reason="hu_bb_fold")

        if ctx.hand_key in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", reason="hu_monster")
        if ctx.hand_key in HU_BTN_4BET or ctx.hand_key in HU_BB_5BET:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            return Proposal(Actions.raise_to(ctx, target), intent="value", reason="hu_4bet")
        return Proposal(Actions.passive(ctx), reason="hu_fallback")


# ===========================================================================
# 9. FLOP POLICY
# ===========================================================================

class FlopPolicy:
    def __init__(self, cfg: Config, opponent_model: OpponentModel):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx: DecisionContext, equity: float,
               villain_range: Optional[Dict[str, float]], signals: dict) -> Proposal:
        rank = _made_rank(ctx.cards, ctx.board)
        wetness = ctx.board_texture.get("wetness", 0)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals) if signals["hands"] >= self.cfg.style_min_hands else "unknown"

        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, wetness, signals, style, rng)
        return self._initiating(ctx, equity, rank, wetness, signals, style, rng)

    def _classify(self, signals: dict) -> str:
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        if signals["vpip"] < 0.18 and signals["pfr"] < 0.10:
            return "nit"
        return "regular"

    def _facing_bet(self, ctx: DecisionContext, equity: float, rank: int,
                    wetness: int, signals: dict, style: str, rng: random.Random) -> Proposal:
        required = ctx.pot_odds + self.cfg.call_buffer + self.cfg.risk_tax * 0.01
        required += self.cfg.multiway_call_tax * max(0, ctx.active_opponents - 1)
        required += self.cfg.wet_board_call_tax * wetness
        if style == "aggressive":
            required -= 0.025
        elif style == "station":
            required += 0.020

        if equity >= self.cfg.raise_equity and rank >= 2:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_flop), equity,
                            intent="value", reason="flop_raise_vs_bet")
        if equity >= required:
            return Proposal({"action": "call"}, equity, reason="flop_call")
        return Proposal({"action": "fold"}, equity, reason="flop_fold")

    def _initiating(self, ctx: DecisionContext, equity: float, rank: int,
                    wetness: int, signals: dict, style: str, rng: random.Random) -> Proposal:
        # Value bet
        if equity >= self.cfg.value_bet_equity or rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_flop), equity,
                            intent="value", reason="flop_value_bet")

        # C-bet
        if ctx.is_preflop_aggressor:
            cbet = self.cfg.cbet_frequency - 0.10 * wetness
            cbet *= 0.62 ** max(0, ctx.active_opponents - 1)
            if style == "station":
                cbet *= 0.55
            elif style == "nit":
                cbet *= self.cfg.k_bluff_freq_vs_nit
            if rng.random() < max(0.0, cbet):
                return Proposal(Actions.pot_bet(ctx, self.cfg.cbet_size), equity,
                                intent="bluff", reason="flop_cbet")

        # Thin value vs station
        if equity >= self.cfg.thin_value_equity and ctx.in_position and ctx.active_opponents == 1:
            size = self.cfg.thin_value_size
            if style == "station":
                size *= self.cfg.k_value_size_vs_station
            return Proposal(Actions.pot_bet(ctx, size), equity, intent="thin_value",
                            reason="flop_thin_value")

        # Bluff
        bluff_freq = self.cfg.bluff_frequency_ip if ctx.in_position else self.cfg.bluff_frequency_oop
        if style != "station" and equity < 0.28 and rng.random() < bluff_freq:
            return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                            intent="bluff", reason="flop_bluff")

        return Proposal({"action": "check"}, equity, reason="flop_check")


# ===========================================================================
# 10. TURN POLICY
# ===========================================================================

class TurnPolicy:
    def __init__(self, cfg: Config, opponent_model: OpponentModel):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx: DecisionContext, equity: float,
               villain_range: Optional[Dict[str, float]], signals: dict) -> Proposal:
        rank = _made_rank(ctx.cards, ctx.board)
        wetness = ctx.board_texture.get("wetness", 0)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals) if signals["hands"] >= self.cfg.style_min_hands else "unknown"

        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, wetness, signals, style, rng)
        return self._initiating(ctx, equity, rank, wetness, signals, style, rng)

    def _classify(self, signals: dict) -> str:
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"

    def _facing_bet(self, ctx: DecisionContext, equity: float, rank: int,
                    wetness: int, signals: dict, style: str, rng: random.Random) -> Proposal:
        required = ctx.pot_odds + self.cfg.call_buffer + 0.02 + self.cfg.risk_tax * 0.02
        required += self.cfg.multiway_call_tax * max(0, ctx.active_opponents - 1)
        required += self.cfg.wet_board_call_tax * wetness

        if equity >= self.cfg.raise_equity and rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_turn), equity,
                            intent="value", reason="turn_raise")
        if equity >= required:
            return Proposal({"action": "call"}, equity, reason="turn_call")
        return Proposal({"action": "fold"}, equity, reason="turn_fold")

    def _initiating(self, ctx: DecisionContext, equity: float, rank: int,
                    wetness: int, signals: dict, style: str, rng: random.Random) -> Proposal:
        # Strong value
        if equity >= self.cfg.value_bet_equity and rank >= 2:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_turn), equity,
                            intent="value", reason="turn_value_bet")

        # Second barrel (continuation)
        if ctx.is_preflop_aggressor and equity >= 0.40:
            fold_eq = EquityModel(self.cfg).fold_equity(ctx, signals)
            if equity + fold_eq * (1.0 - equity) >= 0.50:
                return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                                intent="bluff", reason="turn_barrel")

        # Thin value IP
        if equity >= self.cfg.thin_value_equity and ctx.in_position and ctx.active_opponents == 1:
            size = self.cfg.thin_value_size
            if style == "station":
                size *= self.cfg.k_value_size_vs_station
            return Proposal(Actions.pot_bet(ctx, size), equity, intent="thin_value",
                            reason="turn_thin_value")

        return Proposal({"action": "check"}, equity, reason="turn_check")


# ===========================================================================
# 11. RIVER POLICY
# ===========================================================================

class RiverPolicy:
    def __init__(self, cfg: Config, opponent_model: OpponentModel):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx: DecisionContext, equity: float,
               villain_range: Optional[Dict[str, float]], signals: dict) -> Proposal:
        rank = _made_rank(ctx.cards, ctx.board)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals) if signals["hands"] >= self.cfg.style_min_hands else "unknown"

        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, signals, style, rng)
        return self._initiating(ctx, equity, rank, signals, style, rng)

    def _classify(self, signals: dict) -> str:
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"

    def _facing_bet(self, ctx: DecisionContext, equity: float, rank: int,
                    signals: dict, style: str, rng: random.Random) -> Proposal:
        # Strong made hand → raise for value
        if equity >= self.cfg.raise_equity and rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_river), equity,
                            intent="value", reason="river_value_raise")

        # Bluff catch threshold
        required = ctx.pot_odds + 0.02
        if style == "aggressive":
            required -= 0.03
        elif style == "station":
            required += 0.03
        if signals["hands"] > 0 and signals.get("threebet", 0.10) > 0.20:
            required -= 0.02

        if equity >= required:
            return Proposal({"action": "call"}, equity, reason="river_bluff_catch")

        return Proposal({"action": "fold"}, equity, reason="river_fold")

    def _initiating(self, ctx: DecisionContext, equity: float, rank: int,
                    signals: dict, style: str, rng: random.Random) -> Proposal:
        # Value bet
        if equity >= self.cfg.value_bet_equity and rank >= 2:
            size = self.cfg.value_size_river
            if style == "station":
                size *= self.cfg.k_value_size_vs_station
            return Proposal(Actions.pot_bet(ctx, size), equity, intent="value",
                            reason="river_value_bet")

        # Thin value
        if equity >= self.cfg.thin_value_equity and rank >= 1 and ctx.in_position:
            size = self.cfg.thin_value_size
            if style == "station":
                size *= self.cfg.k_value_size_vs_station
            return Proposal(Actions.pot_bet(ctx, size), equity, intent="thin_value",
                            reason="river_thin_value")

        # Bluff
        if signals["hands"] > 0 and signals.get("fold_to_3rd_barrel", 0.40) > 0.50:
            if equity < 0.20 and ctx.in_position:
                return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                                intent="bluff", reason="river_bluff_vs_nit")

        return Proposal({"action": "check"}, equity, reason="river_check")


# ===========================================================================
# 12. STRATEGY MIXER
# ===========================================================================

class StrategyMixer:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def mix(self, proposal: Proposal, signals: dict, ctx: DecisionContext) -> Proposal:
        """Adjust proposal frequencies and sizing based on opponent signals."""
        if signals["hands"] < self.cfg.style_min_hands:
            return proposal

        action = proposal.action.get("action")
        adjusted = Proposal(
            action=proposal.action, equity=proposal.equity,
            intent=proposal.intent, base_frequency=proposal.base_frequency,
            adjusted_frequency=proposal.base_frequency, reason=proposal.reason,
        )

        style = self._classify(signals)

        # Adjust bet sizing for stations (value bet bigger)
        if style == "station" and proposal.intent in ("value", "thin_value"):
            if action == "raise" and "amount" in proposal.action:
                new_amount = int(proposal.action["amount"] * self.cfg.k_value_size_vs_station)
                adjusted.action = Actions.raise_to(ctx, new_amount)

        # Increase bluff frequency vs nits
        if style == "nit" and proposal.intent == "bluff":
            adjusted.adjusted_frequency = min(1.0, proposal.base_frequency * self.cfg.k_bluff_freq_vs_nit)

        # Reduce aggression vs aggressive opponents
        if style == "aggressive" and proposal.intent in ("bluff", "thin_value"):
            adjusted.adjusted_frequency = proposal.base_frequency * self.cfg.k_fold_to_aggression

        return adjusted

    def _classify(self, signals: dict) -> str:
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["vpip"] > self.cfg.maniac_vpip_threshold and signals["pfr"] > self.cfg.maniac_pfr_threshold:
            return "maniac"
        if signals["vpip"] < self.cfg.nit_vpip_threshold and signals["pfr"] < self.cfg.nit_pfr_threshold:
            return "nit"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"


# ===========================================================================
# 13. RISK POLICY (8 rules)
# ===========================================================================

class RiskPolicy:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def apply(self, ctx: DecisionContext, proposal: Proposal) -> Proposal:
        action = proposal.action.get("action")

        # Rule 1: Preflop all-in call guard
        if (ctx.street == "preflop" and action in ("call", "all_in")
                and ctx.owed > 0 and proposal.equity < 0.65):
            prev_raises = [e for e in ctx.preflop_log
                           if e.get("action") in ("raise", "all_in")
                           and int(e.get("seat", -1)) != ctx.hero_seat]
            if len(prev_raises) >= 2:
                if ctx.hand_key not in TIGHT_MONSTERS:
                    return Proposal(Actions.passive(ctx), proposal.equity,
                                    reason="preflop_allin_call_guard")

        # Rule 2: Cold 4-bet guard
        if ctx.street == "preflop" and action == "raise":
            prev_raises = [e for e in ctx.preflop_log
                           if e.get("action") in ("raise", "all_in")
                           and int(e.get("seat", -1)) != ctx.hero_seat]
            if len(prev_raises) >= 2 and ctx.hand_key not in FOURBET_VALUE:
                return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                reason="cold_4bet_guard")

        # Rule 3: Short stack jam range guard
        if (ctx.street == "preflop" and action == "all_in"
                and ctx.stack_bb < self.cfg.jam_stack_threshold_bb
                and ctx.hand_key not in TIGHT_MONSTERS):
            if ctx.scenario not in ("face_3bet", "face_4bet_plus"):
                pass  # Allow short-stack open-jams

        # Rule 4: Flop multiway raise guard
        if (ctx.street == "flop" and action == "raise"
                and ctx.active_opponents >= 2
                and proposal.equity < self.cfg.flop_multiway_raise_min_equity):
            return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                            reason="flop_multiway_raise_guard")

        # Rule 5: Turn raise guard (multiway + high risk)
        if (ctx.street == "turn" and action in ("raise", "all_in")
                and ctx.active_opponents >= 2):
            risk = ctx.action_risk_fraction(proposal.action)
            rank = _made_rank(ctx.cards, ctx.board)
            if (risk >= self.cfg.turn_raise_guard_risk and rank < 3
                    and proposal.equity < self.cfg.guarded_turn_min_equity):
                return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                reason="turn_raise_guard")

        # Rule 6: River raise guard
        if (ctx.street == "river" and action in ("raise", "all_in")):
            risk = ctx.action_risk_fraction(proposal.action)
            rank = _made_rank(ctx.cards, ctx.board)
            if (risk >= self.cfg.river_raise_guard_risk and rank < 3
                    and proposal.equity < self.cfg.guarded_river_min_equity):
                return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                reason="river_raise_guard")

        # Rule 7: River thin value guard (don't bet thin into aggression)
        if (ctx.street == "river" and action == "raise"
                and proposal.intent == "thin_value"
                and proposal.equity < 0.60
                and ctx.active_opponents >= 1):
            return Proposal({"action": "check"} if ctx.can_check else {"action": "call"},
                            proposal.equity, reason="river_thin_value_guard")

        # Rule 8: Bust avoidance (lost >50% stack this hand)
        if ctx.street in ("turn", "river"):
            current_loss = STARTING_STACK - ctx.stack - ctx.bet_this_street
            if current_loss > STARTING_STACK * self.cfg.bust_avoidance_stack_fraction:
                if action in ("raise", "all_in") and proposal.equity < 0.75:
                    return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                    reason="bust_avoidance_guard")

        return proposal


# ===========================================================================
# 14. TOURNAMENT OBJECTIVE
# ===========================================================================

class TournamentObjective:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def adjust(self, ctx: DecisionContext, proposal: Proposal) -> Proposal:
        """Stack-based risk adjustment."""
        if ctx.stack_bb > self.cfg.protect_lead_threshold_bb:
            # Protect lead: fold more marginal spots
            action = proposal.action.get("action")
            if action in ("raise", "all_in") and proposal.intent in ("bluff", "thin_value"):
                return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                intent=proposal.intent, reason="protect_lead")
            if action == "call" and proposal.equity < 0.50:
                if ctx.owed > ctx.stack * 0.08:
                    return Proposal({"action": "fold"}, proposal.equity,
                                    reason="protect_lead_fold")

        elif ctx.stack_bb < self.cfg.recover_deficit_threshold_bb:
            # Recover deficit: take more aggressive lines
            if proposal.intent in ("value", "thin_value") and proposal.action.get("action") == "check":
                if proposal.equity > 0.45 and ctx.can_check:
                    return Proposal(Actions.pot_bet(ctx, self.cfg.thin_value_size),
                                    proposal.equity, intent="thin_value",
                                    reason="recover_deficit_aggression")

        return proposal


# ===========================================================================
# 15. HELPERS
# ===========================================================================

def _made_rank(cards: List[str], board: List[str]) -> int:
    try:
        result = eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards + board]))
        return HAND_VALUE.get(str(result), 0)
    except Exception:
        return 0


# ===========================================================================
# 16. ENGINE ENTRY POINT
# ===========================================================================

PREFLOP_POLICY = PreflopPolicy(CONFIG, OPPONENT_MODEL)
FLOP_POLICY = FlopPolicy(CONFIG, OPPONENT_MODEL)
TURN_POLICY = TurnPolicy(CONFIG, OPPONENT_MODEL)
RIVER_POLICY = RiverPolicy(CONFIG, OPPONENT_MODEL)
STRATEGY_MIXER = StrategyMixer(CONFIG)
RISK_POLICY = RiskPolicy(CONFIG)
TOURNAMENT_OBJECTIVE = TournamentObjective(CONFIG)
EQUITY_MODEL = EquityModel(CONFIG)
RANGE_MODEL = RangeModel()


def decide(game_state: dict) -> dict:
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        ctx = DecisionContext.from_state(game_state)
        OPPONENT_MODEL.refresh(ctx)

        # Models
        signals = OPPONENT_MODEL.signals(ctx.last_aggressor_id, CONFIG)
        villain_range = RANGE_MODEL.estimate_villain_range(ctx, signals)
        equity = EQUITY_MODEL.estimate(ctx, villain_range)

        # Street routing
        if ctx.street == "preflop":
            proposal = PREFLOP_POLICY.decide(ctx)
        elif ctx.street == "flop":
            proposal = FLOP_POLICY.decide(ctx, equity, villain_range, signals)
        elif ctx.street == "turn":
            proposal = TURN_POLICY.decide(ctx, equity, villain_range, signals)
        else:
            proposal = RIVER_POLICY.decide(ctx, equity, villain_range, signals)

        # Modifiers
        proposal = STRATEGY_MIXER.mix(proposal, signals, ctx)
        proposal = RISK_POLICY.apply(ctx, proposal)
        proposal = TOURNAMENT_OBJECTIVE.adjust(ctx, proposal)

        return proposal.action

    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        if int(game_state.get("amount_owed", 0) or 0) <= int(game_state.get("pot", 0) or 0) * 0.08:
            return {"action": "call"}
        return {"action": "fold"}
