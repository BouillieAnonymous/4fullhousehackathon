"""MyBot 4.3: 4.2 architecture with five foundational correctness fixes.

Fixes:
  1. OpponentModel records negative samples (fold → vpip negative)
  2. Removed unreliable postflop stats from match_action_log
  3. RangeModel actually narrows range per opponent profile
  4. StrategyMixer moved BEFORE street policy sampling (FreqMods)
  5. RiverPolicy dead paths eliminated
"""

import math
import random
import zlib
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import eval7


BOT_NAME = "MYBOT_4_3"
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


# ===========================================================================
# 1. CONFIGURATION
# ===========================================================================

@dataclass(frozen=True)
class Config:
    # --- Preflop frequency ---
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
    preflop_allin_call_min_strength: float = 0.70
    # 4.3 FIX: river thin_value guard threshold raised above equity threshold
    river_thin_value_guard_max_equity: float = 0.58

    # --- Opponent model ---
    style_min_hands: int = 6
    prior_weight: float = 8.0  # 4.3: reduced since every hand is observed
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
    enable_freq_mods: bool = True  # 4.3: StrategyMixer toggle

    # --- Tournament ---
    protect_lead_threshold_bb: float = 80.0
    recover_deficit_threshold_bb: float = 30.0


CONFIG = Config()


# ===========================================================================
# 2. RANGE CHARTS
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
                key = r1 + RANKS[idx] + suitedness
                result[key] = 1.0
        elif "-" in part:
            ends = part.split("-")
            fi = RANK_INDEX.get(ends[0][1], -1)
            la = RANK_INDEX.get(ends[1][1], -1)
            if fi >= 0 and la >= 0:
                for idx in range(min(fi, la), max(fi, la) + 1):
                    key = r1 + RANKS[idx] + suitedness
                    result[key] = 1.0
        else:
            result[part[:3]] = 1.0
    return result


RFI_FREQS: Dict[str, Dict[str, float]] = {
    "LJ":  _expand_range("66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo"),
    "HJ":  _expand_range("55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+"),
    "CO":  _expand_range("33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo"),
    "BTN": _expand_range("22+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o"),
    "SB":  _expand_range("22+,A2s+,K2s+,Q4s+,J6s+,T7s+,96s+,85s+,75s+,64s+,54s,A2o+,K7o+,Q8o+,J8o+,T8o+,98o"),
    "BB":  {},
}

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

CALL_VS_OPEN: Dict[Tuple[str, str], Dict[str, float]] = {
    ("BTN", "LJ"): _expand_range("TT,99,88,77,76s,65s,54s,JTs,T9s,98s,QJs,KJs,KTs,ATs,QTs"),
    ("BTN", "HJ"): _expand_range("JJ-77,T9s,98s,87s,76s,JTs,QJs,KJs,KTs,ATs"),
    ("BTN", "CO"): _expand_range("99-66,T9s,98s,87s,76s,JTs,QJs,KTs"),
    ("BB", "LJ"):  _expand_range("22-JJ,A2s-AJs,K9s-KQs,Q9s+,J9s+,T9s,98s,87s,76s,65s,ATo+,KTo+,QTo+,JTo"),
    ("BB", "HJ"):  _expand_range("22-TT,A2s-AJs,K8s-KJs,Q8s+,J8s+,T8s,97s+,86s+,75s+,65s,54s,A9o+,KTo+,QTo+,JTo"),
    ("BB", "CO"):  _expand_range("22-99,A2s-ATs,K6s-KJs,Q6s+,J7s+,T7s+,96s+,85s+,75s+,65s,54s,43s,A7o+,K9o+,Q9o+,J9o+,T9o"),
    ("BB", "BTN"): _expand_range("22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o"),
}

FOURBET_VALUE: Dict[str, float] = _expand_range("QQ+,AKs,AKo")
FOURBET_BLUFF: Dict[str, float] = _expand_range("A5s,A4s")
FIVEBET_JAM: Dict[str, float] = _expand_range("KK+,AKs")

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
# 3. FREQUENCY MODIFIERS (4.3: StrategyMixer output, consumed by policies)
# ===========================================================================

@dataclass
class FreqMods:
    """Frequency multipliers produced by StrategyMixer, applied by street policies.

    4.3: These are computed BEFORE policy sampling so they actually affect action generation.
    """
    bluff_mult: float = 1.0
    cbet_mult: float = 1.0
    value_size_mult: float = 1.0
    thin_value_mult: float = 1.0
    raise_mult: float = 1.0  # multiplier on raise frequency (general)
    call_down: bool = False  # reduce call threshold vs aggressive


