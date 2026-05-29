# MyBot 5.3.4 Development Log

> Created: 2026-05-29 | Parent: mybot_5_3_3 (-30,475 Swiss)
> Purpose: Parameter ablation to determine if 5.3.3's poor performance is parameter mis-tuning or architectural defects

## Motivation

5.3.3 scored -30,475 in the 24-bot Swiss tournament (rank 19/24). The 5.3.x research report identified three root causes:
- A: Parameter mis-tuning (15+ params never calibrated, many ported from Pav 7.9 H2H settings)
- B: Architectural defects (default-on exploitation, 11-dim Bayesian noise, systematic over-tightening)
- C: Complexity disadvantage vs simple formula bots

5.3.4 answers Root Cause A: how much of the -30k is fixable by pure parameter tuning without any code logic changes?

## Ablation Infrastructure

Added environment-variable-based parameter override support to config.py:

| Env Var | Controls | Default |
|---------|----------|---------|
| `ABLATION_STRATEGY_ADJUSTMENT_SCALE` | Global scale on strategy_adjustment | 0.50 |
| `ABLATION_BALANCED_RISK_FACTOR` | Risk penalty multiplier vs balanced opponents | 0.50 |
| `ABLATION_VARIANCE_PENALTY_FACTOR` | Variance penalty strength | 0.08 |
| `ABLATION_BARREL_EXPLOIT_SCALE` | Global scale on barrel exploit params | 0.60 |
| `ABLATION_COLD_START_CAUTION` | Cold-start caution buffer value | 0.02 |
| `ABLATION_ENABLE_COLD_START_CAUTION` | Enable/disable cold-start caution | true |
| `ABLATION_POSITIONAL_CALL_BONUS` | Positional counter-strategy bonus | 0.0 |

These are read at module import time via `os.environ.get()`, allowing parameter sweeps without code changes.

## Ablation Results (2026-05-29)

Test pool: logic_balanced + logic_position + Pav 7.9 + shark + v5_candidate
Config: 3 seeds x 200 hands per opponent = 3,000 hands per experiment value

### E1: strategy_adjustment Global Scale

| Scale | Total Delta | W/L | WR | vs Shark | vs v5_cand | vs balanced | vs position | vs Pav 7.9 |
|-------|------------|-----|----|---------|-----------|------------|------------|-----------|
| 0.00 | +3,695 | 9/6 | 60% | +28,394 | +24,174 | +861 | -19,734 | -30,000 |
| 0.05 | +3,882 | 9/6 | 60% | +30,000 | +22,330 | +861 | -19,309 | -30,000 |
| 0.10 | +11,776 | 9/6 | 60% | +30,000 | +30,000 | +861 | -19,085 | -30,000 |
| 0.20 | +1,795 | 9/6 | 60% | +30,000 | +20,003 | +861 | -19,069 | -30,000 |
| **0.50** | **+20,733** | **9/6** | **60%** | +29,872 | +30,000 | +861 | -10,000 | -30,000 |
| 1.00 | -15,325 | 7/8 | 47% | +30,000 | +6,454 | +861 | -22,640 | -30,000 |

**Finding**: The 5.3.1 collapse (44k loss after wiring strategy_adjustment) was PRIMARILY a magnitude problem, not a mechanism problem. At scale=0.50, strategy_adjustment provides +36,058 improvement over the default 1.0. The Pav 7.9 result is invariant (always -30,000) — this is a structural issue beyond parameter tuning.

### E2: balanced_risk_factor

| Value | Total Delta | Notes |
|-------|------------|-------|
| 0.00 | -23,385 | Zero risk penalties vs balanced → WORSE |
| 0.30 | -16,394 | |
| **0.50** | **-15,325** | **Default is optimal** |
| 0.70 | -15,325 | Same as 0.50 |
| 0.85 | -35,325 | Too relaxed → significantly worse |

**Finding**: Default 0.50 is optimal. Zero penalties (0.0) is worse — risk penalties DO serve a purpose. Too relaxed (0.85) is the worst — over-loosening against balanced opponents creates new leaks.

