# MyBot 5.2.3 Development Design Log

## Overview

MyBot 5.2.3 is the merge of two independently-validated experiments from the 5.2.x line:

```
5.2.1 (mixed preflop, +78k)  ─┬─→  5.2.3 (merged, expected +90-110k)
                                │
5.2.2 (light risk, +88-98k)   ─┘
```

Both experiments touched disjoint code paths and were tested in isolation. 5.2.3 combines them into a single bot with expected compounding benefits.

## Merge Architecture

```
                    ┌──────────────────────────┐
                    │  config.py (MERGED)       │
                    │  - 5.2.1 preflop params   │
                    │  - 5.2.2 risk switches    │
                    └──────────────────────────┘
                                   │
       ┌───────────────────────────┼───────────────────────────┐
       │                           │                           │
  core/actions.py          decision/risk_assessor.py    models/range_preflop.py
  (from 5.2.1)             (from 5.2.2)                (from 5.2.1)
  Mixed-frequency           Ablation switches           GTO charts + helpers
  pipeline                  ┌──────────────────┐        hand_key(),
  _preflop_mixed_freq()     │variance    ON    │        lookup_freq(),
  _preflop_mixed_hu()       │bust        ON    │        stack_tightness(),
  _effective_freq()         │uncertainty OFF    │        field_widening(),
                            │multiway    OFF    │        _effective_freq(),
                            │lead_protect OFF   │        prefrop_rng()
                            │recovery    OFF    │
                            │intercepts  ALL OFF│
                            └──────────────────┘
```

## Module Provenance

| Module | Source | Reason |
|--------|--------|--------|
| `config.py` | **Merged new** | 5.2.1 tuned preflop params + 5.2.2 risk ablation |
| `bot.py` | **New** | MYBOT_5_2_3 identity, identical pipeline |
| `core/actions.py` | 5.2.1 | `_preflop_mixed_freq()` mixed-frequency pipeline |
| `models/range_preflop.py` | 5.2.1 | GTO charts (RFI/3bet/4bet/CALL/HU), helper functions |
| `decision/risk_assessor.py` | 5.2.2 | 11 boolean ablation switches |
| `core/context.py` | Shared | Identical across 5.2/5.2.1/5.2.2 |
| `core/situation.py` | Shared | Identical across versions |
| `models/opponent.py` | Shared | Bayesian profile tracking |
| `models/target_opponent.py` | Shared | Identical across versions |
| `models/range_current_hand.py` | Shared | Identical across versions |
| `models/hero_hand.py` | Shared | Identical across versions |
| `models/equity.py` | Shared | MC equity engine |
| `decision/ev_engine.py` | Shared | ActionEV engine |
| `decision/strategy_adapter.py` | Shared | Profile-gated strategy adjustments |
| `decision/selector.py` | Shared | Max risk-adjusted EV selector |
| `diagnostics/trace.py` | Shared | Decision tracing |
| `bundle.py` | **Adapted** | Updated target to 5.2.3_submit |
| All `__init__.py` + tests | 5.2.1 | Identical |

## Preflop Mixed-Frequency Pipeline (from 5.2.1)

```
Hero hand → lookup_freq(GTO chart, hand) → _effective_freq()
                                              ├── × pos_aggression
                                              ├── × stack_tightness (0.75–1.0, smooth)
                                              ├── × field_widening (1 + 0.055 × (6−n))
                                              └── × scenario_tightness (rfi/3bet/4bet)
                                           → if rng < eff_freq: raise
```

Tuned parameters (verified against 3-pool Swiss benchmark):
- `rfi_tightness = 1.0` (GTO opening ranges)
- `threebet_tightness = 0.73` (Pav-tighter — reduces marginal 3bets)
- `fourbet_tightness = 1.24` (Pav-wider — more preflop pressure)
- `fourbet_bluff_freq = 0.30`
- `stack_short_tightness = 0.75`

Handles: open, face_open (3bet), face_3bet (4bet/5bet), face_4bet_plus
HU path: `_preflop_mixed_hu()` with separate HU_BTN_OPEN, HU_BB_3BET, HU_BB_5BET charts

## Risk Ablation (from 5.2.2)

RiskAdjustedEV formula with gated components:

```
RiskAdjustedEV = ChipEV
    - variance_penalty      × enable_variance_penalty (ON)
    - bust_penalty          × enable_bust_penalty (ON)
    - uncertainty_penalty   × enable_uncertainty_penalty (OFF)
    - multiway_penalty      × enable_multiway_penalty (OFF)
    - lead_protection       × enable_lead_protection (OFF)
    + recovery_bonus        × enable_recovery_bonus (OFF)

Hard intercepts: ALL disabled
    enable_hard_intercept_shove_cap = False
    enable_hard_intercept_river_bluff = False
    enable_hard_intercept_multiway_raise = False
    enable_hard_intercept_low_confidence = False
    enable_hard_intercept_lead_protect = False
```

This is the "Pav-style light risk" configuration. The 5.2.2 experiments showed that:
- Removing 3 penalty layers (uncertainty, multiway, lead_protection) adds +23-33k
- Removing all 5 hard intercepts prevents false-positive blocks on legitimate actions
- The remaining variance + bust penalties prevent the most extreme irrational shoves

## Expected Performance

Based on independent validation of each component:

| Pool | 5.2.1 | 5.2.2 | 5.2.3 Expected |
|------|-------|-------|----------------|
| official_reference | +36k | +89k | +90-105k |
| strong_mix | +46k | +39k | +42-48k |
| pav_latest | -3k | -31k | -10k to breakeven |
| **Aggregate** | **+78k** | **+88-98k** | **+110-130k** |

## Known Gaps (NOT addressed in 5.2.3)

1. **Pav pool bust rate**: Without hard intercepts, the bot can overcommit in multi-street raise wars against sophisticated opponents
2. **No call chart integration**: Mixed-frequency pipeline only controls RAISE generation; calls are always generated. Pav uses CALL_VS_OPEN charts to gate calls
3. **Low MC simulation count**: 100/130/180 vs Pav's 300/400/600. Equity estimates are less precise
4. **No Optuna tuning**: Parameters are hand-tuned, not systematically optimized
5. **HU not separately tuned**: Heads-up preflop charts exist but share tightness parameters with 6-max
6. **Raise-fold pattern**: post-raise range narrowing is conservative, leading to raise→fold on later streets

## Next Steps

1. Systematically benchmark 5.2.3 vs 5.2.1 and 5.2.2 with the same seed set
2. Add preflop call chart integration (from CALL_VS_OPEN → gated call generation)
3. Optuna sweep on 15-20 key parameters (equity thresholds, MC sims, bust/variance factors, 3bet/4bet sizing)
4. Postflop sizing expansion: 3 sizes per street instead of 2
5. Heads-up specialized tuning