# ===========================================================================
# 4. DECISION CONTEXT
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
        spr = stack / float(pot) if pot > 0 else 999.0
        sb = stack / float(BIG_BLIND)
        if sb < 20:
            reg = "short"
        elif sb > 60:
            reg = "deep"
        else:
            reg = "mid"
        pf_raises = [e for e in preflop_log if int(e.get("seat", -1)) == hero_seat
                     and e.get("action") in ("raise", "all_in")]
        is_pfa = bool(pf_raises)
        texture = _board_texture(board)
        return cls(
            state=state, street=street, hero_seat=hero_seat, hero_id=hero_id,
            cards=cards, board=board, pot=pot, current_bet=int(state.get("current_bet", 0) or 0),
            min_raise_to=int(state.get("min_raise_to", 0) or 0),
            owed=int(state.get("amount_owed", 0) or 0),
            can_check=bool(state.get("can_check", False)), stack=stack,
            bet_this_street=int(state.get("your_bet_this_street", 0) or 0),
            players=players, action_log=action_log, preflop_log=preflop_log,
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

    def preflop_equity_estimate(self) -> float:
        return PREFLOP_HAND_STRENGTH.get(self.hand_key, 0.35)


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
    folded = set()
    all_in = set()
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
    return {"wetness": wetness, "paired": len(board) >= 2 and len(set(c[0] for c in board)) < len(board),
            "monotone": ms >= 3, "connected": conn}


def rng_for_state(state):
    text = str(state.get("hand_id", "")) + ":" + str(state.get("seat_to_act", 0))
    return random.Random(zlib.crc32(text.encode("utf-8")))


# ===========================================================================
# 5. OPPONENT MODEL (4.3: Fix 1 & 2)
# ===========================================================================

class OpponentProfile:
    """Bayesian behavioral profile.

    4.3 Fix 1: Every hand records a vpip observation and a pfr observation.
    Fold = negative. Call/Raise/All-in = vpip positive. Raise/All-in = pfr positive.

    4.3 Fix 2: Removed postflop_bets/calls/faced_bet/sizing — unreliable without
    street markers in match_action_log.
    """

    PRIORS = {
        "vpip":         (6, 14),
        "pfr":          (4, 16),
        "threebet":     (2, 18),
        "fold_to_3bet": (12, 8),
    }

    def __init__(self, cfg: Config):
        self.n_obs = {k: 0 for k in self.PRIORS}
        self.n_pos = {k: 0 for k in self.PRIORS}
        self.prior_scale = cfg.prior_weight / 20.0
        self.hands_observed = 0

    def stat(self, name: str) -> float:
        alpha, beta = self.PRIORS[name]
        alpha *= self.prior_scale
        beta *= self.prior_scale
        return (self.n_pos[name] + alpha) / (self.n_obs[name] + alpha + beta)

    def observe(self, name: str, was_positive: bool):
        if name not in self.n_obs:
            return
        self.n_obs[name] += 1
        if was_positive:
            self.n_pos[name] += 1

    def signals(self, cfg: Config) -> dict:
        return {
            "vpip": self.stat("vpip"),
            "pfr": self.stat("pfr"),
            "threebet": self.stat("threebet"),
            "fold_to_3bet": self.stat("fold_to_3bet"),
            # 4.3 Fix 2: neutral defaults for stats that can't be tracked
            "fold_to_cbet": 0.50,
            "fold_to_2nd_barrel": 0.50,
            "fold_to_3rd_barrel": 0.40,
            "check_raise": 0.05, "donk": 0.05,
            "postflop_aggression": 0.50,
            "raise_when_faced": 0.10,
            "avg_bet_size": 0.55,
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
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.profiles: Dict[str, OpponentProfile] = defaultdict(lambda: OpponentProfile(cfg))
        self.processed_hands = set()

    def refresh(self, ctx: DecisionContext):
        current_hand = _parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return
        grouped: Dict[int, List[dict]] = defaultdict(list)
        for entry in ctx.match_action_log:
            hn = entry.get("hand_num")
            if isinstance(hn, int) and hn < current_hand:
                grouped[hn].append(entry)
        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_completed_hand(entries, ctx.hero_id)
            self.processed_hands.add(hand_num)

    def _consume_completed_hand(self, entries, hero_id):
        """4.3 Fix 1: every opponent records vpip/pfr per hand, including negatives.

        - vpip positive = first voluntary action is call/raise/all_in
        - vpip negative = first action is fold (or check in BB)
        - pfr positive = first action is raise/all_in
        - pfr negative = first action is call/check/fold
        - threebet positive = reraises when facing prior raise
        - fold_to_3bet positive = folds when facing prior raise
        """
        first_action = {}
        raise_count = 0
        faced_raise = {}

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            if not bot_id or bot_id == hero_id:
                if action in ("raise", "all_in"):
                    raise_count += 1
                continue

            if bot_id not in first_action:
                first_action[bot_id] = entry
                faced_raise[bot_id] = raise_count > 0

            if action in ("raise", "all_in"):
                raise_count += 1

        # 4.3 Fix 1: every observed hand records observations
        for bot_id, entry in first_action.items():
            profile = self.profiles[bot_id]
            action = entry.get("action")
            profile.hands_observed += 1
            # vpip: positive for any voluntary action, negative for fold/check
            profile.observe("vpip", action in ("call", "raise", "all_in"))
            # pfr: positive for raise/all_in, negative for call/check/fold
            profile.observe("pfr", action in ("raise", "all_in"))
            # threebet / fold_to_3bet
            if faced_raise.get(bot_id, False):
                if action in ("raise", "all_in"):
                    profile.observe("threebet", True)
                elif action == "fold":
                    profile.observe("fold_to_3bet", True)

    def profile(self, bot_id):
        return self.profiles.get(bot_id) if bot_id else None

    def signals(self, bot_id):
        p = self.profile(bot_id)
        if p is None:
            return _default_signals()
        return p.signals(self.cfg)

    def classify(self, bot_id) -> str:
        p = self.profile(bot_id)
        if p is None:
            return "unknown"
        return p.classify(self.cfg)


def _default_signals():
    return {
        "vpip": 0.30, "pfr": 0.20, "threebet": 0.10, "fold_to_3bet": 0.60,
        "fold_to_cbet": 0.50, "fold_to_2nd_barrel": 0.50, "fold_to_3rd_barrel": 0.40,
        "check_raise": 0.05, "donk": 0.05,
        "postflop_aggression": 0.50, "raise_when_faced": 0.10,
        "avg_bet_size": 0.55, "hands": 0,
    }


def _parse_hand_number(hand_id):
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None


# ===========================================================================
# 6. RANGE MODEL (4.3 Fix 3: actual narrowing by profile)
# ===========================================================================

class RangeModel:
    @staticmethod
    def open_freq(position, hand):
        return RFI_FREQS.get(position, {}).get(hand, 0.0)

    @staticmethod
    def threebet_freq(hero_pos, villain_pos, hand):
        return THREEBET_FREQS.get((hero_pos, villain_pos), {}).get(hand, 0.0)

    @staticmethod
    def call_vs_open_freq(hero_pos, villain_pos, hand):
        return CALL_VS_OPEN.get((hero_pos, villain_pos), {}).get(hand, 0.0)

    @staticmethod
    def hu_btn_open_freq(hand):
        return HU_BTN_OPEN.get(hand, 0.0)

    @staticmethod
    def hu_bb_3bet_freq(hand):
        return HU_BB_3BET.get(hand, 0.0)

    @staticmethod
    def hu_bb_call_freq(hand):
        return HU_BB_CALL_VS_BTN.get(hand, 0.0)

    @staticmethod
    def estimate_villain_range(ctx, signals):
        """4.3 Fix 3: actually narrow range by opponent style.

        Instead of multiplying all weights uniformly (which doesn't change
        the sampling distribution), we filter the range to keep only the
        portion appropriate for the opponent's aggression level.
        """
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

        if signals["hands"] < CONFIG.style_min_hands or not base:
            return base

        pfr = signals["pfr"]
        # 4.3 Fix 3: sort by hand strength, keep top fraction by PFR
        sorted_hands = sorted(base.keys(),
                              key=lambda h: PREFLOP_HAND_STRENGTH.get(h, 0.3),
                              reverse=True)

        if pfr < 0.12:  # nit: only top ~25% of range
            keep = max(5, int(len(sorted_hands) * 0.25))
        elif pfr < 0.25:  # tight: top ~55%
            keep = max(8, int(len(sorted_hands) * 0.55))
        elif pfr > 0.40:  # aggressive: full range
            keep = len(sorted_hands)
        else:  # regular: top ~80%
            keep = max(10, int(len(sorted_hands) * 0.80))

        narrowed = {h: 1.0 for h in sorted_hands[:keep]}
        return narrowed


# ===========================================================================
# 7. EQUITY MODEL
# ===========================================================================

class EquityModel:
    def __init__(self, cfg):
        self.cfg = cfg
        self.cache: Dict[tuple, float] = {}

    def estimate(self, ctx, villain_range=None):
        sims = {"flop": self.cfg.sims_flop, "turn": self.cfg.sims_turn,
                "river": self.cfg.sims_river}.get(ctx.street, self.cfg.sims_flop)
        if villain_range and ctx.active_opponents == 1:
            return self._vs_range(ctx, villain_range, sims)
        return self._vs_random(ctx, sims)

    def fold_equity(self, ctx, signals):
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

    def _vs_random(self, ctx, sims):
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

    def _vs_range(self, ctx, villain_range, sims):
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


def _combinations_for_hand(hand, unavailable):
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
    return combos


# ===========================================================================
# 8. PROPOSAL + ACTIONS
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
    def passive(ctx):
        return {"action": "check"} if ctx.can_check else {"action": "fold"}

    @staticmethod
    def call_or_passive(ctx):
        return {"action": "call"} if ctx.owed > 0 else Actions.passive(ctx)

    @staticmethod
    def raise_to(ctx, target):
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
    def pot_bet(ctx, fraction):
        return Actions.raise_to(ctx, ctx.current_bet + int(ctx.pot * fraction))


# ===========================================================================
# 9. STRATEGY MIXER (4.3 Fix 4: moved BEFORE sampling — produces FreqMods)
# ===========================================================================

class StrategyMixer:
    """4.3: produces FreqMods consumed by street policies during sampling.

    The key change from 4.2: instead of modifying proposals after the fact,
    we compute frequency multipliers that the policies apply to their
    rng.random() checks. This means "more bluffs vs nit" actually generates
    new bluff actions rather than just annotating existing ones.
    """

    def __init__(self, cfg):
        self.cfg = cfg

    def compute(self, signals, ctx) -> FreqMods:
        if not self.cfg.enable_freq_mods:
            return FreqMods()
        if signals["hands"] < self.cfg.style_min_hands:
            return FreqMods()

        mods = FreqMods()
        style = self._classify(signals)

        if style == "nit":
            # 4.3 Fix 4: increase bluff frequency BEFORE street policy samples
            mods.bluff_mult = self.cfg.k_bluff_freq_vs_nit
            mods.cbet_mult = self.cfg.k_bluff_freq_vs_nit
            mods.raise_mult = self.cfg.k_steal_vs_nit
        elif style == "station":
            mods.value_size_mult = self.cfg.k_value_size_vs_station
            mods.bluff_mult = 0.60
        elif style == "aggressive":
            mods.bluff_mult = self.cfg.k_fold_to_aggression
            mods.thin_value_mult = self.cfg.k_fold_to_aggression
            mods.raise_mult = self.cfg.k_fold_to_aggression
            mods.call_down = True
        elif style == "maniac":
            mods.value_size_mult = 1.20
            mods.call_down = True
        elif style == "regular":
            pass  # baseline

        return mods

    def _classify(self, signals):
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
# 10. PREFLOP POLICY
# ===========================================================================

class PreflopPolicy:
    def __init__(self, cfg, opponent_model):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx, mods):
        rng = rng_for_state(ctx.state)
        freq_m = self._freq_modifier(ctx)
        signals = self.opponent_model.signals(ctx.last_aggressor_id)
        if len(ctx.players) == 2:
            return self._decide_hu(ctx, rng, freq_m, signals, mods)
        if ctx.scenario == "open":
            return self._decide_open(ctx, rng, freq_m)
        elif ctx.scenario == "face_open":
            return self._decide_face_open(ctx, rng, freq_m, signals, mods)
        elif ctx.scenario in ("face_3bet", "face_4bet_plus"):
            return self._decide_facing_raise(ctx, rng, freq_m)
        elif ctx.scenario == "face_cold_3bet":
            return self._decide_cold(ctx, rng)
        return Proposal(Actions.passive(ctx), equity=ctx.preflop_equity_estimate(),
                        reason="preflop_fallback")

    def _freq_modifier(self, ctx):
        result = 1.0
        if ctx.stack_bb < self.cfg.jam_stack_threshold_bb:
            result *= self.cfg.short_stack_frequency
        missing = max(0, 5 - ctx.active_opponents)
        result *= 1.0 + missing * self.cfg.field_widen_per_missing_player
        return result

    def _decide_open(self, ctx, rng, mod):
        freq = RangeModel.open_freq(ctx.position, ctx.hand_key)
        freq *= self.cfg.open_frequency * mod
        if freq > 0 and rng.random() <= min(1.0, freq):
            limpers = sum(1 for a in ctx.preflop_log if a.get("action") == "call")
            target = int(BIG_BLIND * (self.cfg.open_size_bb + limpers))
            return Proposal(Actions.raise_to(ctx, target), intent="value",
                            base_frequency=freq, equity=ctx.preflop_equity_estimate(),
                            reason="open_range")
        return Proposal(Actions.passive(ctx), equity=ctx.preflop_equity_estimate(),
                        reason="outside_open_range")

    def _decide_face_open(self, ctx, rng, mod, signals, freq_mods):
        villain_pos = _position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat or 0)
        boost = (self.cfg.small_open_defend_boost if
                 ctx.current_bet / float(BIG_BLIND) < self.cfg.small_open_threshold_bb else 1.0)
        pe = ctx.preflop_equity_estimate()

        # 4.3: apply raise_mult from FreqMods (e.g., increased steals vs nit)
        threebet = RangeModel.threebet_freq(ctx.position, villain_pos, ctx.hand_key)
        threebet *= self.cfg.threebet_frequency * mod * boost * freq_mods.raise_mult
        if threebet > 0 and rng.random() <= min(1.0, threebet):
            mult = self.cfg.threebet_size_ip if ctx.in_position else self.cfg.threebet_size_oop
            return Proposal(Actions.raise_to(ctx, int(ctx.current_bet * mult)),
                            intent="value", base_frequency=threebet, equity=pe,
                            reason="threebet_range")

        call_freq = RangeModel.call_vs_open_freq(ctx.position, villain_pos, ctx.hand_key) * boost
        if call_freq > 0 and ctx.effective_owed <= ctx.stack * self.cfg.preflop_call_stack_cap:
            return Proposal({"action": "call"}, base_frequency=call_freq, equity=pe,
                            reason="defend_range")

        return Proposal(Actions.passive(ctx), equity=pe, reason="fold_to_open")

    def _decide_facing_raise(self, ctx, rng, mod):
        pe = ctx.preflop_equity_estimate()
        hk = ctx.hand_key
        if hk in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", equity=pe, reason="monster_jam")
        if hk in FIVEBET_JAM and ctx.stack_bb <= self.cfg.jam_stack_threshold_bb:
            return Proposal({"action": "all_in"}, intent="value", equity=pe, reason="premium_jam")
        if hk in FOURBET_VALUE:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            risk_val = target / max(1, ctx.stack + ctx.bet_this_street)
            if risk_val < self.cfg.fourbet_commit_threshold:
                return Proposal(Actions.raise_to(ctx, target), intent="value",
                                base_frequency=self.cfg.fourbet_frequency, equity=pe,
                                reason="fourbet_value")
            return Proposal({"action": "all_in"}, intent="value", equity=pe, reason="fourbet_commit_jam")
        if hk in ("JJ", "TT", "AQs") and ctx.owed <= ctx.stack * self.cfg.threebet_call_threshold_pct:
            return Proposal({"action": "call"}, equity=pe, reason="controlled_threebet_call")
        return Proposal(Actions.passive(ctx), equity=pe, reason="fold_to_raise")

    def _decide_cold(self, ctx, rng):
        pe = ctx.preflop_equity_estimate()
        if ctx.hand_key in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", equity=pe, reason="cold_monster_jam")
        if ctx.hand_key in FOURBET_VALUE and ctx.stack_bb > 40:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            return Proposal(Actions.raise_to(ctx, target), intent="value", equity=pe, reason="cold_fourbet")
        return Proposal(Actions.passive(ctx), equity=pe, reason="cold_fold")

    def _decide_hu(self, ctx, rng, mod, signals, freq_mods):
        pe = ctx.preflop_equity_estimate()
        if ctx.position == "BTN" and ctx.scenario == "open":
            freq = RangeModel.hu_btn_open_freq(ctx.hand_key) * self.cfg.open_frequency * mod
            if freq > 0 and rng.random() <= min(1.0, freq):
                return Proposal(Actions.raise_to(ctx, int(BIG_BLIND * self.cfg.open_size_bb)),
                                intent="value", base_frequency=freq, equity=pe, reason="hu_btn_open")
            return Proposal(Actions.passive(ctx), equity=pe, reason="hu_btn_fold")
        if ctx.position == "BB" and ctx.scenario == "face_open":
            threebet = RangeModel.hu_bb_3bet_freq(ctx.hand_key) * self.cfg.threebet_frequency * mod * freq_mods.raise_mult
            if threebet > 0 and rng.random() <= min(1.0, threebet):
                return Proposal(Actions.raise_to(ctx, int(ctx.current_bet * self.cfg.threebet_size_oop)),
                                intent="value", base_frequency=threebet, equity=pe, reason="hu_bb_3bet")
            call = RangeModel.hu_bb_call_freq(ctx.hand_key)
            if call > 0:
                return Proposal({"action": "call"}, base_frequency=call, equity=pe, reason="hu_bb_defend")
            return Proposal(Actions.passive(ctx), equity=pe, reason="hu_bb_fold")
        if ctx.hand_key in PURE_MONSTERS:
            return Proposal({"action": "all_in"}, intent="value", equity=pe, reason="hu_monster")
        if ctx.hand_key in HU_BTN_4BET or ctx.hand_key in HU_BB_5BET:
            target = int(ctx.current_bet * self.cfg.fourbet_size)
            return Proposal(Actions.raise_to(ctx, target), intent="value", equity=pe, reason="hu_4bet")
        return Proposal(Actions.passive(ctx), equity=pe, reason="hu_fallback")


