# Pav SkantBot 7.9 vs mybot_5_2: Program Structure Analysis

> Generated: 2026-05-28
> Source: `external_pav_skantbot7_9/bot.py` (1,765 lines) vs `mybot_5_2/` (25 files, 5,379 lines)

## 1. Architecture Overview

### Pav 7.9: Single-File Procedural

```
bot.py (1,765 lines)
├── 1. Imports                     (lines 33-64)
├── 2. Engine constants            (lines 67-75)
├── 3. Config dataclass            (lines 82-224, 60+ params)
├── 4. Range data                  (lines 227-369, GTO charts)
├── 5. Helper functions            (lines 372-505)
├── 6. Opponent modelling          (lines 508-758, BehaviouralProfile)
├── 7. Position derivation         (lines 760-817)
├── 8. Equity calculation          (lines 900-1156, eval7 MC)
├── 9. Preflop decision            (lines 1158-1469)
├── 10. Postflop decision          (lines 1472-1719)
└── 11. decide() entry point       (lines 1722-1766)
```

No classes except `Config` (dataclass) and `BehaviouralProfile` (dataclass). All decision logic is procedural functions.

### mybot_5_2: Multi-File Modular Pipeline

```
mybot_5_2/ (25 files, 5,379 lines)
├── bot.py                         # decide() entry, pipeline orchestration
├── config.py                      # Config dataclass (115 params)
├── bundle.py                      # Submission bundler
├── core/
│   ├── context.py                 # DecisionContext: state parsing
│   ├── situation.py               # MatchSituationModel: risk modes
│   └── actions.py                 # CandidateActionGenerator, LegalActionBuilder
├── models/
│   ├── opponent.py                # OpponentModel: Bayesian profiles
│   ├── target_opponent.py         # TargetOpponentResolver
│   ├── range_preflop.py           # RangePreflopModel: GTO charts
│   ├── range_current_hand.py      # CurrentHandRangeUpdater: combo-level narrowing
│   ├── hero_hand.py               # HeroHandAnalyzer: eval7 evaluation
│   └── equity.py                  # EquityModel: Monte Carlo simulation
├── decision/
│   ├── ev_engine.py               # ActionEVEngine: ChipEV + ML fold model
│   ├── strategy_adapter.py        # StrategyAdapter: opponent-gated sizing
│   ├── risk_assessor.py           # RiskAssessor: 5 penalty layers + 4 hard blocks
│   └── selector.py                # ActionSelector: max RiskAdjustedEV + mixing
├── diagnostics/
│   └── trace.py                   # DecisionTracer: structured logging
├── data/                          # .npz ML weights (optional)
└── tests/
    ├── test_regression.py         # 10 regression tests
    └── test_suit_awareness.py     # 21 combo/suit tests
```

16 classes with explicit dependency ordering. Each module has a single responsibility.

---

## 2. Decision Flow Comparison

### Pav: Linear Procedural Flow

```
decide(state)
  ├── parse position, hand, scenario
  ├── update opponent profiles from match_action_log
  ├── if 2 players → decide_preflop_hu()
  ├── if 6-max preflop → decide_preflop_6max()
  │   ├── scenario == "open"       → lookup RFI_FREQS[position][hand]
  │   ├── scenario == "face_open"  → lookup THREEBET_FREQS + THREEBET_CALL_FREQS
  │   ├── scenario == "face_3bet"  → lookup FOURBET_VALUE/BLUFF + jam-or-fold
  │   └── scenario == "face_4bet"  → lookup FIVEBET_FREQS
  ├── if postflop → decide_postflop()
  │   ├── equity_vs_random() / equity_vs_range()
  │   ├── equity > value_bet → value bet with sizing
  │   ├── equity > call_threshold → call
  │   └── bluff check → bluff with frequency
  └── return action dict
```

**Key characteristic:** Decision tree. Scenario → lookup → threshold comparison → action. No intermediate data structures between stages.

