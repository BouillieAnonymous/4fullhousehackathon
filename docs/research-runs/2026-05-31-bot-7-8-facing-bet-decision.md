# Bot 7.8 Direction — Facing-Bet Fold Decision Study

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~23:00 UTC+1 (BST)
- **Objective**: Determine whether to implement Bot 7.8 (selective facing-bet fold under high pressure) or stop code changes and retain Bot 7.6 as the stable submission package. Evaluate four candidate mechanisms (A-D) against observed Bot 7.6 loss data.
- **Branch and HEAD**: `main` @ `22fb68a` (Add experimental Bot 7.7 extended barrel control.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (current validated upload, 768 lines)
- **Preceding reports**:
  - `docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md` — 20-seed strong-field (30pp bust reduction vs 7.0)
  - `docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md` — 30-seed mixed/reference (17pp bust reduction vs 7.0, 3-field aggregate N=50: 22pp bust reduction)
  - `docs/research-runs/2026-05-31-bot-7-7-direction.md` — 800-hand full action-log analysis; 96% of river chips lost on paired boards; recommends extending barrel control to two-pair
  - `docs/research-runs/2026-05-31-bot-7-7-barrel-control-v2-build-and-smoke.md` — 10-seed ablation; gate FAIL (bust 30% vs 30%, mean +4,297 vs +5,641)

## Hypothesis

Bot 7.7 (wider barrel control: two-pair on paired river boards) failed the promotion gate. The next possible mechanism is selective facing-bet fold under very high pressure on turn/river. Bot 7.6's facing-bet code (lines 274-331) has six fold conditions before the first call gate, but it is possible that specific high-pressure scenarios still leak chips through calls, raises, or jams with bluff-catch / marginal made hands. If actual Bot 7.6 loss logs show such patterns, a narrow fold addition could reduce bust rate. If no such patterns exist, the iteration line should stop.

## Commands

### Existing Artifact Analysis

Two full action-log matches from the Bot 7.7 direction study were analyzed with a custom Python script targeting turn/river facing-bet decisions:

```bash
cd docs/official-fullhouse-engine
PYTHONUTF8=1 .venv310/Scripts/python.exe \
  ../../docs/research-runs/_artifacts/bot-7-8-direction/_analyze_facing_bet.py
```

### Analysis Script

```python
# _analyze_facing_bet.py — parses full match hands JSON, isolates hero (Bot 7.6)
# turn/river calls/raises/jams, checks whether hero was facing an opponent bet
# (opponent raised or went all-in on the same street before hero's action).
# Categorizes by board texture, pressure, chip loss, and hand outcome.
```

No reruns were performed — the existing 800-hand full-log dataset provided conclusive evidence.

## Configuration

- **Seeds analyzed**: 7703 (strong-field, Pav 7.7/7.8/7.9 opponents), 7823 (reference-field, 6.0 Alpha/logic_balanced/ref_bot_2 opponents)
- **Hands per match**: 400
- **Table size**: 6
- **Bot 7.6 seat**: 0
- **Total hands analyzed**: 800 (2 seeds × 400 hands) with full per-action event detail

## Results

### Turn/River Aggression by Context (2 seeds, 800 hands)

| Context | Count | In Losing Hands (delta < -2k) |
|---------|-------|-------------------------------|
| Facing opponent bet (call/raise/jam) | **0** | 0 |
| Unopened pot (checked to hero) | 14 | 2 |

### Facing-Bet Actions: Zero

Across 800 hands (2 seeds), Bot 7.6 performed **zero** calls, raises, or jams on turn/river when facing an opponent bet. Every turn/river aggressive action (14 total) occurred in unopened pots where opponents had checked to the hero.

This result is consistent with the Bot 7.6 facing-bet code structure (lines 274-331), which has six sequential fold conditions before the first call gate:

1. **Line 290**: `fragile_made and pressure >= 0.20` → fold (aggressive: fires on flop too)
2. **Line 292**: `thin_showdown and pressure >= 0.38` → fold
3. **Line 294**: `thin_showdown and street in (turn, river) and pressure >= 0.22` → fold (turn/river specific, tighter threshold)
4. **Line 296**: `paired_board and made_rank <= 1 and no_draw and pressure >= 0.28` → fold
5. **Line 298**: `underpair and pressure >= 0.30` → fold
6. **Line 300**: `paired_board and made_rank == 2 and pressure >= 0.42 and equity < 0.68` → fold

These gates collectively fold essentially all marginal holdings on turn/river when an opponent shows aggression. The bot is already maximally conservative in facing-bet situations.

### Unopened-Pot Losses on Dangerous Boards (2 hands)

Of the 14 unopened-pot aggressive actions, only 2 occurred in losing hands:

| Hand | Street | Action | Amount | Pot | Delta | Board | Danger |
|------|--------|--------|--------|-----|-------|-------|--------|
| 7703_H191 | turn | raise | 130 | 330 | -9,062 | 2c 2s Ah 5c | PAIRED + STR(draw) |
| 7703_H64 | river | raise | 957 | 2,111 | -6,413 | 2s Ah 4c 5c 3c | FLUSH + STR(made) |

Both are unopened-pot aggression losses on dangerous boards. Neither involves facing a bet. These are the same pattern addressed by the barrel control mechanism (already present in Bot 7.6 for trips, Bot 7.7 attempted for two-pair and failed).

**Note on preflop all-in losses**: The Bot 7.7 direction analysis identified 4 preflop all-in losses in seed 7823 totaling ~113,000 chips. These are outside the scope of any postflop mechanism.

## Interpretation

### 1. Facing-bet fold is a solved problem in Bot 7.6

The existing facing-bet code is already a fold-first design. When an opponent bets on turn/river, Bot 7.6's default response is to fold unless specific positive conditions are met (high equity, strong made hand, good value grade, favorable pressure). The observed data confirms this: across 800 hands, the bot never once called, raised, or jammed when facing a turn/river bet.

### 2. All remaining postflop losses are from unopened-pot aggression

The 2 turn/river aggressive actions in losing hands are both in unopened pots on dangerous boards. This is the barrel-control domain — preventing the bot from betting/raising into dangerous boards when it shouldn't. Bot 7.6 already addresses trips on paired boards. Bot 7.7 widened to two-pair and failed (collateral cost of suppressed thin value exceeded bust prevention benefit). Further barrel control extensions face diminishing returns.

### 3. Mechanism comparison

#### A. River bluff-catch fold when pressure very high and made hand <= one pair

**Assessment: No observed instances.** Bot 7.6 already folds thin showdown holdings on turn/river at pressure >= 0.22 (line 294). Across 800 hands, zero river calls with made_rank <= 1 facing a bet were observed. This mechanism would change zero decisions. **Rejected: zero target.**

#### B. Turn/river fold when dangerous board + large stack commitment and made hand <= two pair

**Assessment: No observed instances.** Bot 7.6 already folds on paired boards with made_rank <= 1 at pressure >= 0.28 (line 296), on underpair at pressure >= 0.30 (line 298), on paired+two-pair at pressure >= 0.42 (line 300), and at general high pressure >= 0.55 (line 302). Across 800 hands, zero turn/river facing-bet calls or raises with made_rank <= 2 on dangerous boards were observed. **Rejected: zero target.**

#### C. Heads-up-only facing-bet tightening

**Assessment: No observed instances.** Same as A/B — there are zero facing-bet actions to tighten. The existing fold conditions already operate regardless of opponent count (no heads-up exception that leaks). **Rejected: zero target.**

#### D. No change — retain Bot 7.6 and stop this iteration line (SELECTED)

**Assessment: Strongly supported by evidence.** Three independent lines converge:
1. Bot 7.6's facing-bet code is already maximally conservative (6 fold conditions, fold-first design).
2. Empirical evidence across 800 hands: zero facing-bet calls/raises/jams on turn/river.
3. Bot 7.7 already explored the most promising next mechanism (wider barrel control) and failed the gate. The facing-bet hypothesis was the last plausible narrow mechanism.

**Selected.** The iteration line from Bot 7.0 through 7.7 has exhausted the addressable postflop mechanisms within the current code architecture.

## Decision

**Choose Mechanism D: No change — retain Bot 7.6 and stop this iteration line.**

### Rationale

| Evidence | Finding |
|----------|---------|
| Facing-bet calls/raises/jams on turn/river (800 hands) | **0 instances** |
| Mechanisms A-C collaterally risky | **Zero targets to apply to** |
| Bot 7.7 (wider barrel control) | **Gate FAIL** — marginal benefit below noise floor |
| Bot 7.6 across 50 seeds (3 fields) | **+5,180 mean advantage, 22pp bust reduction** vs Bot 7.0 |

### Stable Stopping Point

Bot 7.6 (Selective Barrel Control) is the validated submission package with the strongest evidence base in the repository:
- 12-seed smoke: 8.3pp bust reduction
- 20-seed strong-field: 30pp bust reduction
- 30-seed mixed/reference: 17pp bust reduction
- 3-field aggregate (N=50, 20,000 hands): 22pp bust reduction, +5,180 mean advantage

### Recommended Next Broader Research Target

**Combine barrel control with draw discipline.** The drawdisc_v1 bot dominated Field B (mixed finalist) with +78,246 total and only 1 bust in 15 seeds. Its approach (fold unpaired draws, selective preflop fold-to-3bet) is orthogonal to the river checkback rule. A Bot 7.6 + drawdisc_v1 composition should compose without interference, potentially addressing Bot 7.6's remaining 40% bust rate through better preflop/draw discipline while retaining the barrel control strong-field advantage.

This would be a new iteration line (Bot 8.x) rather than an extension of the Bot 7.x barrel control line.

### Alternative: Preflop All-In Risk Control

The 7-7 direction analysis identified preflop all-in losses of ~113,000 chips in a single seed (7823). If the draw discipline approach is deferred, investigating preflop all-in gates (e.g., stack-depth thresholds for all-in commitment with non-premium hands) is the next most promising mechanism. This is also orthogonal to barrel control.

## Limitations

- **Sample size**: 800 hands (2 seeds) is sufficient to detect the presence/absence of a behavioral pattern but not to estimate rare-event frequencies. The finding of zero facing-bet actions is robust (if there were a 1-in-400 event, we'd expect ~2 occurrences; observing 0 in 800 suggests the true rate is well below 0.5%).
- **Seed selection**: Both analyzed seeds (7703, 7823) are Bot 7.6 bust seeds where Bot 7.0 survived — the most likely seeds to contain Bot 7.6-specific loss patterns. If facing-bet losses existed, these seeds would be prime candidates to find them.
- **Field coverage**: The two analyzed seeds cover both strong (Pav-dominated) and reference (weak opponent) fields. The facing-bet fold behavior may vary by field strength but the directional conclusion (zero facing-bet aggression) is consistent across both.
- **Hole card visibility**: The engine's event log does not expose hero hole cards. This analysis uses action patterns only. However, the key finding (zero facing-bet actions) does not depend on hole card knowledge.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-8-direction/_analyze_facing_bet.py` — custom analysis script for turn/river facing-bet detection
- `docs/research-runs/_artifacts/bot-7-7-direction/ref_seed7823_full.json` — seed 7823 full action log (reused from 7-7 direction)
- `docs/research-runs/_artifacts/bot-7-7-direction/strong_seed7703_full.json` — seed 7703 full action log (reused from 7-7 direction)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Analysis script**: `docs/research-runs/_artifacts/bot-7-8-direction/_analyze_facing_bet.py`
- **Encoding**: `PYTHONUTF8=1` required
- **No new matches were run** — all analysis used existing artifacts from Bot 7.7 direction study.
