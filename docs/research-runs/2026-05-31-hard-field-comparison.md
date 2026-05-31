# Hard-Field Comparison — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~12:45 UTC+1 (BST)
- **Objective**: Benchmark 5 mybot candidates plus Pav 7.9/8.1 in a 6-player fixed hard-field match to identify the strongest submission candidate against tough opposition.
- **Branch and HEAD**: `main` @ `180141b` (Add standardized bot research run reports)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1`
  - `docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py`
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3`
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1`
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9`
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot8_1`

## Hypothesis

Prior to this experiment, anti_balanced_v1 was the recommended submission candidate based on dominating a weak-reference smoke field (+10.5k mean) and ranking #3 in the 29-bot Swiss. The hard-field test replaces logic_balanced/logic_value/shark/ref_bot_2 with stronger bots (value_risk_v3, drawdiscipline_v1, Pav 7.9, Pav 8.1) to see whether anti_balanced_v1's edge persists against tougher opposition or is an artifact of exploiting weak bots.

## Commands

### Validator (value_risk_v3)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/mybot_value_risk_v3" --json
```

### Validator (final_drawdiscipline_v1)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1" --json
```

### Validator (pav_skantbot8_1)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot8_1" --json
```

### Match (4 seeds)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/match.py \
  "docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1" \
  "docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py" \
  "docs/official-fullhouse-engine/bots/mybot_value_risk_v3" \
  "docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_9" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot8_1" \
  --hands 400 --seed <SEED> --json
```

## Configuration

- **Seeds**: 4101, 4102, 4103, 4104
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: All 6 bots are candidates; no filler/weak bots in the field

## Results — Newly Measured Metrics

### Validator Outcomes

| Candidate | Passed | Errors | Warnings | Tests Passed |
|-----------|--------|--------|----------|-------------|
| `mybot_value_risk_v3` | PASS | 0 | 0 | 4/4 |
| `mybot_final_drawdiscipline_v1` | PASS | 0 | 0 | 4/4 |
| `external_pav_skantbot8_1` | PASS | 0 | 0 | 4/4 |

**Already-recorded validation state** (from [2026-05-31-submission-candidate-smoke](2026-05-31-submission-candidate-smoke.md)):

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_anti_balanced_v1` | PASS | 0 | All 4 tests |
| `mybot_6_0_alpha_submit/bot.py` | PASS | 0 | All 4 tests |

### Match Results (chip deltas from 10,000 starting stack)

| Seed | anti_balanced_v1 | Alpha 6.0 | value_risk_v3 | drawdisc_v1 | Pav 7.9 | Pav 8.1 | Duration |
|------|-----------------|-----------|---------------|-------------|---------|---------|----------|
| 4101 | -9,589 | -7,350 | -2,848 | -3,078 | **+32,865** | -10,000 | 2.47 s |
| 4102 | -10,000 | -4,550 | -5,275 | **+29,262** | +563 | -10,000 | 2.44 s |
| 4103 | -7,388 | -8,000 | **+38,016** | -10,000 | -2,628 | -10,000 | 2.78 s |
| 4104 | -10,000 | -7,000 | -2,944 | -9,690 | **+39,634** | -10,000 | 2.78 s |

**Summary (mean ± range, n=4):**

| Bot | Mean Delta | Range | Positive Rate | Bust Rate | Bot Errors |
|-----|-----------|-------|---------------|-----------|------------|
| Pav 7.9 | **+17,609** | [-2,628, +39,634] | 3/4 (75%) | 0/4 | 0 |
| value_risk_v3 | +6,737 | [-5,275, +38,016] | 1/4 (25%) | 0/4 | 0 |
| drawdisc_v1 | +1,624 | [-10,000, +29,262] | 1/4 (25%) | 1/4 | 0 |
| Alpha 6.0 | -6,725 | [-8,000, -4,550] | 0/4 (0%) | 0/4 | 0 |
| anti_balanced_v1 | -9,244 | [-10,000, -7,388] | 0/4 (0%) | 2/4 | 0 |
| Pav 8.1 | **-10,000** | [-10,000, -10,000] | 0/4 (0%) | **4/4** | 0 |

- **Mean duration**: 2.62 s (range 2.44–2.78 s)
- **Total table time**: 10.47 s
- **Busts across all seeds**: anti_balanced_v1 ×2, drawdisc_v1 ×1, Pav 8.1 ×4
- **Zero bot errors across all matches** — all busts are from lost chips in normal play, not crashes

## Historical Evidence

From [2026-05-31-submission-candidate-smoke](2026-05-31-submission-candidate-smoke.md) (weak-reference field: logic_balanced, logic_value, shark, ref_bot_2):

| Bot | Mean Delta | Range | Pos Rate | Bust Rate |
|-----|-----------|-------|----------|-----------|
| anti_balanced_v1 | **+10,482** | [+7,712, +12,532] | 3/3 (100%) | 0/3 |
| Alpha 6.0 | -3,650 | [-3,750, -3,600] | 0/3 (0%) | 0/3 |

From `docs/research-source-docs/final_swiss_report.md` (2026-05-30, 29 bots, 3 seeds × 3 rounds, 45 tables, 54,000 hands):

| Bot | Total Cumul. | Mean Rank / 29 | Win Rate | Bust Rate |
|-----|-------------|----------------|----------|-----------|
| anti_balanced_v1 | +77,955 | 5.7 | 67% | 2/9 |
| 6.0 Alpha | -24,275 | 18.0 | 0% | 0/9 |

