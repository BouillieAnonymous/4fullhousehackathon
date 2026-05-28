# Pav SkantBot 7.9 vs mybot_5_2: Direct Comparison

> Generated: 2026-05-28
> Method: H2H (3 seeds × 400 hands) + Swiss screening (3 seeds × 2 rounds × 150 hands)

## 1. Head-to-Head: Pav 7.9 vs mybot_5_2

Direct 400-hand matches, 3 seeds:

| Seed | Pav 7.9 | mybot_5_2 | Winner |
|------|---------|-----------|--------|
| 9101 | +10,000 | -10,000 | **Pav** |
| 9102 | -10,000 | +10,000 | 5.2 |
| 9103 | +10,000 | -10,000 | **Pav** |

**Pav wins 2/3.** All matches ended in bust for one side.

---

## 2. Swiss Screening: Pav Pool

Both bots compete in a 6-max pool with 5 opponents: [Pav 7.9, Pav 7.8, Pav 7.7, Pav 7.6, shark]. 3 seeds × 2 rounds × 150 hands.

| Metric | Pav 7.9 | mybot_5_2 | Difference |
|--------|---------|-----------|------------|
| Used as candidate? | No (pool member) | Yes | — |
| 5.2's delta in this pool | — | **-37,090** | — |
| 5.2's bust count | — | 4/6 | — |
| 5.2's rank mean | — | 4.7/6 | — |

5.2 loses -37k per Swiss tournament against the Pav pool. Pav bots consistently take chips from 5.2 through superior preflop play and postflop value extraction.

---

## 3. Architecture Comparison

| Dimension | Pav 7.9 | mybot_5_2 |
|-----------|---------|-----------|
| **Code size** | 1,765 lines (single file) | 5,379 lines (25 files) |
| **Architecture** | Procedural, linear | Modular pipeline, 16 classes |
| **Decision model** | Equity thresholds + frequency charts | ChipEV → RiskAdjustedEV pipeline |
| **Preflop ranges** | GTO mixed-frequency charts (see below) | GTO charts (identical raw data) |
| **Hero preflop decisions** | Chart lookup → 6-factor frequency pipeline → RNG | Fixed frequency caps (open=0.93, 3bet=0.82) |
| **Postflop equity** | eval7 MC (300/400/600 sims) | eval7 MC (100/130/180 sims) |
| **Opponent model** | 10 stats, Beta-Binomial(prior=15.0), ~30 hands to converge | 5 preflop stats, confidence-gated |
| **Risk management** | Variance penalty + SPR commitment | 5 penalty layers + 4 hard intercepts |
| **Parameter tuning** | Optuna (60+ params) | Manual (115 params) |
| **ML/AI** | None (pure heuristics) | LR fold probability model (AUC=0.857) |

---

## 4. Where Pav Is Better

### 4.1 Preflop Mixed Frequency Pipeline

This is the largest single gap. Pav's `_effective_freq()` pipeline:

```
eff_freq = base_freq × pos_aggression × stack_tightness × field_widening × scenario_tightness × standing_modifier
```

| Factor | Pav Value | What It Does |
|--------|-----------|--------------|
| `rfi_tightness` | **1.51** | Opens 51% wider than GTO chart |
| `threebet_tightness` | **0.73** | 3bets 27% tighter than GTO |
| `fourbet_tightness` | **1.24** | 4bets 24% wider |
| `stack_tightness()` | 0.70–1.00 | Smooth interpolation below 80bb |
| `field_widening()` | 1 + 0.071×(6−n) | Gradually widens when short-handed |
| `pos_aggression_{pos}` | 1.0 each | Per-position tuning (6 params) |
| `standing_alpha/beta` | 0.13/0.32 | Tournament ICM adjustment |

Our 5.2 has the same raw GTO charts but uses them **only for opponent range estimation**, not for hero decision-making. Our hero preflop decisions use simple global frequency caps with no chart lookup, no mixed strategy, and no stack/field adaptation.

**Impact:** Pav's preflop play is GTO-anchored but exploitative (adjusts to stack depth, table size, tournament position). Our preflop play is frequency-capped but not chart-informed.

### 4.2 Opponent Modeling Depth

| Stat | Pav | 5.2 | Note |
|------|-----|-----|------|
| VPIP | ✅ | ✅ | — |
| PFR | ✅ | ✅ | — |
| 3bet | ✅ | ✅ | — |
| fold_to_open | ✅ | ✅ | — |
| fold_to_3bet | ✅ | ✅ | — |
| fold_to_cbet (dry) | ✅ | ❌ | Engine reliability unverified |
| fold_to_cbet (wet) | ✅ | ❌ | Engine reliability unverified |
| fold_to_2nd_barrel | ✅ | ❌ | Engine reliability unverified |
| fold_to_3rd_barrel | ✅ | ❌ | Engine reliability unverified |
| check-raise freq | ✅ | ❌ | Engine reliability unverified |
| donk freq | ✅ | ❌ | Engine reliability unverified |
| showdown strength | ✅ | ❌ | eval7-normalized |
| aggression factor | ✅ | ❌ | (raise+bet)/call |
| bet sizing (avg) | ✅ | ❌ | Per-opponent |

Pav has 10 tracked stats vs our 5, but the **reliability of postflop stats from the engine's match_action_log is unverified**. Pav's preflop stats alone may be sufficient for its advantage.

