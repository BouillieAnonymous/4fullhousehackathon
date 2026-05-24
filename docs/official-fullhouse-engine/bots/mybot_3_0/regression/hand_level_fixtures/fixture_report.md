# Phase 4.5 Hand-Level Regression Fixtures

## 1. Executive Summary
- Negative fixtures: 40
- Positive controls: 20
- Lines covered: A, B, C
- Pools covered: pav_latest, pav_version_stack, strong_reference
- State-level replayable: **NO** (ledger-level only, no board/cards)

## 2. Pattern Coverage
| Pattern | Count |
|---|---|
| large_pot_loss | 37 |
| large_pot_showdown_loss | 35 |
| late_street_overcommit | 20 |
| multi_street_commitment | 15 |
| flop_raise_war | 15 |
| river_raise_overcommit | 13 |
| turn_raise_war | 12 |
| non_showdown_large_loss | 5 |
| all_in_overcommit | 4 |
| raise_fold_disaster | 3 |
| passive_call_down | 2 |
| river_fold_after_large_investment | 2 |

## 3. Line Coverage
| Line | Negative Fixtures |
|---|---|
| A | 10 |
| B | 10 |
| C | 20 |

## 4. Pool Coverage
| Pool | Count |
|---|---|
| pav_latest | 15 |
| pav_version_stack | 14 |
| strong_reference | 11 |

## 5. Top 10 Representative Fixtures

| # | ID | Line | Pool | Δ | Action Chain | Guard |
|---|---|---|---:|---|
| 1 | neg_phase4_4_A_hybrid_021 | A | pav_version_stack | -10668 | preflop:call(101) → flop:check → flop:call(902) → turn:raise(2412) → turn:call(7 | insufficient_data |
| 2 | neg_phase4_3_C_baseline_001 | C | pav_version_stack | -10000 |  | insufficient_data |
| 3 | neg_phase4_3_C_hybrid_011 | C | pav_version_stack | -10000 |  | insufficient_data |
| 4 | neg_phase4_4_B_hybrid_031 | B | pav_latest | -9790 | preflop:call(101) → flop:raise(365) → turn:raise(1023) → turn:call(3080) → river | block_river_all_in |
| 5 | neg_phase4_3_C_baseline_002 | C | pav_latest | -9746 |  | insufficient_data |
| 6 | neg_phase4_3_C_hybrid_012 | C | pav_latest | -9746 |  | insufficient_data |
| 7 | neg_phase4_4_A_hybrid_022 | A | pav_latest | -9715 | preflop:call(101) → flop:raise(365) → turn:raise(1023) → turn:call(3080) → river | block_river_all_in |
| 8 | neg_phase4_3_C_baseline_003 | C | strong_reference | -9549 |  | insufficient_data |
| 9 | neg_phase4_3_C_hybrid_013 | C | strong_reference | -9549 |  | insufficient_data |
| 10 | neg_phase4_4_B_hybrid_032 | B | strong_reference | -9440 | preflop:check → flop:check → flop:raise(874) → flop:raise(4326) → flop:call(5014 | block_second_large_raise |

## 6. Positive Controls
- Count: 20
- All from non-showdown profitable aggressive actions (delta >= 1500)
- Expected guard behavior: `allow_positive_value_raise`
- Purpose: prevent future overcommit guard from killing ALL turn/river raises
  1. pos_phase4_3_C_001: Δ=+2732, baseline, preflop:raise(600) → preflop:raise(4764)
  2. pos_phase4_3_C_002: Δ=+1541, baseline, preflop:call(101) → flop:raise(444) → turn:raise(2054)
  3. pos_phase4_3_C_003: Δ=+1550, baseline, preflop:call(300) → flop:raise(700) → turn:raise(1961)
  4. pos_phase4_3_C_004: Δ=+3330, baseline, preflop:call(800) → flop:check → flop:call(1978) → turn:raise(5172)
  5. pos_phase4_3_C_005: Δ=+1745, baseline, preflop:call(100) → flop:raise(644) → turn:raise(3016)

## 7. Limitations
- **Ledger-level only.** Fixtures have action chains but no board cards, hero cards, or full game state.
- Cannot deterministically replay bot decisions from these fixtures.
- Positive controls are sparse because existing logs focused on worst hands, not best hands.
- These fixtures are for guard design and regression labeling, not final proof.
- Board texture, hand strength, and equity context are MISSING from all fixtures.

## 8. Next Step

Recommendation: **Phase 4.6 Pot-Escalation Guard Design**
- Use these fixtures as test cases for a late-street raise sizing / re-raise guard
- Do NOT implement guard in this phase
- First design the guard in a spec document, then implement