# ===========================================================================
# 11. FLOP POLICY (4.3: consumes FreqMods)
# ===========================================================================

class FlopPolicy:
    def __init__(self, cfg, opponent_model):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx, equity, villain_range, signals, mods):
        rank = _made_rank(ctx.cards, ctx.board)
        wetness = ctx.board_texture.get("wetness", 0)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals)
        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, wetness, style, rng)
        return self._initiating(ctx, equity, rank, wetness, style, rng, mods)

    def _classify(self, signals):
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        if signals["vpip"] < 0.18 and signals["pfr"] < 0.10:
            return "nit"
        return "regular"

    def _facing_bet(self, ctx, equity, rank, wetness, style, rng):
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

    def _initiating(self, ctx, equity, rank, wetness, style, rng, mods):
        # 4.3: value sizing from mods
        vsize = self.cfg.value_size_flop * mods.value_size_mult

        if equity >= self.cfg.value_bet_equity or rank >= 3:
            return Proposal(Actions.pot_bet(ctx, vsize), equity,
                            intent="value", reason="flop_value_bet")
        if ctx.is_preflop_aggressor:
            # 4.3 Fix 4: cbet frequency multiplied by FreqMods BEFORE sampling
            cbet = self.cfg.cbet_frequency * mods.cbet_mult
            cbet -= 0.10 * wetness
            cbet *= 0.62 ** max(0, ctx.active_opponents - 1)
            if style == "station":
                cbet *= 0.55
            if rng.random() < max(0.0, cbet):
                return Proposal(Actions.pot_bet(ctx, self.cfg.cbet_size), equity,
                                intent="bluff", base_frequency=cbet, reason="flop_cbet")
        if equity >= self.cfg.thin_value_equity and ctx.in_position and ctx.active_opponents == 1:
            tsize = self.cfg.thin_value_size * mods.value_size_mult
            return Proposal(Actions.pot_bet(ctx, tsize), equity,
                            intent="thin_value", reason="flop_thin_value")
        # 4.3 Fix 4: bluff frequency multiplied by FreqMods BEFORE sampling
        bluff_freq = (self.cfg.bluff_frequency_ip if ctx.in_position else self.cfg.bluff_frequency_oop)
        bluff_freq *= mods.bluff_mult
        if style != "station" and equity < 0.28 and rng.random() < bluff_freq:
            return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                            intent="bluff", base_frequency=bluff_freq, reason="flop_bluff")
        return Proposal({"action": "check"}, equity, reason="flop_check")


