"""MyBot 5.0 configuration.
All tunable parameters in one place. Frozen dataclass prevents accidental mutation.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    # --- Bot identity ---
    bot_name: str = "MYBOT_5_2_2"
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
    call_buffer: float = 0.045
    multiway_call_tax: float = 0.025
    wet_board_call_tax: float = 0.018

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

    # --- Risk assessor ---
    # 5.2.2: Risk ablation switches — Experiment F: Pav-style light risk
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
    large_pot_threshold_pct: float = 0.40  # fraction of effective stack

    # Bust penalty
    bust_penalty_factor: float = 0.15
    elimination_pressure_threshold: float = 0.30  # fraction of stack at risk

    # Uncertainty penalty
    uncertainty_penalty_factor: float = 0.10
    low_confidence_threshold: float = 6  # hands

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
