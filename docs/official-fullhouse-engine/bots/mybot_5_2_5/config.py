"""MyBot 5.2.5 configuration — 5.2.4 + adaptive call discipline.

5.2.4 fixed the Pav gap (+37k) but regressed official pool (-83k) because
the call_buffer penalty was too blunt — same penalty for all opponent types.

5.2.5 makes call discipline opponent-adaptive:
  - Aggressive/nit opponents (Pav-like): strict penalty (full call_buffer)
  - Station/loose opponents (official pool): relaxed penalty (scaled down)
  - Regular/unknown: moderate penalty
  - Call chart gating from 5.2.4 kept (structurally correct baseline)

Expected: Pav +17k preserved, official recovered from +22k toward +60-80k.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # --- Bot identity ---
    bot_name: str = "MYBOT_5_2_5"
    bot_avatar: str = "robot_1"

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
    threebet_size_ip: float = 3.35
    threebet_size_oop: float = 3.80
    fourbet_size: float = 2.30
    preflop_call_stack_cap: float = 0.19
    jam_stack_threshold_bb: float = 32.0
    threebet_call_threshold_pct: float = 0.13
    fourbet_commit_threshold: float = 0.25

    # --- Monte Carlo simulation ---
    sims_flop: int = 100
    sims_turn: int = 130
    sims_river: int = 180

    # --- Equity thresholds ---
    value_bet_equity: float = 0.64
    thin_value_equity: float = 0.55
    raise_equity: float = 0.78
    call_buffer: float = 0.020
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018

    # --- Adaptive call discipline (5.2.5) ---
    # Per-opponent-type penalty scales. 1.0 = full call_buffer penalty.
    # Lower values = more calls allowed (looser) against that opponent type.
    call_penalty_scale_aggressive: float = 1.00  # Pav-style: strict
    call_penalty_scale_nit: float = 0.90         # tight but exploitable
    call_penalty_scale_station: float = 0.35     # calling station → we call too
    call_penalty_scale_maniac: float = 0.50      # wide range, exploit by calling
    call_penalty_scale_regular: float = 0.65     # moderate
    call_penalty_scale_unknown: float = 0.80     # cautious when unknown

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

    # --- Risk assessor (from 5.2.2: Experiment F optimal) ---
    # Risk ablation: variance + bust only. Everything else disabled.
    # This is the Pav-style light risk that gave +98k aggregate.
    enable_variance_penalty: bool = True
    enable_bust_penalty: bool = True
    enable_uncertainty_penalty: bool = False
    enable_multiway_penalty: bool = False
    enable_lead_protection: bool = False
    enable_recovery_bonus: bool = False
    enable_hard_intercept_shove_cap: bool = False
    enable_hard_intercept_river_bluff: bool = False
    enable_hard_intercept_multiway_raise: bool = False
    enable_hard_intercept_low_confidence: bool = False
    enable_hard_intercept_lead_protect: bool = False

    # Variance penalty
    variance_penalty_factor: float = 0.08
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
