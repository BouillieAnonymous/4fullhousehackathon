# MyBot 5.4.0 Development Log

> Created: 2026-05-29 | Parent: mybot_5_3_4 (-35,333 Swiss validation)
> Purpose: Architecture surgery — remove harmful modules, establish GTO-first baseline

## Motivation

5.3.4 parameter ablation proved tuning alone cannot close the gap to 5.2.7. The architecture needs surgery:

1. **Opponent model (11D->2D)**: Only VPIP/PFR get enough observations in 200-hand Swiss. Other 18 dimensions are prior-dominated noise.

2. **Risk assessor (8->1 penalties)**: 5.3.4 ablation showed variance_penalty is beneficial, but 7 others were dead code or net-negative.

3. **StrategyAdapter->ExploitGate**: 5-class style system made directionally wrong adjustments. E.g., classifying logic_position as "aggressive" and reducing bluffing — opposite of correct exploitation.

## Changes

### 1. Opponent Model: 20->2 dimensions

Removed: 5 Bayesian preflop stats, 6 Bayesian postflop stats, 5 raw postflop trackers, 4 per-position trackers
Kept: VPIP raw counts, PFR raw counts, hands_observed, Laplace smoothing, confidence gate
New: 4 binary exploit detection flags (is_loose/is_tight/is_aggressive_opener/is_passive_opener)

### 2. Risk Assessor: 8->1 penalty

Removed: variance, uncertainty, multiway, lead_protection, recovery_bonus, 6 hard intercepts
Kept: bust_penalty (only when stack_bb < 15)
Formula: risk_adjusted_ev = chip_ev + strategy_bonus - bust_pen

### 3. StrategyAdapter->ExploitGate

Complete rewrite:
- Confidence gate: no exploitation below 10 hands
- 4 deviation detection flags (not 5-class style)
- Adjustments: +-2-3% pot via strategy_adjustment, scaled by confidence
- Max adjustment: 2-3% pot (vs 5.3.x's 38% pot!)

## Swiss Validation (2026-05-29)

| Metric | 5.3.4 | 5.4.0 | Change |
|--------|-------|-------|--------|
| Total Delta | -35,333 | -26,250 | +9,083 (26% better) |
| Busts | 4/9 (44%) | 0/8 (0%) | Eliminated |
| Mean/Table | -3,926 | -3,281 | +645 |
| Positive Rate | 33% | 0% | All small losses |
| Avg Rank | 8.0/12 | 8.7/13 | Similar |

5.4.0 shows fundamentally different risk profile: zero busts, consistent small losses. The 0% positive rate suggests exploitation is too conservative — confidence gate (10 hands) means ~30% of match with zero exploitation.

## Code Size

| Version | Lines | Change |
|---------|-------|--------|
| 5.3.3 | 5,352 | Baseline |
| 5.4.0 | 4,373 | -979 lines (-18%) |

Modules: opponent.py -86%, risk_assessor.py -80%, strategy_adapter.py -71%, config.py -42%

## Next Steps

1. Lower confidence threshold: 10->6 hands
2. Tune exploitation magnitudes slightly higher
3. Run full 24-bot Swiss for definitive comparison
