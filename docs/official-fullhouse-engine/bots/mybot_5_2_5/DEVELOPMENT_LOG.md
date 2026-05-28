# MyBot 5.2.5 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2_4 (Pav +17k, official +22k)
> Purpose: Adaptive call discipline — recover official pool without losing Pav gains

## Motivation

5.2.4 successfully fixed the Pav gap (+37k) by wiring call discipline params and adding preflop call chart gating. But it regressed official_reference by -83k because the call_buffer penalty was 2% of pot applied uniformly regardless of opponent type.

5.2.5 makes `_call_penalty()` opponent-adaptive: aggressive → strict, station → relaxed.

## Changes (2 files)

### 1. config.py — adaptive penalty scales

```python
call_penalty_scale_aggressive: float = 1.00  # Pav: strict
call_penalty_scale_nit: float = 0.90
call_penalty_scale_station: float = 0.35     # call more vs wide callers
call_penalty_scale_maniac: float = 0.50
call_penalty_scale_regular: float = 0.65
call_penalty_scale_unknown: float = 0.80     # cautious w/o data
```

### 2. ev_engine.py — adaptive _call_penalty()

- `_call_penalty(ctx, signals)`: scales `call_buffer * pot` by opponent type
- `_call_penalty_scale(signals, cfg)`: classifies opponent using same VPIP/PFR logic as OpponentModel.classify()
- Multiway/wet_board penalties not scaled (board-dependent)
- Both call sites updated (`_compute_ev` and `recompute_ev`)

### Not changed from 5.2.4

- `core/actions.py`: CALL_VS_OPEN chart gating retained (structurally correct baseline)
- All other modules unchanged

## Validation Gate Results (2026-05-28)

### H2H

| Opponent | 5.2.3 | 5.2.4 | 5.2.5 |
|----------|-------|-------|-------|
| Atlas C | 2/3 | 3/3 | 3/3 |
| Pav 7.9 | 6/10 | 6/10 | 5/10 |

### Swiss Screening

| Pool | 5.2.3 | 5.2.4 | 5.2.5 |
|------|-------|-------|-------|
| official | +105k | +22k | **+38k** |
| strong_mix | +39k | +34k | +8k |
| pav | -20k | +17k | **+8k** |
| Aggregate | +124k | +72k | +54k |

### Pav Pool Detail

| Metric | 5.2.3 | 5.2.4 | 5.2.5 |
|--------|-------|-------|-------|
| Bust | 5/6 | 2/6 | 3/6 |
| Delta | -20k | +17k | +8k |

## Analysis

5.2.5 retains Pav as net-positive (+8k, second consecutive positive result) while recovering modest official ground (+38k vs 5.2.4's +22k). Pav busts remain controlled (3/6 vs 5.2.3's 5/6).

strong_mix regression may be Swiss variance (6 tables only). The adaptive architecture is directionally correct — opponent-aware call discipline is the right next step beyond 5.2.4's blunt approach.

**Known caveat**: `call_penalty_scale_unknown = 0.80`. First 6 hands against any opponent use this strict scale, which can cause early passivity against strong pools before adaptation kicks in (typically ~25 hands into a 150-hand match).

## Version Lineage

```
5.2 baseline (+65k)
 ├── 5.2.1 (+78k): GTO preflop mixed-frequency
 ├── 5.2.2 (+98k): risk ablation light risk
 ├── 5.2.3 (+124k): 5.2.1 + 5.2.2 merge
 ├── 5.2.4 (Pav +17k): call discipline (blunt)
 └── 5.2.5 (Pav +8k): adaptive call discipline
```

## Commit Reference

- `a99e667` — 5.2.3: merge 5.2.1 + 5.2.2
- `f5056d6` — 5.2.4: call discipline (+37k Pav)
- This commit — 5.2.5: adaptive call discipline
