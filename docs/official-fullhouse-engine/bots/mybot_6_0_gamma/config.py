"""MyBot 6.0 Gamma Configuration.

GTO-first baseline with aggressive inline exploitation (anti_balanced_v1 style).
Changes from Alpha: removed confidence gate, increased magnitudes, inline thresholds.
Only parameters proven effective by cross-version testing (v1.0-v2.1).
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    bot_name: str = "MYBOT_6_0_GAMMA"
    bot_avatar: str = "robot_1"

    # === Game Constants ===
    big_blind: int = 100
    starting_stack: int = 10000

    # === GTO Preflop Charts ===
    # "original" = 5.2.7 hand-crafted with mixed frequencies (default)
    # "pav"     = PokerCoaching GTO from Pav skantbot (binary solver ranges)
    chart_source: str = "original"
    rfi_tightness: float = 1.0
    threebet_tightness: float = 0.73
    fourbet_tightness: float = 1.24
    open_size_bb: float = 2.25
    threebet_size_ip: float = 3.70
    threebet_size_oop: float = 4.10
    fourbet_size: float = 2.30
    cbet_frequency: float = 0.54
    fourbet_bluff_freq: float = 0.30
    jam_stack_threshold_bb: float = 32.0
    fourbet_commit_threshold: float = 0.25

    # Stack-aware tightness
    stack_full_threshold_bb: float = 80.0
    stack_short_threshold_bb: float = 30.0
    stack_short_tightness: float = 0.75
    field_widen_per_missing_player: float = 0.055

    # === Monte Carlo Simulation ===
    sims_flop: int = 72
    sims_turn: int = 88
    sims_river: int = 96

    # === Opponent Tracking (6.0 Gamma: immediate activation, no gate) ===
    min_hands_for_exploit: int = 0  # was 8 — removed confidence gate

    # === Exploit Flag Thresholds (from anti_balanced_v1) ===
    exploit_loose_aggro_aggr: float = 0.42
    exploit_passive_aggr: float = 0.15
    exploit_station_call: float = 0.38
    exploit_station_fold: float = 0.24
    exploit_overfold_fold: float = 0.42
    exploit_overfold_call: float = 0.30

    # === Exploit Magnitudes (6.0 Gamma: increased to anti_balanced_v1 levels) ===
    exploit_call_margin_station: float = 0.05    # was 0.02 — call wider vs stations
    exploit_call_margin_passive: float = -0.05   # was -0.02 — fold more vs passive
    exploit_value_bonus_station: float = 0.10    # was 0.07 — bet bigger vs stations
    exploit_bluff_bonus_overfold: float = 0.05   # was 0.03 — bluff more vs overfolders
    exploit_pfr_call_widen_max: float = 1.50
    exploit_pfr_call_widen_min: float = 0.70
    exploit_global_scale: float = 2.0  # Step 6: amplify deltas for tighter GTO preflop

    # === HU Specialization ===
    enable_hu_specialized_ranges: bool = True
