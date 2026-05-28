# MyBot 5.2.8 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2_7 (+157k aggregate)
> Purpose: Strength gate in call widen + flop raise range tightening

## Motivation

Comprehensive 105-bot benchmark revealed two gaps from 5.2.7:
1. Pure PFR-based call widen widens against Pav (high PFR, strong postflop) — we call more vs a superior opponent
2. Post-raise range tightening only applied to turn/river — cbet-to-face-raise on flop went unprotected

## Changes (2 files)

### 1. `core/actions.py` — strength-aware widen

```python
# 5.2.8: Strong wide openers (Pav-like) get TIGHTENING, not widening
if pfr > 0.30 and fold_to_3bet < 0.50:
    return 0.85
```

Distinguishes "wide but weak" (high fold_to_3bet) from "wide but strong" (low fold_to_3bet).

### 2. `models/range_current_hand.py` — flop raise protection

Post-raise tightening extended from `("turn", "river")` → `("flop", "turn", "river")`. When opponent raises our cbet on flop, their range is immediately narrowed toward premium hands.

## Swiss Results

| Pool | 5.2.7 | 5.2.8 |
|------|-------|-------|
| official | +103k | +38k |
| strong_mix | +30k | +50k |
| pav | +24k | -3k |
| Aggregate | +157k | +86k |

Note: 6-table Swiss per pool has high single-run variance. Differences <30k per pool may be noise. The comprehensive 105-bot benchmark is the authoritative test.

## Version Lineage

```
5.2.5 (+54k):  adaptive call penalty
5.2.6a (+87k): live param calibration (MC, sizing, widen)
5.2.7 (+157k): adaptive call widen + cbet wiring + turn overbet
5.2.8 (+86k):  strength gate (fold_to_3bet) + flop raise protection
```
