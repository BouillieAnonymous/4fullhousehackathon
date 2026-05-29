"""MyBot 6.0 Alpha Configuration.

GTO-first baseline with confidence-gated exploitation overlay.
Only parameters proven effective by cross-version testing (v1.0-v2.1).
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    bot_name: str = "MYBOT_6_0_ALPHA"
    bot_avatar: str = "robot_1"

    # === Game Constants ===
    big_blind: int = 100
    starting_stack: int = 10000

    # === GTO Preflop Charts (from 5.2.7, proven effective) ===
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

    # === Opponent Tracking ===
    min_hands_for_exploit: int = 8

    # === Exploit Flag Thresholds (from anti_balanced_v1, #1 at +155k) ===
    exploit_loose_aggro_aggr: float = 0.42
    exploit_passive_aggr: float = 0.15
    exploit_station_call: float = 0.38
    exploit_station_fold: float = 0.24
    exploit_overfold_fold: float = 0.42
    exploit_overfold_call: float = 0.30

    # === Exploit Magnitudes ===
    exploit_call_margin_loose: float = 0.02
    exploit_call_margin_passive: float = -0.02
    exploit_value_bonus_station: float = 0.07
    exploit_bluff_bonus_overfold: float = 0.03
    exploit_pfr_call_widen_max: float = 1.50
    exploit_pfr_call_widen_min: float = 0.70

    # === HU Specialization ===
    enable_hu_specialized_ranges: bool = True
