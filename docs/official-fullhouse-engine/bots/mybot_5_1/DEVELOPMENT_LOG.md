# MyBot 5.1 Development Log

> Baseline: mybot_5_0 @ commit 73878f2
> Started: 2026-05-27
> Purpose: Fix 5 failure patterns found in Phase 5.0 Validation Gate

## Validation Gate Baseline (5.0 results)
- official_reference: +63,025 (rank 1.3) ✅
- strong_mix: -60,000 (6/6 busted) ❌
- pav_latest: -48,461 (5/6 busted) ❌
- Top failure: 57x-pot shoves, 12 busts in 18 tables

### Fix 1: All-in Size-to-Pot Ratio Cap (applied)
- File: decision/risk_assessor.py, config.py
- Added hard intercept: block all_in > 5x pot when equity < 0.70
- Parameter: max_shove_pot_multiplier = 5.0 in config.py
- Targets: Failure Category A (57x, 38x, 33x pot shoves)
- Expected: eliminate 5/13 worst losses

### Fix 2: Post-Raise Range Narrowing (applied)
- File: models/range_current_hand.py
- Added _post_raise_multipliers() with aggressive strength weighting
- Applied on turn/river raises: air×0.03, nuts×2.5
- Targets: Failure Category C (escalation trap)
- Expected: reduce bust rate in strong_mix by recognizing opponent strength

### Fix 3: River Fold-Equity Cap (applied)
- File: decision/ev_engine.py
- Added river-specific fold-equity caps based on opponent profile
- Loose (vpip>0.40): max 0.18, Nit (vpip<0.18): max 0.45, Default: max 0.30
- Targets: Failure Category D (river overbet bluff vs Pav)
- Expected: reduce river bluff losses by ~50%

### Fix 4: Candidate Sizing Expansion (applied)
- File: core/actions.py
- Flop: 3 sizes (33%, 50%, 75% pot)
- Turn: 3 sizes (40%, 60%, 85% pot)  
- River: 4 sizes (45%, 65%, 90%, 125% pot)
- Facing bet: 3 raise multipliers (2.0x, 2.8x, 3.5x)
- Targets: Failure Category F (passive-then-maniac — no medium options)
- Expected: EV engine can now select intermediate sizes instead of check vs all_in

### Fix 5: Preflop 4bet Discipline (applied)
- File: core/actions.py
- All-in candidate in face_3bet/face_4bet only added when committed (>25% stack in) or short (<20bb)
- Uses existing fourbet_commit_threshold config
- Targets: Failure Category E (preflop overcommit)
- Expected: reduce preflop busts by not 5bet jamming into nit 3bet ranges

---

## Bundle & Validation Status
- Bundle: regenerated (16 modules, 140,987 chars, 3,715 lines)
- Validator: PASS (4/4 tests)
- Suit tests: 21/21 passed
- Regression tests: 9/9 passed
- Pytest all: 30/30 passed

---

## Validation Gate Results (5.1)

### Head-to-Head vs Atlas C
| Seed | 5.1 delta | Atlas delta | Result |
|------|-----------|-------------|--------|
| 5001 | -10,000 | +10,000 | LOSS |
| 5002 | -10,000 | +10,000 | LOSS |
| 5003 | -10,000 | +10,000 | LOSS |

Total: -30,000 | Wins: 0/3
⚠️ Heads-up performance degraded vs 5.0 (which was 2/3 wins). Fix 1 (shove cap) may be too restrictive for heads-up, where shoving is correct more often. Needs further investigation.

### Swiss Screening (6-max)

| Pool | 5.0 Delta | 5.1 Delta | 5.0 Bust | 5.1 Bust | Change |
|------|-----------|-----------|----------|----------|--------|
| official_reference | +63,025 | **+72,074** | 1 | 1 | **+9k** |
| strong_mix | -60,000 | **+3,246** | 6 | 2 | **+63k** |
| pav_latest | -48,461 | **+20,829** | 5 | 4 | **+69k** |
| **Aggregate** | **-45,436** | **+96,149** | **12** | **7** | **+141k** |

### Key Improvements
- **Total delta**: -45k → +96k (141k swing — all 3 pools positive)
- **Bust count**: 12 → 7 (42% reduction)
- **All-in losses**: 17 → 10 (41% reduction)
- **strong_mix**: Worst table went from 6/6 busted to 2/6 busted
- **pav_latest**: From -48k to +20k (+69k improvement)

### Remaining Issues
- Heads-up degraded (0/3 vs 2/3) — Fix 1 too aggressive for 2-player
- pav_latest bust count still 4/6 (improved from 5/6 but still high)
- 5 raise-fold big losses (up from 1) — Fix 3 making river folds that lose chips
- min_hand still -10,236 (category A not fully eliminated)

### Next Steps
1. Evaluate heads-up fix specifically (relax shove cap for 2-player scenarios)
2. Analyze the 5 new raise-fold losses to tune Fix 3
3. Run broader benchmark (more seeds, more pools)
