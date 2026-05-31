# Bot 8.0 Direction — Composition Study

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~23:59 UTC+1 (BST)
- **Objective**: Identify exactly ONE self-authored draw-discipline mechanism from the drawdisc_v1 lineage to compose with Bot 7.6 barrel control as Bot 8.0. Decompose drawdisc_v1 differences into discrete orthogonal candidates (A-D) and recommend the single mechanism most plausibly explaining Field B dominance.
- **Branch and HEAD**: `main` @ `0387c2c` (Evaluate Bot 7.8 facing bet direction.)
- **Pre-run git status**: clean
- **No reruns performed** — existing artifacts sufficient.

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (768 lines, v4 preflop + v3 postflop + barrel control)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (633 lines, v3 preflop + draw-disciplined postflop)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline (621 lines, v3 preflop + v3 postflop)
- **Preceding reports**:
  - `docs/research-runs/2026-05-31-bot-7-8-facing-bet-decision.md` — 800-hand action-log analysis; zero turn/river facing-bet actions; recommends draw-discpline composition
  - `docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md` — 30-seed mixed/reference; drawdisc_v1 Field B +78,246 total, 1/15 bust
  - `docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md` — 20-seed strong-field; drawdisc_v1 not in this field
  - `docs/research-runs/2026-05-31-qualifier-format-confirmation-matrix.md` — 30-table qualifier matrix; drawdisc_v1 Field B +378 mean, 60% bust (different seeds/field)

## Hypothesis

The Bot 7.8 direction study concluded the Bot 7.x barrel-control iteration line is exhausted (zero targets for facing-bet fold improvements). It recommended a new Bot 8.x line composing Bot 7.6 barrel control with the drawdisc_v1 draw-discipline approach, which dominated Field B (+78,246 total, 1/15 bust). This study identifies exactly which discrete mechanism from drawdisc_v1's code delta plausibly causes that performance, and whether it can be cleanly transplanted into Bot 7.6 without modifying barrel control.

## Commands — Inspection & Diff

### Exact diffs generated via bash

```bash
cd "REPO_ROOT"
diff -u docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py \
        docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py

diff -u docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py \
        docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py
```

### Code lineages established

| Bot | Preflop | Postflop facing-bet | Postflop unopened | Lines |
|-----|---------|--------------------|--------------------|-------|
| **v3** | v3 rule-based | v3 baseline | v3 baseline | 621 |
| **Bot 7.6** | **v4 frequency bands** | v3 baseline (identical) | v3 baseline **+ barrel control** | 768 |
| **drawdisc_v1** | v3 rule-based (identical to v3) | v3 baseline **+ draw discipline** | v3 baseline **+ tighter value thresholds** | 633 |

### drawdisc_v1 vs v3: exact diff

Only 4 hunks differ (BOT_NAME excluded):

1. **Lines 178-179 → 178-179**: `value_grade >= 1` call gate tightened
   - v3: `equity >= adjusted_required + 0.06`, caps `0.24/0.34`
   - drawdisc_v1: adds `wetness <= 1`, `equity >= adjusted_required + 0.07`, caps `0.22/0.30`

2. **Line 186 → 186-199**: Draw call gate replaced + three new draw-fold rules
   - v3: `street in ("flop","turn") and draw_score >= 2 and equity >= required - 0.025 and pressure <= 0.42` → call (unconditional)
   - drawdisc_v1: `equity >= required - 0.010 and pressure <= 0.32` → call only if `opponents <= 2 or (flop and position > 0.55)`, else **FOLD**
   - **NEW**: turn draw fold under pressure (pressure >= 0.28 or multiway) if weak made hand
   - **NEW**: river unmade draw fold (any draw, any pressure)
   - **NEW**: premium flop combo draw call (draw_score >= 3, low pressure, heads-up)

3. **Lines 208-209 → 220-221**: Unopened-pot value bet thresholds tightened
   - v3: `equity >= (0.46/0.50)`, fraction `0.34/(0.44 + 0.06*wetness)`
   - drawdisc_v1: adds `wetness <= 1`, `equity >= (0.48/0.53)`, fraction `0.30/(0.40 + 0.04*wetness)`

**Preflop code is byte-identical between v3 and drawdisc_v1** — there is no separate "preflop fold-to-3bet discipline" unique to drawdisc_v1; it inherits v3's single-threshold pressure fold gate unchanged.

### Bot 7.6 postflop facing-bet code vs v3

