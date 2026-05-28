# MyBot 5.0 Development Design Log

## Overview

MyBot 5.0 is a complete architectural rebuild from the 4.x line. Rather than continuing to patch the 4.3 codebase with incremental fixes, 5.0 implements a new architecture with the following core principle:

```
Opponent Range → Equity → Action EV → Risk Adjusted EV → Final Action
```

The cognitive core is opponent range estimation, not style labels or fixed default parameters. Every large action must be explainable: what range do we think opponent has, where does the ChipEV come from, and why does the situation allow this risk.

## Architecture Diagram

```
Game State → StateParser/DecisionContext
  → MatchSituationModel (chip position/SPR/risk_mode)
  → OpponentModel (long-term history + confidence)
  → TargetOpponentResolver (primary opponent identification)
  → RangePreflopModel (position-based base range)
  → CurrentHandRangeUpdater (street-by-street action narrowing)
  → HeroHandAnalyzer (hand strength/draws/blockers)
  → EquityModel (Monte Carlo vs weighted range)
  → CandidateActionGenerator (legal action + sizing)
  → ActionEVEngine (per-candidate ChipEV)
  → StrategyAdapter (profile-gated sizing/frequency tweaks)
  → RiskAssessor (risk-adjusted EV + hard intercepts)
  → ActionSelector (max RiskAdjustedEV selection)
  → LegalActionBuilder (engine-legal action)
```

## Key Design Decisions

### 1. Range-Driven, Not Profile-Driven

4.x bots classify opponents into style buckets (nit, station, aggressive, maniac) and adjust frequencies/sizing based on the classification. 5.0 uses opponent profiles only to adjust edge combo weights in the range model. The primary cognitive object is the weighted opponent range, updated street by street.

### 2. Street-by-Street Range Narrowing (Section 9.2)

This is the most important structural difference from 4.3. Instead of using the same wide preflop range on the river, CurrentHandRangeUpdater applies action-based weight multipliers:

| Event | Range Update |
|-------|-------------|
| flop check | Slightly reduce strong hands |
| flop bet | Increase made hands + strong draws |
| flop raise | Significantly narrow to strong hands |
| turn barrel | Remove unimproved air |
| turn all-in | Strong value + high-equity draws only |
| river large bet | Polarized: strong value + controlled bluffs |

Each update carries an impact score, and cumulative impact determines range_strength (weak/medium/strong/very_strong).

### 3. Risk Layer Separation (Section 13)

Risk assessment is a separate layer AFTER EV computation, not mixed into policies. The formula:

```
RiskAdjustedEV = ChipEV
  - VariancePenalty (large pot, deep stack, low certainty)
  - BustPenalty (elimination risk, all-in exposure)
  - UncertaintyPenalty (low confidence range/profile + large action)
  - MultiwayPenalty (extra opponent per active player)
  - LeadProtectionPenalty (chip leader marginal actions)
  + RecoveryBonus (trailing + clearly +EV opportunity)
```

Hard intercepts only block actions in 4 clearly defined cases:
1. Deep stack river low-equity large bluff without fold indicators
2. Multiway raise below equity threshold
3. Low confidence + large exploit
4. Lead protection + large marginal risk

### 4. Target Opponent Resolution (Section 8)

4.3 only reads profiles when facing a preflop aggressor. 5.0's TargetOpponentResolver handles all scenarios:

- Hero open, opponent call → target is the caller
- Opponent open, hero call → target is the aggressor
- Multiway → maintain all ranges, no forced single-target
- Postflop raiser → overrides preflop aggressor

### 5. Data Reliability Constraints (Section 7)

Following 4.3's Fix 2, 5.0 also avoids using unreliable postflop stats from match_action_log. The engine does not provide street markers in the log, so fold_to_cbet, fold_to_2nd_barrel, etc. are all constants (0.50/0.50/0.40). Any stat that can't be verified from the log is set to a neutral default.

## Module Map

| Module | Phase | File | Lines |
|--------|-------|------|-------|
| Config | Foundation | config.py | ~90 |
| DecisionContext | 1 | core/context.py | ~230 |
| MatchSituation | 1 | core/situation.py | ~140 |
| Actions + Candidates | 4 | core/actions.py | ~170 |
| OpponentModel | 2 | models/opponent.py | ~180 |
| TargetOpponent | 2 | models/target_opponent.py | ~120 |
| RangePreflop | 3 | models/range_preflop.py | ~200 |
| RangeCurrentHand | 3 | models/range_current_hand.py | ~190 |
| HeroHand | 4 | models/hero_hand.py | ~195 |
| Equity | 4 | models/equity.py | ~155 |
| ActionEV | 4 | decision/ev_engine.py | ~145 |
| StrategyAdapter | 5 | decision/strategy_adapter.py | ~120 |
| RiskAssessor | 6 | decision/risk_assessor.py | ~200 |
| Selector | 6 | decision/selector.py | ~80 |
| Main Entry | All | bot.py | ~130 |
| Tracer | Diagnostics | diagnostics/trace.py | ~130 |

## Reused from 4.3

The following components are validated and carried forward with adaptation:

1. **Preflop range charts** (RFI_FREQS, THREEBET_FREQS, CALL_VS_OPEN, HU ranges) — moved to `models/range_preflop.py` with the same `_expand_range()` format
2. **Monte Carlo equity engine** — refactored into `models/equity.py` with the same eval7-based `_vs_range()` and `_vs_random()` approach
3. **Legal action builder** — `Actions.raise_to()`, `Actions.pot_bet()`, `Actions.passive()` carried to `core/actions.py`
4. **Opponent model core** — Bayesian Beta-Binomial approach, per-hand first-action tracking, `match_action_log` grouping logic
5. **Position/scenario parsing** — `_position_label()`, `_preflop_scenario()`, `_extract_preflop_log()` in `core/context.py`

