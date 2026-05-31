# Submission Candidate Smoke — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~12:00 UTC+1 (BST)
- **Objective**: Validate anti_balanced_v1 and 6.0 Alpha against a mixed reference field with the official local tooling; measure chip deltas and error rates at 400 hands.
- **Branch and HEAD**: `main` @ `532d973` (Add complete technology lineage roadmap to README)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1` — rule-based + equity baseline, validated clean
  - `docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py` — GTO-first baseline, validated clean (1,926-line bundled submission)
  - `docs/official-fullhouse-engine/bots/logic_balanced` — reference
  - `docs/official-fullhouse-engine/bots/logic_value` — reference
  - `docs/official-fullhouse-engine/bots/shark` — reference
  - `docs/official-fullhouse-engine/bots/ref_bot_2` — reference

## Hypothesis

anti_balanced_v1 is the strongest non-Pav bot in prior 29-bot Swiss tests (+78k cumulative, ranked #3). 6.0 Alpha is the best 6.0-series bot (ranked #18, -24k cumulative) with zero busts — the only zero-bust architecture in that field. A 400-hand 6-player smoke against mixed-reference opposition should reproduce anti_balanced_v1's relative strength over Alpha, though variance at 400 hands is high.

## Commands

### Validator (anti_balanced_v1)

```bash
.venv310/Scripts/python.exe sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1" --json
```

### Validator (6.0 Alpha, multi-file directory — expected failure)

```bash
.venv310/Scripts/python.exe sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/mybot_6_0_alpha" --json
```

### Validator (6.0 Alpha, bundled submission)

```bash
.venv310/Scripts/python.exe sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py" --json
```

### Match (3 seeds)

```bash
python sandbox/match.py \
  "docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1" \
  "docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py" \
  "docs/official-fullhouse-engine/bots/logic_balanced" \
  "docs/official-fullhouse-engine/bots/logic_value" \
  "docs/official-fullhouse-engine/bots/shark" \
  "docs/official-fullhouse-engine/bots/ref_bot_2" \
  --hands 400 --seed <SEED> --json
```

## Configuration

- **Seeds**: 3101, 3102, 3103
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: logic_balanced, logic_value, shark, ref_bot_2

## Results — Newly Measured Metrics

### Validator Outcomes

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_anti_balanced_v1` (directory) | PASS | 0 | All 4 tests: raise 600, check, fold, all_in |
| `mybot_6_0_alpha` (multi-file directory) | FAIL | 2 | `bundle.py` and `config.py` forbidden at root; validator rejects non-submission development dirs |
| `mybot_6_0_alpha_submit/bot.py` (bundled) | PASS | 0 | All 4 tests: fold, check, fold, fold |

### Match Results (chip deltas from 10,000 starting stack)

| Seed | anti_balanced_v1 | Alpha 6.0 (submit) | logic_balanced | logic_value | shark | ref_bot_2 | Duration |
|------|-----------------|--------------------|----------------|-------------|-------|-----------|----------|
| 3101 | **+11,201** | -3,600 | -8,130 | -2,195 | +3,324 | -600 | 1.72 s |
| 3102 | **+7,712** | -3,600 | +1,443 | -2,000 | -740 | -2,815 | 1.70 s |
| 3103 | **+12,532** | -3,750 | +1,028 | -10,000 | +2,640 | -2,450 | 1.63 s |

**Summary (mean ± range):**

| Bot | Mean Delta | Range | Bot Errors |
|-----|-----------|-------|------------|
| anti_balanced_v1 | **+10,482** | [+7,712, +12,532] | 0 |
| Alpha 6.0 (submit) | **-3,650** | [-3,750, -3,600] | 0 |
| logic_balanced | -1,886 | [-8,130, +1,443] | 0 |
| logic_value | -4,732 | [-10,000, -2,000] | 0 (1 bust at 3103) |
| shark | +1,741 | [-740, +3,324] | 0 |
| ref_bot_2 | -1,955 | [-2,815, -600] | 0 |

## Historical Evidence

From `docs/research-source-docs/final_swiss_report.md` (2026-05-30, 29 bots, 3 seeds x 3 rounds, 45 tables, 54,000 hands):

| Bot | Total Cumul. | Mean Rank / 29 | Win Rate | Bust Rate |
|-----|-------------|----------------|----------|-----------|
| anti_balanced_v1 | **+77,955** | 5.7 | 67% | 2/9 |
| 6.0 Alpha | -24,275 | 18.0 | 0% | 0/9 |

