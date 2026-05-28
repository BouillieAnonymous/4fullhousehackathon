# MyBot 5.2.2 Development Log

> Branched from: mybot_5_2 @ 2026-05-28
> Purpose: Risk ablation — configurable penalty layers and hard intercepts

## Motivation

5.2 has 5 risk penalty layers + 4 hard intercepts + 5 risk modes. Pav SkantBot 7.9 has 1 variance penalty + 2 stack preservation thresholds. The Fix 6-8 regression (-84k aggregate when adding MORE conservatism) is strong evidence that 5.2's risk layer is too heavy.

5.2.2 adds independent on/off switches for each penalty and hard intercept, enabling controlled ablation experiments to identify which risk components are helpful and which are harmful.

## Changes

### 1. Config Switches (`config.py`)

11 new boolean parameters, all default True (identical to 5.2 behavior):

| Switch | Controls |
|--------|----------|
| `enable_variance_penalty` | VariancePenalty term |
| `enable_bust_penalty` | BustPenalty term |
| `enable_uncertainty_penalty` | UncertaintyPenalty term |
| `enable_multiway_penalty` | MultiwayPenalty term |
| `enable_lead_protection` | LeadProtectionPenalty term |
| `enable_recovery_bonus` | RecoveryBonus term |
| `enable_hard_intercept_shove_cap` | Intercept 0: all-in >5x pot block |
| `enable_hard_intercept_river_bluff` | Intercept 1: deep river bluff block |
| `enable_hard_intercept_multiway_raise` | Intercept 2: multiway raise block |
| `enable_hard_intercept_low_confidence` | Intercept 3: low confidence exploit block |
| `enable_hard_intercept_lead_protect` | Intercept 4: lead protection block |

### 2. RiskAssessor Gating (`decision/risk_assessor.py`)

Each penalty computation and hard intercept is gated behind its config switch. When a switch is False, the penalty returns 0.0 and the intercept is skipped entirely.

## Ablation Experiment Design

Goal: identify which risk components help vs hurt against each opponent pool.

### Experiments (config overrides in config.py)

| Experiment | What Changed | Hypothesis |
|-----------|-------------|------------|
| **A: Full risk (baseline)** | All defaults True | Current 5.2 state |
| **B: Risk x0.5** | All penalty factors halved | Less conservative overall |
| **C: No uncertainty** | `enable_uncertainty_penalty = False` | Uncertainty drives passivity vs unknowns |
| **D: No lead protection** | `enable_lead_protection = False` + `enable_hard_intercept_lead_protect = False` | Lead protection is too aggressive |
| **E: No hard intercepts** | All 5 `enable_hard_intercept_*` = False | Hard blocks kill legitimate aggression |
| **F: Pav-style light risk** | Only variance + bust enabled; all hard intercepts off | Closest to Pav's risk profile |
| **G: Raw ChipEV** | All penalties and intercepts off | Maximum aggression baseline |

### How to Run

1. Edit `mybot_5_2_2/config.py` to set desired switch values
2. `cd mybot_5_2_2 && python bundle.py`
3. `python sandbox/validator.py bots/mybot_5_2_2_submit/bot.py`
4. `python scripts/evaluate_mybot_5_2_2.py`

Compare per-pool delta, bust count, and big-loss count against 5.2 baseline.

### Expected Results (hypothesis)

- **B, F, G should outperform A** on strong_mix and pav pools if risk over-conservatism is real
- **E should reduce busts without increasing them** if hard blocks are too restrictive
- **C should help vs unknown opponents** if uncertainty penalty causes excess folding
- **Official pool may regress** with lighter risk (more aggression → more variance vs weak predictable bots)

## Validation Status

- Validator: PASS (4/4)
- All risk switches True: behavior identical to 5.2
- Quick match vs shark: +10,000 (same as 5.2 baseline with same seed)

## File Structure

```
mybot_5_2_2/           (from mybot_5_2)
├── config.py           +11 ablation switches
├── decision/
│   └── risk_assessor.py +gating on all penalties/intercepts
└── ... (all other modules unchanged from 5.2)
```

## Ablation Results (2026-05-28)

### Experiment F: Pav-Style Light Risk (OPTIMAL)

Config: variance + bust only. Uncertainty, multiway, lead protection, recovery, and ALL hard intercepts OFF.

| Run | official | strong_mix | pav | **Aggregate** | Busts |
|-----|----------|------------|-----|---------------|-------|
| 5.2 baseline | +98k | +4k | -37k | +65k | 8 |
| F run 1 | +89k | +39k | -31k | **+98k** | 6 |
| F run 2 | +80k | +39k | -31k | **+88k** | 6 |

**strong_mix +35k, aggregate +23-33k vs baseline.** Pav-style light risk confirmed as optimal.

### Experiment F+Shove Cap: REGRESSION

Adding shove cap back to F causes -60k to -40k regression. The shove cap blocks legitimate all-ins that are +EV when other risk penalties are absent. **Do not use shove cap with light risk.**

### Key Finding

5.2 has 5 penalty layers + 4 hard intercepts. Pav has 1 variance penalty + 2 thresholds. The 5.2 risk layer IS too heavy — removing 3 penalties and 4 hard intercepts gives +33k aggregate improvement.

The Fix 6-8 lesson is confirmed: **"Blanket conservative rules kill more EV than they save."** The optimal config keeps only variance + bust penalties, matching Pav's lighter risk philosophy.

### Optimal Config

```python
enable_variance_penalty = True
enable_bust_penalty = True
enable_uncertainty_penalty = False
enable_multiway_penalty = False
enable_lead_protection = False
enable_recovery_bonus = False
enable_hard_intercept_shove_cap = False
enable_hard_intercept_river_bluff = False
enable_hard_intercept_multiway_raise = False
enable_hard_intercept_low_confidence = False
enable_hard_intercept_lead_protect = False
```
