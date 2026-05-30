"""GTO Preflop Charts and Action Helpers.

Charts ported from 5.2.7 (proven effective in cross-version testing).
Mixed-frequency pipeline: chart lookup -> tightness scaling -> RNG gate.
"""

import zlib

from config import Config


# ═══════════════════════════════════════════════════════════════════
# GTO Preflop Charts
# ═══════════════════════════════════════════════════════════════════

# RFI frequencies by position
RFI_FREQS = {
    "LJ": {
        "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
        "99": 1.0, "88": 1.0, "77": 0.80, "66": 0.60, "55": 0.40,
        "44": 0.30, "33": 0.25, "22": 0.20,
        "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 0.90, "A9s": 0.50,
        "A8s": 0.30, "A7s": 0.25, "A6s": 0.20, "A5s": 0.50, "A4s": 0.30, "A3s": 0.20, "A2s": 0.15,
        "KQs": 1.0, "KJs": 0.90, "KTs": 0.70, "K9s": 0.40,
        "QJs": 0.80, "QTs": 0.60, "JTs": 0.70, "T9s": 0.50, "98s": 0.40, "87s": 0.30, "76s": 0.20, "65s": 0.15, "54s": 0.10,
        "AKo": 1.0, "AQo": 0.90, "AJo": 0.60, "ATo": 0.30, "KQo": 0.70, "KJo": 0.30,
    },
    "HJ": {
        "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
        "99": 1.0, "88": 1.0, "77": 0.90, "66": 0.70, "55": 0.50,
        "44": 0.40, "33": 0.30, "22": 0.25,
        "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 1.0, "A9s": 0.60,
        "A8s": 0.40, "A7s": 0.30, "A6s": 0.25, "A5s": 0.60, "A4s": 0.40, "A3s": 0.30, "A2s": 0.20,
        "KQs": 1.0, "KJs": 1.0, "KTs": 0.80, "K9s": 0.50,
        "QJs": 0.90, "QTs": 0.70, "JTs": 0.80, "T9s": 0.60, "98s": 0.50, "87s": 0.40, "76s": 0.30, "65s": 0.20, "54s": 0.15,
        "AKo": 1.0, "AQo": 1.0, "AJo": 0.80, "ATo": 0.50, "KQo": 0.90, "KJo": 0.50, "QJo": 0.25,
    },
    "CO": {
        "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
        "99": 1.0, "88": 1.0, "77": 1.0, "66": 0.80, "55": 0.60,
        "44": 0.50, "33": 0.40, "22": 0.30,
        "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 1.0, "A9s": 0.80,
        "A8s": 0.60, "A7s": 0.50, "A6s": 0.40, "A5s": 0.80, "A4s": 0.60, "A3s": 0.50, "A2s": 0.40,
        "KQs": 1.0, "KJs": 1.0, "KTs": 0.90, "K9s": 0.60, "K8s": 0.30,
        "QJs": 1.0, "QTs": 0.80, "Q9s": 0.40, "JTs": 0.90, "J9s": 0.30,
        "T9s": 0.70, "98s": 0.60, "87s": 0.50, "76s": 0.40, "65s": 0.30, "54s": 0.25,
        "AKo": 1.0, "AQo": 1.0, "AJo": 1.0, "ATo": 0.70, "A9o": 0.30,
        "KQo": 1.0, "KJo": 0.70, "KTo": 0.40, "QJo": 0.50, "QTo": 0.30, "JTo": 0.30,
    },
    "BTN": {
        "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
        "99": 1.0, "88": 1.0, "77": 1.0, "66": 1.0, "55": 0.80,
        "44": 0.70, "33": 0.60, "22": 0.50,
        "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 1.0, "A9s": 1.0,
        "A8s": 0.80, "A7s": 0.70, "A6s": 0.60, "A5s": 1.0, "A4s": 0.80, "A3s": 0.70, "A2s": 0.60,
        "KQs": 1.0, "KJs": 1.0, "KTs": 1.0, "K9s": 0.80, "K8s": 0.50, "K7s": 0.30,
        "QJs": 1.0, "QTs": 0.90, "Q9s": 0.60, "Q8s": 0.30,
        "JTs": 1.0, "J9s": 0.50, "T9s": 0.80, "T8s": 0.30,
        "98s": 0.70, "87s": 0.60, "76s": 0.50, "65s": 0.40, "54s": 0.35, "43s": 0.20,
        "AKo": 1.0, "AQo": 1.0, "AJo": 1.0, "ATo": 0.90, "A9o": 0.50, "A8o": 0.30,
        "KQo": 1.0, "KJo": 0.90, "KTo": 0.60, "K9o": 0.30,
        "QJo": 0.70, "QTo": 0.50, "JTo": 0.50, "T9o": 0.30, "98o": 0.20,
    },
    "SB": {
        "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
        "99": 1.0, "88": 1.0, "77": 1.0, "66": 1.0, "55": 1.0,
        "44": 0.90, "33": 0.80, "22": 0.70,
        "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 1.0, "A9s": 1.0,
        "A8s": 1.0, "A7s": 0.90, "A6s": 0.80, "A5s": 1.0, "A4s": 1.0, "A3s": 0.90, "A2s": 0.80,
        "KQs": 1.0, "KJs": 1.0, "KTs": 1.0, "K9s": 0.90, "K8s": 0.70, "K7s": 0.50, "K6s": 0.40,
        "QJs": 1.0, "QTs": 1.0, "Q9s": 0.80, "Q8s": 0.50,
        "JTs": 1.0, "J9s": 0.70, "T9s": 0.90, "T8s": 0.50,
        "98s": 0.80, "87s": 0.70, "76s": 0.60, "65s": 0.50, "54s": 0.45,
        "AKo": 1.0, "AQo": 1.0, "AJo": 1.0, "ATo": 1.0, "A9o": 0.80, "A8o": 0.60,
        "KQo": 1.0, "KJo": 1.0, "KTo": 0.80, "QJo": 0.90, "QTo": 0.70, "JTo": 0.70,
        "T9o": 0.50, "98o": 0.30,
    },
}

