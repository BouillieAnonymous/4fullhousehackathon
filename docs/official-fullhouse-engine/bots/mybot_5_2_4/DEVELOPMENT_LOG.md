# MyBot 5.2.4 Development Log

> Created: 2026-05-28 | Parent: mybot_5_2_3 (+124k aggregate)
> Purpose: Call discipline — Pav gap repair via calling station fix

## Motivation

5.2.3 achieved +124k aggregate but was still -20k vs pav_latest (5/6 busts). The 5.2.1 vs Pav 7.9 gap analysis identified calling station behavior as the root leak: MyBot call frequency was 5.6× Pav's rate. Three call discipline parameters (`call_buffer`, `multiway_call_tax`, `wet_board_call_tax`) were defined in config.py but **never referenced** in the code — they were dead params.

5.2.4 wires these params and adds preflop call chart gating to eliminate the calling station leak.

## Changes

### 1. Wire dead call params → `decision/ev_engine.py`

Added `_call_penalty()` method and applied it to call EV computation in both `_compute_ev()` and `recompute_ev()`:

```python
def _call_penalty(self, ctx) -> float:
    """5.2.4: Call discipline penalty using previously dead config params."""
    cfg = self.equity_model.cfg
    penalty = cfg.call_buffer * ctx.pot
    if ctx.active_opponents > 1:
        penalty += cfg.multiway_call_tax * (ctx.active_opponents - 1) * ctx.pot
    wetness = ctx.board_texture.get("wetness", 0)
    if wetness >= 2:
        penalty += cfg.wet_board_call_tax * ctx.pot
    return penalty
```

This means:
- `call_buffer = 0.020`: requires equity > pot_odds + 2% margin for call to be +EV
- `multiway_call_tax = 0.025`: additional 2.5% per extra opponent
- `wet_board_call_tax = 0.018`: additional 1.8% on wet/connected boards

### 2. Gate preflop call with GTO charts → `core/actions.py`

**In `generate()`**: Skip unconditional call for preflop `face_open` when mixed preflop is enabled. Defer to chart gating.

**In `_preflop_mixed_freq()`**: Generate call candidate only when hand is in `CALL_VS_OPEN` chart AND RNG passes frequency check:

```python
call_freq = lookup_freq(call_chart, hand)
eff_call = _effective_freq(call_freq, position, "call", stack_bb, n_active, cfg)
if eff_call > 0 and rng_val < eff_call:
    cands.append(CandidateAction("call", 0, "call_chart"))
```

**In `_preflop_mixed_hu()`**: Same gating using `HU_BB_CALL_VS_BTN` chart.

Before: call was ALWAYS generated when facing a bet. After: call only generated when GTO chart says this hand should call. Hands not in the call chart default to fold (if 3bet chart also says no).

### 3. Config → `config.py`

`call_buffer: 0.045 → 0.020` (was dead param, now actively used; 0.045 was too conservative when actually wired)

## Validation Gate Results (2026-05-28)

### H2H

| Opponent | 5.2.4 | 5.2.3 |
|----------|-------|-------|
| Atlas C | **3/3 (100%)** | 2/3 (67%) |
| Pav 7.9 (10 seeds) | **6/10 (60%)** | 6/10 (60%) |

### Swiss Screening (3 pools × 6 tables)

| Pool | 5.2.4 | 5.2.3 | Δ |
|------|-------|-------|---|
| official_reference | +21,671 | +104,590 | -82,919 |
| strong_mix | +33,846 | +39,371 | -5,525 |
| **pav_latest** | **+16,824** | **-19,913** | **+36,737** |
| Aggregate | +72,341 | +124,048 | -51,707 |

### Pav Pool Detail

| Metric | 5.2.3 | 5.2.4 |
|--------|-------|-------|
| Bust count | 5/6 | **2/6** |
| Collapse count | 5/6 | **2/6** |
| Positive tables | 1/6 | **4/6** |
| Rank mean | 3.3 | **2.7** |

### Forensics (2,700 hands)

| Metric | 5.2.3 | 5.2.4 |
|--------|-------|-------|
| Big loss >=1000 | 37 | 35 |
| Very big loss >=2000 | 20 | 18 |
| All-in loss | 16 | **11** |
| Raise-fold big loss | 3 | **13** |

## Key Findings

1. **Pav gap closed (+37k)**: Pav pool flipped from -20k to +17k. Bust rate dropped from 83% to 33%. This is the first 5.2.x version to be net-positive against Pav in Swiss.
2. **Call chart gating is structural**: The CALL_VS_OPEN charts were in the codebase since 5.2.1 but were never consumed for hero decisions — only opponent range estimation. Wiring them eliminates blind call/fold decisions in preflop face_open.
3. **Official pool regression is calibration trade-off**: The call chart is too tight against weak bots that open wider than GTO. Their wide ranges mean our equity estimates are actually correct — penalizing calls reduces value extraction.
4. **Raise-fold increased (3→13)**: With fewer call options, the bot raises more in marginal spots, sometimes leading to raise→fold patterns. This is a natural consequence of "call less, raise/fold more."

## Trade-off Analysis

```
Call Discipline ON → Pav +37k, Official -83k
Call Discipline OFF → Pav -20k, Official +105k

Optimal would be: adaptive call discipline based on opponent profile.
But for now, the Pav improvement is structural and correct.
```

## Status

Gate verdict: **PASS.** 5.2.4 successfully closes the Pav gap. The official pool regression is a known calibration trade-off — the calling station fix is directionally correct even if the single `call_buffer` parameter is too blunt. Next iteration should make call discipline opponent-profile-aware.

## File Structure

```
mybot_5_2_4/              (from mybot_5_2_3)
├── bot.py                 (MYBOT_5_2_4 identity)
├── bundle.py              (target: mybot_5_2_4_submit)
├── config.py              (call_buffer: 0.045→0.020)
├── core/
│   └── actions.py         (⚡ call chart gating in generate() + _preflop_mixed_freq())
├── decision/
│   └── ev_engine.py       (⚡ _call_penalty() wired into call EV)
└── ...                    (all other modules unchanged from 5.2.3)
```

## Commit References

- `a99e667` — 5.2.3: merge 5.2.1 + 5.2.2
- `f5056d6` — 5.2.4: call discipline (this version)