### 5.2: Pipeline with Explicit Data Flow

```
decide(state)
  ├── 1. DecisionContext.from_state()      → ctx (parsed state)
  ├── 2. OpponentModel.refresh(ctx)        → updated profiles
  ├── 3. MatchSituationModel.evaluate()    → situation (risk mode)
  ├── 4. TargetOpponentResolver.primary()  → target opponent
  ├── 5. RangePreflopModel.estimate()      → base_range
  ├── 6. CurrentHandRangeUpdater.apply()   → narrowed_range
  ├── 7. HeroHandAnalyzer.analyze()        → hero_features
  ├── 8. EquityModel.estimate()            → equity (float)
  ├── 9. CandidateActionGenerator.generate() → candidates
  ├── 10. ActionEVEngine.evaluate()        → evaluations (ChipEV each)
  ├── 11. StrategyAdapter.adapt()          → sizing/frequency markers
  ├── 12. Normalize raise→all_in
  ├── 13. EVEngine.recompute_ev()          → consistent fold_prob + chip_ev
  ├── 14. Apply adapter markers            → _fold_mult, _chip_mult
  ├── 15. RiskAssessor.assess()            → RiskAdjustedEV + hard blocks
  ├── 16. ActionSelector.select()          → best action (+ mixing)
  └── 17. LegalActionBuilder.build()       → engine-legal action dict
```

**Key characteristic:** Data pipeline. Each stage produces typed intermediate data consumed by the next stage. Explicit state transformations at every step.

---

## 3. Preflop Strategy: The Critical Difference

### Pav: Mixed-Frequency Chart Pipeline

```python
# 1. Look up hand in position×scenario chart
base_freq = lookup_freq(RFI_FREQS.get(position, {}), hand)

# 2. Apply 6-factor frequency pipeline
eff_freq = _effective_freq(base_freq, position, "open", stack_bb, n_active, cfg)
#   = base_freq × pos_aggression × stack_tightness() × field_widening() × rfi_tightness × standing_modifier

# 3. Randomized decision
if eff_freq > 0 and rng.random() < eff_freq:
    return {"action": "raise", "amount": open_size}
```

**Tunable parameters per scenario:**

| Scenario | Tightness Param | Optuna Value |
|----------|----------------|--------------|
| RFI (open) | `rfi_tightness` | 1.51 |
| 3bet | `threebet_tightness` | 0.73 |
| 4bet | `fourbet_tightness` | 1.24 |

**Stack-aware tightness (smooth curve):**
```python
def stack_tightness(stack_bb, cfg):
    if stack_bb >= cfg.stack_full_threshold_bb:  # 80bb
        return 1.0
    if stack_bb <= cfg.stack_short_threshold_bb:  # 30bb
        return cfg.stack_short_tightness  # 0.70
    # Linear interpolation
    t = (stack_bb - 30) / (80 - 30)
    return 0.70 + t * 0.30
```

**Field-size widening:**
```python
def field_widening(n_active, cfg):
    if n_active >= 6:
        return 1.0
    return 1.0 + cfg.shrink_widening_factor * (6 - n_active)
    # 5-handed: 1.071, 4-handed: 1.142, 3-handed: 1.214
```

### 5.2: Binary Fixed-Frequency Decision

```python
# Fixed frequency caps, no chart lookup for hero's own hand
if scenario == "open":
    if random.random() < cfg.open_frequency:  # 0.93
        return raise(open_size_bb * BB)
    return check_or_fold()
elif scenario == "face_open":
    if random.random() < cfg.threebet_frequency:  # 0.82
        return raise(current_bet * 3.35)
```

**Key difference:** 5.2 does NOT consult the GTO charts for hero decisions. It uses global frequency caps with no position awareness, no stack adaptation, no field-size adjustment. The GTO charts exist in `range_preflop.py` but are used ONLY for opponent range estimation.

