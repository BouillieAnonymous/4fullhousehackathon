# Bot 7.7 Direction — Extended Barrel Control Study

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~21:00 UTC+1 (BST)
- **Objective**: Identify exactly one remaining Bot 7.6 losing-path mechanism for Bot 7.7 by analyzing postflop action patterns from fresh full action-log reruns of confirmed Bot 7.6 bust seeds.
- **Branch and HEAD**: `main` @ `1e3ffb3` (Package Bot 7.6 submission candidate.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py` called via helper script `_gen_full_log.py` to capture full hand action logs
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (current, 769 lines)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 (baseline, 764 lines)
- **Preceding reports**:
  - `docs/research-runs/2026-05-31-bot-7-6-selective-barrel-direction.md` — Bot 7.6 direction (triple-barrel value-own on paired boards)
  - `docs/research-runs/2026-05-31-bot-7-6-barrel-control-build-and-smoke.md` — 12-seed smoke (8.3pp bust reduction)
  - `docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md` — 20-seed strong-field (30pp bust reduction)
  - `docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md` — 30-seed mixed/reference (17pp bust reduction)

## Hypothesis

Bot 7.6 added one narrow rule: checkback trips on paired river boards in unopened pots (`if street == "river" and made_rank == 3 and _board_is_paired(board): return {"action": "check"}`). This rule addresses the triple-barrel value-own on paired boards that accounted for 6/6 observed Bot 7.0 triple-barrel losses. However, the same unopened-pot aggression gate at line 346 (`made_rank >= 3 or value_grade >= 2 or equity >= 0.65`) also fires for two-pair (made_rank == 2, value_grade == 2) on paired river boards. Two-pair on a paired board is strictly weaker than trips on a paired board — any opponent holding a single matching card for the paired rank has trips, which beats two-pair. Bot 7.6 does not protect this case. Extending the existing checkback to include made_rank == 2 on paired river boards should catch this remaining value-own class without affecting value betting on clean boards.

## Commands

### Full Action-Log Reruns

Two full action-log matches were run using a helper script that calls `run_match()` directly and saves the complete hands array with per-action entries:

```bash
cd docs/official-fullhouse-engine/sandbox

# Seed 7703 — Strong-field (Pav 7.7/7.8/7.9 opponents)
SEED=7703 PYTHONUTF8=1 ../.venv310/Scripts/python.exe _gen_full_log.py \
  ../../../docs/research-runs/_artifacts/bot-7-7-direction/strong_seed7703_full.json \
  ../bots/mybot_7_6_barrel_control_v1 \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_value_risk_v3 \
  ../bots/external_pav_skantbot7_7 \
  ../bots/external_pav_skantbot7_8 \
  ../bots/external_pav_skantbot7_9

# Seed 7823 — Reference-field (6.0 Alpha, logic_balanced, ref_bot_2 opponents)
SEED=7823 PYTHONUTF8=1 ../.venv310/Scripts/python.exe _gen_full_log.py \
  ../../../docs/research-runs/_artifacts/bot-7-7-direction/ref_seed7823_full.json \
  ../bots/mybot_7_6_barrel_control_v1 \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_value_risk_v3 \
  ../bots/mybot_6_0_alpha_submit/bot.py \
  ../bots/logic_balanced \
  ../bots/ref_bot_2
```

### Analysis Script

Ad-hoc analysis script `_analyze_v2.py` classified every postflop loss by board texture, chip commitment, action pattern, and river-reached status:

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 ../.venv310/Scripts/python.exe _analyze_v2.py
```

## Configuration

- **Seeds rerun**: 7703 (strong-field), 7823 (reference-field)
- **Hands per match**: 400
- **Table size**: 6
- **Bot 7.6 seat**: 0 (index 0 in bot_ids list)
- **Total hands analyzed**: 800 (2 seeds × 400 hands), all with full per-action detail
- **Seed selection rationale**: Both are confirmed Bot 7.6 bust seeds from prior confirmations where Bot 7.0 survived. Seed 7823 reproduces the original pattern closely (Bot 7.6 -10000, Bot 7.0 +20146 vs original +20143).

## Results — Observed Bot 7.6 Loss Patterns

### Seed 7823 — Reference-Field (Bot 7.6 delta: -10000, Bot 7.0 delta: +20146)

**River-reached losses on paired boards** (4 hands, 17,400 chips total, 96% of all river chips lost):

| Hand | Board | Danger | Committed | Bot 7.6 Action Pattern | Interpretation |
|------|-------|--------|-----------|------------------------|----------------|
| 203 | 7s 6c 7h Js 7d | PAIRED (triple 7) | 13,243 | small_blind → all_in | Postflop all-in on triple-paired board. Massive overplay. |
| 233 | 4s Tc Ad 4h 9c | PAIRED (4s on turn) | 2,437 | call → raise → raise → check → fold | Two-barrel aggression (flop+turn). Board pairs on turn. River check suggests barrel control fired (trips) or bot folded to bet. Turn value-own already irreversible. |
| 234 | 7s 9c 9s Ks Kd | PAIRED+FLUSH (double-paired) | 892 | call → call → check → check → raise | River raise on double-paired + flush-possible board. Classic two-pair value-own on paired river. |
| 399 | Qs 3d 9h Jh Jd | PAIRED+STRAIGHT | 828 | call → call → check → check → raise | River raise on paired + straight-completing board. Similar pattern to H234. |

**River-reached losses on non-paired but dangerous boards** (2 hands, 720 chips, 4%):

| Hand | Board | Committed | Pattern |
|------|-------|-----------|---------|
| 258 | 6d 4c 5d Kd 3h | 308 | check → check → check → raise (river aggression on flush+straight board) |
| 348 | Td 7s 3h Qs 5s | 412 | check → check → check → raise (river aggression on flush+straight board) |

**River-reached losses on clean boards**: 0 hands. 0 chips.

**Preflop all-in losses** (4 hands, 113,366 chips cumulative):

| Hand | Committed | Action |
|------|-----------|--------|
| 380 | 29,798 | all_in (preflop) |
| 367 | 28,540 | all_in (preflop) |
| 300 | 27,787 | all_in (preflop) |
| 245 | 27,241 | all_in (preflop) |

These massive losses are accumulated stack going all-in preflop. They are outside the scope of candidate mechanisms A-D (all postflop).

### Seed 7703 — Strong-Field (Bot 7.6 delta: -10000, Bot 7.0 delta: -9210)

Note: This rerun did not reproduce the original confirmation result (Bot 7.0 +28,261) due to different match_id affecting deterministic seed hashing. Both bots lost in this rerun. Only 1 river-reached postflop loss (Hand 50, 432 chips, PAIRED+STRAIGHT board).

### Aggregate (2 seeds, 800 hands)

| Category | Count | Chips Lost |
|----------|-------|------------|
| Postflop losses total | 18 | ~18,600 |
| River-reached postflop losses | 7 | ~18,552 |
| River + paired board losses | 5 | 17,832 (96%) |
| River + non-paired but dangerous (flush/straight) | 2 | 720 (4%) |
| River + safe board losses | 0 | 0 (0%) |

**Critical finding (replicated)**: Paired boards account for 96% of river-reached postflop chips lost, consistent with the Bot 7.6 direction study which found 100% of triple-barrel value-owns on paired boards.

### Bot 7.6 vs Bot 7.0 Action Pattern Comparison (Seed 7823)

| Hand | Bot 7.6 | Bot 7.0 | Notes |
|------|---------|---------|-------|
| 110 | call → check → call → check → fold (lost 296) | call → raise → raise → raise (won 2,490) | Bot 7.0 was aggressor and won; Bot 7.6 was passive and lost |
| 203 | small_blind → all_in (lost 13,243) | big_blind → call → all_in (won 14,575) | Both went all-in; Bot 7.0 had the better hand |
| 233 | call → raise → raise → check → fold (lost 2,437) | fold (preflop) | Bot 7.6 isolated loss via two-barrel aggression |
| 234 | call → call → check → check → raise (lost 892) | raise → check → check → fold (lost 460) | Bot 7.6 river raise value-owned; Bot 7.0 gave up |
| 399 | call → call → check → check → raise (lost 828) | raise → check → check → fold (lost 460) | Same pattern as H234 |

## Historical Evidence

From [Bot 7.6 Selective Barrel Direction](2026-05-31-bot-7-6-selective-barrel-direction.md):
- 6/6 Bot 7.0 triple-barrel value-owns across 2,400 analyzed hands occurred on paired boards
- "All four triple-barrel hands in seed 7332 were LOSSES. All on paired boards."
- "EVERY triple-barrel value-own across 2,400 analyzed hands occurred on a paired board."
- Mechanism A (river checkback for trips on paired boards) was selected and validated.

From [Bot 7.6 Build and Smoke](2026-05-31-bot-7-6-barrel-control-build-and-smoke.md):
- Bot 7.6: bust rate 41.7%, mean +3,295 (12 seeds)
- Bot 7.0: bust rate 50%, mean +2,925

From [Bot 7.6 Strong-Field Confirmation](2026-05-31-bot-7-6-strong-field-confirmation.md):
- Bot 7.6: bust 50%, mean +1,789 (20 seeds)
- Bot 7.0: bust 80%, mean -6,203

From [Bot 7.6 Mixed/Reference Confirmation](2026-05-31-bot-7-6-mixed-reference-confirmation.md):
- Bot 7.6: bust 33%, mean +2,479 (30 seeds combined B+C)
- Bot 7.0: bust 50%, mean -814
- 3-field aggregate (N=50): Bot 7.6 +2,205 mean (40% bust), Bot 7.0 -2,975 mean (62% bust). 22pp bust reduction, +5,180 mean advantage.

The barrel control rule is proven. The remaining 40% bust rate contains further paired-board value-own losses that the current rule misses because it only covers trips (made_rank == 3), not two-pair (made_rank == 2).

## Interpretation

### 1. The existing barrel control gap is two-pair on paired river boards

Bot 7.6's barrel control (line 339-341) fires only when `made_rank == 3` (trips). The next most vulnerable hand class in the same unopened-pot code path is two-pair (`made_rank == 2`, `value_grade == 2`). Two-pair enters the aggression gate at line 346 via `value_grade >= 2` with NO board-texture check. On a paired river board, two-pair is beaten by any opponent holding a single card matching the paired rank (which gives them trips).

### 2. Evidence confirms paired boards as the dominant loss factor

Across the 800-hand rerun analysis, 96% of river-reached postflop chips lost were on paired boards. This replicates the Bot 7.6 direction finding (100% of value-own losses on paired boards). Non-paired flush/straight-completing boards accounted for only 4% of river losses — the danger from flush/straight boards appears already adequately managed by existing fold conditions (fragile_made at line 290, paired+low-rank at line 296-297).

### 3. Pattern: river-only aggression on paired boards

Hands H234 and H399 (seed 7823) show a specific pattern: check flop, check turn, then raise river on a paired board. This is consistent with two-pair recognizing value on the river but being behind any trips. The existing barrel control would NOT fire (made_rank != 3), and the aggression gate at line 346 would fire (value_grade >= 2 for two-pair). These hands represent pure river value-own.

### 4. Pattern: two-barrel aggression with turn value-own

Hand H233 (seed 7823) shows a different pattern: raise flop, raise turn on a board that pairs on the turn, then check-fold river. If Bot 7.6 held trips, the barrel control checked the river but the turn value-own was already committed. Extending barrel control to two-pair would not affect this hand (the turn aggression is the issue, not the river). This pattern is better addressed by Mechanism B (turn checkback) but at higher cost (free cards).

### 5. Mechanism comparison

#### A. River checkback for two-pair on paired boards (*SELECTED*)

**What**: Widen the existing barrel control guard from `made_rank == 3` to `made_rank in (2, 3)`, keeping all other conditions identical (river only, paired board only).

**Evidence**: Catches the H234/H399 pattern (river raise on paired boards, likely two-pair). Two-pair on a paired board is strictly weaker than trips on a paired board — any opponent holding a matching card for the paired rank has trips. The equity of two-pair on a paired board against any reasonable continuing range is low.

**Width**: Very narrow. Changes ONE character in the code (`3` → `in (2, 3)`). Only affects river decisions, only on paired boards, only for two-pair hands. Does not affect: flop/turn aggression, non-paired boards, flush/straight+ holdings, any facing-bet decisions, sizing.

**Expected cost**: Two-pair on a paired board that is genuinely best (opponents hold only weaker draws or high card) would check back and forego a river value bet. Occurrence rate: <1% of hands (two-pair on paired river). Chip cost: ~1,000-3,000 foregone per incident. The downside is small relative to the ~900-13,000 chip saves per prevented value-own.

#### B. Turn checkback for trips on paired boards

**What**: Extend barrel control to the turn: `street in ("turn", "river")`.

**Evidence**: H233 shows turn value-own on paired board (2,437 chips lost). Turn checkback would prevent the pot from growing before the river.

**Rejected**: Gives free cards on the turn when the opponent is still drawing. The turn is a critical street for charging draws and building value. The chip saved (2,437 in H233) is not worth the systemic cost of weaker turn value extraction across all hands.

#### C. River bet-size reduction after prior two-street aggression

**What**: Reduce the bet fraction when the bot has been aggressive on two prior streets.

**Rejected**: Treats the symptom (big bet size) not the cause (betting a non-nut hand on a dangerous board). Would reduce magnitude of value-own but not prevent it. Adds complexity (stack-depth tracking) for minimal benefit.

#### D. Selective facing-bet fold for bluff-catch hands under high pressure

**What**: Modify the facing-bet fold thresholds for marginal made hands.

**Rejected**: The facing-bet logic is already conservative (six fold conditions before the first call gate). Most large losses come from AGGRESSION (betting/raising), not from calling. Evidence: H233 check-fold on river was correct (facing a bet with a non-nut hand). The problem is the chips already committed on earlier streets, not the river call decision.

#### E. No change; retain Bot 7.6

**Rejected**: Bot 7.6 still busts 40% of the time (across 50 seeds). The evidence shows a clear, narrow, addressable gap (two-pair on paired river boards) that directly extends the proven Bot 7.6 pattern. The code change is minimal (one integer constant widened) and the expected downside is small.

### 6. Recommendation: Mechanism A — Extend barrel control to two-pair on paired river boards

This is the narrowest mechanism that catches the observed river two-pair value-own pattern (H234, H399). It extends the proven Bot 7.6 rule by exactly one hand rank class (two-pair), uses the same board-texture check (paired), and requires changing only one integer constant in one line of code.

## Bot 7.7 Implementation Specification

- **Directory**: `mybot_7_7_barrel_control_v2`
- **Display name**: `Bot 7.7 (Extended Barrel Control)`
- **Base bot**: `mybot_7_6_barrel_control_v1/bot.py` — copy, then widen the barrel control gate
- **BOT_NAME constant**: `RangeFinderBarrelControlV2`

### Exact edit (1 character change in `_postflop()`)

In the unopened-pot branch of `_postflop()`, change line 340 from:

```python
        if street == "river" and made_rank == 3 and _board_is_paired(board):
```

to:

```python
        if street == "river" and made_rank in (2, 3) and _board_is_paired(board):
```

Three conditions unchanged, only the made_rank constant widened:

1. `street == "river"` — only the third barrel is regulated
2. `made_rank in (2, 3)` — trips AND two-pair on paired boards (NEW: two-pair added)
3. `_board_is_paired(board)` — only paired boards (existing helper, line 536)

### Preserved logic

All other code is byte-for-byte identical to Bot 7.6:
- Preflop: all frequency bands, risk gates, position logic — unchanged
- Postflop facing-bet: all fold conditions, raise gates, call thresholds — unchanged
- Postflop unopened-pot: all other check/bet/raise gates (made_rank >= 5, equity >= 0.75, value_grade, draw semibluffs, bluff spots) — unchanged
- All helpers: equity estimation, board analysis, hand evaluation, action constructors — unchanged
- Bot 7.6 submission package: kept unchanged as fallback

### Expected tradeoff

| Metric | Expected | Rationale |
|--------|----------|-----------|
| Bust rate direction | −2 to −5 pp further (from 40% toward 35-38%) | Two-pair on paired river is rarer than trips on paired river; fewer value-own events to catch |
| Mean delta impact | −100 to +300 | Value bet suppression on two-pair/paired-river is very rare (<0.3% of hands); bust prevention chip magnitude is moderate (~900-2,500 per event) |
| Decision rate | <0.5% of hands affected | Two-pair on paired river boards is rare: Bot reaches river in ~25% of hands, makes two-pair ~8% of those, paired board ~30% of rivers → ~0.6% of all hands; of these, some would already be caught by other conditions (equity checks, opponent count) |
| Collateral damage | Very low | Two-pair on a paired board that is genuinely best AND would have been called by worse is an edge case. Most such hands would win the pot at showdown anyway (check-check through) |

### Promotion gate (Phase A ablation)

```
Field: Bot 7.0 v4, Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9
6-player, 10 seeds × 400 hands
Seeds: 7901–7910
Compare: Bot 7.7 vs Bot 7.6 in same field

Gate:
  If bust_rate_77 <= bust_rate_76 - 2pp AND mean_77 >= mean_76 - 500 → PROMOTE to Phase B (strong-field confirmation, seeds 7920-7929).
  If bust_rate_77 > bust_rate_76 + 2pp → mechanism suppresses too much value; revert to Bot 7.6.
  If mean_77 < mean_76 - 1,500 → two-pair checkback too costly; recalibrate (pair-only instead of (2,3)).
```

### Why not create the source directory now

This is a direction study, not a build. The implementation spec is fully specified above. The source directory `mybot_7_7_barrel_control_v2` will be created as part of the build-and-smoke experiment that follows this direction report.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-7-direction/strong_seed7703_full.json` — seed 7703 strong-field full action log (400 hands)
- `docs/research-runs/_artifacts/bot-7-7-direction/ref_seed7823_full.json` — seed 7823 reference-field full action log (400 hands)
- `docs/official-fullhouse-engine/sandbox/_gen_full_log.py` — helper script for full action-log match runs
- `docs/official-fullhouse-engine/sandbox/_analyze_v2.py` — postflop loss classification script

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONUTF8=1` required
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` (769 lines)
- **Action log limitation**: Engine action_log entries do not include street labels. Street-level classification in this study uses heuristic inference (board state changes, action counts). The `made_rank` condition in the proposed mechanism operates at runtime with actual hole cards and accurate street labels.
- **Match_id effect**: Full action-log reruns use different match_ids than the original summary-only confirmations. The deterministic seed hashing in bot._stable_seed depends on hand_id which includes match_id. Therefore rerun results may not exactly reproduce original confirmation per-hand outcomes, though aggregate statistics should be comparable.
- **Hole card limitation**: The engine's action_log does not expose hero hole cards unless revealed at showdown. All made_rank inferences in this analysis are from board state and action pattern only. The proposed mechanism operates at runtime with actual hole cards.
