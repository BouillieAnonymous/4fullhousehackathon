"""MyBot 5.4.0 configuration — 5.3.4 + architecture surgery.

5.4.0 removes 7 of 8 risk penalties (bust only), reduces opponent model
from 11 to 2 dimensions (VPIP/PFR only), and replaces StrategyAdapter
with ExploitGate (confidence-gated, deviation-detection-based).

Key config changes from 5.3.4:
  - Removed: barrel exploit knobs, cold-start caution, river MDF/V2B,
    positional tracking, re-raise freq blending, match standing,
    variance/uncertainty/multiway/lead_protection/recovery parameters
  - Kept: GTO preflop pipeline, bust penalty, strategy_adjustment_scale
  - New: exploit_gate confidence threshold
"""

import os
from dataclasses import dataclass


def _env_float(name: str, default: float) -> float:
    val = os.environ.get(name)
    return float(val) if val else default


@dataclass(frozen=True)
class Config:
    # --- Bot identity ---
    bot_name: str = "MYBOT_5_4_0"
    bot_avatar: str = "robot_1"

    # --- Ablation/tuning overrides ---
    ablation_strategy_adjustment_scale: float = _env_float("ABLATION_STRATEGY_ADJUSTMENT_SCALE", 0.50)

    # --- Game constants ---
    big_blind: int = 100
    starting_stack: int = 10000

    # --- Preflop frequency ---
    open_frequency: float = 0.93
    threebet_frequency: float = 0.82
    fourbet_frequency: float = 0.90
    short_stack_frequency: float = 0.78
    field_widen_per_missing_player: float = 0.055
    small_open_threshold_bb: float = 2.35
    small_open_defend_boost: float = 1.30

    # --- Preflop mixed-frequency pipeline ---
    enable_mixed_preflop: bool = True
    rfi_tightness: float = 1.0
    threebet_tightness: float = 0.73
    fourbet_tightness: float = 1.24
    pos_aggression_lj: float = 1.0
    pos_aggression_hj: float = 1.0
    pos_aggression_co: float = 1.0
    pos_aggression_btn: float = 1.0
    pos_aggression_sb: float = 1.0
    stack_full_threshold_bb: float = 80.0
    stack_short_threshold_bb: float = 30.0
    stack_short_tightness: float = 0.75
    fourbet_bluff_freq: float = 0.30

    # --- Preflop sizing ---
    open_size_bb: float = 2.25
    threebet_size_ip: float = 3.70
    threebet_size_oop: float = 4.10
    fourbet_size: float = 2.30
    preflop_call_stack_cap: float = 0.19
    jam_stack_threshold_bb: float = 32.0
    threebet_call_threshold_pct: float = 0.13
    fourbet_commit_threshold: float = 0.25

    # --- Monte Carlo simulation ---
    sims_flop: int = 200
    sims_turn: int = 250
    sims_river: int = 300

    # --- Equity thresholds ---
    value_bet_equity: float = 0.64
    thin_value_equity: float = 0.55
    raise_equity: float = 0.78
    call_buffer: float = 0.020
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018

    # --- Call chart ---
    call_chart_widen_factor: float = 1.20

    # --- Adaptive call discipline ---
    call_penalty_scale_aggressive: float = 1.00
    call_penalty_scale_nit: float = 0.90
    call_penalty_scale_station: float = 0.35
    call_penalty_scale_maniac: float = 0.50
    call_penalty_scale_regular: float = 0.45
    call_penalty_scale_unknown: float = 0.55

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

    # --- Opponent model (minimal) ---
    style_min_hands: int = 6
    prior_weight: float = 8.0
    aggressive_pfr_threshold: float = 0.42
    station_vpip_threshold: float = 0.48
    station_pfr_threshold: float = 0.20
    maniac_vpip_threshold: float = 0.52
    maniac_pfr_threshold: float = 0.40
    nit_vpip_threshold: float = 0.18
    nit_pfr_threshold: float = 0.10

    # --- Risk assessor (5.4.0: bust penalty only) ---
    bust_penalty_factor: float = 0.15

    # --- Candidate sizing ---
    flop_bet_sizes: tuple = (0.33, 0.60)
    turn_bet_sizes: tuple = (0.50, 0.75)
    river_bet_sizes: tuple = (0.50, 0.80)
    raise_multipliers: tuple = (2.5,)

    # --- HU preflop specialization ---
    enable_hu_specialized_ranges: bool = True

    # ── 5.4.0: Disabled features (kept for backwards compat with range_current_hand.py) ──
    enable_reraise_freq_blending: bool = False
    reraise_normal_threshold: float = 0.15
    reraise_freq_prior_strength: float = 20.0
    reraise_freq_prior_mean: float = 3.0
