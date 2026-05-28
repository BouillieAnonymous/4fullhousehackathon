# MyBot 5.2.3 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2 (baseline)
> Purpose: Merge 5.2.1 (mixed preflop) + 5.2.2 (light risk)

## Motivation

Two independent experiments proved beneficial in isolation:
- **5.2.1**: GTO chart-driven hero preflop with mixed frequencies → +78k aggregate
- **5.2.2**: Risk ablation (variance+bust only, no hard intercepts) → +88-98k aggregate

Both touched disjoint code paths. 5.2.3 merges them for expected compounding.

## Changes

### Merge Architecture

| Module | Source | Reason |
|--------|--------|--------|
| `config.py` | **Merged new** | 5.2.1 preflop params + 5.2.2 risk switches |
| `bot.py` | **New** | MYBOT_5_2_3 identity, identical pipeline |
| `core/actions.py` | 5.2.1 | `_preflop_mixed_freq()` mixed-frequency pipeline |
| `models/range_preflop.py` | 5.2.1 | GTO charts (RFI/3bet/4bet/CALL/HU) + helpers |
| `decision/risk_assessor.py` | 5.2.2 | 11 boolean ablation switches |
| All other modules | Shared | Identical across 5.2/5.2.1/5.2.2 |

### Key Config

```python
# Preflop (5.2.1 tuned): rfi=1.0 GTO, 3bet=0.73 Pav-tight, 4bet=1.24 Pav-wide
enable_mixed_preflop = True
rfi_tightness = 1.0
threebet_tightness = 0.73
fourbet_tightness = 1.24

# Risk (5.2.2 optimal): variance+bust only, everything else OFF
enable_variance_penalty = True
enable_bust_penalty = True
enable_uncertainty_penalty = False   # + 4 more
enable_hard_intercept_* = False      # all 5 OFF
```

## Validation Gate Results (2026-05-28)

### H2H

| Opponent | 5.2.3 | 5.2.1 | 5.2.2 |
|----------|-------|-------|-------|
| Atlas C | 2/3 (+10k) | 0/3 (-30k) | 2/3 (+10k) |
| Pav 7.9 (10 seeds) | 6/10 (60%) | 3/9 (33%) | 5/9 (56%) |

### Swiss Screening (3 pools × 6 tables)

| Pool | 5.2.3 | 5.2.1 | 5.2.2 |
|------|-------|-------|-------|
| official_reference | **+104,590** | +36,000 | +89,000 |
| strong_mix | +39,371 | +46,000 | +39,000 |
| pav_latest | **-19,913** | -3,000 | -31,000 |
| **Aggregate** | **+124,048** | +78,000 | +98,000 |

### Forensics (2,700 hands)

| Metric | 5.2.1 | 5.2.2 | 5.2.3 |
|--------|-------|-------|-------|
| Loss >=2000 | 20 | 19 | 20 |
| All-in loss | 12 | 14 | 16 |
| Raise-fold big loss | 8 | 7 | **3** |

## Key Findings

1. **Compounding confirmed**: +124k aggregate vs 5.2.1 +78k and 5.2.2 +98k
2. **Pav remains the hardest pool**: -20k with 5/6 busts. Pav's precise postflop exploits the gap between GTO preflop (accurate) and heuristic postflop (imprecise)
3. **Raise-fold reduced dramatically** (3 vs 7-8): the mixed preflop pipeline puts us in better spots before committing
4. **official pool dominance**: +105k, rank mean 1.0 — the best 5.2.x result for official reference

## Status

Gate verdict: **CONDITIONAL PASS.** 5.2.3 is the best 5.2.x variant and the new development baseline. Pav pool needs focused calibration (see 5.2.4).

## File Structure

```
mybot_5_2_3/
├── bot.py              (MYBOT_5_2_3 identity)
├── bundle.py            (target: mybot_5_2_3_submit)
├── config.py            (merged: 5.2.1 preflop + 5.2.2 risk)
├── core/
│   ├── actions.py       (from 5.2.1: mixed-frequency pipeline)
│   ├── context.py       (shared)
│   └── situation.py     (shared)
├── decision/
│   ├── ev_engine.py     (shared)
│   ├── risk_assessor.py (from 5.2.2: ablation switches)
│   ├── selector.py      (shared)
│   └── strategy_adapter.py (shared)
├── models/
│   ├── range_preflop.py (from 5.2.1: GTO charts + helpers)
│   └── ...              (all other models shared)
├── diagnostics/trace.py (shared)
├── data/                (ML fold model weights)
├── experiments/validation_gate/ (test results)
└── tests/               (regression + suit awareness)
```
