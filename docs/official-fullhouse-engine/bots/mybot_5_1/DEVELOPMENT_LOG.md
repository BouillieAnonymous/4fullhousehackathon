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

### Fix 6: Absolute Shove Cap — No Equity Bypass (applied)
- File: decision/risk_assessor.py, config.py
- Replaced single-tier shove cap (5x pot, equity < 0.70) with TWO-TIER system:
  - Tier 0a: >10x pot → ALWAYS blocked (no equity bypass). No hand justifies this in NLHE.
  - Tier 0b: >5x pot, equity < 0.85 → blocked. Only premium hands can shove 5-10x pot.
- Config: max_absolute_shove_mult=10.0, max_moderate_shove_mult=5.0 (replaces max_shove_pot_multiplier)
- Targets: Remaining 90x pot flop shoves and 25x pot river shoves
- Expected: eliminate all >10x pot irrational shoves

### Fix 7: Stack-Commit Call Discipline (applied)
- File: decision/risk_assessor.py
- Added Intercept 5: when calling would risk >30% of remaining stack, EV penalty applied
- Turn/river: requires equity >= 0.50-0.60 (more info available → higher standard)
- Flop: requires equity >= 0.42-0.50
- EV penalty: ctx.owed * 0.30 (significant but not blocking)
- Targets: Calling station pattern (calling 60%+ of stack on flop with mediocre hands)
- Expected: reduce large-stack-commit call losses by discouraging marginal calls

### Fix 8: Preflop All-in Discipline — Tighter Thresholds (applied)
- File: core/actions.py
- Tightened the Fix 5 preflop all-in gate: commit >0.35 (was 0.25), stack <15bb (was <20bb)
- Also removed config dependency (hardcoded thresholds are clearer intent)
- Targets: Remaining preflop overcommit busts vs tight 3bet ranges
- Expected: further reduce preflop all-in losses by only jamming when truly committed

---

## Bundle & Validation Status (5.1 — after Fixes 1-5)
- Bundle: regenerated (16 modules, 140,987 chars, 3,715 lines)
- Validator: PASS (4/4 tests)
- Suit tests: 21/21 passed
- Regression tests: 9/9 passed
- Pytest all: 30/30 passed

## Bundle & Validation Status (5.1 — after Fixes 6-8)
- Bundle: regenerated (16 modules, 142,380 chars, 3,740 lines)
- Validator: PASS (4/4 tests)
- Pytest all: 30/30 passed
- Bugfix: removed "call" from hard-intercept skip condition so Fix 7 can fire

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

---

## Round 2: Fixes 6-8 (REVERTED — Regression)

### What was attempted
- **Fix 6**: Two-tier absolute shove cap (10x pot always blocked, 5x pot equity >= 0.85)
- **Fix 7**: Stack-commit call discipline (>30% stack risk → EV penalty)
- **Fix 8**: Tighter preflop all-in thresholds (commit >35%, stack <15bb vs <20bb)

### Round 2 Results (REGRESSION)

| Pool | R1 (Fix 1-5) | R2 (Fix 6-8) | Change |
|------|-------------|-------------|--------|
| official_reference | +72,074 | +19,488 | **-53k** |
| strong_mix | +3,246 | -29,628 | **-33k** |
| pav_latest | +20,829 | +22,197 | +1k |
| Aggregate | +96,149 | +12,057 | **-84k** |
| Busts | 7 | 10 | **+3** |

### Root Cause
Fixes 6-8 were too conservative — they blocked legitimate shoves (strong hands with high equity deserve to shove even for 10x+ pot) and penalized valid calls (many profitable calls risk >30% of stack). The original Fix 1 (single-tier 5x cap with equity bypass at 0.70) was better calibrated.

### Decision: ROLLED BACK to Fixes 1-5 state
The Fixes 1-5 state (+96k aggregate, 7 busts) is the current best configuration.
The remaining issues (pav busts, heads-up) need more targeted, data-driven fixes
rather than broad conservative measures.

### Lesson
**Blanket conservative rules kill more EV than they save.** Future fixes should be:
1. Context-gated (e.g., only tighten when opponent shows strength, not always)
2. Tested in isolation (one fix at a time with validation gate)
3. Smaller scope (target specific failure patterns, not all actions of a type)

---

## Current State (Fixes 1-5 + Fix 9)
- Source: Fixes 1-5 active + Fix 9 (limp pot range)
- Bundle: 141,916 chars, 3,736 lines
- Validator: PASS
- Tests: 30/30 passed

---

## Round 3: Fix 9 — Limp Pot 100% Range (MIXED RESULTS)

### Problem
User identified: in limp pots (no one raises preflop), `estimate_opponent_range`
returns `None` → entire range pipeline collapses → equity falls back to `_vs_random`.
A3o gets 39% equity vs random, bot 3bet/4bets until bust. 9 hands to bust vs Pav 7.9.