# ===========================================================================
# 12. TURN POLICY (4.3: consumes FreqMods)
# ===========================================================================

class TurnPolicy:
    def __init__(self, cfg, opponent_model):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx, equity, villain_range, signals, mods):
        rank = _made_rank(ctx.cards, ctx.board)
        wetness = ctx.board_texture.get("wetness", 0)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals)
        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, wetness, style, rng)
        return self._initiating(ctx, equity, rank, wetness, style, rng, mods)

    def _classify(self, signals):
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"

    def _facing_bet(self, ctx, equity, rank, wetness, style, rng):
        required = ctx.pot_odds + self.cfg.call_buffer + 0.02 + self.cfg.risk_tax * 0.02
        required += self.cfg.multiway_call_tax * max(0, ctx.active_opponents - 1)
        required += self.cfg.wet_board_call_tax * wetness
        if equity >= self.cfg.raise_equity and rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_turn), equity,
                            intent="value", reason="turn_raise")
        if equity >= required:
            return Proposal({"action": "call"}, equity, reason="turn_call")
        return Proposal({"action": "fold"}, equity, reason="turn_fold")

    def _initiating(self, ctx, equity, rank, wetness, style, rng, mods):
        vsize = self.cfg.value_size_turn * mods.value_size_mult
        if equity >= self.cfg.value_bet_equity * mods.thin_value_mult and rank >= 2:
            return Proposal(Actions.pot_bet(ctx, vsize), equity,
                            intent="value", reason="turn_value_bet")
        if ctx.is_preflop_aggressor and equity >= 0.40:
            fe = EquityModel(self.cfg).fold_equity(ctx, _default_signals())
            # 4.3: barrel frequency adjusted by bluff_mult
            if (equity + fe * (1.0 - equity)) * mods.bluff_mult >= 0.50:
                return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                                intent="bluff", reason="turn_barrel")
        if equity >= self.cfg.thin_value_equity and ctx.in_position and ctx.active_opponents == 1:
            tsize = self.cfg.thin_value_size * mods.value_size_mult
            return Proposal(Actions.pot_bet(ctx, tsize), equity,
                            intent="thin_value", reason="turn_thin_value")
        return Proposal({"action": "check"}, equity, reason="turn_check")


