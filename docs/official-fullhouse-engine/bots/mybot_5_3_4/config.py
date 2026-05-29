"""MyBot 5.3.4 configuration — 5.3.3 + ablation override support.

5.3.4 is the parameter ablation branch of 5.3.3. It supports overriding
key parameters via environment variables (ABLATION_*), enabling systematic
parameter sensitivity experiments without code changes between runs.

Ablation env vars:
  ABLATION_STRATEGY_ADJUSTMENT_SCALE  — global scale on strategy_adjustment (E1)
  ABLATION_BALANCED_RISK_FACTOR       — overrides balanced_risk_factor (E2)
  ABLATION_VARIANCE_PENALTY_FACTOR    — overrides variance_penalty_factor (E3)
  ABLATION_BARREL_EXPLOIT_SCALE       — global scale on barrel exploit params (E4)
  ABLATION_COLD_START_CAUTION         — overrides cold_start_caution value (E5)
  ABLATION_ENABLE_COLD_START_CAUTION  — overrides enable_cold_start_caution (E5)
  ABLATION_POSITIONAL_CALL_BONUS      — overrides positional call_bonus (E6)
"""

import os
from dataclasses import dataclass


def _env_float(name: str, default: float) -> float:
    val = os.environ.get(name)
    return float(val) if val else default