From `docs/swiss-final-results/mybot_v_final_swiss_aggregate_tables.md` (36 bots):

- 6-max: anti_balanced_v1 ranked #7, +67,761 cumul., 38.9% positive, 7/18 busts
- 9-max: anti_balanced_v1 ranked #10, +46,515 cumul., 55.6% positive, 6/18 busts

## Failures / Timeouts

- **Pav 8.1 busts in all 4 seeds** (final stack = 0 every match). Validator passes cleanly (4/4 tests), and no bot errors are logged. The busts appear to be from losing all chips in normal play rather than an import/runtime crash. Pav 8.1's preflop raise of 201 (vs. standard 600) and short-stack fold (vs. all-in) on the validator suggest very conservative sizing that may blind out against aggressive opponents. **This is a pathological result** — a bot that busts 4/4 in a small field is non-viable for submission.
- **anti_balanced_v1 busts in 2/4 seeds** (4102, 4104). This is consistent with its known bust rate in Swiss data: 2/9 in the 29-bot field, 7/18 in 6-max. The hard field amplifies bust frequency.
- **drawdisc_v1 busts in 1/4 seeds** (4103).
- No timeouts, no load failures, no bot errors for any bot across 4 matches (2,400 total hands).

## Interpretation

1. **Pav 7.9 dominates decisively.** Mean +17,609 delta, 75% positive, never busts. This is the strongest bot in the field by a wide margin. Pav 7.9 is a submission-class bot and sets the benchmark for the hard field.

2. **Pav 8.1 is broken or pathologically weak in this configuration.** 4/4 busts, mean -10,000 (worst possible outcome). Despite passing the validator, it loses every chip every time. The validator's preflop-raise-201 and short-stack-fold behaviors hint at ultra-conservative sizing that leaks blinds. Pav 8.1 is unfit for competition.

3. **anti_balanced_v1 collapses against hard opposition.** Mean -9,244 vs. +10,482 in the weak-reference smoke. The bot exploits passive/weak opponents effectively (+78k cumulative in 29-bot Swiss, dominated the smoke) but is itself exploited by stronger bots. Its bust rate doubles (2/4 here vs. 2/9 Swiss) when all opponents are competent. **anti_balanced_v1 is field-dependent: strong in weak fields, weak in strong fields.**

4. **value_risk_v3 shows high-variance potential.** Mean +6,737 is the best among our bots, driven by a single +38,016 explosion (seed 4103). The other 3 seeds are negative (-2,844 to -5,275). At n=4 it's unclear whether the big win is skill or variance. The zero-bust property across all 4 seeds is promising.

5. **Alpha 6.0 is consistently survivable but consistently losing.** Mean -6,725, range tight [-8,000, -4,550], 0/4 busts, 0/4 positive. Same pattern as the prior smoke (-3,650 mean) and Swiss (-24k). It folds too much to win but never busts. Not a viable submission for a chip-accumulation format.

6. **drawdisc_v1 is middling.** Mean +1,624 driven by one +29k win (seed 4102), but busted in seed 4103 and nearly busted in 4104 (310 chips). Too volatile for a 400-hand sample to draw conclusions.

7. **The magnitude of the field effect is extreme.** Swapping 4 weak reference bots for 4 competent candidates flipped anti_balanced_v1 from +10.5k winner to -9.2k loser. This demonstrates that historical Swiss rankings against mixed fields of unknown composition should not be extrapolated to a hard field of known strong opponents.

## Submission Recommendation

**Submit value_risk_v3** as the primary candidate for the 1 June qualifier. Rationale:

- Best mean delta among our bots (+6,737) in this hard field
- Zero busts across 4 seeds in this experiment
- Validates cleanly on the official local validator
- The high variance (one +38k win, three moderate losses) is acceptable at n=4 — the upside case is demonstrated, and the downside is bounded (never below -5,275)
- anti_balanced_v1 is disqualified by its hard-field collapse (0/4 positive, 2/4 busts)
- Alpha 6.0 is survivable but doesn't accumulate chips (0/4 positive, -6,725 mean)
- drawdisc_v1 is viable as a backup (+1,624 mean, 1 big win) but busted once

**Backup candidate: drawdisc_v1** if value_risk_v3 fails late-stage validation or a safer option is preferred.

**Do NOT submit anti_balanced_v1 or Alpha 6.0** for the 1 June qualifier based on this hard-field data.

## Next Experiment

Run a 6-player 2,000-hand endurance match with the top 3 mybots (value_risk_v3, drawdisc_v1, anti_balanced_v1) plus Pav 7.9, Pav 7.8, Pav 7.7 to:

- Determine whether value_risk_v3's +38k spike is repeatable (skill) or a one-shot (variance)
- Measure bust frequency at higher hand counts for each candidate
- Compare against a Pav ladder (7.7, 7.8, 7.9) to calibrate relative strength
- Parameters: 3 seeds × 2,000 hands, 6-player, fixed bot lineup

## Artifacts

Raw match JSON output embedded in the Results table above. No separate artifact files saved — the 4 seeds' results are fully captured.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Unicode**: `PYTHONIOENCODING=utf-8` required — the emoji-print codepath raises `UnicodeEncodeError` under GBK without it
- **Python**: `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (Python 3.10, eval7 installed with Cython<3 workaround)
- **Seeds**: 4101–4104 chosen arbitrarily. Reproduce with the exact command lines above.