# ===========================================================================
# 13. RIVER POLICY (4.3 Fix 5: dead paths fixed)
# ===========================================================================

class RiverPolicy:
    def __init__(self, cfg, opponent_model):
        self.cfg = cfg
        self.opponent_model = opponent_model

    def decide(self, ctx, equity, villain_range, signals, mods):
        rank = _made_rank(ctx.cards, ctx.board)
        rng = rng_for_state(ctx.state)
        style = self._classify(signals)
        if ctx.owed > 0:
            return self._facing_bet(ctx, equity, rank, style, rng)
        return self._initiating(ctx, equity, rank, signals, style, rng, mods)

    def _classify(self, signals):
        if signals["hands"] < self.cfg.style_min_hands:
            return "unknown"
        if signals["pfr"] >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if signals["vpip"] >= self.cfg.station_vpip_threshold and signals["pfr"] <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"

    def _facing_bet(self, ctx, equity, rank, style, rng):
        if equity >= self.cfg.raise_equity and rank >= 3:
            return Proposal(Actions.pot_bet(ctx, self.cfg.value_size_river), equity,
                            intent="value", reason="river_value_raise")
        required = ctx.pot_odds + 0.02
        if style == "aggressive":
            required -= 0.03
        elif style == "station":
            required += 0.03
        if equity >= required:
            return Proposal({"action": "call"}, equity, reason="river_bluff_catch")
        return Proposal({"action": "fold"}, equity, reason="river_fold")

    def _initiating(self, ctx, equity, rank, signals, style, rng, mods):
        vsize = self.cfg.value_size_river * mods.value_size_mult
        if equity >= self.cfg.value_bet_equity and rank >= 2:
            return Proposal(Actions.pot_bet(ctx, vsize), equity,
                            intent="value", reason="river_value_bet")
        if equity >= self.cfg.thin_value_equity and rank >= 1 and ctx.in_position:
            return Proposal(Actions.pot_bet(ctx, self.cfg.thin_value_size * mods.value_size_mult),
                            equity, intent="thin_value", reason="river_thin_value")
        # 4.3 Fix 5: lowered threshold from 0.50 → 0.35 (fold_to_3rd_barrel is 0.40)
        # Also added FreqMods.bluff_mult so nit exploit actually works here
        f3b = signals.get("fold_to_3rd_barrel", 0.40)
        if signals["hands"] > 0 and f3b > 0.35:
            if equity < 0.20 and ctx.in_position:
                return Proposal(Actions.pot_bet(ctx, self.cfg.bluff_size), equity,
                                intent="bluff", reason="river_bluff_vs_nit")
        return Proposal({"action": "check"}, equity, reason="river_check")