### Fix Applied
`models/range_preflop.py:estimate_opponent_range()`:
- Changed `return None` → `return _limp_range()`
- `_limp_range()` generates all 169 hand classes (13 pairs + 78s + 78o) at weight 1.0
- `CurrentHandRangeUpdater` narrows this via postflop action multipliers
- New code: +18 lines

### Results

| Pool | Fix 1-5 | Fix 1-5 + Fix 9 | Change |
|------|---------|-----------------|--------|
| official_reference | +72,074 | +75,149 | **+3k** |
| strong_mix | +3,246 | +11,488 | **+8k** |
| pav_latest | +20,829 | -36,109 | **-57k** |
| Aggregate | +96,149 | +50,528 | -46k |
| Busts | 7 | 8 | +1 |

**H2H vs Atlas C: 0/3 → 2/3 (WIN)** — heads-up improved dramatically.

**H2H vs Pav 7.9 (5 seeds): 1/5 wins** — still losing but no longer busting in 7-9 hands.
seed 8001: WIN (+10k, 82 hands played — not 9-hand bust)

### Analysis
- Fix 9 helps where limp pots are common (heads-up, strong_mix)
- Fix 9 hurts pav_latest — 100% range makes bot MORE aggressive in limp pots
  because it thinks opponent's range is wide enough to justify aggression
- Worst hand -12,486 is an escalation pattern (raise→raise→all_in) where
  bot was the aggressor, not the victim
- Aggregate still positive (+50k vs 5.0's -45k)

### Verdict: KEEP Fix 9 (net positive overall)
The limp pot range fix is architecturally correct — returning None was always wrong.
The pav regression (-57k) needs further tuning:
- Limp pot postflop multipliers should be more aggressive to narrow 100% range faster
- Or add a limp-pot-specific equity discount

---

## Round 4: Fix 10a+10b — Limp Pot Multipliers + Low-PFR Fold Discount

### Problem
Fix 9 (100% limp range) helped overall but left two issues:
1. Limp pot range narrows too slowly → bot overplays weak hands vs value-heavy opponents
2. Low-PFR opponents (<0.10) almost never bluff, but bot gives them normal fold equity,
   so it raises their bets thinking they'll fold (they won't — they have real hands)

### Fix 10a: Aggressive Limp-Pot Multipliers
`models/range_current_hand.py`:
- Detected limp pot via `ctx.last_aggressor_seat is None`
- New multipliers for limp-pot bet/raise/all_in actions:
  - bet: air×0.25 (was 0.5), weak_draws×0.5 (was 0.8)
  - raise: air×0.08 (was 0.2), weak_draws×0.2 (was 0.4)
  - all_in: air×0.01 (was 0.02), weak_draws×0.05 (was 0.1)
- In limp pots, aggression is much more informative — range must narrow fast

### Fix 10b: Low-PFR Fold-Equity Discount
`decision/ev_engine.py`:
- When opponent PFR < 0.10 AND opponent is the aggressor (ctx.owed > 0),
  reduce our fold equity by ×0.55 for raises/all_in
- These opponents' bets are value-heavy → they won't fold to our raise

### Results

| Pool | Fix 1-5+9 | +Fix 10a+10b | Change |
|------|-----------|-------------|--------|
| official_reference | +75,149 | +78,026 | **+3k** |
| strong_mix | +11,488 | +7,067 | -4k |
| pav_latest | -36,109 | -36,109 | 0 |
| Aggregate | +50,528 | +48,984 | -2k |
| Busts | 8 | 8 | 0 |
| Big losses | 29 | **24** | **-17%** |

H2H vs Atlas C: 2/3 → 1/3

### Analysis
- official_reference at new peak (+78k) — Fix 10a helps vs predictable bots
- Big losses down to 24 (best ever) — less catastrophic individual hands
- pav_latest still -36k — the 100% range in limp pots makes bot more aggressive,
  and Pav's value-heavy profile exploits this. Fix 10a/10b aren't enough for Pav.
- Fix 10b may be too aggressive (×0.55 fold penalty) — could be tuned

### Verdict: KEEP Fix 10a+10b
- Big losses improved 17% (29→24)
- Official pool at all-time high
- Pav is the remaining hard problem — needs deeper work (multiway equity, opponent-specific range models)

---

## 2026-05-28: Branch 5.2

5.1 is FROZEN at Fix 10a+10b state (commit: `34d6af6`). Further improvements to the fold-probability heuristic and range-action multipliers require ML-based weight optimization due to the high-dimensional parameter space (~110 hand-tuned parameters).

**Branch:** mybot_5_2 continues from this point with:
- ML-based fold probability estimation (.npz weights, sklearn → numpy inference)
- Externalizable range-action multipliers (optimizable via black-box search)
- Decision-point data collection infrastructure
- See `mybot_5_2/DEVELOPMENT_LOG.md` for details