# 3bet frequencies by (hero_position, aggressor_position)
THREEBET_FREQS = {}

# Call vs open by (hero_position, aggressor_position)
CALL_VS_OPEN = {}

# Build 3bet and call charts from hero positions
for _hero_pos in ["LJ", "HJ", "CO", "BTN", "SB", "BB"]:
    for _agg_pos in ["LJ", "HJ", "CO", "BTN", "SB", "BB"]:
        THREEBET_FREQS[(_hero_pos, _agg_pos)] = {}
        CALL_VS_OPEN[(_hero_pos, _agg_pos)] = {}

# 3bet value ranges by position pair
_thb = {
    ("BB", "LJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.80, "TT": 0.50, "AKs": 1.0, "AQs": 0.70, "AKo": 0.80},
    ("BB", "HJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 0.60, "AKs": 1.0, "AQs": 0.80, "AKo": 0.90},
    ("BB", "CO"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 0.70, "99": 0.40, "AKs": 1.0, "AQs": 0.90, "AJs": 0.50, "AKo": 1.0, "AQo": 0.60},
    ("BB", "BTN"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 0.80, "99": 0.50, "88": 0.30, "AKs": 1.0, "AQs": 1.0, "AJs": 0.70, "ATs": 0.40, "AKo": 1.0, "AQo": 0.80, "AJo": 0.40},
    ("BB", "SB"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 0.90, "99": 0.60, "88": 0.40, "AKs": 1.0, "AQs": 1.0, "AJs": 0.80, "ATs": 0.50, "AKo": 1.0, "AQo": 0.90, "AJo": 0.50},
    ("SB", "LJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.70, "TT": 0.40, "AKs": 1.0, "AQs": 0.60, "AKo": 0.70},
    ("SB", "HJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.80, "TT": 0.50, "AKs": 1.0, "AQs": 0.70, "AKo": 0.80},
    ("SB", "CO"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.90, "TT": 0.60, "AKs": 1.0, "AQs": 0.80, "AJs": 0.40, "AKo": 0.90, "AQo": 0.50},
    ("SB", "BTN"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 0.70, "99": 0.40, "AKs": 1.0, "AQs": 0.90, "AJs": 0.60, "ATs": 0.30, "AKo": 1.0, "AQo": 0.70, "AJo": 0.30},
    ("BTN", "LJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.70, "TT": 0.40, "AKs": 1.0, "AQs": 0.60, "AKo": 0.70},
    ("BTN", "HJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.80, "TT": 0.50, "AKs": 1.0, "AQs": 0.70, "AKo": 0.80},
    ("BTN", "CO"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.90, "TT": 0.60, "AKs": 1.0, "AQs": 0.80, "AJs": 0.40, "AKo": 0.90, "AQo": 0.50},
    ("CO", "LJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.60, "TT": 0.30, "AKs": 1.0, "AQs": 0.50, "AKo": 0.60},
    ("CO", "HJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.70, "TT": 0.40, "AKs": 1.0, "AQs": 0.60, "AKo": 0.70},
    ("HJ", "LJ"): {"AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.50, "AKs": 1.0, "AQs": 0.40, "AKo": 0.50},
}
for k, v in _thb.items():
    THREEBET_FREQS[k].update(v)

# Call vs open ranges
_cvo = {
    ("BB", "LJ"): {"JJ": 1.0, "TT": 0.80, "99": 1.0, "88": 1.0, "77": 1.0, "66": 0.80, "55": 0.60, "44": 0.40, "33": 0.30, "22": 0.25, "AQs": 0.40, "AJs": 0.80, "ATs": 0.60, "A9s": 0.30, "KQs": 0.50, "KJs": 0.60, "QJs": 0.60, "JTs": 0.50, "T9s": 0.40, "98s": 0.30, "AQo": 0.40, "KQo": 0.30},
    ("BB", "HJ"): {"JJ": 1.0, "TT": 1.0, "99": 1.0, "88": 1.0, "77": 0.90, "66": 0.70, "55": 0.50, "44": 0.35, "33": 0.25, "22": 0.20, "AQs": 0.60, "AJs": 0.90, "ATs": 0.70, "A9s": 0.40, "KQs": 0.60, "KJs": 0.70, "QJs": 0.70, "JTs": 0.60, "T9s": 0.50, "98s": 0.35, "AQo": 0.50, "KQo": 0.40},
    ("BB", "CO"): {"JJ": 0.80, "TT": 1.0, "99": 1.0, "88": 1.0, "77": 1.0, "66": 0.80, "55": 0.60, "44": 0.45, "33": 0.35, "22": 0.25, "AQs": 0.70, "AJs": 1.0, "ATs": 0.80, "A9s": 0.50, "A8s": 0.30, "KQs": 0.80, "KJs": 0.80, "KTs": 0.50, "QJs": 0.80, "QTs": 0.50, "JTs": 0.70, "T9s": 0.60, "98s": 0.45, "87s": 0.30, "AQo": 0.60, "KQo": 0.50, "AJo": 0.30},
    ("BB", "BTN"): {"JJ": 0.50, "TT": 1.0, "99": 1.0, "88": 1.0, "77": 1.0, "66": 0.90, "55": 0.70, "44": 0.55, "33": 0.45, "22": 0.35, "AQs": 0.80, "AJs": 1.0, "ATs": 0.90, "A9s": 0.60, "A8s": 0.40, "A7s": 0.30, "A5s": 0.40, "KQs": 1.0, "KJs": 0.90, "KTs": 0.60, "K9s": 0.30, "QJs": 0.90, "QTs": 0.60, "JTs": 0.80, "T9s": 0.70, "98s": 0.55, "87s": 0.40, "76s": 0.30, "AQo": 0.70, "KQo": 0.60, "AJo": 0.40, "KJo": 0.30},
    ("BB", "SB"): {"JJ": 0.40, "TT": 0.90, "99": 1.0, "88": 1.0, "77": 1.0, "66": 0.85, "55": 0.65, "44": 0.50, "33": 0.40, "22": 0.30, "AQs": 0.70, "AJs": 0.90, "ATs": 0.80, "A9s": 0.50, "A8s": 0.35, "A5s": 0.35, "KQs": 0.90, "KJs": 0.80, "KTs": 0.50, "QJs": 0.80, "QTs": 0.50, "JTs": 0.70, "T9s": 0.60, "98s": 0.50, "87s": 0.35, "AQo": 0.60, "KQo": 0.50, "AJo": 0.35},
    ("SB", "BTN"): {"JJ": 0.60, "TT": 1.0, "99": 1.0, "88": 1.0, "77": 0.90, "66": 0.70, "55": 0.50, "44": 0.35, "33": 0.25, "22": 0.20, "AJs": 0.80, "ATs": 0.60, "KQs": 0.80, "KJs": 0.60, "QJs": 0.60, "JTs": 0.50, "AQo": 0.50, "AJo": 0.30},
    ("BTN", "CO"): {"TT": 0.80, "99": 0.90, "88": 0.80, "77": 0.60, "66": 0.40, "55": 0.30, "AJs": 0.70, "ATs": 0.50, "KQs": 0.70, "KJs": 0.50, "QJs": 0.50, "JTs": 0.40, "AQo": 0.40},
    ("CO", "HJ"): {"TT": 0.70, "99": 0.80, "88": 0.70, "77": 0.50, "AJs": 0.60, "ATs": 0.40, "KQs": 0.60, "KJs": 0.40, "QJs": 0.40, "AQo": 0.30},
    ("CO", "LJ"): {"TT": 0.60, "99": 0.70, "88": 0.60, "77": 0.40, "AJs": 0.50, "KQs": 0.50, "KJs": 0.40, "QJs": 0.30, "AQo": 0.25},
    ("HJ", "LJ"): {"TT": 0.50, "99": 0.60, "88": 0.50, "AJs": 0.40, "KQs": 0.40, "AQo": 0.20},
}
for k, v in _cvo.items():
    CALL_VS_OPEN[k].update(v)

# 4bet value / bluff / 5bet jam ranges
FOURBET_VALUE = {"AA": 1.0, "KK": 1.0, "QQ": 0.80, "AKs": 0.70, "AKo": 0.50}
FOURBET_BLUFF = {"AQs": 0.40, "AJs": 0.30, "ATs": 0.25, "A5s": 0.35, "A4s": 0.25, "KQs": 0.30, "KJs": 0.20}
FIVEBET_JAM = {"AA": 1.0, "KK": 1.0, "QQ": 0.60, "AKs": 0.50}
TIGHT_MONSTERS = {"AA", "KK"}
PURE_MONSTERS = {"AA", "KK", "QQ", "AKs"}

# HU charts
HU_BTN_OPEN = {
    "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 1.0, "TT": 1.0,
    "99": 1.0, "88": 1.0, "77": 1.0, "66": 1.0, "55": 1.0,
    "44": 0.90, "33": 0.80, "22": 0.70,
    "AKs": 1.0, "AQs": 1.0, "AJs": 1.0, "ATs": 1.0, "A9s": 1.0,
    "A8s": 0.90, "A7s": 0.80, "A6s": 0.70, "A5s": 1.0, "A4s": 0.90, "A3s": 0.80, "A2s": 0.70,
    "KQs": 1.0, "KJs": 1.0, "KTs": 1.0, "K9s": 0.90, "K8s": 0.60, "K7s": 0.50,
    "QJs": 1.0, "QTs": 1.0, "Q9s": 0.70, "JTs": 1.0, "J9s": 0.60,
    "T9s": 0.90, "T8s": 0.50, "98s": 0.80, "87s": 0.70, "76s": 0.60, "65s": 0.50, "54s": 0.45,
    "AKo": 1.0, "AQo": 1.0, "AJo": 1.0, "ATo": 1.0, "A9o": 0.70, "A8o": 0.50, "A7o": 0.40,
    "KQo": 1.0, "KJo": 1.0, "KTo": 0.80, "K9o": 0.50,
    "QJo": 0.80, "QTo": 0.60, "JTo": 0.60, "T9o": 0.50, "98o": 0.40,
}
HU_BB_CALL_VS_BTN = {
    "JJ": 0.40, "TT": 0.90, "99": 1.0, "88": 1.0, "77": 1.0, "66": 1.0,
    "55": 0.90, "44": 0.70, "33": 0.50, "22": 0.40,
    "AQs": 0.60, "AJs": 0.90, "ATs": 0.80, "A9s": 0.60, "A8s": 0.50, "A7s": 0.40, "A6s": 0.30, "A5s": 0.50, "A4s": 0.40, "A3s": 0.30, "A2s": 0.25,
    "KQs": 0.80, "KJs": 0.70, "KTs": 0.60, "K9s": 0.40, "QJs": 0.70, "QTs": 0.50, "JTs": 0.60, "T9s": 0.50, "98s": 0.40, "87s": 0.35,
    "AQo": 0.40, "KQo": 0.30, "AJo": 0.25,
}
HU_BB_3BET = {
    "AA": 1.0, "KK": 1.0, "QQ": 1.0, "JJ": 0.50, "TT": 0.30,
    "AKs": 1.0, "AQs": 0.70, "AJs": 0.40, "AKo": 0.80, "AQo": 0.40,
}
HU_BTN_4BET = {"AA": 1.0, "KK": 1.0, "QQ": 0.60, "AKs": 0.60, "AKo": 0.40}
HU_BB_5BET = {"AA": 1.0, "KK": 1.0, "QQ": 0.40, "AKs": 0.40}


# ═══════════════════════════════════════════════════════════════════
# Chart Helpers
# ═══════════════════════════════════════════════════════════════════

def _lookup(chart, hand):
    """Look up frequency in chart. Returns 0.0 if hand not found."""
    return chart.get(hand, 0.0)


def _preflop_rng(hand_id, hero_seat):
    """Deterministic RNG for mixed-frequency gating.
    Uses zlib.crc32 for cross-platform reproducibility.
    """
    seed_str = f"{hand_id}:{hero_seat}"
    return (zlib.crc32(seed_str.encode()) & 0x7fffffff) / 0x7fffffff


def _effective_freq(base_freq, position, action_type, stack_bb, n_active, cfg):
    """Apply tightness, stack-depth, and field-size scaling."""
    freq = base_freq
    if action_type == "open":
        freq *= cfg.rfi_tightness
    elif action_type == "threebet":
        freq *= cfg.threebet_tightness
    elif action_type == "fourbet":
        freq *= cfg.fourbet_tightness

    # Stack depth: tighten when short
    if stack_bb < cfg.stack_short_threshold_bb:
        freq *= cfg.stack_short_tightness

    # Field size: widen when fewer players
    if n_active < 6:
        missing = 6 - n_active
        freq = min(1.0, freq + missing * cfg.field_widen_per_missing_player)

    return min(1.0, max(0.0, freq))


# ═══════════════════════════════════════════════════════════════════
# Action Constructors
# ═══════════════════════════════════════════════════════════════════

def action_fold():
    return {"action": "fold"}


def action_check():
    return {"action": "check"}


def action_call():
    return {"action": "call"}


def action_raise_to(ctx, target):
    max_total = ctx.stack + ctx.bet_this_street
    if max_total <= ctx.current_bet:
        return action_call() if ctx.owed > 0 else action_check()
    if max_total <= ctx.min_raise_to or target >= max_total:
        return {"action": "all_in"}
    legal = min(max(target, ctx.min_raise_to), max_total)
    if legal >= max_total:
        return {"action": "all_in"}
    return {"action": "raise", "amount": legal}


def action_all_in():
    return {"action": "all_in"}


def safe_passive(ctx):
    if ctx.can_check or ctx.owed == 0:
        return {"action": "check"}
    return {"action": "fold"}


def fold_or_check(ctx):
    if ctx.can_check and ctx.owed == 0:
        return {"action": "check"}
    return {"action": "fold"}