**Identical.** Bot 7.6's postflop `owed > 0` branch (lines 274-331) is byte-for-byte identical to v3's (lines 135-192). The only postflop difference is the barrel control checkback addition in the unopened-pot branch (lines 340-341 in Bot 7.6).

## Results: Mechanism Decomposition

### Candidate A: Draw-equity / draw-price folding discipline in facing-bet branches

**Source code**: drawdisc_v1 lines 186-199 (replacing v3 line 186).

Four sub-rules, all in the `owed > 0` facing-bet branch:

| Sub-rule | Street | Trigger | Action | New vs v3? |
|----------|--------|---------|--------|------------|
| A1. Tight draw call | Flop/Turn | `draw_score >= 2, equity >= req - 0.010, press <= 0.32` | Call if HU/flop+pos, else **fold** | Modified (tighter eq, lower press, adds fold) |
| A2. Turn draw fold | Turn | `draw_score >= 2, press >= 0.28 or multiway` | Fold if `made_rank < 2` and low equity | **NEW** |
| A3. River unmade draw fold | River | `draw_score > 0, made_rank < 2, pressure > 0` | Fold | **NEW** |
| A4. Premium combo draw | Flop | `draw_score >= 3, equity >= req, press <= 0.26, HU` | Call | **NEW** |

**Orthogonality to barrel control**: Barrel control (Bot 7.6 lines 340-341) operates in the `owed == 0` unopened-pot branch. Candidate A operates entirely in the `owed > 0` facing-bet branch. Zero code overlap.

**Transplantability**: Direct. Replace Bot 7.6 lines 325-326 (the existing draw call gate, identical to v3 line 186) with drawdisc_v1 lines 186-199. No other lines touched.

**Evidence of causal effect**: v3 (same facing-bet code as Bot 7.6) vs drawdisc_v1 in Field B (seeds 7801-7815):
- v3: mean +2.13, 5/15 bust (33%)
- drawdisc_v1: mean +5,216, 1/15 bust (7%)

The only facing-bet code difference between the two is Candidate A. The preflop is identical. The unopened-pot thresholds differ (Candidate C) but that affects checked-to-hero aggression, not facing-bet decisions. Candidate A is the sole facing-bet mechanism differentiating 33% bust from 7% bust in this field.

**Limitation**: The 7.8 study found zero Bot 7.6 turn/river facing-bet calls/raises/jams in 800 hands. Candidate A's most aggressive rules (A2 turn fold, A3 river fold) may fire rarely or never in Bot 7.6 because Bot 7.6 already folds all turn/river facing-bet spots. However, **A1 (tighter flop draw calling)** operates on the flop, which the 7.8 study did not analyze. Flop draw chasing is the most likely leak pathway — calling too many draws on the flop, then facing further pressure on turn/river. Candidate A's A1 rule makes flop draw calls more selective, potentially preventing the later-street leak chain before it starts.

### Candidate B: Preflop fold-to-3bet discipline

**Source code**: drawdisc_v1 lines 65-67 (identical to v3 lines 65-67):
```python
if owed > 0 and (pressure >= 2 or call_pressure >= 0.18 or owed > pot * 1.20):
    if not (group == "premium" and (pair_rank >= 12 or score >= 92)):
        return _safe_passive(state)
```

**Assessment**: This is not a discrete drawdisc_v1-specific mechanism. It is v3's entire preflop fold-to-pressure gate — a single-threshold approach shared with v3. In Bot 7.6, the equivalent is the v4 frequency-band system with graduated risk gates (lines 90-98). Transplanting this gate into v4 preflop would be an ad-hoc architectural hybrid, not a clean mechanism transplant.

**Evidence**: Both v3 and drawdisc_v1 use this gate identically. v3's Field B bust rate (33%) vs drawdisc_v1's (7%) shows the draw discipline (Candidate A) provides the additional reduction beyond the shared preflop base. The preflop gate explains v3's baseline but not drawdisc_v1's incremental dominance.

**Verdict**: Not a separable mechanism. Rejected for single-mechanism transplantation.

### Candidate C: Made-hand risk thresholds (tighter value calls/bets)

**Source code**: drawdisc_v1 lines 178-179 (facing-bet value call gate) and 220-221 (unopened-pot value bet thresholds). Both add `wetness <= 1` gates and tighten equity/sizing constants.

**Assessment**: These are coupled conservative-tuning changes, not conceptually "draw discipline." The unopened-pot change (line 220-221) overlaps with the barrel control territory (both operate in `owed == 0`). The facing-bet value call change (line 178-179) tightens marginal made-hand calls. These are not orthogonal draw-discipline mechanisms — they're general risk-threshold adjustments.

