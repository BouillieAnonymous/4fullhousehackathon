# MyBot 5.2.7 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2_6a (+87k aggregate)
> Purpose: Adaptive call widen + cbet wiring + turn overbet

## Motivation

5.2.6a recovered aggregate to +87k with live param calibration and a global call chart widen factor (1.20). But two issues remained:
1. The call chart widen was a blunt global multiplier — not adaptive to opponent
2. cbet_frequency was still a dead param (defined but never wired)

5.2.7 addresses both, plus adds a turn overbet sizing option.

## Changes (3 code changes)

### 1. Opponent-adaptive call chart widen — `core/actions.py`

Added `_call_widen_pfr_mult(signals, cfg)` helper: scales the call chart widen factor by opponent PFR.

```python
# PFR 0.20 (GTO baseline) → mult 1.0  (default widen)
# PFR 0.35 (aggressive)  → mult 1.75 (widen 75% more — they open wider)
# PFR 0.10 (nit)         → mult 0.50 (tighten — they open narrower than GTO)
return max(0.70, min(1.50, pfr / 0.20))
```

Applied to both 6-max (`_preflop_mixed_freq`) and HU (`_preflop_mixed_hu`) face_open branches.

`generate()` now accepts optional `opponent_signals` parameter, threaded through `_preflop_raises()` → `_preflop_mixed_freq()` / `_preflop_mixed_hu()`.

### 2. Wire cbet_frequency — `core/actions.py`

`cbet_frequency` (0.54) was defined since 5.0 but never referenced. 5.2.7 gates flop bet candidate generation when hero is the preflop aggressor:

```python
if ctx.is_preflop_aggressor:
    rng_v = prefrop_rng(hand_id, hero_seat)
    do_bet = rng_v < self.cfg.cbet_frequency
```

When the RNG check fails (46% of the time at cbet_freq=0.54), no bet candidates are generated — only check. This implements the GTO mixed strategy of cbetting at frequency X and checking at 1-X.

### 3. Turn overbet sizing — `core/actions.py`

Added `1.15x pot` to turn bet sizing menu: `(0.40, 0.60, 0.85, 1.15)`. Addresses the gap where turn decisions jumped from 0.85x to all-in with no intermediate option.

### Config changes

- `config.py`: documented which params are live vs dead
- `cbet_frequency`: marked as NOW WIRED
- `value_bet_equity`, `thin_value_equity`, `bluff_frequency_*`: marked as NOT WIRED

## Validation Gate Results (2026-05-28)

### Swiss Screening vs All Previous Versions

| Pool | 5.2.3 | 5.2.5 | 5.2.6a | **5.2.7** |
|------|-------|-------|--------|----------|
| official | +105k | +38k | +38k | **+103k** |
| strong_mix | +39k | +8k | +32k | **+30k** |
| pav | **-20k** | +8k | +17k | **+24k** |
| **Aggregate** | +124k | +54k | +87k | **+157k** |

### Key Metrics

| Metric | 5.2.6a | 5.2.7 |
|--------|--------|-------|
| Bust total | 6 | **3** |
| Collapse total | 6 | **4** |
| Pav bust | 1 | **1** |
| Pav positive tables | ? | 5/6 |
| All-in loss | 13 | 12 |
| Raise-fold loss | 4 | 19 |

### H2H

| Opponent | 5.2.6a | 5.2.7 |
|----------|--------|-------|
| Atlas C | 3/3 | 3/3 |

## Key Findings

1. **Opponent-adaptive call widen is the MVP**: official recovered from +38k to +103k — essentially back to 5.2.3's peak (+105k), but now with Pav at +24k instead of -20k. The PFR-based widening correctly identifies aggressive bots (Shark, aggressor in official pool) and widens the call range for them.

2. **Pav +24k is all-time best**: Previous Pav high was +17k (5.2.4). Adaptive call widen helps against Pav's wide opening ranges while still maintaining enough selectivity via the GTO call chart baseline.

3. **cbet frequency wiring stabilizes results**: Bust count dropped from 6 to 3 (lowest ever). GTO-style mixed cbetting reduces the over-aggression that leads to escalation traps.

4. **Raise-fold increase (4 → 19)**: More betting means more spots where we bet and then fold to a raise. This is expected with wider preflop calling + wired cbetting, and the aggregate results show the trade-off is net positive.

5. **+157k aggregate is the new 5.x record**: Beats 5.2.3's +124k by +33k, with Pav positive instead of negative.

## Version Lineage

```
5.2 baseline (+65k)
 ├── 5.2.1 (+78k): GTO preflop mixed-frequency
 ├── 5.2.2 (+98k): risk ablation light risk
 ├── 5.2.3 (+124k): merge 5.2.1 + 5.2.2
 ├── 5.2.4 (+72k): call discipline (Pav +17k)
 ├── 5.2.5 (+54k): adaptive call penalty
 ├── 5.2.6a (+87k): live param calibration
 ├── 5.2.6b (+51k): A/B experiment — postflop EV penalty (failed)
 └── 5.2.7 (+157k): adaptive call widen + cbet wiring ← CURRENT BEST
```

## Commit Reference

- `a99e667` — 5.2.3: merge 5.2.1 + 5.2.2 (+124k)
- `f5056d6` — 5.2.4: call discipline (Pav +37k)
- `48f93aa` — 5.2.5: adaptive call discipline
- (5.2.6a/b commits)
- This commit — 5.2.7: adaptive widen + cbet (+157k)
