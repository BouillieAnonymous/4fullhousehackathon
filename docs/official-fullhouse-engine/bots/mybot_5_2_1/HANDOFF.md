# MyBot 5.0 Handoff Document

## Overview

MyBot 5.0 is a complete architectural rebuild of the poker bot from the 4.x line. The core principle is:

```
Opponent Range → Equity → Action EV → Risk Adjusted EV → Final Action
```

The bot is **range-driven**: it estimates opponent hand ranges and narrows them street-by-street based on observed actions, rather than relying on fixed style labels (nit/station/aggressive) like 4.x.

## File Structure

```
mybot_5_0/
├── bot.py                     # Main entry point: decide() function, pipeline orchestration
├── config.py                  # All tunable parameters (frozen dataclass, ~90 params)
├── bundle.py                  # Bundles all modules into single-file submission bot.py
├── development-plan.md        # Original 5.0 spec (copied from parent directory)
├── development-design-log.md  # Running design decisions and fix log
├── HANDOFF.md                 # This document
├── core/
│   ├── context.py             # DecisionContext: parses engine state, computes derived fields
│   ├── situation.py           # MatchSituationModel: 5 risk modes, SelfRiskHistory
│   └── actions.py             # LegalActionBuilder, CandidateActionGenerator, ActionEvaluation
├── models/
│   ├── opponent.py            # OpponentModel: Bayesian profiles, confidence, opportunity-gated stats
│   ├── target_opponent.py     # TargetOpponentResolver: identifies primary opponent in all scenarios
│   ├── range_preflop.py       # RangePreflopModel: position-based preflop range charts
│   ├── range_current_hand.py  # CurrentHandRangeUpdater: street-by-street combo-level range narrowing
│   ├── hero_hand.py           # HeroHandAnalyzer: eval7-based hand analysis, tiered blockers
│   └── equity.py              # EquityModel: Monte Carlo vs weighted ranges, combo-key aware
├── decision/
│   ├── ev_engine.py           # ActionEVEngine: ChipEV per candidate, blocker-aware fold equity
│   ├── strategy_adapter.py    # StrategyAdapter: profile-gated sizing/frequency markers
│   ├── risk_assessor.py       # RiskAssessor: formula-based RiskAdjustedEV, 4 hard intercepts
│   └── selector.py            # ActionSelector: max RiskAdjustedEV + mixed strategy
├── diagnostics/
│   └── trace.py               # DecisionTracer: in-memory structured trace (no file I/O for sandbox)
└── tests/
    └── test_suit_awareness.py # 21 tests: combo expansion, flush detection, card removal, etc.
```

**Submission bundle:** `../mybot_5_0_submit/bot.py` — single-file output from `bundle.py`, validator-compliant.

## Pipeline Flow (in bot.py decide())

```
1. DecisionContext.from_state()    → parse engine state
2. OpponentModel.refresh()         → update historical profiles
3. SituationModel.evaluate()       → compute risk_mode, chip position
4. TargetOpponentResolver.primary() → identify main opponent
5. RangePreflop.estimate_range()   → preflop base range
6. RangeUpdater.apply_action_log() → street-by-street narrowing
7. HeroHandAnalyzer.analyze()      → hand features, blockers
8. EquityModel.estimate()          → Monte Carlo equity vs range
9. CandidateActionGenerator.generate() → legal action candidates
10. EVEngine.evaluate()            → ChipEV per candidate
11. StrategyAdapter.adapt()        → sizing/frequency markers
12. Normalize raise→all_in         → fix action_type after sizing changes
13. EVEngine.recompute_ev()        → consistent fold_prob + chip_ev
14. Apply adapter markers          → _fold_mult, _chip_mult
15. RiskAssessor.assess()          → RiskAdjustedEV + hard intercepts
16. ActionSelector.select()        → best action (with mixed strategy)
17. LegalActionBuilder.build()     → engine-legal action dict
```

## Key Architectural Decisions

