"""RangePreflopModel: preflop range library with position-based charts.

5.0 principle: base ranges come from position and observable action,
NOT from postflop behavior or style labels. Historical profiles only
adjust edge combo weights — the fundamental structure is position-based.

Reuses verified range charts from 4.3, organized as a proper model class.
"""

import math
import zlib
from typing import Dict, Optional, Tuple

RANKS = "23456789TJQKA"
RANK_INDEX = {rank: index for index, rank in enumerate(RANKS)}
SUITS = "shdc"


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


# --- 6-max RFI by position ---
RFI_FREQS: Dict[str, Dict[str, float]] = {
    "LJ":  _expand_range("66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo"),
    "HJ":  _expand_range("55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+"),
    "CO":  _expand_range("33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo"),
    "BTN": _expand_range("22+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o"),
    "SB":  _expand_range("22+,A2s+,K2s+,Q4s+,J6s+,T7s+,96s+,85s+,75s+,64s+,54s,A2o+,K7o+,Q8o+,J8o+,T8o+,98o"),
    "BB":  {},
}

# --- 3bet by (hero_pos, villain_pos) ---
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

# --- Call vs open by (hero_pos, villain_pos) ---
CALL_VS_OPEN: Dict[Tuple[str, str], Dict[str, float]] = {
    ("BTN", "LJ"): _expand_range("TT,99,88,77,76s,65s,54s,JTs,T9s,98s,QJs,KJs,KTs,ATs,QTs"),
    ("BTN", "HJ"): _expand_range("JJ-77,T9s,98s,87s,76s,JTs,QJs,KJs,KTs,ATs"),
    ("BTN", "CO"): _expand_range("99-66,T9s,98s,87s,76s,JTs,QJs,KTs"),
    ("BB", "LJ"):  _expand_range("22-JJ,A2s-AJs,K9s-KQs,Q9s+,J9s+,T9s,98s,87s,76s,65s,ATo+,KTo+,QTo+,JTo"),
    ("BB", "HJ"):  _expand_range("22-TT,A2s-AJs,K8s-KJs,Q8s+,J8s+,T8s,97s+,86s+,75s+,65s,54s,A9o+,KTo+,QTo+,JTo"),
    ("BB", "CO"):  _expand_range("22-99,A2s-ATs,K6s-KJs,Q6s+,J7s+,T7s+,96s+,85s+,75s+,65s,54s,43s,A7o+,K9o+,Q9o+,J9o+,T9o"),
    ("BB", "BTN"): _expand_range("22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o"),
}

# --- 4bet/5bet ranges ---
FOURBET_VALUE: Dict[str, float] = _expand_range("QQ+,AKs,AKo")
FOURBET_BLUFF: Dict[str, float] = _expand_range("A5s,A4s")
FIVEBET_JAM: Dict[str, float] = _expand_range("KK+,AKs")

# --- Heads-up ranges ---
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

# Special hand sets
TIGHT_MONSTERS = {"AA", "KK", "QQ", "AKs"}
PURE_MONSTERS = {"AA", "KK"}

# Preflop hand strength for range narrowing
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


# ---------------------------------------------------------------------------
# 5.2.1: Hero Preflop Mixed-Frequency Pipeline
# ---------------------------------------------------------------------------

def hand_key(hole_cards) -> str:
    """Convert hole cards to chart key: 'AKs', 'AA', 'AKo', etc."""
    if not hole_cards or len(hole_cards) < 2:
        return ""
    c1, c2 = hole_cards[0], hole_cards[1]
    r1, s1 = c1[0], c1[1]
    r2, s2 = c2[0], c2[1]
    if r1 == r2:
        return r1 + r2
    # Order: higher rank first
    if RANK_INDEX.get(r1, -1) < RANK_INDEX.get(r2, -1):
        r1, r2, s1, s2 = r2, r1, s2, s1
    suited = "s" if s1 == s2 else "o"
    return r1 + r2 + suited