---

## 4. Opponent Modeling

### Pav: 10-Track Beta-Binomial Profiles

```python
@dataclass
class BehaviouralProfile:
    stats: dict  # 10 stats, each with (n_pos, n_obs) counts
    avg_bet_sizes: list
    showdown_strengths: list

    PRIORS = {
        "vpip":               (6, 14),   # 30%
        "pfr":                (4, 16),   # 20%
        "three_bet":          (2, 18),   # 10%
        "fold_to_3bet":       (12, 8),   # 60%
        "fold_to_cbet_dry":   (12, 8),   # 60%
        "fold_to_cbet_wet":   (8, 12),   # 40%
        "fold_to_2nd_barrel": (10, 10),  # 50%
        "fold_to_3rd_barrel": (8, 12),   # 40%
        "donk":               (1, 19),   # 5%
        "check_raise":        (1, 19),   # 5%
    }
    prior_weight = 15.0

    def stat(self, name):
        alpha, beta = self.PRIORS[name]
        return (n_pos + alpha * prior_weight) / (n_obs + (alpha+beta) * prior_weight)
```

**Classification:**
- `is_maniac()`: VPIP > 0.44 AND PFR > 0.48
- `is_calling_station()`: VPIP > 0.38 AND PFR < 0.20
- `is_unknown()`: hands < 6 → cold_start_caution (+0.013 equity threshold)

### 5.2: 5-Track Confidence-Gated Profiles

```python
@dataclass
class OpponentProfile:
    PRIORS = {
        "vpip":         (6, 14),   # 30%
        "pfr":          (4, 16),   # 20%
        "threebet":     (2, 18),   # 10%
        "fold_to_open": (10, 10),  # 50%
        "fold_to_3bet": (12, 8),   # 60%
    }
    prior_scale = 0.4  # Much weaker prior than Pav's 15.0

    def confidence(self):
        if hands >= 20: return "high"
        if hands >= 8:  return "medium"
        if hands >= 3:  return "low"
        return "unknown"
```

**Classification:**
- `maniac`: VPIP > 0.52 AND PFR > 0.40
- `nit`: VPIP < 0.18 AND PFR < 0.10
- `aggressive`: PFR >= 0.42
- `station`: VPIP >= 0.48 AND PFR <= 0.20
- `regular`: default

---

## 5. Risk Management

### Pav: Minimal, Mathematical

```python
def passes_variance_check(state, owed, hole, cfg):
    risk_pct = owed / stack
    if risk_pct < 0.10:
        return True  # skip check for small risks
    variance_term = cfg.variance_c * (risk_pct ** 2)  # 0.037 * risk²
    required_eq = pot_odds + variance_term
    return equity >= required_eq

# Stack preservation thresholds
if risk_pct > 0.30:  # High risk
    required_eq = 0.84 (vs normal) or 0.68 (vs maniac)
elif risk_pct > 0.15:  # Medium risk
    required_eq = 0.55 (vs normal) or 0.74 (vs maniac)
```

1 variance penalty (quadratic in risk fraction) + 2 stack preservation thresholds.

### 5.2: Heavy, Multi-Layer

```python
RiskAdjustedEV = ChipEV
    - VariancePenalty       (0.08 × risk_frac × pot_bb)
    - BustPenalty           (0.15 × risk_frac × stack_bb × elimination_pressure)
    - UncertaintyPenalty    (0.10 × risk_frac × 20bb, hands<3 → ×1.5)
    - MultiwayPenalty       (0.04 × extra_opps × pot_bb)
    - LeadProtectionPenalty (0.12 × pot_bb, if equity<0.55 in PROTECT_LEAD mode)
    + RecoveryBonus         (0.06 × pot_bb, if trailing)

# 4 hard intercepts
1. Deep river bluff: block if equity<0.25 AND fold_prob<0.25 AND stack>50bb
2. Multiway raise: block if equity<0.72 AND active_opponents>=2
3. Low confidence exploit: block if hands<6 AND equity<0.40 AND large action
4. Lead protection: block if PROTECT_LEAD AND equity<0.50 AND risk>0.15
```