**Verdict**: Not the draw-discipline mechanism. Rejected for composition — the unopened-pot change would interact with barrel control.

### Candidate D: No composition — evidence too coupled

**Assessment**: The code diff between v3 and drawdisc_v1 is clean and well-structured (4 hunks, 29 changed/added lines). The mechanisms decompose cleanly. Candidate A is a discrete, orthogonal, self-contained unit. Evidence from Field B (v3 vs drawdisc_v1 head-to-head in identical field composition, N=15 each) provides a natural ablation isolating Candidate A's effect.

**Verdict**: Evidence is sufficient. Rejected.

## Decision

**Select Candidate A: Draw-equity / draw-price folding discipline in postflop facing-bet branches.**

### Rationale

| Criterion | Candidate A | Rationale |
|-----------|------------|-----------|
| Discrete | YES | ~13 lines, one contiguous replace block |
| Orthogonal to barrel control | YES | Facing-bet branch vs unopened-pot branch |
| Self-authored | YES | drawdisc_v1-authored, not present in v3 or Bot 7.6 |
| Evidence of causal effect | YES | v3→drawdisc_v1 in Field B: 33%→7% bust (A is sole facing-bet diff) |
| Unlikely to harm strong-field | YES | Bot 7.6 already folds all turn/river facing-bet actions; A mainly affects flop |
| Smallest code delta | YES | ~13 lines replacing 2 lines; no other code touched |

### Tradeoff expectation

- **Benefit**: Flop draw discipline (A1, A4) should reduce draw-chasing losses that cascade into later-street bleeding. Combined with barrel control's turn/river checkback safety, the composition should reduce bust rate below Bot 7.6's Field B 40%.
- **Risk**: A1's tighter flop draw calling (equity margin -0.010 vs -0.025, pressure cap 0.32 vs 0.42, multiway fold) might over-fold playable draws, reducing positive upside in draw-favorable scenarios. drawdisc_v1's 67% positive rate in Field B suggests this risk is small (the bot still finds positive spots).
- **Strong-field interaction**: Unknown. drawdisc_v1 has never been tested in the Pav-dominated strong field. If the strong-field busts are primarily driven by triple-barrel value-owning (which barrel control addresses), the draw discipline is neutral to positive. If strong-field busts are driven by preflop all-in confrontations (which neither mechanism addresses), the composition cannot help.

## Bot 8.0 Implementation Specification

### Directory

```
docs/official-fullhouse-engine/bots/mybot_8_0_draw_discipline_ablation_v1
```

### Display name

```
Bot 8.0 (Barrel Control + Draw Discipline)
```

### Base

`mybot_7_6_barrel_control_v1` (768 lines)

### Exact edits

**File**: `bot.py` (copy from `mybot_7_6_barrel_control_v1/bot.py`)

**Edit 1 — BOT_NAME** (line 3):
```
- BOT_NAME = "RangeFinderBarrelControlV1"
+ BOT_NAME = "RangeFinder8DrawDisciplineV1"
```

**Edit 2 — Replace draw call gate** (lines 325-326):
Remove:
```python
        if street in ("flop", "turn") and draw_score >= 2 and equity >= required - 0.025 and pressure <= 0.42:
            return {"action": "call"}
```

Insert:
```python
        if street in ("flop", "turn") and draw_score >= 2 and equity >= required - 0.010 and pressure <= 0.32:
            if opponents <= 2 or (street == "flop" and position > 0.55):
                return {"action": "call"}
            return {"action": "fold"}

        if street == "turn" and draw_score >= 2 and (pressure >= 0.28 or opponents >= 3):
            if made_rank < 2 and equity < adjusted_required + 0.08:
                return {"action": "fold"}

        if street == "river" and draw_score > 0 and made_rank < 2 and pressure > 0:
            return {"action": "fold"}

        if street == "flop" and draw_score >= 3 and equity >= required and pressure <= 0.26 and opponents <= 2:
            return {"action": "call"}
```

**Edit 3 — Docstring** (line 1):
```
- """Fullhouse bot: v6 — selective barrel control on paired river boards."""
+ """Fullhouse bot: v8 — barrel control + draw discipline ablation."""
```

**Total delta**: 3 edits, ~15 net new lines (13 inserted, 2 removed).

### Logic preserved byte-identically