def lookup_freq(chart: Dict[str, float], hand: str) -> float:
    """Look up a hand in a frequency chart. Returns 0.0 if not found."""
    if not chart or not hand:
        return 0.0
    return chart.get(hand, 0.0)


def stack_tightness(stack_bb: float, cfg) -> float:
    """Smooth interpolation of range tightness based on stack depth.

    Returns 1.0 at full stack (>=80bb), cfg.stack_short_tightness at
    short stack (<=30bb), linearly interpolated in between.
    """
    if stack_bb >= cfg.stack_full_threshold_bb:
        return 1.0
    if stack_bb <= cfg.stack_short_threshold_bb:
        return cfg.stack_short_tightness
    t = (stack_bb - cfg.stack_short_threshold_bb) / (
        cfg.stack_full_threshold_bb - cfg.stack_short_threshold_bb)
    return cfg.stack_short_tightness + t * (1.0 - cfg.stack_short_tightness)


def field_widening(n_active: int, cfg) -> float:
    """Widen ranges when playing short-handed.

    Returns 1.0 at 6 players, linearly wider for fewer players.
    E.g. 5-handed: 1.055, 4-handed: 1.11, 3-handed: 1.165
    """
    if n_active >= 6:
        return 1.0
    return 1.0 + cfg.field_widen_per_missing_player * (6 - n_active)


def _effective_freq(base_freq: float, position: str, scenario: str,
                    stack_bb: float, n_active: int, cfg) -> float:
    """Apply tightness/aggression/stack/field adjustments to a base chart frequency.

    Pipeline: base_freq × pos_aggression × stack_tightness × field_widening × scenario_tightness

    All factors are clamped to [0.0, 1.0] after multiplication.
    """
    if base_freq <= 0.0:
        return 0.0

    pos_key = position.lower() if position else ""
    pos_mult = getattr(cfg, f"pos_aggression_{pos_key}", 1.0)
    stack_mult = stack_tightness(stack_bb, cfg)
    field_mult = field_widening(n_active, cfg)

    if scenario == "open":
        scenario_mult = cfg.rfi_tightness
    elif scenario == "threebet":
        scenario_mult = cfg.threebet_tightness
    elif scenario == "fourbet":
        scenario_mult = cfg.fourbet_tightness
    else:
        scenario_mult = 1.0

    return max(0.0, min(1.0,
        base_freq * pos_mult * stack_mult * field_mult * scenario_mult))


def prefrop_rng(hand_id: str, seat: int) -> float:
    """Deterministic RNG for preflop mixed strategies.

    Uses zlib.crc32 on hand_id + seat for reproducibility across runs.
    Returns a float in [0.0, 1.0).
    """
    seed = zlib.crc32(f"{hand_id}:{seat}".encode("utf-8"))
    # Simple xorshift to get a decent float
    x = seed
    x ^= (x << 13) & 0xFFFFFFFF
    x ^= (x >> 17)
    x ^= (x << 5) & 0xFFFFFFFF
    return (x & 0x7FFFFFFF) / 2147483648.0