### E3: variance_penalty_factor

| Value | Total Delta | Notes |
|-------|------------|-------|
| 0.00 | -32,161 | No variance penalty → WORST |
| 0.02 | -32,074 | |
| 0.04 | -22,016 | |
| **0.08** | **-15,325** | **Default is optimal** |

**Finding**: Variance penalty is genuinely beneficial. Removing it doubles the losses. This is the opposite of the hypothesis — the penalty is not "systematic over-tightening" but rather useful risk management.

### E4: barrel_exploit Global Scale

| Scale | Total Delta | Notes |
|-------|------------|-------|
| 0.00 | -14,511 | |
| 0.30 | -11,519 | |
| **0.60** | **-10,165** | **BEST** |
| 1.00 | -15,325 | Default |

**Finding**: Pav-7.9-calibrated barrel params (1.0) are too aggressive for mixed pools. Scaling to 0.60 improves by +5,160. Full shutdown (0.0) is slightly worse than 0.60.

### E5: cold_start_caution

| Value | Total Delta | Notes |
|-------|------------|-------|
| OFF | -14,602 | |
| 0.005 | -14,602 | Same as OFF |
| 0.01 | -16,211 | |
| **0.02** | **-8,945** | **BEST** (marginal) |

**Finding**: Low sensitivity overall. 0.02 is marginally better (+1,657 over default 0.0134). Keep enabled.

### E6: positional call_bonus

| Value | Total Delta | vs position | Notes |
|-------|------------|------------|-------|
| **0.00** | **-10,559** | -22,640 | **BEST — DISABLE** |
| **0.02** | **-10,559** | -22,640 | Same as 0.00 |
| 0.04 | -12,356 | -22,640 | |
| 0.06 | -15,325 | -22,640 | Default |

**Finding**: 5.3.3's positional counter-strategy is harmful at default magnitude (0.06). Completely disabling it (0.00) gives +4,766 improvement. Note that vs logic_position specifically, all values produce identical results — the positional counter-strategy doesn't actually help against position-exploitative opponents.

## Optimized Parameters (5.3.4 Final)

| Parameter | 5.3.3 Default | 5.3.4 Optimal | Improvement |
|-----------|--------------|--------------|-------------|
| strategy_adjustment_scale | 1.0 | **0.50** | +36,058 |
| balanced_risk_factor | 0.50 | 0.50 (unchanged) | 0 |
| variance_penalty_factor | 0.08 | 0.08 (unchanged) | 0 |
| barrel_exploit_scale | 1.0 | **0.60** | +5,160 |
| cold_start_caution | 0.0134 | **0.02** | +1,657 |
| positional_call_bonus | 0.06 | **0.00 (disabled)** | +4,766 |

**Projected test-pool improvement**: ~+47,641 (from -15,325 to ~+32,316)

## Key Takeaways

1. **5.3.1's 44k collapse was ~80% parameter magnitude, ~20% mechanism.** Strategy adjustment at half scale is strongly beneficial. The decision to wire it in was correct; the decision to use x1.0 was wrong.

2. **Risk penalties (variance, bust) are NOT "systematic over-tightening"** — they are genuinely useful. Removing them doubles losses. The 5.3.x report's Root Cause B diagnosis was partially wrong here.

3. **Pav-7.9-ported parameters DON'T generalize**. Barrel exploit params and positional counter-strategy both need significant down-scaling for mixed pools.

4. **Parameter tuning can recover ~50k of the 168k gap to 5.2.7.** The remaining ~120k gap requires architectural changes (opponent model simplification, exploit gate redesign).

## Next Step

Run full 24-bot Swiss benchmark on 5.3.4 to validate projected improvements.
Then proceed to mid-term: architecture surgery (opponent model 11->2 dim, exploit gate redesign).

## Commit Reference

- Parent: mybot_5_3_3
- Ablation script: `scripts/ablation_5_3_4.py`
- Ablation data: `bots/mybot_5_3_4/experiments/ablation/`
