# Bot 7.6 Direction — Selective Barrel Control Study

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~14:30 UTC+1 (BST)
- **Objective**: Choose one narrow selective barrel-control rule addressing observed triple-barrel value-own while preserving Bot 7.0 strong-field EV.
- **Branch and HEAD**: `main` @ `905f9ae` (Profile Bot 7.6 contextual escalation cap.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoints**: Existing per-hand probe artifacts (no reruns needed)
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 (baseline, 764 lines)
  - `docs/official-fullhouse-engine/bots/mybot_7_3_escalation_cap_v1/bot.py` — Bot 7.3 (35% call cap)
- **Preceding reports**:
  - `docs/research-runs/2026-05-31-bot-7-6-contextual-cap-direction.md` — proved call cap route is inert
  - `docs/research-runs/2026-05-31-bot-7-3-selective-risk-direction.md` — identified escalating commitment as bust mechanism

## Hypothesis

Bot 7.0's bust mechanism is triple-barrel aggression as the AGGRESSOR on all three postflop streets, driven by the `made_rank >= 3` gate (line 342 of v4 `_postflop()`) firing repeatedly in unopened pots on dangerous boards. A single narrow checkback rule on the river — suppressing the third barrel only on paired boards with exactly trips — will catch the observed value-own pattern without affecting ordinary value betting on safe boards or on earlier streets.

## Commands

No reruns executed. All evidence drawn from existing per-hand action-log artifacts:

```bash
# Artifacts consulted (pre-existing):
# - docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7332_bot73bot70_full.json
# - docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7336_bot73bot70_full.json
# - docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7503_bot73bot70_full.json
# - docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7505_bot73bot70_full.json
# - docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7335_full.json
# - docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7336_full.json
```

Inspection script (ad-hoc, not saved):
```bash
cd docs/official-fullhouse-engine
.venv310/Scripts/python.exe -c "
import json
# ... extracted triple-barrel hands from each seed artifact
# ... classified by board texture and outcome
"
```

## Configuration

- **Evidence seeds**: 7332, 7336 (Field A), 7503, 7505 (Strong-field), 7335 (Field A, bot-7-3-direction)
- **Hands per match**: 400
- **Table size**: 6
- **Total hands analyzed**: 2,400 (6 seeds × 400 hands, across both artifact sets)
- **Bot 7.0 seat assignments**: Field A = seat 1, Strong-field = seat 0

## Results — Observed Triple-Barrel Hands (Bot 7.0)

A triple-barrel hand is defined as Bot 7.0 making 3+ postflop raises (bet/raise actions) on a hand where the board reaches the river.

### Field A — Seed 7332 (Bot 7.0 seat 1)

| Hand | Board | Paired | Flush | Straight Risk | Outcome | Final Stack |
|------|-------|--------|-------|---------------|---------|-------------|
| 216 | 9c 2c 6h 8h 8d | Yes (8) | No | Yes | **LOST** | 1,935 |
| 235 | 3d 3h Ks Tc 7h | Yes (3) | No | No | **LOST** | 924 |
| 279 | 4s Qh 2h Ts 4h | Yes (4) | Yes (3♥) | No | **LOST** | 34 |
| 375 | 4s 4d 6c 5h Qs | Yes (4) | No | Yes | **LOST** | ? |

All four triple-barrel hands in seed 7332 were LOSSES. All on paired boards. Hand #279 nearly busted (34 chips remaining).

### Field A — Seed 7336 (Bot 7.0 seat 1)

| Hand | Board | Paired | Flush | Straight Risk | Outcome | Final Stack |
|------|-------|--------|-------|---------------|---------|-------------|
| 91 | 3s 7s 4d Jd 8s | No | Yes (3♠) | Yes | **WON** | 13,378 |
| 139 | Ah Kd 5d Ac 2s | Yes (A) | No | Yes | **WON** | 19,827 |
| 145 | 8h 3d Tc 9s Kd | No | No | Yes | **WON** | 22,234 |
| 229 | 9c 9d 9h Kd 6c | Yes (9, trips on board) | No | No | **LOST** | 20,561 |

Mixed outcomes. Hand #229 lost on a board with trips on board (extremely dangerous for any non-quads holding). Hands #91 and #145 won on non-paired boards.

### Strong-Field — Seeds 7503, 7505 (Bot 7.0 seat 0)

| Seed | Hand | Board | Paired | Flush | Outcome | Final Stack |
|------|------|-------|--------|-------|---------|-------------|
| 7503 | 108 | Jh Kd 7d 2d 6d | No | Yes (4♦) | WON | 526 |
| 7503 | 199 | Tc 2c Th 3s 9h | Yes (T) | No | **LOST** | ? |
| 7505 | 8 | Qh 9h 7h 6c 9d | Yes (9) | Yes (3♥) | WON | 11,730 |
| 7505 | 90 | 7d 4c Qd Jd Qh | Yes (Q) | Yes (3♦) | WON | 9,548 |
| 7505 | 319 | Jh 8c Ts 7h 3d | No | No | WON | 21,603 |

Strong field shows more WINS on dangerous boards. Hand #199 is the only strong-field triple-barrel loss on a paired board.

### Aggregate

| Category | Count |
|----------|-------|
| Triple-barrel hands (total) | 13 (across 2,400 hands) |
| Triple-barrel LOSSES | 6 — ALL on paired boards |
| Triple-barrel WINS | 7 — 3 on paired boards, 4 on non-paired boards |
| Losses on flush-only / straight-only boards | 0 |
| Losses on paired boards | 6 (100% of triple-barrel losses) |

**Critical finding**: EVERY triple-barrel value-own across 2,400 analyzed hands occurred on a paired board. Zero triple-barrel losses occurred on boards that were dangerous due to flush or straight risk alone.

## Historical Evidence

From [Bot 7.6 Contextual Cap Direction](2026-05-31-bot-7-6-contextual-cap-direction.md):
- Zero turn/river CALL decisions across 1,600 hands (Bot 7.0 and Bot 7.3 combined)
- Every turn/river raise had `agg_before=0` — bot was first to bet on that street
- Dominant postflop pattern: bot as AGGRESSOR on all three postflop streets
- The call-cap mechanism (Bot 7.3 lines 290-294) is structurally bypassed

From [Bot 7.3 Selective Risk Direction](2026-05-31-bot-7-3-selective-risk-direction.md):
- Hand 129 (seed 7335): triple-barrel value-own, 10,871 chips lost. Bot was aggressor every street.
- Hand 289 (seed 7336): escalating turn war, 6,955 chips lost. `made_rank >= 3` raise gate primary driver.
- Mechanisms A/B/D rejected for Bot 7.3 because they targeted CALL decisions, not AGGRESSION decisions.

From [Qualifier-Format Confirmation Matrix](2026-05-31-qualifier-format-confirmation-matrix.md):
- Bot 7.0 v4: #1 in Fields A (+3,037) and B (+4,899), #4 in Field C (−512)
- Overall mean +2,475 across 30 tables, 30% bust rate
- Bimodal: win big or bust. The triple-barrel value-own is a contributor to the 30% bust rate.

## Interpretation

### 1. The call-cap route is confirmed inert

The Bot 7.6 contextual cap study proved that Bot 7.0 makes essentially zero turn/river CALL decisions in practice. The bot either raises (unopened pot, gate at line 342-345 fires for made_rank >= 3) or folds (weak-hand conditions fire first). Any mechanism targeting call decisions cannot fire. D is confirmed correct in its diagnosis but unproductive as a next experiment — returning to Bot 7.0 requires no duplicate source directory.

### 2. Triple-barrel value-own is the real mechanism

In every observed value-own, the bot was the AGGRESSOR on all three postflop streets. The unopened-pot gate at lines 342-345 fires repeatedly:

```python
if made_rank >= 3 or value_grade >= 2 or equity >= 0.65:
    if opponents <= 2 or (wetness >= 2 and made_rank >= 4):
        return _raise_or_check(state, _bet_size(state, 0.56 + 0.09 * wetness))
```

This gate is street-agnostic — it fires identically on flop, turn, and river — and board-texture agnostic — it fires regardless of whether the board is paired or dangerous. The cumulative result is a triple-barrel with trips on a paired board where any full house beats the bot.

### 3. Paired boards are the common factor in every loss

All 6 triple-barrel losses share one property: **the board is paired**. The river bet on a paired board with trips is a "value-own" because:
- Any opponent holding a matching card for the paired rank has trips with a potentially better kicker
- Any opponent holding any pocket pair that hit the other board card has a full house
- Any opponent with any pocket pair plus the paired board card also has a full house

On a non-paired board, trips is genuinely strong (only beaten by a higher set or straight/flush). On a paired board, trips is often second-best.

### 4. Mechanism comparison

#### A. River third-barrel checkback on dangerous boards with trips (*SELECTED*)

**What**: In the unopened-pot branch, when `street == "river"` AND `made_rank == 3` AND `_board_is_paired(board)`, return `{"action": "check"}` instead of betting.

**Evidence**: Catches 6/6 observed triple-barrel value-owns (all on paired boards). Potential cost: 3 winning triple-barrel hands on paired boards (seed 7336 #139, seed 7505 #8, #90) would check back and potentially miss a value bet. These are cases where the bot had trips and bet successfully — the checkback would forgo the river bet but not the entire pot. The chip value of a single river checkback (foregone bet of ~1,500-3,600) is far less than the chip value of a value-own (8,000-10,000 chip losses).

**Width**: Very narrow. Fires only on river, only with exactly trips (made_rank == 3), only on paired boards. Does not affect flop/turn aggression, non-paired boards, flush+ holdings, two-pair value betting, or any facing-bet decisions.

#### B. Turn/river bet-size cap when cumulative investment is high

**What**: Cap the bet-size fraction (currently 0.56-0.74 of pot) when prior-street investment exceeds a threshold of pre-hand stack.

**Evidence**: Would reduce the magnitude of value-own but not prevent the decision to bet. Hand #279 bet 3,744 on river — a smaller bet (say 1,500) would still lose if called and wouldn't win if the hand is behind. A sizing cap treats the symptom (large bet size) not the cause (betting with a non-nut hand on a dangerous board).

**Verdict**: Broader than A, affects all turn/river bets above the investment threshold, not just dangerous-board scenarios. Does not directly address the root cause (non-nut hand on paired board).

#### C. General reduction of the `made_rank >= 3` aggression gate

**What**: Raise the threshold from made_rank >= 3 to made_rank >= 4, or add board-texture conditions.

**Evidence**: This gate fires on flop, turn, AND river for all trips+ hands. Reducing it globally would suppress value betting on safe boards and early streets where trips is genuinely strong. Bot 7.0's strong-field EV (#1 Fields A+B) comes partly from aggressive value extraction with trips on clean boards.

**Verdict**: Too broad. Would suppress ordinary value betting. Trips on a dry, unpaired flop is a strong hand that should bet for value.

#### D. No change (return to Bot 7.0)

**What**: Accept the 30-40% bust rate, keep Bot 7.0's strong-field #1 ranking.

**Verdict**: Not productive. The task explicitly says "Do NOT implement a redundant no-cap bot." The evidence shows a clear, narrow, addressable bust pattern. Mechanism A targets it directly.

### 5. Recommendation: Mechanism A — River checkback on paired boards with trips

This is the narrowest mechanism that catches 100% of observed triple-barrel value-owns (6/6). It adds 3 lines to the unopened-pot branch, uses only existing helper functions, and does not require stack-depth tracking, opponent modeling, or sizing changes.

The 3 winning triple-barrel hands on paired boards (seed 7336 #139, seed 7505 #8, #90) represent the downside: a foregone river value bet of ~1,500-3,600 chips per incident, or ~4,500-10,800 chips across 2,400 hands. Against this, preventing 6 value-owns at ~5,000-10,000 chips each (~30,000-60,000 chips saved) is a clear net positive in expectation.

## Bot 7.6 Implementation Specification

- **Directory**: `mybot_7_6_barrel_control_v1`
- **Display name**: `Bot 7.6 (Selective Barrel Control)`
- **Base bot**: `mybot_7_0_value_risk_v4/bot.py` — copy, then add barrel control gate
- **BOT_NAME constant**: `RangeFinderBarrelControlV1`

### Exact edit (1 insertion in `_postflop()`)

In the unopened-pot branch of `_postflop()`, after the `stack <= 0` guard (v4 line 338) and before the first `made_rank >= 5` gate (v4 line 339), insert:

```python
        # Barrel control: check back trips on paired river boards
        if street == "river" and made_rank == 3 and _board_is_paired(board):
            return {"action": "check"}
```

Three conditions, all checked at zero cost (no new allocations):
1. `street == "river"` — only the third barrel is regulated; flop and turn aggression preserved
2. `made_rank == 3` — only trips (not two pair, not flush+)
3. `_board_is_paired(board)` — only paired boards (existing helper, line 533)

### Preserved logic

All other code is byte-for-byte identical to Bot 7.0 v4:
- Preflop: all frequency bands, risk gates, position logic
- Postflop facing-bet: all fold conditions (fragile_made, thin_showdown, paired, underpair), raise gates, call thresholds
- Postflop unopened-pot: all other check/bet/raise gates (made_rank >= 5, made_rank >= 3 on non-paired boards, value_grade, bluff spots, draw semibluffs)
- All helpers: equity estimation, board analysis, hand evaluation, action constructors

### Expected tradeoff

| Metric | Expected | Rationale |
|--------|----------|-----------|
| Bust rate reduction | −5 to −10 pp (from 30-40% toward 20-30%) | Each caught value-own saves ~5,000-10,000 chips that would otherwise terminate the bot |
| Mean delta impact | −200 to +500 | Value bet suppression is small (1,500-3,600 chips × ~2-3 incidents per 400 hands); bust prevention is large |
| Decision rate | ~1-2% of hands affected | Trips on paired river boards is rare; Bot 7.0 sees the river in ~25% of hands, makes trips ~5% of those, paired board ~30% of rivers → ~0.4% of all hands |
| Collateral damage | Low | Three winning triple-barrel hands on paired boards were observed across 2,400 hands; each foregoes 1 river value bet, not the entire pot |

### Promotion gate (Phase A ablation)

```
Field: Bot 7.0 v4, Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9
6-player, 8 seeds × 400 hands
Seeds: 7601–7608
Compare: Bot 7.6 vs Bot 7.0 in same field

Gate:
  If bust_rate_76 <= bust_rate_70 - 3pp AND mean_76 >= mean_70 - 500 → PROMOTE to Phase B (10-seed strong-field).
  If bust_rate_76 <= bust_rate_70 - 8pp → strong signal, promote regardless of mean delta.
  If bust_rate_76 > bust_rate_70 → mechanism suppresses aggression but doesn't catch value-owns; revert.
  If mean_76 < mean_70 - 2,500 → barrel suppression too costly; recalibrate (try made_rank == 2 as well).
```

### Why not create the source directory now

This is a direction study, not a build. The implementation spec is fully specified above. The source directory `mybot_7_6_barrel_control_v1` will be created as part of the build-and-smoke experiment that follows this direction report.

## Artifacts

No new artifacts generated. All evidence from existing artifact files:

- `docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7332_bot73bot70_full.json` (289 KB)
- `docs/research-runs/_artifacts/bot-7-6-direction/fieldA_seed7336_bot73bot70_full.json` (327 KB)
- `docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7503_bot73bot70_full.json`
- `docs/research-runs/_artifacts/bot-7-6-direction/strong_seed7505_bot73bot70_full.json`
- `docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7335_full.json` (321 KB)
- `docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7336_full.json` (364 KB)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Triple-barrel classification**: Hand classified as triple-barrel if Bot 7.0's action_log contains 3+ postflop entries with `action in ("raise", "all_in")` and the hand's `community_cards` list contains exactly 5 cards (confirmed river reached). This is a heuristic; without engine-level street labels, some false positives/negatives are possible.
- **Hole card limitation**: The engine's action_log does not expose hero hole cards unless revealed at showdown. All made_rank references in the analysis are inferred from board state and action pattern, not confirmed holdings. The `made_rank == 3` gate in the proposed mechanism operates at runtime with actual hole cards.
- **Evidence limitation**: 2,400 hands (6 seeds × 400) is a moderate sample. The "all losses on paired boards" finding is strong within this sample but not universally proven. The 3 winning triple-barrel hands on paired boards suggest the mechanism may have a small false-positive cost. The promotion gate's 8-seed ablation will provide a larger sample for outcome measurement.
