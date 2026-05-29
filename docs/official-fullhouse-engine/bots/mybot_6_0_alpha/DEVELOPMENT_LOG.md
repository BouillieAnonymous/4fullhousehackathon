# MyBot 6.0 Alpha Development Log

> Created: 2026-05-29 | Architecture: GTO-first + confidence-gated exploitation
> Based on: cross-version testing v1.0-v2.1 (504,000 hands, 101 bots)

## Architecture Design

Three-phase decision pipeline:

```
Phase 1: GTO Baseline (always active)
  - Chart-driven preflop (5.2.7 proven GTO charts)
  - Formula-driven postflop (anti_balanced_v1 proven logic, #1 at +155k)
  
Phase 2: Silent Stat Collection (always active, non-interfering)
  - Full opponent tracking from match_action_log
  - ~20 dimensions tracked (preflop, postflop, texture-aware, positional)
  - Raw counts only — no Bayesian priors
  
Phase 3: Exploit Overlay (activates when hands >= 8)
  - 4 discrete flags from anti_balanced_v1 (loose_aggro, passive, calling_station, overfolder)
  - Small threshold modifications (+-2-7% pot)
  - PFR-adaptive call widen from 5.2.7 (MVP feature)
```

## Key Design Decisions

| Decision | Rationale | Evidence |
|----------|-----------|----------|
| No EV calculation | #1 #2 bots don't compute EV | anti_balanced_v1 +155k, range_v2 +132k |
| No range modeling | #1 #2 bots don't model ranges | CurrentHandRangeUpdater contributed 0 measurable benefit |
| No risk penalties | #1 #2 bots have zero risk penalties | 5.4.0 proved removing them improves consistency |
| Discrete flags > continuous variables | anti_balanced_v1 beats range_v2 by 23k | Direct head-to-head evidence |
| GTO charts for preflop | Only 5.2.7 feature proven valuable | PFR-adaptive widen alone was +30k |
| Formula for postflop | anti_balanced_v1's exact logic | #1 in 101-bot rankings |
| 8-hand confidence threshold | anti_balanced_v1's exact threshold | Proven by #1 bot |
| Full stat tracking | Collect now, use later | Future-proofing for new exploit strategies |

## Module Structure

```
mybot_6_0_alpha/          (~1,900 lines bundled)
├── config.py             (60 lines) — proven parameters only
├── bot.py                (80 lines) — pipeline orchestration
├── core/
│   ├── context.py        (160 lines) — state parsing
│   ├── actions.py        (260 lines) — GTO charts + action constructors
│   └── situation.py      (40 lines) — match situation
├── models/
│   ├── opponent.py       (220 lines) — full-stat tracking
│   ├── equity.py         (90 lines) — eval7 MC estimation
│   └── hand.py           (180 lines) — hand evaluation
├── decision/
│   ├── gto_preflop.py    (190 lines) — chart-driven preflop
│   ├── gto_postflop.py   (210 lines) — formula-driven postflop
│   └── exploit.py        (60 lines) — discrete flag overlay
└── bundle.py             (80 lines) — submission bundler
```

Total: ~1,900 lines bundled (vs 5.3.3: 5,352, vs 5.4.0: 4,373)

## Removed vs 5.x Series

Explicitly NOT included (all proven harmful or unnecessary):

- ❌ EV calculation pipeline (ActionEVEngine: 483 lines)
- ❌ Range modeling (RangePreflopModel + CurrentHandRangeUpdater: 1,216 lines)
- ❌ Risk penalties (8 types: variance, bust, uncertainty, multiway, lead_protection, recovery, 6 hard intercepts)
- ❌ StrategyAdapter style classification (5-class system)
- ❌ Barrel exploit parameters (Pav 7.9 port, proven harmful in mixed pools)
- ❌ Cold start caution (proven noise by 5.3.4 ablation E5)
- ❌ River MDF/V2B decision layer (never validated for mixed pools)
- ❌ Positional counter-strategy (proven harmful by 5.3.4 ablation E6)
- ❌ Match standing perception
- ❌ Re-raise frequency blending
- ❌ Postflop Bayesian stats (never converge in 200-hand matches)
- ❌ Per-position stat tracking (sample size too small)
- ❌ Fold model ML predictions (5.2.7 submit proved code-model mismatch risk)
- ❌ Hero hand blocker analysis (interesting but unproven)
- ❌ Decision tracing/diagnostics

## Baseline Test Results (2026-05-29)

H2H vs shark (3 seeds x 200 hands):
- Seed 9001: -450 (0 errors)
- Seed 9002: -600 (0 errors)
- Seed 9003: -600 (0 errors)
- **Average: -550 per 200 hands**
- **Errors: 0**

The GTO baseline is slightly negative vs shark in 1v1. This is expected:
- Pure GTO has a small edge that accumulates slowly
- The exploitation overlay activates after 8 hands but adjustments are conservative (+-2-7%)
- Shark is an aggressive/bluffy opponent — GTO defends correctly but doesn't exploit shark's massive leaks without the overlay having enough data

The real test is Swiss format where:
1. Multiple opponents provide more stat collection opportunities
2. Bust avoidance (no risk penalties) compounds over rounds
3. Selective exploitation can target specific weak opponents

## Next Steps

1. Run 12-bot Swiss mini-tournament (3 seeds x 3 rounds)
2. Run 101-bot full-scale Swiss (3 seeds x 3 rounds)
3. Compare vs anti_balanced_v1, range_v2, 5.2.7
4. Tune exploitation magnitudes based on Swiss results