### 1. Combo-Level Range (not class-level)
Ranges are expanded from hand classes ("AKs") to specific combos ("AsKs", "AhKh") with proper card removal. EquityModel._combinations_for_hand() accepts 4-char combo keys directly. After the flop, combos blocked by board/hero cards are removed. On turn/river, new board cards trigger re-filtering.

### 2. Street-by-Street Range Narrowing
CurrentHandRangeUpdater applies action-based weight multipliers per combo. Example: opponent raises → air combos get ×0.2, flush combos get ×1.5. `_combo_board_category()` uses eval7 for actual made-hand evaluation and suit-counting for draw detection.

### 3. Board-Only Contribution Detection
On the river, compares combo+board handtype vs board-only handtype. Same type → hole cards contribute nothing → "air". On flop/turn, uses rank-count heuristic. KsKd on AA22J correctly identified as improving (not air). 7h6h on AAA correctly returns "air".

### 4. Risk Layer Separation
Risk assessment is a separate layer AFTER EV computation. Full formula:
```
RiskAdjustedEV = ChipEV - VariancePenalty - BustPenalty - UncertaintyPenalty
                 - MultiwayPenalty - LeadProtectionPenalty + RecoveryBonus
```
4 hard intercepts: deep river bluff without blockers, multiway raise threshold, low-confidence exploit, lead-protection edge.