class RangePreflopModel:
    """Provides base preflop ranges for opponent hand reading.

    Ranges are indexed by position and scenario. When opponent profile
    data is available, edge combos are weighted up/down but the
    structural range comes from position, not profile.
    """

    @staticmethod
    def open_range(position: str) -> Dict[str, float]:
        return dict(RFI_FREQS.get(position, {}))

    @staticmethod
    def threebet_range(hero_pos: str, villain_pos: str) -> Dict[str, float]:
        return dict(THREEBET_FREQS.get((hero_pos, villain_pos), {}))

    @staticmethod
    def call_vs_open_range(hero_pos: str, villain_pos: str) -> Dict[str, float]:
        return dict(CALL_VS_OPEN.get((hero_pos, villain_pos), {}))

    @staticmethod
    def fourbet_range() -> Dict[str, float]:
        return dict(FOURBET_VALUE)

    @staticmethod
    def jam_range() -> Dict[str, float]:
        return dict(FIVEBET_JAM)

    @staticmethod
    def estimate_opponent_range(ctx, signals: dict) -> Optional[Dict[str, float]]:
        """Estimate the primary opponent's range from position and action.

        Returns a Dict[hand_key, weight] representing the opponent's
        likely holding distribution. This is the base range — it will
        be further narrowed by CurrentHandRangeUpdater.
        """
        from core.context import _position_label

        scenario = ctx.scenario

        # P0 Fix: handle hero-open/caller BEFORE checking last_aggressor_seat.
        # When hero opens and opponent calls, last_aggressor_seat is None
        # because hero was the last raiser, not the opponent.
        if scenario == "open" and ctx.is_preflop_aggressor:
            # Hero opened, opponent called — use call-vs-open range
            opp_pos = ctx.position
            for entry in ctx.preflop_log:
                seat = int(entry.get("seat", -1))
                if seat != ctx.hero_seat and entry.get("action") == "call":
                    opp_pos = _position_label(ctx.players, ctx.action_log, seat)
                    break
            base = dict(CALL_VS_OPEN.get((opp_pos, ctx.position), {}))
            if not base:
                # Fallback: wide defending range from BB
                base = dict(CALL_VS_OPEN.get(("BB", ctx.position), {}))
            return RangePreflopModel._narrow_by_profile(base, signals)

        if ctx.last_aggressor_seat is None:
            # Limp pot: no raiser → opponent can have any two cards.
            # Return 100% range (169 classes, weight 1.0 each). The
            # CurrentHandRangeUpdater will narrow this based on postflop
            # bet/raise/check actions so we don't stay wide for long.
            return RangePreflopModel._limp_range()

        villain_pos = _position_label(ctx.players, ctx.action_log, ctx.last_aggressor_seat)

        if scenario in ("face_3bet", "face_cold_3bet", "face_4bet_plus"):
            base = dict(FOURBET_VALUE)
        elif scenario == "face_open":
            # 5.3.0: HU opponent uses HU-specific RFI range (~80%, not 6-max ~40%)
            if ctx.active_opponents <= 1 and ctx.players_remaining <= 2:
                base = dict(HU_BTN_OPEN)
            else:
                base = dict(RFI_FREQS.get(villain_pos, {}))
        else:
            return None

        return RangePreflopModel._narrow_by_profile(base, signals)

    @staticmethod
    def _limp_range() -> Dict[str, float]:
        """100% range: all 169 hand classes at weight 1.0.

        In limp pots the opponent has literally any two cards since they
        invested nothing to see the flop.  CurrentHandRangeUpdater will
        narrow this aggressively once postflop actions are observed.
        """
        result: Dict[str, float] = {}
        for i, r1 in enumerate(RANKS):
            # Pairs: 13 classes
            result[r1 + r1] = 1.0
            for r2 in RANKS[i + 1:]:
                # Suited + offsuit: 78 + 78 classes
                result[r1 + r2 + "s"] = 1.0
                result[r1 + r2 + "o"] = 1.0
        return result

    @staticmethod
    def _narrow_by_profile(base: Dict[str, float], signals: dict) -> Dict[str, float]:
        """Narrow range by opponent PFR profile (edge adjustment, not structural)."""
        if not base:
            return base
        if signals.get("hands", 0) < 6:
            return base
        pfr = signals.get("pfr", 0.20)
        sorted_hands = sorted(base.keys(),
                              key=lambda h: PREFLOP_HAND_STRENGTH.get(h, 0.3),
                              reverse=True)
        if pfr < 0.12:  # nit
            keep = max(5, int(len(sorted_hands) * 0.25))
        elif pfr < 0.25:  # tight
            keep = max(8, int(len(sorted_hands) * 0.55))
        elif pfr > 0.40:  # aggressive
            keep = len(sorted_hands)
        else:
            keep = max(10, int(len(sorted_hands) * 0.80))
        return {h: 1.0 for h in sorted_hands[:keep]}