### 4.3 Systematic Parameter Optimization

Pav's 60+ parameters were tuned via Optuna against a reference opponent pool. Our 115 parameters are hand-tuned. Specific values reveal the optimized strategy:

| Parameter | Pav (Optuna) | 5.2 (Manual) | Effect |
|-----------|-------------|-------------|--------|
| C-bet frequency | 0.636 | 0.54 | Pav c-bets more |
| Value bet equity | 0.563 | 0.64 | Pav value-bets thinner (lower threshold) |
| Call threshold | 0.392 | equity-dependent | Pav calls wider preflop |
| Cold start caution | 0.013 | None | Pav only adds 1.3% equity vs unknowns |
| Multiway C-bet penalty | 0.574 | N/A | Pav reduces c-bets 43% per extra opponent |

---

## 5. Where 5.2 Is Better

### 5.1 Postflop Range Convergence

5.2's `CurrentHandRangeUpdater` does street-by-street Bayesian-style range narrowing at the combo level, tracking specific card combinations (e.g., "AsKs") through the hand. Pav's `aggressor_likely_range()` is a rough function based on number of raises, not combo-level updates.

**However:** 5.2's multipliers are hand-written magic numbers (air×0.2, nuts×1.6). This is theoretically correct but uncalibrated.

### 5.2 EV-Based Decision Framework

5.2 computes ChipEV for every candidate action with explicit fold probability and equity inputs, then applies risk adjustment. Pav uses simpler equity-threshold decision rules (e.g., "if equity > 0.563, value bet").

**However:** The EV framework's accuracy depends on its inputs. If fold probability or equity estimates are wrong, the EV output is wrong. Pav's simpler model with better-calibrated inputs may produce better decisions.

### 5.3 Blocker Awareness

5.2 has a tiered blocker system (nut_flush, high_flush, weak_flush, straight). Pav only checks for A/K blockers on the river. 5.2 uses blockers in fold probability estimation, risk assessment, and EV calculation.

### 5.4 ML Fold Probability (Unique to 5.2)

5.2's logistic regression fold model (AUC=0.857) is the only ML component in either bot. Pav uses pure heuristics for fold probability estimation (street-based baseline with PFR adjustment).

---

## 6. Direct Match Dynamics

In the H2H matches, both bots showed extreme aggression. All 3 matches ended in bust for one side within 400 hands — neither bot has heads-up specific logic, and the short-handed dynamic amplifies preflop edge.

Pav's preflop advantage is most visible heads-up:
- Pav's HU-specific ranges (HU_BTN_OPEN = ~290 combos, HU_BB_3BET = ~22 combos) adapt to 2-player dynamics
- 5.2 uses the same 6-max logic heads-up (no HU branch in preflop decision code)
- Result: Pav wins 2/3 through superior HU preflop play

---

## 7. Key Numbers Summary

```
                    Pav 7.9    mybot_5_2    Edge
Code size:           1,765      5,379       Pav (simpler)
Preflop params:      60+        5 global    Pav (tuned)
Opponent stats:      10         5           Pav (deeper, unverified)
Preflop strategy:    Mixed      Binary      Pav (critical gap)
Postflop range:      Coarse     Combo-level 5.2 (uncalibrated)
EV framework:        Simple     Full pipeline 5.2 (input-dependent)
ML:                  None       LR fold prob 5.2 (unique)
Risk management:     Light      5 layers    5.2 (possibly too heavy)
H2H:                 2/3        1/3         Pav
Swiss (Pav pool):    Wins       -37k        Pav
```

---

## 8. What 5.2 Needs to Beat Pav

Based on this analysis, three changes would most close the gap:

### Priority 1: Preflop Mixed-Frequency Chart Pipeline

Replace binary preflop decisions with Pav's `_effective_freq()` model:
- Chart lookup for hero hand in position×scenario frequency dict
- Stack-aware tightness curve
- Field-size widening
- Scenario multipliers (rfi/3bet/4bet tightness)
- Deterministic per-hand RNG

**Expected impact:** Largest single improvement. Addresses the structural preflop gap directly.

### Priority 2: Risk Layer Simplification

Pav uses one variance penalty. 5.2 uses 5 penalty layers + 4 hard blocks. The Fix 6-8 regression (-84k) is evidence that our risk layer actively harms performance. Test whether reducing to 1-2 penalties improves results.

### Priority 3: Optuna Tuning of 15 Key Parameters

Systematically tune the preflop + postflop + risk parameters that have the highest leverage, rather than hand-tuning 115 values.

---

## 9. Bottom Line

Pav 7.9 beats mybot_5_2 2/3 in heads-up and by ~37k in Swiss tournaments. The gap is primarily explained by:

1. **Preflop strategy quality** (Pav: mixed-frequency GTO pipeline; 5.2: fixed-frequency binary)
2. **Parameter optimization** (Pav: Optuna 60+ params; 5.2: manual 115 params)
3. **Code simplicity** (Pav: 1,765 lines doing one thing well; 5.2: 5,379 lines with uncalibrated complexity)

The irony: 5.2 has the more sophisticated architecture (EV pipeline, combo-level range tracking, blocker awareness, ML fold model) but Pav's simpler, better-tuned approach wins. **Calibration beats complexity.**