### 5. Betting-Round Reconstruction
`_build_street_map()` reconstructs postflop street boundaries from the flat action_log (which has no street markers). Tracks pending players after each raise, handles short all-in (doesn't reopen), folds, and multiway scenarios. Current_bet/last_full_raise reset at each street boundary.

### 6. Adapter Marker Mechanism
StrategyAdapter stores `_fold_mult` and `_chip_mult` markers instead of directly modifying chip_ev/fold_prob. bot.py applies them AFTER EV recompute, so sizing changes get consistent EV and profile adjustments survive.

### 7. Opportunity-Gated Opponent Stats
All stats require the right opportunity to have occurred:
- vpip/pfr: every hand
- fold_to_open: first action facing exactly 1 raise (rc == 1)
- threebet: first action facing >= 1 raise AND action is raise
- fold_to_3bet: any preflop action facing >= 2 raises AND action is fold
- Only preflop actions consumed (street filter from match_action_log)
- Both positive AND negative observations recorded

### 8. Tiered Blocker System
HeroHandAnalyzer outputs: nut_flush_blocker (Ace), high_flush_blocker (K-T), weak_flush_blocker (lower). Only nut/high affect fold equity and risk penalties.

## Granular Hand Categories

Used by range updater for action multipliers:
- **nuts**: Full House+
- **flush**: Flush
- **premium**: Straight+
- **strong_made**: Trips
- **made_hands**: Two Pair
- **one_pair**: Pair (hole-contributed only)
- **nut_flush_draw**: Nut flush draw
- **strong_draws**: Strong draw (OESD, combo draw)
- **weak_draws**: Weak draw (gutshot, backdoor)
- **air**: Nothing

Multipliers vary by category and action type (check/bet/raise/all_in).

## Reused from 4.3

- Preflop range charts (RFI_FREQS, THREEBET_FREQS, CALL_VS_OPEN, HU ranges)
- eval7 Monte Carlo equity engine core
- Legal action builder (Actions.raise_to, etc.)
- Bayesian opponent model framework
- Position/scenario parsing helpers

## Major Fix Rounds (chronological)

### Round 1 (first review): 10 fixes
- Bundle script for validator compliance
- CurrentHandRangeUpdater wired into main chain
- Hero-open/caller range branch fixed
- EV(call) formula corrected (incremental at decision point)
- Risk/EV units unified (all chips)
- Opponent stacks passed to situation model
- Short-stack shove candidates
- fold_to_3bet opportunity split (faced_open vs faced_3bet)
- All-in intercept bypass fixed
- hero_features and profile_confidence wired

### Round 2 (suit awareness): 
- Board-aware hand categories (_board_aware_category)
- Blocker-aware fold equity in EV engine
- Blocker-aware risk audit in RiskAssessor

### Round 3 (combo-level + cursor):
- Action cursor prevents double-processing
- Combo-level range expansion with card removal
- Multiway opponent filtering
- Tiered blockers (nut/high/weak)
- River draw detection disabled
- threebet tracking corrected

### Round 4 (equity bridge):
- EquityModel accepts 4-char combo keys
- Card removal weight corrected (per_combo = weight, not weight/total)
- Turn/river combo re-filtering
- eval7 flush detection
- Street transition detection
- Negative observations for threebet/fold_to_3bet

### Round 5 (EV formula):
- EV formula uses hero_cost and villain_call (not actual_bet directly)
- All-in ceiling = ctx.stack + ctx.bet_this_street
- Board-only pair downgraded to air
- fold_to_3bet scoped to face_open
- Strategy adapter EV recomputation

### Round 6 (board-only handtype):
- River handtype comparison (same type → air)
- Nut flush draw preserved
- Kicker improvement detected via score comparison
- Flop/turn board trips/quads detected

### Round 7 (street + all-in + fold prob):
- Street labeling simplified to ctx.street
- Pocket pair contribution on strong boards
- Raise→all_in normalized before EV/risk
- Fold probability recomputation
- Submission bundle regenerated

### Round 8 (adapter + street detection):
- Proper betting-round boundary detection
- EV recompute unified entry point (recompute_ev)
- StrategyAdapter simplified (markers only)

### Round 9 (short all-in + adapter markers):
- Short all-in detection (doesn't reopen action)
- Folded player handling in street detection
- Adapter marker mechanism (_fold_mult, _chip_mult)
- Markers applied after EV recompute

### Round 10 (bet state + fold EV):
- Preflop bet state reset at postflop entry
- chip_ev recomputed with modified fold probability

### Round 11 (all-in pending + fold overwrite):
- All-in players excluded from pending on full raise reopen
- Fold multiplier applied without recompute_ev overwrite

## Current Known Limitations

1. **Street detection for postflop**: The `_build_street_map()` function reconstructs betting rounds from flat action_log without street markers. Edge cases with complex multiway scenarios may still have issues. Engine-side street markers would be needed for a complete fix.

2. **Multiway equity falls back to random**: When facing 2+ opponents with ranges, equity estimation drops to vs-random mode rather than using all opponent profiles.

3. **No ICM/prize-pool awareness**: RiskAssessor uses stack-based heuristics for bust penalty rather than actual tournament equity.

4. **Candidate sizing is limited**: 2 sizes per street + all-in, rather than continuous sizing optimization.

5. **Board-only contribution on flop/turn**: Only checks handtype for 5-card (river) boards. For < 5 cards, uses rank-count heuristic which may miss some board-only contributions.

6. **fold_to_3bet from opener perspective**: Limited by match_action_log's historical lack of street markers (now fixed in match.py).

## How to Bundle for Submission

```bash
cd mybot_5_0
python bundle.py
# Output: ../mybot_5_0_submit/bot.py
```

Or with explicit output path:
```bash
python bundle.py --output path/to/bot.py
```

## How to Validate

```bash
cd docs/official-fullhouse-engine
python sandbox/validator.py bots/mybot_5_0_submit/bot.py --json
```

## How to Run Tests

```bash
cd docs/official-fullhouse-engine
python -m pytest bots/mybot_5_0/tests/test_suit_awareness.py -q --disable-warnings
```

## Key Files for Quick Orientation

| File | Lines | Purpose |
|------|-------|---------|
| bot.py | ~160 | Pipeline orchestration, decide() entry |
| range_current_hand.py | ~620 | Core range logic: combo expansion, street detection, board-aware categories |
| ev_engine.py | ~180 | ChipEV computation, fold probability estimation |
| risk_assessor.py | ~260 | Risk-adjusted EV, hard intercepts |
| opponent.py | ~230 | Profile tracking, opportunity-gated stats |

## Current State

- **HEAD**: `3ee0362` on `main`, synced with `origin/main`
- **Tests**: 21 passed (suit awareness / combo-level)
- **Validator**: Passes (4 smoke actions)
- **Bundle**: 3656 lines, validator-compliant
- **Engine tests**: 8 passed