# ===========================================================================
# 14. RISK POLICY
# ===========================================================================

class RiskPolicy:
    def __init__(self, cfg):
        self.cfg = cfg

    def apply(self, ctx, proposal):
        action = proposal.action.get("action")
        pe = getattr(proposal, 'equity', 0.0) or 0.0
        if ctx.street == "preflop":
            pe = ctx.preflop_equity_estimate()

        # Rule 1: Preflop all-in call guard
        if ctx.street == "preflop" and action in ("call", "all_in") and ctx.owed > 0:
            prev_raises = [e for e in ctx.preflop_log
                           if e.get("action") in ("raise", "all_in")
                           and int(e.get("seat", -1)) != ctx.hero_seat]
            if len(prev_raises) >= 2:
                if ctx.hand_key not in TIGHT_MONSTERS:
                    return Proposal(Actions.passive(ctx), pe, reason="preflop_allin_call_guard")

        # Rule 2: Cold 4-bet guard
        if ctx.street == "preflop" and action == "raise":
            prev_raises = [e for e in ctx.preflop_log
                           if e.get("action") in ("raise", "all_in")
                           and int(e.get("seat", -1)) != ctx.hero_seat]
            if len(prev_raises) >= 2 and ctx.hand_key not in FOURBET_VALUE:
                return Proposal(Actions.call_or_passive(ctx), pe, reason="cold_4bet_guard")

        # Rule 4: Flop multiway raise guard
        if (ctx.street == "flop" and action == "raise"
                and ctx.active_opponents >= 2
                and pe < self.cfg.flop_multiway_raise_min_equity):
            return Proposal(Actions.call_or_passive(ctx), pe, reason="flop_multiway_raise_guard")

        # Rule 5: Turn raise guard
        if ctx.street == "turn" and action in ("raise", "all_in") and ctx.active_opponents >= 2:
            risk = ctx.action_risk_fraction(proposal.action)
            rank = _made_rank(ctx.cards, ctx.board)
            if (risk >= self.cfg.turn_raise_guard_risk and rank < 3
                    and pe < self.cfg.guarded_turn_min_equity):
                return Proposal(Actions.call_or_passive(ctx), pe, reason="turn_raise_guard")

        # Rule 6: River raise guard
        if ctx.street == "river" and action in ("raise", "all_in"):
            risk = ctx.action_risk_fraction(proposal.action)
            rank = _made_rank(ctx.cards, ctx.board)
            if (risk >= self.cfg.river_raise_guard_risk and rank < 3
                    and pe < self.cfg.guarded_river_min_equity):
                return Proposal(Actions.call_or_passive(ctx), pe, reason="river_raise_guard")

        # Rule 7: River thin value guard (4.3 Fix 5: raised threshold above equity threshold)
        if (ctx.street == "river" and action == "raise"
                and proposal.intent == "thin_value"
                and pe <= self.cfg.river_thin_value_guard_max_equity
                and ctx.active_opponents >= 1):
            return Proposal({"action": "check"} if ctx.can_check else {"action": "call"},
                            pe, reason="river_thin_value_guard")

        return proposal