5 penalty layers + 4 hard intercepts + 5 risk modes (NORMAL, SHORT_STACK, PROTECT_LEAD, CRITICAL_SURVIVAL, RECOVERY).

---

## 6. Postflop Equity & Decision

### Pav: Threshold-Based

```python
equity = equity_vs_random(hole, board, n_sims=300)  # or equity_vs_range()

if equity > cfg.equity_value_bet:      # 0.56
    bet(value_size * pot)
elif equity > cfg.equity_thin_value:   # 0.48 (IP only)
    bet(thin_size * pot)
elif equity > cfg.equity_call_threshold:  # 0.39
    call()
elif can_bluff:
    if random < bluff_freq:  # 0.052 IP, 0.039 OOP
        bet(bluff_size * pot)
```

Simple, threshold-driven. C-bet frequency adjusted by board texture (paired: -0.33, monotone: -0.26, connected: -0.04, high-card: +0.15).

### 5.2: EV-Based with ML Fold Model

```python
# Generate candidates: fold, check, call, raise(sizes), all_in
candidates = generator.generate(ctx, situation)

# Compute ChipEV for each
for cand in candidates:
    fold_prob = estimate_fold_probability(ctx, cand, signals)  # ML or heuristic
    if cand == "fold":    ev = 0
    if cand == "check":   ev = equity * pot
    if cand == "call":    ev = equity*pot - (1-equity)*cost
    if cand == "raise":   ev = fold_pct*pot + call_pct*EV_when_called

# Risk-adjust and select best
evaluations = risk_assessor.assess(evaluations, ...)
best = selector.select(evaluations)
```

Generates multiple candidates, computes explicit EV for each, risk-adjusts, selects best. ML fold model (LR AUC=0.857) replaces heuristic (AUC=0.645) when weights present.

---

## 7. Parameter Count & Tuning

| Category | Pav | 5.2 | Pav Tuned? | 5.2 Tuned? |
|----------|-----|-----|------------|------------|
| Preflop tightness | 3 | 3 frequencies | Optuna | Manual |
| Position aggression | 6 | 0 | Optuna | N/A |
| Stack tightness | 3 | 0 | Optuna | N/A |
| Field widening | 1 | 1 | Optuna | Manual |
| Postflop equity thresholds | 4 | 4 | Optuna | Manual |
| Bet sizing | 8 | 8 | Optuna | Manual |
| C-bet / bluff | 6 | 3 | Optuna | Manual |
| Risk / variance | 3 | 7 | Optuna | Manual |
| Opponent model | 4 | 5 | Optuna | Manual |
| Standing / ICM | 3 | 0 | Optuna | N/A |
| Cold start | 2 | 0 | Optuna | N/A |
| **Total** | **~60** | **~115** | **All Optuna** | **All Manual** |

---

## 8. Unique Features Summary

### Only Pav Has

| Feature | Implementation |
|---------|---------------|
| Mixed-frequency preflop charts | `_effective_freq()` 6-factor pipeline |
| Stack-aware tightness curve | Linear interpolation [0.70, 1.0] over 30-80bb |
| Field-size widening | `1 + 0.071 × (6 - n_active)` |
| Per-position aggression | 6 `pos_aggression_{pos}` multipliers |
| Tournament ICM preflop | `tanh(k × delta / stack)` standing modifier |
| Small-open detection | Boost 3bet/call vs min-raises |
| Maniac table adaptation | Tighten to premium only when maniac present |
| Heads-up preflop branch | Separate HU ranges (5 charts) |
| Deterministic RNG | `zlib.crc32(hand_id + seat)` for CRN compatibility |
| Showdown strength tracking | eval7-normalized per-opponent |
| Aggression factor | (raise+bet)/call per opponent |
| SPR commitment model | Logistic regression for commitment decisions |
| River MDF + V2B model | Minimum defense frequency with blocker adjustment |

