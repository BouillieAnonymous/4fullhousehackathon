# MyBot 5.3.0 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2_8
> Purpose: Port pav7.9 features into bot5.2 modular pipeline

## Architecture

5.3.0 ports 6 major capability gaps identified in bot5.2.8 vs pav7.9 gap analysis:
1. Postflop opponent profile (11 Bayesian stats)
2. Re-raise frequency-aware range narrowing
3. River MDF/V2B decision layer
4. Cold-start caution + barrel-folder exploit
5. Match standing perception
6. Enabled risk features (uncertainty penalty, river intercepts)

## Changes by File

### config.py
- bot_name: MYBOT_5_2_8 → MYBOT_5_3_0
- Added 30+ new config fields in 5 groups:
  - Postflop opponent tracking thresholds
  - Re-raise freq blending (Pav v7.7 Phase 2a)
  - River MDF/V2B (Pav v7.9 decide_river)
  - Cold-start caution
  - Match standing (k_standing, standing_alpha/beta)
  - Barrel exploit knobs (k_bluff_vs_cbet/2barrel/3barrel/wtsd)
  - k_call_threshold_vs_aggression
- Enabled: uncertainty_penalty, river_bluff intercept, low_confidence intercept, v2b_bluff intercept

### models/opponent.py
- OpponentProfile.PRIORS: 5→11 entries (added fold_to_cbet_dry/wet, fold_to_2nd_barrel, fold_to_3rd_barrel, donk, check_raise)
- New raw tracking fields: postflop_bets_raises, postflop_calls, faced_bet_postflop, raised_when_faced_postflop, bet_size_pcts, showdown_ranks
- New properties: aggression_factor, wtsd_strength, mean_bet_pct_pot, re_raise_freq, raise_when_faced_pct
- signals(): 14 signals now live-tracked (was 5 live + 9 hardcoded)
- Raw-frequency classifiers: is_maniac_raw(), is_station_raw(), is_unknown()
- OpponentModel._consume_completed_hand(): full rewrite with sequential state machine
  - Preflop: 5-stat tracking preserved
  - Postflop: street transitions, last_bettor tracking, donk/check-raise, barrel folds (texture-aware), bet sizing, showdown ranks
- OpponentModel helpers: any_active_unknown(), any_active_maniac(), any_cold_start_opponent()

### models/range_current_hand.py
- update_from_action(): added re_raise_freq parameter
- Snapshot pre_action_combos before applying action multipliers
- After normalization: blend narrowed range with pre-action range based on opponent's re-raise freq
  - Laplace-smoothed: (rwf + 3) / (fb + 20)
  - Weight: w = 1 - (excess / (1 - threshold)) where excess = max(0, reraise_freq - 0.15)
  - Full narrowing at reraise_freq <= 0.15; no narrowing at reraise_freq >= 1.0
- apply_action_log(): passes re_raise_freq through to update_from_action()

### decision/strategy_adapter.py
- New methods (5.3.0):
  - _river_mdf_v2b_adjust(): MDF defense when facing river bet; V2B-aware value/bluff sizing
  - _barrel_exploit(): adjust bluff freq vs cbet/2barrel/3barrel folders + WTSD strength
  - _cold_start_caution(): additive equity buffer vs unknown opponents
  - _aggression_call_adjust(): widen calls vs high aggression_factor
  - _apply_standing(): tanh standing_modifier for call/raise freq adjustments
- adapt(): now accepts optional `situation` parameter; calls barrel_exploit regardless of style

### core/situation.py
- MatchSituation: added match_delta_bb field
- evaluate(): computes match_delta_bb from ctx (stack + invested - starting_stack)

### bot.py
- Passes re_raise_freq to RANGE_UPDATER.apply_action_log()
- Passes situation to STRATEGY_ADAPTER.adapt()
- Calls _river_mdf_v2b_adjust() per evaluation (post-adapt)
- Calls _cold_start_caution() when any_active_cold_start
- Calls _aggression_call_adjust() per evaluation

## Verification
- [x] CRN determinism: 3 identical runs = identical output
- [x] Regression tests: 13/13 passed
- [x] H2H vs pav7.9 (200h): +6,108 chips
- [x] H2H vs shark (200h): +10,000 (bust in 109 hands)
- [x] Comprehensive benchmark: 18 opponents x 3 seeds x 100h

## Comprehensive Benchmark Results (2026-05-28)

```
Reference pool (4 bots):  +22,049 total  avg +1,837/match  w% 67%
Strong mix  (14 bots):   +154,084 total  avg +3,669/match  w% 74%
─────────────────────────────────────────────────────────
GRAND TOTAL:             +176,133 total  avg +3,262/match  w% 72%
```

**Top performers:** shark +9,929, logic_texture +9,020, logic_exploit +7,451
**Key matchup:** vs pav7.9 — avg +1,526 (67% win rate)
**Notable:** vs parent 5.2.8 — breakeven (-53 avg)
**Known issue:** aggressor -10,000 (range over-narrowing vs indiscriminate raisers)

Full report: `docs/research-source-docs/bot5series_research/5.3.0_comprehensive_benchmark_report.md`