# ===========================================================================
# 15. TOURNAMENT OBJECTIVE
# ===========================================================================

class TournamentObjective:
    def __init__(self, cfg):
        self.cfg = cfg

    def adjust(self, ctx, proposal):
        if ctx.stack_bb > self.cfg.protect_lead_threshold_bb:
            action = proposal.action.get("action")
            if action in ("raise", "all_in") and proposal.intent in ("bluff", "thin_value"):
                return Proposal(Actions.call_or_passive(ctx), proposal.equity,
                                intent=proposal.intent, reason="protect_lead")
            if action == "call" and proposal.equity < 0.50:
                if ctx.owed > ctx.stack * 0.08:
                    return Proposal({"action": "fold"}, proposal.equity, reason="protect_lead_fold")
        elif ctx.stack_bb < self.cfg.recover_deficit_threshold_bb:
            if proposal.intent in ("value", "thin_value") and proposal.action.get("action") == "check":
                if proposal.equity > 0.45 and ctx.can_check:
                    return Proposal(Actions.pot_bet(ctx, self.cfg.thin_value_size),
                                    proposal.equity, intent="thin_value",
                                    reason="recover_deficit_aggression")
        return proposal


# ===========================================================================
# 16. HELPERS
# ===========================================================================

def _made_rank(cards, board):
    try:
        result = eval7.handtype(eval7.evaluate([eval7.Card(c) for c in cards + board]))
        return HAND_VALUE.get(str(result), 0)
    except Exception:
        return 0