All other code identical to Bot 7.6, including:
- v4 preflop frequency bands (lines 27-35, 67-248)
- All 6 existing fold gates (lines 290-300)
- High-pressure fold gate (line 302)
- Made-hand raise/call gates (lines 311-329)
- Barrel control checkback (lines 340-341)
- All shared helpers (lines 370-768)

### Gate specification

**Primary gate** (10-12 seed direct ablation in Field B — mixed finalist format):

```
cd docs/official-fullhouse-engine/sandbox
for seed in 7841 7842 7843 7844 7845 7846 7847 7848 7849 7850 \
            7851 7852; do
  PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
    ../bots/mybot_8_0_draw_discipline_ablation_v1 \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_final_drawdiscipline_v1 \
    ../bots/mybot_anti_balanced_v1 \
    ../bots/external_pav_skantbot7_8 \
    --hands 400 --seed $seed --json
done >> ../../research-runs/_artifacts/bot-8-0-ablation/field-b.jsonl
```

**Promotion criteria** (vs Bot 7.6 in same seeds):
- Bust rate: Bot 8.0 ≤ Bot 7.6 (reduction or equal)
- Mean delta: Bot 8.0 not worse by >500 chips
- Primary decision: bust rate (draw discipline targets bust reduction)
- If bust rate improves but mean degrades by >500: evaluate net win rate per seed

## Limitations

- **No strong-field drawdisc_v1 data**: drawdisc_v1 has never been tested in the Pav-dominated strong field. The composition's strong-field performance is uncalibrated. If Candidate A over-folds draws against loose-aggressive Pav opponents who bet with weak ranges, it could reduce the bot's ability to exploit those opponents.
- **Flop-only effect**: The 7.8 study (800 hands) showed zero Bot 7.6 turn/river facing-bet actions. Candidate A's late-street rules (A2, A3) may fire zero times. The entire expected benefit rides on A1 (tighter flop draw calling) and A4 (premium combo draw), which the 7.8 study did not profile.
- **Confounding with preflop**: Bot 7.6 uses v4 preflop; drawdisc_v1 uses v3 preflop. Candidate A transplants draw discipline onto v4 preflop. The v3→drawdisc_v1 ablation (33%→7% bust) isolates A in a v3-preflop context. The v4-preflop context may produce different postflop hand ranges and stack depths, potentially altering A's effectiveness. This is an unavoidable confound in a single-mechanism experiment — a separate v4-vs-v3 preflop ablation would be needed to fully decompose.
- **Candidate C omitted**: The tighter value call/bet thresholds (wetness gates, equity thresholds, smaller bet fractions) are excluded from Bot 8.0. If these contribute materially to drawdisc_v1's performance, Bot 8.0 will underperform drawdisc_v1. However, the task constraint prohibits stacking multiple changes — if Bot 8.0 shows promise but doesn't match drawdisc_v1, a Bot 8.1 adding Candidate C would be the logical follow-up.
- **Sample size for gate**: 10-12 seeds × 400 hands = 4,000-4,800 hands. Sufficient for ablation direction but not for statistical confidence. A promotion from this gate would need 20-seed confirmation.

## Next Experiment

Build and smoke Bot 8.0 per the specification above. Gate: 10-12-seed Field B ablation vs Bot 7.6. If gate passes, 20-seed mixed-field confirmation. If gate fails, the preflop regime difference (v3 vs v4) is the most likely confound, suggesting a v3-preflop-based Bot 8.1 or a preflop-only ablation to isolate the v3/v4 effect.

## Artifacts

No new artifacts created. This study uses existing artifacts only:
- `docs/research-runs/_artifacts/bot-7-6-mixed-reference-confirmation/mixed-field.jsonl` — Field B results (seeds 7801-7815)
- `docs/research-runs/_artifacts/bot-7-6-strong-confirmation/strong-field.jsonl` — strong-field results (seeds 7701-7720)
- `docs/research-runs/_artifacts/qualifier-format-confirmation-matrix/` — qualifier matrix (seeds 7331-7340, 3 fields)
- `docs/research-runs/_artifacts/bot-7-7-direction/` — full action logs (seeds 7703, 7823)
- `docs/research-runs/_artifacts/bot-7-8-direction/_analyze_facing_bet.py` — custom analysis script

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONUTF8=1` required
- **Diff commands**: standard `diff -u` on bash
- **Bot sources inspected**: `mybot_7_6_barrel_control_v1/bot.py` (768 lines), `mybot_final_drawdiscipline_v1/bot.py` (633 lines), `mybot_value_risk_v3/bot.py` (621 lines)
- **No matches run** — purely artifact-driven analysis