def _env_bool(name: str, default: bool) -> bool:
    val = os.environ.get(name)
    if val is None:
        return default
    return val.lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Config:
    # --- Bot identity ---
    bot_name: str = "MYBOT_5_3_4"
    bot_avatar: str = "robot_1"

    # --- Ablation overrides (read from env, default = no override) ---
    # 5.3.4 tuned defaults from parameter ablation (2026-05-29):
    #   E1: strategy_adjustment_scale 1.0→0.50 (+36k improvement)
    #   E4: barrel_exploit_scale      1.0→0.60 (+5k improvement)
    #   E5: cold_start_caution  0.0134→0.02 (+1.6k improvement, minor)
    #   E6: positional_call_bonus 0.06→0.00 (+4.8k improvement, disable)
    ablation_strategy_adjustment_scale: float = _env_float("ABLATION_STRATEGY_ADJUSTMENT_SCALE", 0.50)
    ablation_barrel_exploit_scale: float = _env_float("ABLATION_BARREL_EXPLOIT_SCALE", 0.60)
    ablation_positional_call_bonus: float = _env_float("ABLATION_POSITIONAL_CALL_BONUS", 0.0)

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

    # --- Preflop mixed-frequency pipeline (from 5.2.1) ---
    enable_mixed_preflop: bool = True
    # Scenario tightness: 1.0 = GTO chart, >1 = wider, <1 = tighter
    # Tuned: rfi=1.0 (GTO), 3bet=0.73 (Pav tighter), 4bet=1.24 (Pav wider)
    rfi_tightness: float = 1.0
    threebet_tightness: float = 0.73
    fourbet_tightness: float = 1.24
    # Per-position aggression multipliers
    pos_aggression_lj: float = 1.0
    pos_aggression_hj: float = 1.0
    pos_aggression_co: float = 1.0
    pos_aggression_btn: float = 1.0
    pos_aggression_sb: float = 1.0
    # Stack-aware tightness curve (smooth interpolation)
    stack_full_threshold_bb: float = 80.0
    stack_short_threshold_bb: float = 30.0
    stack_short_tightness: float = 0.75
    # Fourbet bluff frequency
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
    # NOTE: value_bet_equity and thin_value_equity are NOT wired yet.
    # 5.2.6b experiment showed simple EV penalty wiring hurts Pav.
    # These need CandidateActionGenerator-level gating, not EV penalty.
    value_bet_equity: float = 0.64
    thin_value_equity: float = 0.55
    raise_equity: float = 0.78
    call_buffer: float = 0.020
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018

    # --- Call chart softening (5.2.6) ---
    call_chart_widen_factor: float = 1.20  # widen GTO call range by 20%

    # --- Adaptive call discipline (5.2.5, tuned 5.2.6) ---
    call_penalty_scale_aggressive: float = 1.00
    call_penalty_scale_nit: float = 0.90
    call_penalty_scale_station: float = 0.35
    call_penalty_scale_maniac: float = 0.50
    call_penalty_scale_regular: float = 0.45  # 5.2.6: relaxed from 0.65
    call_penalty_scale_unknown: float = 0.55   # 5.2.6: relaxed from 0.80

    # --- Postflop sizing ---
    value_size_flop: float = 0.68
    value_size_turn: float = 0.72
    value_size_river: float = 0.78
    thin_value_size: float = 0.38
    cbet_size: float = 0.42
    cbet_frequency: float = 0.54        # 5.2.7: NOW WIRED (gates flop cbet when PFA)
    bluff_frequency_ip: float = 0.05     # NOT WIRED yet
    bluff_frequency_oop: float = 0.02    # NOT WIRED yet
    bluff_size: float = 0.55

    # --- Opponent model ---
    style_min_hands: int = 6
    prior_weight: float = 8.0
    aggressive_pfr_threshold: float = 0.42
    station_vpip_threshold: float = 0.48
    station_pfr_threshold: float = 0.20
    maniac_vpip_threshold: float = 0.52
    maniac_pfr_threshold: float = 0.40
    nit_vpip_threshold: float = 0.18
    nit_pfr_threshold: float = 0.10

    # --- Risk assessor (5.3.0: conservative enable — uncertainty only after data) ---
    enable_variance_penalty: bool = True
    enable_bust_penalty: bool = True
    enable_uncertainty_penalty: bool = False     # needs postflop data to be reliable
    enable_multiway_penalty: bool = False
    enable_lead_protection: bool = False
    enable_recovery_bonus: bool = False
    enable_hard_intercept_shove_cap: bool = False
    enable_hard_intercept_river_bluff: bool = True   # river MDF/V2B compatible
    enable_hard_intercept_multiway_raise: bool = False
    enable_hard_intercept_low_confidence: bool = False  # too restrictive without data
    enable_hard_intercept_lead_protect: bool = False
    enable_hard_intercept_v2b_bluff: bool = False   # not yet wired in risk_assessor

    # 5.3.2: Balanced opponent risk reduction
    # When opponent is regular/balanced (no clear leak), halve risk penalties
    # to avoid over-folding against opponents who don't bluff enough to justify them.
    balanced_risk_factor: float = _env_float("ABLATION_BALANCED_RISK_FACTOR", 0.50)

    # Variance penalty
    variance_penalty_factor: float = _env_float("ABLATION_VARIANCE_PENALTY_FACTOR", 0.08)
    large_pot_threshold_pct: float = 0.40

    # Bust penalty
    bust_penalty_factor: float = 0.15
    elimination_pressure_threshold: float = 0.30

    # Uncertainty penalty
    uncertainty_penalty_factor: float = 0.10
    low_confidence_threshold: float = 6

    # Multiway penalty
    multiway_penalty_per_opponent: float = 0.04

    # Lead protection
    lead_protection_penalty: float = 0.12
    protect_lead_threshold_bb: float = 80.0

    # Recovery
    recovery_bonus: float = 0.06
    recovery_deficit_threshold_bb: float = 30.0

    # Hard intercepts
    max_shove_pot_multiplier: float = 5.0
    deep_river_bluff_max_risk: float = 0.35
    multiway_raise_min_equity: float = 0.72
    low_confidence_exploit_max_risk: float = 0.25
    lead_protect_max_bluff_risk: float = 0.15

    # --- Strategy adapter ---
    k_value_size_vs_station: float = 1.25
    k_bluff_freq_vs_nit: float = 1.40
    k_fold_to_aggression: float = 0.85
    k_steal_vs_nit: float = 1.30
    enable_freq_mods: bool = True

    # --- Candidate sizing ---
    flop_bet_sizes: tuple = (0.33, 0.60)
    turn_bet_sizes: tuple = (0.50, 0.75)
    river_bet_sizes: tuple = (0.50, 0.80)
    raise_multipliers: tuple = (2.5,)

    # --- Postflop opponent tracking (5.3.0) ---
    cold_start_threshold_hands: int = 6
    maniac_min_sample: int = 6
    station_min_sample: int = 8

    # --- Re-raise frequency-aware range narrowing (5.3.0: Pav v7.7 Phase 2a) ---
    enable_reraise_freq_blending: bool = True
    reraise_freq_prior_strength: float = 20.0   # Laplace prior denominator
    reraise_freq_prior_mean: float = 3.0         # Laplace prior numerator
    reraise_normal_threshold: float = 0.15       # re-raise freq below this = full narrowing

    # --- River MDF/V2B (5.3.0: Pav v7.9 decide_river) ---
    enable_river_mdf: bool = True
    river_mdf_aggression: float = 1.18           # >1.0 = defend wider than strict MDF
    enable_river_v2b: bool = True
    river_v2b_half_pot: float = 2.0              # V:B ratio for half-pot river bets
    river_v2b_pot_sized: float = 1.0             # V:B ratio for pot-sized river bets
    river_value_strong_threshold: float = 0.75
    river_value_thin_threshold: float = 0.61
    river_value_strong_size: float = 0.85         # fraction of pot
    river_value_thin_size: float = 0.50
    k_river_bluff_blocker: float = 0.17           # blocker boost for river bluffs

    # --- Cold-start caution (5.3.0) ---
    enable_cold_start_caution: bool = _env_bool("ABLATION_ENABLE_COLD_START_CAUTION", True)
    cold_start_caution: float = _env_float("ABLATION_COLD_START_CAUTION", 0.02)  # 5.3.4: tuned from 0.0134 (E5)
    cold_start_caution_min_hands: int = 20        # hands before opponent is "known" for caution

    # --- Match standing (5.3.0) ---
    enable_match_standing: bool = True
    k_standing: float = 0.21                      # tanh scaling for match delta
    standing_alpha: float = 0.13                  # call/4bet tightening when ahead
    standing_beta: float = 0.32                   # 3bet loosening when ahead

    # --- HU preflop specialization (5.3.0) ---
    enable_hu_specialized_ranges: bool = True

    # --- Barrel exploit knobs (5.3.0: Pav v7.9 opp-exploit) ---
    k_bluff_vs_cbet_folder: float = 0.20          # extra bluff freq vs high fold_to_cbet
    k_bluff_vs_2barrel_folder: float = 0.35       # extra bluff freq vs high fold_to_2barrel
    k_bluff_vs_3barrel_folder: float = 0.48       # extra bluff freq vs high fold_to_3barrel
    k_bluff_vs_wtsd: float = 0.08                 # reduce bluff vs high WTSD strength
    k_call_threshold_vs_aggression: float = 0.38  # widen call vs high aggression
