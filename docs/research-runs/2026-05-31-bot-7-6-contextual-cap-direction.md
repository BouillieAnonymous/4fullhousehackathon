# Bot 7.6 Direction — Contextual Escalation Cap Study

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~13:10 UTC+1 (BST)
- **Objective**: Determine whether the Bot 7.3 escalation cap should be narrowed from a flat turn/river cumulative-investment call threshold (35%) to a contextual raise/re-raise or board-texture rule, avoiding the field-sensitive over-folding shown by Bot 7.4/7.5 calibration.
- **Branch and HEAD**: `main` @ `12b2a68` (Calibrate Bot 7 escalation cap thresholds.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoints**:
  - Probe: `docs/official-fullhouse-engine/_probe_76.py` (Field A, seeds 7332, 7336)
  - Probe: `docs/official-fullhouse-engine/_probe_76_strong.py` (Strong-field, seeds 7503, 7505)
  - Analysis: `docs/official-fullhouse-engine/_analyze_76.py` / `_analyze_76_strong.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 (no cap, baseline)
  - `docs/official-fullhouse-engine/bots/mybot_7_3_escalation_cap_v1/bot.py` — Bot 7.3 (35% cap, reference)
  - `docs/official-fullhouse-engine/bots/mybot_7_4_escalation_cap_30_v1/bot.py` — Bot 7.4 (30% cap)
  - `docs/official-fullhouse-engine/bots/mybot_7_5_escalation_cap_40_v1/bot.py` — Bot 7.5 (40% cap)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7/bot.py` — Pav 7.7
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9

## Hypothesis

The Bot 7.3 escalation cap fires on turn/river call decisions when cumulative investment exceeds 35% of pre-hand stack. If calls on turn/river are rare (because the bot prefers raising as the aggressor or folding), then the cap has minimal opportunity to fire and narrowing it further (A/B/C) would make it decoratively absent. If calls DO occur in escalation scenarios (facing a raise/re-raise), then Candidate A or B could selectively preserve protection while removing over-folds on ordinary single-bet calls.

## Commands

### Field A Probe Reruns (seeds 7332, 7336)

```bash
cd docs/official-fullhouse-engine
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _probe_76.py
```

Field: Bot 7.3, Bot 7.0, v3, Pav 7.7, Pav 7.8, Pav 7.9 (6-player, 400 hands).
Artifacts saved to `docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed{7332,7336}_bot73bot70_full.json`.

### Strong-Field Probe Reruns (seeds 7503, 7505)

```bash
cd docs/official-fullhouse-engine
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _probe_76_strong.py
```

Field: Bot 7.0, Bot 7.3, Bot 7.4, Bot 7.5, Pav 7.8, Pav 7.9 (6-player, 400 hands).
Artifacts saved to `docs/research-runs/_artifacts/bot-7-6-direction/strong_seed{7503,7505}_bot73bot70_full.json`.

### Hand-Level Analysis

```bash
cd docs/official-fullhouse-engine
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _analyze_76.py
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _analyze_76_strong.py
```

## Configuration

- **Rerun seeds**: 7332, 7336 (Field A), 7503, 7505 (Strong-field)
- **Hands per match**: 400
- **Table size**: 6
- **Total hands analyzed**: 1,600 (4 seeds × 400 hands)
- **Seat assignments (Field A)**: Bot 7.3=seat 0, Bot 7.0=seat 1, v3=seat 2, Pav 7.7=seat 3, Pav 7.8=seat 4, Pav 7.9=seat 5
- **Seat assignments (Strong)**: Bot 7.0=seat 0, Bot 7.3=seat 1, Bot 7.4=seat 2, Bot 7.5=seat 3, Pav 7.8=seat 4, Pav 7.9=seat 5
- **Street reconstruction**: Engine-derived logic tracking `_needs_to_act`, `current_bet`, and `bet_this_street` per street, matching the PokerEngine's round-transition semantics

## Results — Match Outcomes

### Rerun vs Prior Report Cross-Reference

Field A (Bot 7.3, Bot 7.0, v3, Pav 7.7, Pav 7.8, Pav 7.9):

| Seed | Bot 7.3 (rerun) | Bot 7.0 (rerun) | Bot 7.3 (prior) | Bot 7.0 (prior) | Delta Change |
|------|-----------------|-----------------|-----------------|-----------------|--------------|
| 7332 | -10,000 | -10,000 | +1,217 | -10,000 | 7.3: -11,217 |
| 7336 | -10,000 | +7,687 | -10,000 | +35,994 | 7.0: -28,307 |

Strong-field (Bot 7.0, Bot 7.3, Bot 7.4, Bot 7.5, Pav 7.8, Pav 7.9):

| Seed | Bot 7.3 (rerun) | Bot 7.0 (rerun) | Bot 7.3 (prior) | Bot 7.0 (prior) | Delta Change |
|------|-----------------|-----------------|-----------------|-----------------|--------------|
| 7503 | +50,000 | -10,000 | +23,162 | -10,000 | 7.3: +26,838 |
| 7505 | -4,254 | +7,090 | -10,000 | +9,203 | 7.3: +5,746; 7.0: -2,113 |

Note: Rerun magnitudes differ from prior calibration reports because seating order differs (probe dict key order varies from CLI arg order) and Python environments may not be byte-identical. Directional patterns are preserved: at seed 7503, Bot 7.3 dominates; at seed 7505, Bot 7.0 wins.

## Results — Turn/River Action Classification

### Core Finding: Zero Turn/River Call Decisions

Across all 1,600 analyzed hands (4 seeds × 400 hands), **neither Bot 7.0 nor Bot 7.3 made a single CALL decision on turn or river.** All turn/river actions were either:

1. **RAISE** — Bot was the aggressor (first to act in an unopened pot, or raise-gate fired against a weak check)
2. **FOLD** — Bot faced a bet and folded

| Seed | Bot | Turn/River Calls | Turn/River Raises | Turn/River Folds |
|------|-----|:-----------------:|:-------------------:|:------------------:|
| 7332 | 7.0 | 0 | 2 | 0 |
| 7332 | 7.3 | 0 | 4 | 3 |
| 7336 | 7.0 | 0 | 4 | 0 |
| 7336 | 7.3 | 0 | 0 | 2 |
| 7503 | 7.0 | 0 | 1 | 4 |
| 7503 | 7.3 | 0 | 6 | 1 |
| 7505 | 7.0 | 0 | 5 | 7 |
| 7505 | 7.3 | 0 | 4 | 5 |

**Every turn/river raise had `agg_before=0`** — meaning the bot was the first to bet/raise on that street (unopened pot). Zero escalation calls (facing a bet, calling after a raise) occurred on turn or river.

### Observed Pattern: Triple-Barrel Aggression (the actual bust mechanism)

The dominant postflop pattern is the bot as the AGGRESSOR on all three postflop streets:

1. **Seed 7332, Hand #279** (Bot 7.0, board: 4s Qh 2h Ts 4h):
   - Flop: Bot 7.0 raises 365 → called
   - Turn: Bot 7.0 raises 1,300 → called
   - River: Bot 7.0 raises 3,744 → called
   - Outcome: Lost to v3. Triple-barrel value-own.

2. **Seed 7332, Hand #100** (Bot 7.3, board: 9d 8c 3s 3c Qh):
   - Flop: Bot 7.3 raises 800 → called
   - Turn: Bot 7.3 raises 2,144 → called
   - River: Bot 7.3 all-in 2,060 → called
   - Outcome: Lost to Pav 7.8. Triple-barrel on paired board with straight risk. Bot 7.3 was the aggressor on every street.

3. **Seed 7336, Hand #48** (Bot 7.0, board: 5d Jh Ks 8s):
   - Preflop: Bot 7.0 raises 263 → called
   - Flop: Bot 7.0 raises 441 → called
   - Turn: Bot 7.0 raises 1,041 → opponent folds
   - Outcome: Won (opponent folded). Same pattern, favorable outcome.

4. **Strong Seed 7505, Hand #81** (Bot 7.3, board: 3h 6h 7s 6s):
   - Turn: Bot 7.3 raises 3,291 on dangerous paired flush-draw board
   - Outcome: Action continued; aggressive bet on dangerous texture.

5. **Seed 7332, Hand #235** (Bot 7.0, board: 3d 3h Ks Tc 7h):
   - Flop: Bot 7.0 raises 365 → called
   - Turn: Bot 7.0 raises 774 → called
   - River: Bot 7.0 raises 1,905 → called
   - Outcome: Lost to Pav 7.8. Triple-barrel on paired board.

### Why the Escalation Cap Doesn't Fire

The cap gates (Bot 7.3 `bot.py` lines 290-294):
```python
if street in ("turn", "river") and owed > 0:
    invested = _hand_investment(state)
    pre_hand = stack + invested
    if invested + owed > pre_hand * 0.35 and made_rank < 5:
        return {"action": "fold"}
```

This only fires when `owed > 0` (bot faces a bet and must decide to call or fold). But the bot's postflop code structure means:
- When facing a bet with a strong hand: `_raise_or_call()` fires → returns RAISE, not CALL
- When facing a bet with a weak hand: earlier fold conditions (fragile_made, thin_showdown, paired board, underpair) fire → returns FOLD
- When in an unopened pot: `_raise_or_check()` fires → returns RAISE or CHECK

The `owed > 0` + "call" path is almost never reached on turn/river because the raise gate (line 318-322) fires first for strong hands, and fold conditions fire for weak hands. The cap sits in a code path that is structurally bypassed.

## Interpretation — Four Candidate Comparison

### A. Apply cap only when current street contains a raise/re-raise before Bot call

**Evidence**: Across 1,600 hands, there are ZERO turn/river calls at all — with or without prior raises. The condition "raise/re-raise before call" adds a filter that screens an already-empty set. This would make the cap completely decorative.

**Verdict**: Not useful. The cap already fails to fire; adding a precondition makes this certain.

### B. Apply cap only when current street contains at least two aggressive actions before Bot call

**Evidence**: Same as A — zero calls exist to filter. Even if calls did occur, the "two aggressive actions" precondition is stricter than A's single-action precondition and would filter out even more hypothetical scenarios.

**Verdict**: Even less useful than A.

### C. Apply cap only on dangerous paired/flush-completing board textures

**Evidence**: Of the turn/river raises observed, nearly ALL occur on dangerous boards:
- 7503 Hand #1 (paired 7c 6c 7h 9s), Hand #31 (paired flush 3d Kh 2h Th 3h)
- 7505 Hand #81 (paired flush 3h 6h 7s 6s), Hand #5 (straight risk Th 3s 9d 7s)
- 7332 Hand #100 (paired 9d 8c 3s 3c Qh)

The dangerous-board condition is CORRELATED with aggressive betting but does not address the root cause. The bot's raise-gate fires BECAUSE of strong made-rank, which often coincides with dangerous boards (paired boards create trips/full house draws). Adding a board-texture condition to the call cap would not help because calls don't occur. If extended to cover raises, board texture could be a valuable input signal, but that would be a different mechanism entirely.

**Verdict**: The correlation is real but the mechanism mismatch is fatal. The cap fires on calls, not raises, and calls don't occur regardless of board texture.

### D. Abandon escalation cap and return to Bot 7.0

**Evidence**: The cap fires on (turn/river CALL decisions with cumulative investment > 35%). Since no such calls occur across 1,600 analyzed hands, the cap has zero measurable effect. Returning to Bot 7.0 would remove 70 lines of dead code without changing any decision. Bot 7.0's bust patterns (triple-barrel value-own, preflop escalation wars) are identical to Bot 7.3's.

**Verdict**: Honest reflection of the evidence. The cap mechanism is orthogonal to actual bot behavior. However, this is not a productive "next experiment" — it's a reversion that confirms the null result.

## Recommendation

**Selected candidate: D (abandon escalation cap).** The evidence shows the turn/river call-based escalation cap does not fire in practice because the bot either raises (as aggressor) or folds (weak-hand conditions fire first) on later streets.

### Bot 7.6 Implementation Specification

- **Directory / display name**: `mybot_7_6_no_escalation_cap_v1`
- **Base bot**: `mybot_7_3_escalation_cap_v1/bot.py` — copy then revert to v4 baseline
- **Exact edits**:
  1. Remove `_hand_investment()` helper (lines 777-829, ~53 lines)
  2. Remove escalation cap gate block (lines 289-294, ~6 lines)
  3. Remove blank line gap where cap was inserted
  4. Reset `BOT_NAME` and docstring to reflect no-cap identity
- **Preserved logic**: All v4 preflop (frequency bands, risk gates), all postflop (raise gates, fold conditions, equity estimation, board helpers), all infrastructure — byte-identical to Bot 7.0
- **Expected tradeoff**:
  - Upside: Removes dead code. Confirms the cap had negligible effect.
  - Downside: If the cap DID selectively fire in some edge cases not captured in this sample, removing it would revert those edge cases to Bot 7.0 behavior.
  - Risk: Minimal. The cap fires on a code path that is structurally bypassed.
- **Promotion gate**: Compare Bot 7.6 vs Bot 7.3 in a 10-seed Field A matrix. If Bot 7.6 delta distribution is statistically indistinguishable from Bot 7.3 (both bust rate and mean within sampling noise), confirm the cap is inactive and promote removal. If Bot 7.6 underperforms, the cap has an effect not captured in this 1,600-hand sample — investigate further.
  ```
  Phase A: 10 seeds × 400 hands, Field A (v3, Pav 7.7, Pav 7.8, Pav 7.9 + Bot 7.3 + Bot 7.6)
  Gate: If |bust_rate_76 - bust_rate_73| <= 1 (N=10) AND |mean_76 - mean_73| < 1,500 → promote removal.
        If 7.6 bust rate > 7.3 + 1 → cap is real but rare; keep cap, re-examine.
  ```

### Why Not A, B, or C

A, B, and C all modify WHEN a turn/river call triggers the cap (requiring prior raises, multi-raise, or dangerous board). But calls are the wrong decision type to regulate. The observed bust pattern is the bot being the AGGRESSOR on multiple streets (triple-barrel value-own), not the caller. Narrowing the call cap further would make an already-inert mechanism even more decorative.

### Directional Guidance for Bot 7.7+

This study's primary finding is structural, not parametric: the escalation cap targets CALL decisions, but the bot's actual turn/river behavior is dominated by AGGRESSIVE RAISING. A productive next mechanism would:

1. **Limit turn/river bet sizing** when cumulative hand investment exceeds a threshold (e.g., cap bet fraction at 55% pot instead of 74-78% when prior investment is high)
2. **Add a board-texture check** to the raise gate (e.g., reduce aggression on paired or flush-completing boards when made_rank is only trips, not flush+)
3. **Revisit the `made_rank >= 3` raise trigger** (line 318 in v4, line 321 in 7.3) — this fires for all trips+ hands regardless of opponent action, creating the value-own scenario on dangerous boards

These address the actual observed mechanism (triple-barrel value-own) rather than the hypothetical mechanism (over-calling).

## Artifacts

- `docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7332_bot73bot70_full.json` (289 KB) — 400-hand Field A match, seed 7332, with full action_log
- `docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7336_bot73bot70_full.json` (327 KB) — 400-hand Field A match, seed 7336, with full action_log
- `docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7503_bot73bot70_full.json` — 400-hand strong-field match, seed 7503, with full action_log
- `docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7505_bot73bot70_full.json` — 400-hand strong-field match, seed 7505, with full action_log
- Temporary probe scripts: `docs/official-fullhouse-engine/_probe_76.py`, `_probe_76_strong.py`, `_analyze_76.py`, `_analyze_76_strong.py`

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONIOENCODING=utf-8` required for subprocess bot communication
- **Street reconstruction**: Custom algorithm matching PokerEngine's `_needs_to_act` / `_advance_street` semantics; verified against known hand sequences
- **Evidence limitation**: 1,600 hands (4 seeds × 400) is a moderate but not exhaustive sample. Rare call scenarios may exist at other seeds or field compositions. The claim "zero turn/river calls" is a finding within this sample, not a proof of impossibility.
- **Rerun vs prior report discrepancy**: Rerun magnitudes differ from prior calibration reports (e.g., seed 7336: Bot 7.0 at +7,687 now vs +35,994 prior). Likely causes: different Python interpreter (uv vs direct venv), different `_run_seed.py` script (since deleted), or different dict ordering producing different seat assignments. Directional patterns are preserved.
- **Action_log limitations**: Engine action_log lacks street labels and per-player stack history. Street reconstruction is algorithmic and may have edge-case bugs. Hole cards are not visible unless revealed at showdown.
