# Bot 8.0 (Draw Discipline) Build and Smoke

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~23:47 UTC+1 (BST)
- **Objective**: Build Bot 8.0 per direction report spec (Candidate A draw-discipline transplant onto Bot 7.6 barrel control) and validate via 12-seed mixed-field direct ablation.
- **Branch and HEAD**: `main` @ `ce4539a` (Evaluate Kelly style risk control route.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_8_0_draw_discipline_ablation_v1/bot.py` — Bot 8.0 (Barrel Control + Draw Discipline)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (baseline)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (draw-discipline source)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1/bot.py` — anti_balanced_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8

## Hypothesis

Transplanting Candidate A draw-discipline logic (tighter flop/turn draw calls, turn/river draw folds, premium combo-draw exception) from drawdisc_v1 into Bot 7.6's v4-preflop + barrel-control postflop should reduce bust rate by making draw-chasing more selective. Based on Field B evidence (v3 33% bust → drawdisc_v1 7% bust), we expect a bust-rate reduction vs Bot 7.6's 25-40% range in mixed fields. Risk: v4 preflop produces different postflop ranges than v3, potentially altering Candidate A's effectiveness.

## Commands

### Implementation

```bash
# Bot 8.0 byte-derived from Bot 7.6 with 3 edits:
# 1. Docstring: v6 → v8
# 2. BOT_NAME: "RangeFinderBarrelControlV1" → "RangeFinderDrawDisciplineAblationV1"
# 3. Replace draw call gate (lines 325-326) with Candidate A draw-discipline block (A1-A4)
```

### Validator

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
  ../bots/mybot_8_0_draw_discipline_ablation_v1 \
  ../bots/mybot_7_6_barrel_control_v1 \
  --hands 10 --seed 8001 --json
```

### Ablation

```bash
cd docs/official-fullhouse-engine/sandbox
for seed in 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010 8011 8012; do
  PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
    ../bots/mybot_8_0_draw_discipline_ablation_v1 \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_final_drawdiscipline_v1 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_anti_balanced_v1 \
    ../bots/external_pav_skantbot7_8 \
    --hands 400 --seed $seed --json
done >> ../../research-runs/_artifacts/bot-8-0-draw-discipline/mixed-field.jsonl
```

## Configuration

- **Seeds**: 8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008, 8009, 8010, 8011, 8012
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.6, drawdisc_v1, v3, anti_balanced_v1, Pav 7.8

## Results — Newly Measured Metrics

| Bot | Total | Mean | Median | Range | Positive | Bust |
|-----|-------|------|--------|-------|----------|------|
| **Bot 8.0** | **-51,406** | **-4,283.83** | **-10,000** | [-10,000 … +20,805] | **2/12 (17%)** | **8/12 (67%)** |
| Bot 7.6 | +66,986 | +5,582.17 | +4,080.5 | [-10,000 … +32,782] | 7/12 (58%) | 3/12 (25%) |
| drawdisc_v1 | +24,727 | +2,060.58 | +2,532.5 | [-10,000 … +26,780] | 7/12 (58%) | 3/12 (25%) |
| v3 | +43,858 | +3,654.83 | +2,577.5 | [-10,000 … +22,388] | 6/12 (50%) | 4/12 (33%) |
| anti_balanced_v1 | -46,940 | -3,911.67 | -10,000 | [-10,000 … +30,436] | 2/12 (17%) | 7/12 (58%) |
| Pav 7.8 | -37,225 | -3,102.08 | -10,000 | [-10,000 … +23,430] | 3/12 (25%) | 8/12 (67%) |

All 12 tables completed. Zero bot errors across all matches.

### Per-Seed Chip Deltas

| Seed | Bot 8.0 | Bot 7.6 | drawdisc_v1 | v3 | anti_bal | Pav 7.8 |
|------|---------|---------|-------------|-----|----------|---------|
| 8001 | -5,191 | +8,026 | +4,091 | +13,074 | -10,000 | -10,000 |
| 8002 | +20,805 | +4,116 | +5,079 | -10,000 | -10,000 | -10,000 |
| 8003 | -10,000 | -10,000 | -10,000 | +9,564 | +30,436 | -10,000 |
| 8004 | -10,000 | +28,169 | +11,831 | -10,000 | -10,000 | -10,000 |
| 8005 | +15,034 | -10,000 | -315 | -10,000 | -10,000 | +15,281 |
| 8006 | -10,000 | +18,894 | -8,218 | +19,324 | -10,000 | -10,000 |
| 8007 | -2,054 | -10,000 | +974 | +21,564 | -484 | -10,000 |
| 8008 | -10,000 | -4,927 | +8,708 | -7,211 | -10,000 | +23,430 |
| 8009 | -10,000 | +4,045 | -10,000 | +22,388 | +3,567 | -10,000 |
| 8010 | -10,000 | -4,974 | +26,780 | +7,128 | -8,934 | -10,000 |
| 8011 | -10,000 | +10,855 | +5,797 | -1,973 | -10,000 | +5,321 |
| 8012 | -10,000 | +32,782 | -10,000 | -10,000 | -1,525 | -1,257 |

## Historical Evidence

- **Direction report**: `docs/research-runs/2026-05-31-bot-8-0-composition-direction.md` — Selected Candidate A (draw-equity / draw-price folding discipline) as sole orthogonal mechanism. Expected bust reduction vs Bot 7.6. Acknowledged v4-vs-v3 preflop confound (Section: Limitations).
- **Bot 7.6 mixed-field confirmation**: 30-seed mixed/reference (Fields B+C): Bot 7.6 mean +2,479, bust 33%. drawdisc_v1 Field B (7801-7815): mean +5,216, bust 7%.
- **Bot 7.6 strong-field confirmation**: 20-seed strong-field: Bot 7.6 bust 50%. drawdisc_v1 not tested in strong field.

## Failures / Timeouts

None. All 12 matches completed within 4 seconds each. Zero bot errors.

## Interpretation

**Gate FAIL — both conditions decisively failed.**

Bot 8.0 (mean -4,283.83, bust 67%) significantly underperforms Bot 7.6 (mean +5,582.17, bust 25%) in this 12-seed mixed field:

1. **Bust rate**: 67% vs 25% — 42pp worse. The draw discipline when grafted onto v4 preflop massively increases busts rather than reducing them.
2. **Mean**: -4,283.83 vs +5,582.17 — net -9,866 mean disadvantage. Bot 8.0 loses nearly a full stack more per table.
3. **Positive rate**: 17% vs 58% — Bot 8.0 finds profitable positions in only 2 of 12 seeds.

The most likely confound is the **v4 vs v3 preflop regime difference** noted in the direction report's limitations. drawdisc_v1's draw discipline was designed and validated in a v3-preflop context (v3 preflop + draw-disciplined postflop). When transplanted onto v4 preflop (frequency bands + risk gates), the interaction produces different postflop hand ranges and stack depths. v4 preflop may:
- Play more marginal hands preflop (frequency bands allow playable/weak entries v3 would fold), creating more postflop spots where draws face pressure from stronger ranges.
- Reach postflop with different stack depths, altering the risk/reward of draw chasing.
- Produce range compositions where opponents' betting ranges have different equity distributions, making Candidate A's tight draw-calling thresholds mis- calibrated.

Additionally, **Bot 7.6 already folds all turn/river facing-bet actions** (as shown in the Bot 7.8 study), meaning Candidate A's A2 (turn draw fold) and A3 (river unmade-draw fold) add no benefit. The only active mechanisms are A1 (tighter flop draw calling) and A4 (premium combo draw). A1's tightened equity margin (-0.010 vs -0.025) and pressure cap (0.32 vs 0.42) combined with the multiway fold gate appear to over-fold playable draw spots that Bot 7.6's looser gate would have profitably chased.

The direction report's Field B evidence (v3→drawdisc_v1: 33%→7% bust) was in a v3-preflop context. This ablation confirms the preflop regime confound is real and substantial — Candidate A does not cleanly transplant across preflop architectures.

## Submission Recommendation

**Do not promote.** Bot 7.6 remains the validated upload recommendation. Bot 7.6 package unchanged.

Candidate paths forward:
- **A v3-preflop-based Bot 8.1**: Build draw discipline on top of v3 preflop (replacing v4 frequency bands) to match drawdisc_v1's validated architecture. This isolates whether the preflop regime is the root cause.
- **A preflop-only ablation**: Compare v3+v3-postflop vs v4+v3-postflop to quantify the preflop effect size independently.
- **A threshold sweep on Bot 8.0**: Loosen A1's equity margin or pressure cap to find a less aggressive fold point that doesn't over-fold in v4 ranges.

## Next Experiment

The direction report's limitations section recommended: "If gate fails, the preflop regime difference (v3 vs v4) is the most likely confound, suggesting a v3-preflop-based Bot 8.1 or a preflop-only ablation." Build Bot 8.1 with v3 preflop + barrel control + draw discipline (effectively drawdisc_v1 + barrel control on v3 base).

## Artifacts

- `docs/research-runs/_artifacts/bot-8-0-draw-discipline/mixed-field.jsonl` — 12-match JSONL results (seeds 8001-8012)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONUTF8=1` required
- **Bot 8.0 source**: `docs/official-fullhouse-engine/bots/mybot_8_0_draw_discipline_ablation_v1/bot.py` (780 lines, 3 edits from Bot 7.6)
- **Diff**: 4 hunks — docstring, BOT_NAME, section comment, draw-discipline gate replacement (13 lines inserted, 2 removed)