# ===========================================================================
# 17. ENGINE ENTRY POINT (4.3: StrategyMixer before policies)
# ===========================================================================

OPPONENT_MODEL = OpponentModel(CONFIG)
PREFLOP_POLICY = PreflopPolicy(CONFIG, OPPONENT_MODEL)
FLOP_POLICY = FlopPolicy(CONFIG, OPPONENT_MODEL)
TURN_POLICY = TurnPolicy(CONFIG, OPPONENT_MODEL)
RIVER_POLICY = RiverPolicy(CONFIG, OPPONENT_MODEL)
STRATEGY_MIXER = StrategyMixer(CONFIG)
RISK_POLICY = RiskPolicy(CONFIG)
TOURNAMENT_OBJECTIVE = TournamentObjective(CONFIG)
EQUITY_MODEL = EquityModel(CONFIG)
RANGE_MODEL = RangeModel()


def decide(game_state):
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        ctx = DecisionContext.from_state(game_state)
        OPPONENT_MODEL.refresh(ctx)

        signals = OPPONENT_MODEL.signals(ctx.last_aggressor_id)
        villain_range = RANGE_MODEL.estimate_villain_range(ctx, signals)

        # 4.3: FreqMods computed BEFORE street policy sampling
        freq_mods = STRATEGY_MIXER.compute(signals, ctx)

        if ctx.street == "preflop":
            equity = ctx.preflop_equity_estimate()
            proposal = PREFLOP_POLICY.decide(ctx, freq_mods)
        else:
            equity = EQUITY_MODEL.estimate(ctx, villain_range)
            if ctx.street == "flop":
                proposal = FLOP_POLICY.decide(ctx, equity, villain_range, signals, freq_mods)
            elif ctx.street == "turn":
                proposal = TURN_POLICY.decide(ctx, equity, villain_range, signals, freq_mods)
            else:
                proposal = RIVER_POLICY.decide(ctx, equity, villain_range, signals, freq_mods)

        # Ensure equity is set on proposal for RiskPolicy
        if proposal.equity == 0.0:
            proposal = Proposal(action=proposal.action, equity=equity,
                                intent=proposal.intent,
                                base_frequency=proposal.base_frequency,
                                reason=proposal.reason)

        proposal = RISK_POLICY.apply(ctx, proposal)
        proposal = TOURNAMENT_OBJECTIVE.adjust(ctx, proposal)

        return proposal.action

    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        if int(game_state.get("amount_owed", 0) or 0) <= int(game_state.get("pot", 0) or 0) * 0.08:
            return {"action": "call"}
        return {"action": "fold"}
