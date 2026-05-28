# MyBot 5.2.1 Development Log

> Branched from: mybot_5_2 @ 2026-05-28
> Purpose: Hero preflop mixed-frequency chart pipeline (Pav-style)

## Motivation

Pav SkantBot 7.9's biggest advantage over 5.2 is its preflop mixed-frequency pipeline. While both bots use identical GTO range charts, Pav uses them for HERO decisions (with 6 frequency adjustment factors), while 5.2 only uses them for opponent range estimation.

5.2.1 adds a chart-driven hero preflop decision path without changing postflop, risk, or opponent modeling.

## Changes

### 1. Frequency Pipeline Functions (`models/range_preflop.py`)

New module-level functions:

| Function | Purpose |
|----------|---------|
| `hand_key(cards)` | Convert hole cards to chart key ("AKs", "AA", "AKo") |
| `lookup_freq(chart, hand)` | Look up hand in frequency dict, return 0.0 if absent |
| `stack_tightness(stack_bb, cfg)` | Smooth interpolation [0.75, 1.0] over 30-80bb |
| `field_widening(n_active, cfg)` | Linear widening: 1 + 0.055x(6-n) for <6 players |
| `_effective_freq(base, pos, scenario, bb, n, cfg)` | Main pipeline: base x pos x stack x field x scenario |
| `prefrop_rng(hand_id, seat)` | Deterministic RNG via zlib.crc32 |

### 2. Mixed-Frequency Preflop Generator (`core/actions.py`)

New methods on `CandidateActionGenerator`:

- `_preflop_mixed_freq()`: Chart-driven raise candidate generation for 6-max
  - `open`: RFI chart lookup + effective frequency -> raise or pass
  - `face_open`: 3bet chart lookup + effective frequency -> 3bet or pass
  - `face_3bet`/`face_4bet_plus`: 4bet value/bluff chart + jam-or-fold logic
- `_preflop_mixed_hu()`: Heads-up specific decision with HU charts

Feature flag: `enable_mixed_preflop` (default True). When False, uses legacy fixed-frequency path.

### 3. Config Parameters (`config.py`)

```
enable_mixed_preflop: bool = True
rfi_tightness: float = 1.0          # 1.0=GTO, >1=wider
threebet_tightness: float = 1.0
fourbet_tightness: float = 1.0
pos_aggression_lj/hj/co/btn/sb: float = 1.0
stack_full_threshold_bb: float = 80.0
stack_short_threshold_bb: float = 30.0
stack_short_tightness: float = 0.75
fourbet_bluff_freq: float = 0.30
```

## Validation Results (default tightness=1.0)

| Pool | 5.2 (legacy preflop) | 5.2.1 (mixed freq) | Change |
|------|---------------------|-------------------|--------|
| official_reference | +98,236 | +57,445 | -41k |
| strong_mix | +3,866 | +17,699 | **+14k** |
| pav_latest | -37,090 | -25,378 | **+12k** |
| **Aggregate** | **+65,012** | **+49,766** | -15k |
| Busts | 8 | 7 | -1 |
| H2H vs Atlas | 3/3 | 0/3 | -3 |

### Analysis

**The mixed-frequency mechanism works correctly.** The default tightness=1.0 makes the bot MORE selective preflop (only opens GTO-chart hands), which:

- **Helps against strong opponents** (+14k strong_mix, +12k pav): fewer marginal opens -> less likely to face 3bets with weak hands -> fewer difficult postflop spots
- **Hurts against weak opponents** (-41k official): fewer opens with marginal hands -> less value extraction from weak players who can't defend properly
- **Hurts heads-up** (0/3 vs 3/3): HU ranges at tightness=1.0 are too tight for 2-player dynamics

### Next Steps

1. **Tune `rfi_tightness`**: Pav's Optuna value is 1.51 (51% wider than GTO). Testing at 1.3-1.5 should recover the official pool without losing strong_mix gains.
2. **Tune `threebet_tightness`**: Pav's value is 0.73 (tighter than GTO). Our 1.0 may be too loose.
3. **HU-specific tuning**: HU ranges need separate tightness parameters or wider defaults.
4. **Risk ablation (parallel)**: The preflop tightness may be masking risk-layer passivity.

## File Structure

```
mybot_5_2_1/           (from mybot_5_2)
├── config.py           +mixed-freq params
├── models/
│   └── range_preflop.py +frequency pipeline functions
├── core/
│   └── actions.py       +_preflop_mixed_freq, _preflop_mixed_hu
└── ... (all other modules unchanged from 5.2)
```
