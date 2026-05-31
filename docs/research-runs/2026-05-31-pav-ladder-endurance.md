# Pav Ladder Endurance — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~13:00 UTC+1 (BST)
- **Objective**: Test whether mybot_value_risk_v3's hard-field win signal survives a longer sample (2,000 hands) against the Pav 7.x ladder and whether drawdiscipline_v1 is a viable backup.
- **Branch and HEAD**: `main` @ `930a2bd` (Record hard-field bot comparison)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3`
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1`
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1`
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7`
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8`
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9`

## Hypothesis

value_risk_v3 posted a +6,737 mean across 4×400-hand seeds in the hard-field comparison, driven by a single +38,016 spike. At 2,000 hands per seed (5× the observation window), we test whether the spike is repeatable (skill-driven win rate) or a single-observation outlier (variance). The Pav ladder (7.7 → 7.8 → 7.9) provides a calibrated strength gradient — if value_risk_v3 genuinely beats Pav 7.x opponents, the 2,000-hand aggregate should show a positive mean. drawdiscipline_v1 (+1,624 mean at 400h, 1 bust) serves as a backup candidate; 2,000-hand data will clarify whether its volatility is structural. anti_balanced_v1 (-9,244 mean at 400h, 2/4 busts) is included for completeness but expected to underperform.

## Commands

### Validator (Pav 7.7)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_7" --json
```

### Validator (Pav 7.8)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_8" --json
```

### Validator (Pav 7.9)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/validator.py \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_9" --json
```

### Match (5 seeds × 2,000 hands)

```bash
PYTHONIOENCODING=utf-8 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/match.py \
  "docs/official-fullhouse-engine/bots/mybot_value_risk_v3" \
  "docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1" \
  "docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_7" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_8" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_9" \
  --hands 2000 --seed <SEED> --json