From `docs/swiss-final-results/mybot_v_final_swiss_aggregate_tables.md` (earlier Swiss, 36 bots):

- 6-max 6-round: anti_balanced_v1 ranked #7, +67,761 cumul., 38.9% positive, 7 busts out of 18 matches
- 9-max 6-round: anti_balanced_v1 ranked #10, +46,515 cumul., 55.6% positive, 6 busts out of 18 matches
- The "0 bust" property belongs to 6.0 Alpha in the 29-bot Swiss — anti_balanced_v1 does bust (2/9 seeds)

## Failures / Timeouts

- **mybot_6_0_alpha (multi-file directory)**: Load-failed on all hands when used directly with `match.py`. The runner's `importlib.util.spec_from_file_location` does not add the bot directory to `sys.path`, so `from config import Config` and sibling-package imports fail at load time. The bundled submission variant (`_submit/bot.py`) works correctly. This is expected — the competition portal uses the validator, which accepts directories, but `match.py` in subprocess mode needs single-file bots or submits.
- **logic_value**: Bust in seed 3103 (final stack 0). No bot errors; lost all chips in normal play.
- No timeouts, no crashes for any bot across 3 matches (1,200 total hands).

## Interpretation

1. **anti_balanced_v1 dominates the smoke field.** Mean +10,482 delta across 3 seeds, winning all 3 matches with consistent strong margins. This is consistent with its historical #3 ranking in the 29-bot Swiss.

2. **6.0 Alpha underperforms significantly in this small field.** Mean -3,650 delta (~9.1 BB/100 loss rate). Notably, Alpha's chip delta is nearly identical across all 3 seeds (-3,600, -3,600, -3,750), suggesting structurally tight/folding play that loses blinds steadily to more aggressive opponents. The 29-bot Swiss showed Alpha ranked #18 (-24k) with 0 busts — the small-field smoke is consistent with a bot that survives but doesn't accumulate chips.

3. **Corroboration with historical data**: In the 29-bot Swiss, anti_balanced_v1 (+78k) outpaced Alpha (-24k) by ~102k chips. In this smoke, the margin is ~14k per 400-hand match. Extrapolated to Swiss scale (multiple rounds, varied opponents), the magnitude is directionally consistent.

4. **Alpha's zero-bust property is both strength and weakness.** It never busts (confirmed here: no errors, no negative spikes below -3,750), but it also never wins. In a survival-format tournament this could be valuable; in a chip-accumulation format (Swiss), it's a liability.

5. **The run time (~1.7 s for 400 hands) confirms these are lightweight rule-based/eval7 bots with no heavy NN/CFR compute.** All decisions complete well under the 2 s/action timeout.

## Submission Recommendation

**Submit anti_balanced_v1** for the 1 June qualifier. Rationale:
- Validates cleanly on the official local validator
- Dominates both the Swiss historical data (+78k, ranked #3 of 29) and this smoke (+10.5k avg)
- The known bust risk (2/9 in the 29-bot Swiss) is acceptable in a top-64-advance format
- 6.0 Alpha is safer (0 busts) but doesn't accumulate enough chips to qualify in a competitive field

If the format were single-elimination with survival-only scoring, Alpha's zero-bust property would make it the better conservative choice.

## Next Experiment

Run a 6-player 2,000-hand endurance match (anti_balanced_v1 vs Alpha submit vs 4 reference fillers) with hand-log capture to identify:
- Whether Alpha's consistent -3,600 loss rate is structural (blinding out) or bad-beat variance at low sample
- anti_balanced_v1's bust frequency at higher hand counts
- Specific hand-street categories where Alpha deviates from anti_balanced_v1

## Artifacts

Raw match JSON output embedded in commands above. No separate artifact files saved — the 3 seeds' results are fully captured in the Results table.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Unicode issue**: The validator's `--json` flag must be used on this Windows terminal — the emoji-print codepath (`✅`/`❌`) raises `UnicodeEncodeError` under GBK. Use `PYTHONIOENCODING=utf-8` or `--json`.
- **Alpha multi-file note**: `match.py` subprocess mode cannot load the multi-file Alpha directory. Always use the bundled `_submit/bot.py` single-file variant for local matches.
- **eval7**: Installed in `.venv310` with `Cython<3` workaround. Confirm with `.venv310/Scripts/python.exe -c "import eval7; print('ok')"`.