## NOT Inherited from 4.3

- Street-based policy classes (FlopPolicy, TurnPolicy, RiverPolicy) — replaced by unified CandidateActionGenerator + ActionEVEngine pipeline
- StrategyMixer — replaced by StrategyAdapter with explicit gating
- RiskPolicy with 7 numbered guards — replaced by RiskAssessor with formula-based scoring and 4 hard intercepts
- TournamentObjective — folded into MatchSituationModel + RiskAssessor
- Fixed default values posing as opponent stats — eliminated

## Known Limitations (First Build)

1. **CurrentHandRangeUpdater is rule-based**: uses category multipliers based on preflop hand strength rather than board-aware hand reading. This is per spec section 9.2: "initial implementation may use rule-based weight updates"

2. **Fold equity estimation is conservative**: uses base rates adjusted by simple multipliers. No opponent-specific fold-to-cbet tracking (engine limitation)

3. **Multiway equity falls back to random**: when facing 2+ opponents with ranges, equity estimation drops to vs-random mode

4. **No ICM/prize-pool awareness**: RiskAssessor uses stack-based heuristics for bust penalty, not actual tournament equity

5. **Candidate sizing is limited**: 2 sizes per street + all-in, rather than continuous sizing optimization

## Next Steps After First Build

1. Run validator to ensure all actions are legal
2. Run screening pools vs baseline opponents
3. Analyze trace output for large-loss hands
4. Calibrate risk_assessor parameters
5. Add more sophisticated board-aware range narrowing
6. Profile and optimize Monte Carlo performance

## Post-Review Fixes (2026-05-27)

Ten issues identified in code review, all resolved:

### P0 - Critical (pipeline disconnected)
1. **Bundle script**: Added `bundle.py` to generate single-file `bot.py` for validator compliance
2. **CurrentHandRangeUpdater wired**: Added `apply_action_log()` method and call it from `bot.py`; added `reset_all()` for hand transitions
3. **Hero-open/caller range fixed**: Moved `scenario == "open" and is_preflop_aggressor` check BEFORE the `last_aggressor_seat is None` early return in `estimate_opponent_range()`

### P1 - Logic errors
4. **EV(call) formula corrected**: Changed from `equity * (pot + cost) - (1-equity) * cost` to `equity * pot - (1-equity) * cost` (incremental EV at decision point). Same fix applied to `_ev_bet_or_raise`.
5. **Risk/EV unit unification**: All risk penalty methods now multiply by `BIG_BLIND` to convert BB to chips, matching `chip_ev` units
6. **Opponent stacks wired**: `bot.py` extracts opponent stacks from `ctx.players` and passes to `SITUATION_MODEL.evaluate()`, enabling `leader/trailing` classification
7. **Short-stack shove candidates**: `CandidateActionGenerator` now accepts optional `situation` parameter and generates `all_in` candidates when `risk_mode == short_stack`
8. **fold_to_3bet opportunity fixed**: Split `faced_raise` into `faced_open` (>=1 raise) and `faced_3bet` (>=2 raises) so fold-to-open doesn't incorrectly count as fold-to-3bet

### P2 - Edge cases
9. **All-in intercept bypass fixed**: Intercept 3 now checks `action_type == "all_in"` directly (not just `amount > pot * 0.5`). Short-stack unblock moved BEFORE hard intercepts so blocked actions can be unblocked.
10. **Hero features and profile confidence wired**: `hero_features` passed to `EV_ENGINE.evaluate()`; `profile_confidence` passed to `RISK_ASSESSOR.assess()` for uncertainty penalty gating

## Suit-Aware Range & Decision Upgrade (2026-05-27)

Addressed the suit-awareness gap: equity calculation always used suits via `eval7`, but the decision framework didn't consume suit/blocker information.

### Changes

**`models/range_current_hand.py` — board-aware hand evaluation**
- Replaced `_hand_category()` (pure preflop-strength lookup) with `_board_aware_category()` that evaluates each hand class against the current board
- On 3-flush boards: suited hands get upgraded to `flush`/`nut_flush_draw` categories with positive board bonus; offsuit hands with matching rank get mild blocker bonus
- On 2-flush boards: suited hands get `nut_flush_draw` category
- Added `_straight_connect_bonus()` for rank connectivity evaluation
- Added `_board_suit_analysis()` for dominant suit detection
- `_apply_multipliers()` now passes `ctx.board` to `_board_aware_category()`

**`decision/ev_engine.py` — blocker-aware fold equity**
- `_estimate_fold_probability()` now uses `hero_features.blocker_features`:
  - `flush_blocker` on monotone board → +8% fold equity
  - `flush_blocker` on wet board (wetness >= 2) → +5% fold equity
  - `straight_blocker` on connected board → +5% fold equity

**`decision/risk_assessor.py` — blocker-aware risk audit**
- `_variance_penalty()`: strong draws (draw_strength > 0.4) reduce variance penalty by 30%
- `_uncertainty_penalty()`: flush_blocker reduces uncertainty penalty by 50% for low-equity actions
- `_apply_hard_intercepts()`: deep river bluff NOT blocked when hero has flush_blocker on monotone board
- `assess()` now accepts `hero_features` parameter

**`bot.py`**
- Passes `hero_features` to `RISK_ASSESSOR.assess()`

**`tests/test_suit_awareness.py`** (7 tests)
- Board suit analysis correctness
- Same hand class, different board suits → different categories
- Suited hand upgrade on monotone / 2-flush boards
- Offsuit blocker bonus verification
- Premium pairs unchanged by board texture