```

## Configuration

- **Seeds**: 5101, 5102, 5103, 5104, 5105
- **Hands per match**: 2,000
- **Table size**: 6
- **Opponents**: All 6 bots are candidates; no filler/weak bots

## Results — Newly Measured Metrics

### Validator Outcomes

**Newly validated** (this run — Pav bots not previously confirmed clean):

| Candidate | Passed | Errors | Warnings | Tests Passed |
|-----------|--------|--------|----------|-------------|
| `external_pav_skantbot7_7` | PASS | 0 | 0 | 4/4 |
| `external_pav_skantbot7_8` | PASS | 0 | 0 | 4/4 |
| `external_pav_skantbot7_9` | PASS | 0 | 0 | 4/4 |

Notable: Pav 7.9 calls the river large bet (validator test 3), while Pav 7.7 and 7.8 fold. All three raise 201 preflop (vs. standard 600) and fold short-stack all-in, consistent with the Pav family's ultra-conservative sizing.

**Already-recorded validation state** (from prior reports):

| Candidate | Passed | Errors | Source |
|-----------|--------|--------|--------|
| `mybot_value_risk_v3` | PASS | 0 | [2026-05-31-hard-field-comparison](2026-05-31-hard-field-comparison.md) |
| `mybot_final_drawdiscipline_v1` | PASS | 0 | [2026-05-31-hard-field-comparison](2026-05-31-hard-field-comparison.md) |
| `mybot_anti_balanced_v1` | PASS | 0 | [2026-05-31-submission-candidate-smoke](2026-05-31-submission-candidate-smoke.md) |

All 6 participants validated clean (4/4 tests, 0 errors, 0 warnings). No substitutions needed.

### Match Results (chip deltas from 10,000 starting stack)

Format note: The engine runs a knockout (last-bot-standing) format. When one bot acquires all 60,000 chips, the match terminates early. Seeds 5103 (533h), 5104 (879h), and 5105 (1,799h) terminated early; seeds 5101 and 5102 ran the full 2,000 hands.

| Seed | n_hands | value_risk_v3 | drawdisc_v1 | anti_bal_v1 | Pav 7.7 | Pav 7.8 | Pav 7.9 | Winner | Duration |
|------|---------|---------------|-------------|-------------|---------|---------|---------|--------|----------|
| 5101 | 2,000 | -3,536 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+43,536** | -10,000 ⬛ | Pav 7.8 | 5.44 s |
| 5102 | 2,000 | +343 | **+39,657** | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | drawdisc | 4.71 s |
| 5103 | 533 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | -10,000 ⬛ | Pav 7.8 | 3.43 s |
| 5104 | 879 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | -10,000 ⬛ | -10,000 ⬛ | Pav 7.7 | 5.87 s |
| 5105 | 1,799 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | Pav 7.9 | 5.16 s |

⬛ = bust (final stack = 0). Winners in **bold**.

**Summary (mean ± range, n=5):**

| Bot | Mean Delta | Range | Positive Rate | Bust Rate | Total Delta | Bot Errors |
|-----|-----------|-------|---------------|-----------|-------------|------------|
| Pav 7.8 | **+12,707** | [-10,000, +50,000] | 2/5 (40%) | 3/5 (60%) | +63,536 | 0 |
| Pav 7.7 | +2,000 | [-10,000, +50,000] | 1/5 (20%) | 4/5 (80%) | +10,000 | 0 |
| Pav 7.9 | +2,000 | [-10,000, +50,000] | 1/5 (20%) | 4/5 (80%) | +10,000 | 0 |
| drawdisc_v1 | -69 | [-10,000, +39,657] | 1/5 (20%) | 4/5 (80%) | -343 | 0 |
| value_risk_v3 | -6,639 | [-10,000, +343] | 1/5 (20%) | 3/5 (60%) | -33,193 | 0 |
| anti_balanced_v1 | **-10,000** | [-10,000, -10,000] | 0/5 (0%) | **5/5 (100%)** | -50,000 | 0 |

- **Mean duration**: 4.92 s (range 3.43–5.87 s)
- **Total table time**: 24.61 s
- **Total hands across all seeds**: 2,000 + 2,000 + 533 + 879 + 1,799 = 7,211
- **Zero bot errors across all matches** — all busts are from lost chips in normal play, not crashes
- **Pav bots won 4/5 seeds** (7.8 ×2, 7.7 ×1, 7.9 ×1); mybots won 1/5 (drawdisc_v1, seed 5102)

## Historical Evidence

From [2026-05-31-hard-field-comparison](2026-05-31-hard-field-comparison.md) (6-player hard-field, 4 seeds × 400 hands, Pav 7.9 + Pav 8.1 field):

| Bot | Mean Delta | Range | Positive Rate | Bust Rate | Bot Errors |
|-----|-----------|-------|---------------|-----------|------------|
| Pav 7.9 | +17,609 | [-2,628, +39,634] | 3/4 (75%) | 0/4 | 0 |
| value_risk_v3 | +6,737 | [-5,275, +38,016] | 1/4 (25%) | 0/4 | 0 |
| drawdisc_v1 | +1,624 | [-10,000, +29,262] | 1/4 (25%) | 1/4 | 0 |
| anti_balanced_v1 | -9,244 | [-10,000, -7,388] | 0/4 (0%) | 2/4 | 0 |

Key context from that report:
> "value_risk_v3 shows high-variance potential. Mean +6,737 is the best among our bots, driven by a single +38,016 explosion (seed 4103). The other 3 seeds are negative. At n=4 it's unclear whether the big win is skill or variance."
> "anti_balanced_v1 is field-dependent: strong in weak fields, weak in strong fields."
> "drawdisc_v1 is middling. Too volatile for a 400-hand sample to draw conclusions."

## Failures / Timeouts

- **No timeouts, no load failures, no bot errors** for any bot across 5 matches (7,211 total hands).
- **anti_balanced_v1 busts 5/5 (100%)**. This is a structural hard-field failure — the bot cannot survive against Pav-class opponents at any hand count.
- **drawdisc_v1 busts 4/5 (80%)**. The single win (+39,657, seed 5102) is the only non-bust outcome. In the other 4 seeds it busts: twice at full 2,000h (5101) and twice in early-termination games (5103, 5104).
- **value_risk_v3 busts 3/5 (60%)**. Survives 2,000h in seeds 5101 (-3,536) and 5102 (+343), but busts in the 3 early-termination games.
- Three matches terminated early (533h, 879h, 1,799h) because a Pav bot eliminated all 5 opponents before the 2,000-hand ceiling. These early knockouts demonstrate the Pav bots' ability to convert chip advantages into table wipes.

## Interpretation

1. **The 400-hand data was misleading.** value_risk_v3's +6,737 mean at 400h was driven by a single +38,016 spike. At 2,000h endurance, it regresses to -6,639 with 60% bust rate. The +38k was variance, not a repeatable skill signal. At higher hand counts, the Pav bots systematically eliminate value_risk_v3.

2. **drawdiscipline_v1 is not a viable backup.** Despite winning seed 5102 (+39,657 — the only mybot win across all seeds), its 80% bust rate is worse than value_risk_v3's. The win is a single outlier in an otherwise catastrophic 5-seed profile. A bot that busts 4/5 against Pav opposition is not submission-grade.

3. **anti_balanced_v1 is definitively disqualified for hard-field submission.** 100% bust rate (5/5) at 2,000h confirms and amplifies the 50% bust rate (2/4) at 400h. The bot cannot survive against competent opponents. This is consistent with the hard-field comparison report's finding that anti_balanced_v1 exploits weak bots but is itself exploited by strong ones.

4. **The Pav ladder dominance is stark.** Pav bots won 4/5 seeds. Pav 7.8 is the standout (mean +12,707, 2/5 wins), with Pav 7.7 and 7.9 each winning 1/5. The Pav 7.x family's ultra-conservative preflop sizing (201 vs. 600) and disciplined postflop folding appear to be highly effective in knockout format — they survive until aggressive opponents bust each other, then accumulate chips on the remaining short stacks.

5. **The knockout format amplifies bust risk.** In the 400h matches, bots that lost chips could survive to 400h with non-zero stacks. At 2,000h (or early termination), losing bots eventually bust. This reveals a structural weakness in the mybot designs: they lose chips to Pav-class opponents at a rate that guarantees eventual bust. The key metric is not mean delta at fixed hands but survival time / bust probability against strong opposition.

6. **value_risk_v3 is the least-bad mybot but still negative.** It's the only mybot to survive both full-length 2,000h matches (seeds 5101, 5102), with a near-breakeven delta (+343) in one. But its 60% bust rate and -6,639 mean are not submission-grade against a Pav ladder.

7. **The Pav ladder does not form a clean strength gradient at n=5.** Pav 7.8 is clearly strongest (2 wins, +63.5k total), but 7.7 and 7.9 are indistinguishable (both +2,000 mean, 1/5 wins each). More seeds would be needed to order 7.7 vs. 7.9.

## Submission Recommendation

**No mybot candidate is submission-grade against the Pav ladder at endurance scale.**

- **value_risk_v3**: Best of the three (survives 2/5 full-length matches, lowest bust rate at 60%), but -6,639 mean and 3/5 busts are not acceptable for a qualifier submission. If forced to submit one mybot, this is the least-bad option, but expect elimination against Pav-class opponents.
- **drawdisc_v1**: NOT recommended as backup. 80% bust rate is worse than value_risk_v3. The single +39,657 win is an outlier — the other 4 seeds are all busts.
- **anti_balanced_v1**: DO NOT submit. 100% bust rate (5/5 here, plus 2/4 at 400h). This bot is field-dependent and collapses against competent opposition.

**Recommended development direction**: None of the three mybots tested can compete with the Pav 7.x ladder in knockout format. The core problem is structural — these bots lose chips to Pav-class opponents at a rate where survival past ~1,000 hands is improbable. The next iteration should:
- Study what Pav 7.8 does differently (it's the strongest Pav variant tested)
- Focus on survival-time metrics rather than fixed-hand-count chip delta
- Consider the anti-exploit properties that let Pav survive while multiple opponents bust

## Next Experiment

Two directions, ordered by priority:

1. **Profile Pav 7.8's hand-category performance** to understand its edge: run 2,000h with hand-log capture (value_risk_v3 vs Pav 7.8 heads-up, or 6-player with full street-by-street logging) to identify which situations produce the largest EV gaps.

2. **Re-test with anti_balanced_v2** (already in the bots directory) against the Pav ladder. If the "v2" designation represents a meaningful design iteration over v1, it may address the field-dependence that caused v1's 100% bust rate.

## Artifacts

Raw match JSON output embedded in the Results table above. All 5 seeds' complete chip deltas, bust states, durations, and error counts are fully captured. No separate artifact files saved.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Unicode**: `PYTHONIOENCODING=utf-8` required — the emoji-print codepath raises `UnicodeEncodeError` under GBK without it
- **Python**: `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (Python 3.10, eval7 installed with Cython<3 workaround)
- **Seeds**: 5101–5105 chosen arbitrarily. Reproduce with the exact command lines above.