### Only 5.2 Has

| Feature | Implementation |
|---------|---------------|
| Combo-level range tracking | `CurrentHandRangeUpdater` street-by-street narrowing |
| Full EV pipeline | ChipEV computation for every candidate action |
| ML fold probability | Logistic regression (AUC=0.857) with opponent calibration |
| Multi-tier blocker awareness | nut_flush, high_flush, weak_flush, straight |
| 5-mode risk assessment | NORMAL, SHORT_STACK, PROTECT_LEAD, CRITICAL_SURVIVAL, RECOVERY |
| Strategy adapter | Opponent-profile-gated bet sizing/frequency markers |
| Structured diagnostics | `DecisionTracer` per-decision structured logs |
| Regression test suite | 30 tests (10 regression + 21 suit awareness) |
| Modular architecture | 25 files, 16 classes, explicit dependency order |
| Fallback ML design | Delete `data/` → reverts to heuristic |

---

## 9. Key Insights

### 9.1 Calibration > Complexity

Pav has 1,765 lines of simple procedural code. 5.2 has 5,379 lines of sophisticated modular architecture. Pav wins.

The explanation is not that 5.2's architecture is wrong — it's that **uncalibrated complexity adds noise without adding signal**. Pav's simpler codebase is easier to tune, easier to verify, and easier to understand what each parameter does.

### 9.2 The Preflop Frequency Pipeline Is the Single Biggest Gap

Pav's `_effective_freq()` is ~30 lines of code. It's the single function that most explains why Pav beats 5.2. It transforms static GTO charts into dynamic, adaptive mixed strategies. 5.2 has the same GTO charts but no frequency pipeline.

### 9.3 Risk Over-Conservatism Is Likely Hurting 5.2

Pav has 1 variance penalty + 2 stack thresholds. 5.2 has 5 penalty layers + 4 hard intercepts + 5 risk modes. The Fix 6-8 regression (-84k aggregate when adding MORE conservatism) is strong evidence that 5.2's risk layer is too heavy.

### 9.4 Both Bots Lack True Machine Learning

Pav uses zero ML. 5.2 uses one LR model for fold probability (AUC=0.857). Neither uses neural networks, reinforcement learning, or any form of online adaptation beyond Bayesian stat tracking. The "ML" in 5.2 is a small sklearn model trained on 777 hand-labeled samples — it's ML in the sklearn sense, not the deep learning sense.

### 9.5 The Architecture Debate Is Settled by Results

| Metric | Pav | 5.2 |
|--------|-----|-----|
| H2H | 2/3 wins | 1/3 |
| Swiss (Pav pool) | Wins | -37k |
| Code complexity | Low | High |
| Tuning quality | High (Optuna) | Low (Manual) |
| Theoretical ceiling | Lower | Higher |

5.2 has the higher theoretical ceiling (combo-level range tracking, full EV pipeline, ML integration) but Pav has the higher current performance. The gap is execution, not architecture.

---

## 10. Recommendation

1. **Adopt Pav's preflop frequency pipeline** — `_effective_freq()` with stack/field/scenario multipliers. This is ~30 lines of code and the highest-leverage change.
2. **Simplify the risk layer** — reduce from 5 penalties + 4 hard blocks to 1-2 variance penalties, matching Pav's lighter approach. Run ablation to confirm.
3. **Optuna-tune 15 high-leverage params** — not all 115. Start with preflop tightness + key equity thresholds + risk factors.
4. **Add deterministic RNG** — `zlib.crc32(hand_id + seat)` for reproducible mixed strategies.
5. **Keep 5.2's unique advantages** — ML fold model, combo-level range tracking, blocker awareness. These are real differentiators once the base is calibrated.
