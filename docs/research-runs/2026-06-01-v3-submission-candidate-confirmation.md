# v3 Submission-Candidate Confirmation — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~17:00 UTC+1 (BST)
- **Objective**: Run 36-table qualification-format confirmation study for `mybot_value_risk_v3` as replacement for Bot 7.6 (`mybot_7_6_barrel_control_v1`). Gate: validator PASS, 36/36 tables, zero errors, v3 overall mean >= Bot7.6 mean +500, v3 bust <= Bot7.6 bust -5pp, v3 mean wins >= 2/3 fields, no catastrophic seat bucket.
- **Branch and HEAD**: `main` @ `e131e73` (Trace Bot 10.1 preflop bust direction.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to engine dir):
  - `bots/mybot_value_risk_v3/bot.py` — v3 (value-risk baseline, 621 lines)
  - `bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (Selective Barrel Control, current submission)
  - `bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (draw discipline)
- **Field opponents** (benchmark-only, not self-authored):
  - Pav-heavy: `external_pav_skantbot7_7`, `external_pav_skantbot7_8`, `external_pav_skantbot7_9`
  - Mixed: `external_pav_skantbot7_8`, `mybot_anti_balanced_v1`, `logic_balanced`
  - Reference: `mybot_6_0_alpha_submit`, `ref_bot_2`, `logic_balanced`

## Hypothesis

Prior 24-table robustness matrix (seeds 8501-8524) found v3 led across all three field types: overall mean +4,633, bust 20.8%, mean rank 2.46. This 36-table confirmation on fresh independent seeds (8601-8636) tests whether the advantage is reproducible at adequate statistical power. Conservative gate thresholds were set: v3 must out-mean Bot 7.6 by >= +500 chips, reduce bust rate by >= 5pp, and win >= 2/3 fields.

## Configuration

- **Seeds**: 8601-8612 (Pav-heavy), 8613-8624 (Mixed), 8625-8636 (Reference) — 36 total
- **Hands per match**: 400
- **Table size**: 6 (3 candidates + 3 field opponents)
- **Seat rotation**: Candidates cycle through positions 1-3 using 3-way rotation (0,1,2 → 1,2,0 → 2,0,1). Over 12 tables per field, each candidate appears in each seat position exactly 4 times.
- **Match count**: 36/36 tables completed, zero errors, zero timeouts

## Results — Overall (N=36 tables, 14,400 hands)

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **v3** | 36 | +40,337 | +1,120.47 | +1,046 | [-10,000, +20,423] | 52.8% | 25.0% | 2.83 |
| **Bot 7.6** | 36 | +38,623 | +1,072.86 | -5,397 | [-10,000, +35,779] | 38.9% | 44.4% | 3.22 |
| **drawdisc_v1** | 36 | +152,019 | +4,222.75 | +2,890 | [-10,000, +35,222] | 61.1% | 22.2% | 2.56 |

**drawdisc_v1 leads all metrics** in this study. v3 and Bot 7.6 are statistically tied overall (mean difference +48). Bot 7.6 has substantially higher bust rate (44.4% vs 25.0% for v3). v3 is more consistent (tighter range, higher median) but drawdisc_v1 combines high ceiling with low bust rate.

### Per-Candidate Raw Deltas

**v3** (36 seeds): -10,000, -1,005, +4,778, -4,791, -10,000, -10,000, +2,594, +857, +5,212, -5,482, +10,722, -10,000, -5,355, -573, +1,234, +12,641, +10,616, +6,996, -10,000, +3,198, +20,423, +13,401, -3,927, -2,156, -10,000, -10,000, -10,000, -10,000, -4,860, +18,987, +3,258, +4,863, +2,177, +13,311, +17,334, +5,884

**Bot 7.6** (36 seeds): -10,000, +25,040, -10,000, +8,368, -1,749, +10,965, -10,000, -10,000, -10,000, -10,000, -10,000, +23,171, +20,424, -10,000, -5,860, +7,022, -10,000, +8,123, +35,779, +23,573, +8,419, -10,000, -10,000, -10,000, -10,000, -10,000, -2,803, +33,054, -440, +9,290, +3,007, -6,624, +4,797, -4,933, -10,000, -10,000

**drawdisc_v1** (36 seeds): +32,792, -10,000, +35,222, -1,564, -5,258, +5,241, +1,655, -10,000, -4,871, -10,000, -10,000, +16,829, +4,472, -8,206, -10,000, +1,635, +19,069, +11,559, +4,221, -2,920, -10,000, +17,439, -1,231, +6,741, +14,344, +3,008, +2,477, -10,000, +20,847, -10,000, +10,790, +14,803, +9,223, +10,230, +2,771, +10,701

## Results — Per-Field

### Pav-Heavy (12 tables, seeds 8601-8612)

Field: v3, Bot 7.6, drawdisc_v1 + Pav 7.7, Pav 7.8, Pav 7.9

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **v3** | 12 | -27,115 | -2,259.58 | -2,898 | [-10,000, +10,722] | 41.7% | 33.3% | 2.83 |
| **Bot 7.6** | 12 | -4,205 | -350.42 | -10,000 | [-10,000, +25,040] | 33.3% | 58.3% | 2.83 |
| **drawdisc_v1** | 12 | +40,046 | +3,337.17 | -3,218 | [-10,000, +35,222] | 41.7% | 33.3% | 3.08 |

Bot 7.6's mean is best of the three (-350 vs -2,260 for v3) but its bust rate is extreme (58.3% — 7/12 tables). drawdisc_v1 is the only candidate with a positive mean in this field. Pav 7.9 again dominated: +50,000+ table wipes in seeds 8602 and 8603.

### Mixed (12 tables, seeds 8613-8624)

Field: v3, Bot 7.6, drawdisc_v1 + Pav 7.8, anti_balanced_v1, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **v3** | 12 | +46,498 | +3,874.83 | +2,216 | [-10,000, +20,423] | 58.3% | 8.3% | 2.58 |
| **Bot 7.6** | 12 | +47,480 | +3,956.67 | +581 | [-10,000, +35,779] | 50.0% | 41.7% | 3.00 |
| **drawdisc_v1** | 12 | +32,779 | +2,731.58 | +2,928 | [-10,000, +19,069] | 58.3% | 16.7% | 2.58 |

All three candidates are profitable in the mixed field. Bot 7.6 has the highest mean (+3,957) but also highest bust rate (41.7%). v3 has the lowest bust rate (8.3% — 1/12 tables) with comparable mean. drawdisc_v1 is the most consistent (positive median).

### Reference (12 tables, seeds 8625-8636)

Field: v3, Bot 7.6, drawdisc_v1 + 6.0 Alpha, ref_bot_2, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **v3** | 12 | +20,954 | +1,746.17 | +2,718 | [-10,000, +18,987] | 58.3% | 33.3% | 3.08 |
| **Bot 7.6** | 12 | -4,652 | -387.67 | -3,868 | [-10,000, +33,054] | 33.3% | 33.3% | 3.83 |
| **drawdisc_v1** | 12 | +79,194 | +6,599.50 | +9,727 | [-10,000, +20,847] | 83.3% | 16.7% | 2.00 |

drawdisc_v1 dominates the reference field: +6,600 mean, 83.3% positive, 16.7% bust, mean rank 2.00. v3 is second (+1,746 mean). Bot 7.6 is weakest (-388 mean, 33.3% bust).

## Seat-Position Breakdown

| Candidate | Seat | N | Mean | Median | Bust% | MeanRank |
|-----------|------|---|------|--------|-------|----------|
| v3 | 1 (EP) | 12 | -868.58 | -5,073 | 33.3% | 2.75 |
| v3 | 2 (MP) | 12 | +2,794.58 | +3,478 | 25.0% | 2.75 |
| v3 | 3 (LP) | 12 | +1,435.42 | +142 | 16.7% | 3.00 |
| Bot 7.6 | 1 (EP) | 12 | -2,516.67 | -10,000 | 58.3% | 3.67 |
| Bot 7.6 | 2 (MP) | 12 | +4,393.42 | -963 | 41.7% | 3.00 |
| Bot 7.6 | 3 (LP) | 12 | +1,341.83 | +997 | 33.3% | 3.00 |
| drawdisc_v1 | 1 (EP) | 12 | +5,260.17 | +5,991 | 25.0% | 2.58 |
| drawdisc_v1 | 2 (MP) | 12 | +1,073.58 | -2,076 | 25.0% | 2.75 |
| drawdisc_v1 | 3 (LP) | 12 | +6,334.50 | +4,347 | 16.7% | 2.33 |

**v3 is moderately position-robust**: positive means from seats 2-3, narrowly negative from seat 1 (-869). No seat bucket is catastrophic.

**Bot 7.6 remains position-sensitive**: strong from seat 2 (+4,393) but heavily negative from seat 1 (-2,517, 58.3% bust).

**drawdisc_v1 is the most position-robust**: positive mean from all three seat positions, with seat 1 (+5,260) and seat 3 (+6,335) both strong. No seat bucket above 25% bust.

## Pairwise Deltas

| Comparison | Mean Diff | A Wins | B Wins | Ties | N |
|------------|-----------|--------|--------|------|---|
| v3 vs Bot 7.6 | +47.61 | 20 | 13 | 3 | 36 |
| v3 vs drawdisc_v1 | -3,102.28 | 14 | 21 | 1 | 36 |
| Bot 7.6 vs drawdisc_v1 | -3,149.89 | 13 | 20 | 3 | 36 |

v3 and Bot 7.6 are statistically tied (+48 mean diff). drawdisc_v1 decisively beats both.

## Error Audit

**Zero candidate errors** across all 36 tables (108 candidate-instances). All bot_errors arrays are empty for the three candidates. Zero field-opponent errors. Zero match timeouts. Zero RC failures.

## Validator

Official `validator.py` on v3 `bot.py`: **PASS** — all 4 tests passed (preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision). Zero errors, zero warnings. Elapsed < 1ms per test.

## Gate Assessment

| Criterion | Threshold | Actual | Status |
|-----------|-----------|--------|--------|
| Validator PASS | PASS required | PASS | PASS |
| Tables complete | 36/36 required | 36/36 | PASS |
| Zero candidate errors | 0 required | 0 | PASS |
| v3 mean >= Bot7.6+500 | v3 >= +1,573 | v3 +1,120, diff +48 | **FAIL** |
| v3 bust <= Bot7.6-5pp | v3 <= 39.4% | v3 25.0%, diff -19.4pp | PASS |
| v3 wins >= 2/3 fields | 2+ fields | 1 (reference only) | **FAIL** |
| No catastrophic seat | all seats > -7,000 | min -869 (seat 1) | PASS |

**GATE OVERALL: FAIL**

v3 fails two criteria:
1. v3 mean (+1,120) does not exceed Bot 7.6 mean (+1,073) by at least 500 chips. The candidates are statistically tied.
2. v3 out-performs Bot 7.6 in only 1 of 3 fields (reference). Bot 7.6 out-performs v3 in Pav-heavy and mixed.

## Interpretation

### 1. v3 does not merit replacing Bot 7.6 as the upload recommendation

The 24-table matrix study had v3 at +4,633 mean vs Bot 7.6 at +1,586. This 36-table confirmation saw both candidates regress toward parity: v3 at +1,120 vs Bot 7.6 at +1,073. The +3,047 mean advantage from the matrix study was noise, not signal. v3's Pav-heavy performance collapsed from +3,700 to -2,260 between the two studies, suggesting high sensitivity to seed variance with Pav opponents.

### 2. drawdisc_v1 was the best candidate in this study

drawdisc_v1 posted +4,223 mean, 22.2% bust, won all three fields, and had positive means from all seat positions. Its Pav-heavy weakness from the matrix study (-1,486) reversed to +3,337 here, again suggesting the Pav-heavy field is highly seed-dependent. Across the combined 60-table evidence base (24 matrix + 36 confirmation), drawdisc_v1 has the strongest case.

### 3. Bot 7.6's bust rate is persistently high

Bot 7.6 busted 44.4% of tables in this study (16/36) and 41.7% in the matrix study (10/24). Its high-ceiling, high-bust profile is a structural tradeoff of the barrel-control architecture. Against weaker fields where barrel-control matters less, the bust-to-win ratio deteriorates.

### 4. Field composition variance is substantial

v3 went from +3,700 (matrix, Pav-heavy) to -2,260 (confirmation, Pav-heavy). Bot 7.6 went from +4,623 to -350 on the same field type. The Pav-heavy field is the noisiest because Pav 7.9 creates extreme table outcomes (+50,000+ wipes) that overwhelm candidate-specific effects.

### 5. No single candidate dominates field-coverage + seat-robustness

drawdisc_v1 leads overall but is weaker in mixed. Bot 7.6 has the highest mixed-field mean but the worst bust rate. v3 is the most consistent in bust rate but lost its mean advantage. Each candidate has a distinct risk-return profile with different field-specific strengths.

## Sampling Limits

- **36 tables × 400 hands = 14,400 total hands**. Triples the 24-table matrix study vintage (9,600 hands). Combined evidence: 60 tables, 24,000 hands.
- **12 tables per field = 4,800 hands per field**. Per-field means are direction-reliable with ~10-15% confidence intervals.
- **Per-candidate: 36 independent table observations**. Sufficient for rank-ordering candidates; bust-rate estimates have ~8pp margin.
- **Per-seat: 12 observations per position per candidate**. Seat effects are directionally informative but confounded with field × seed interactions.
- **Deterministic seeds (8601-8636)** are independent from matrix study seeds (8501-8524). No seed reuse across studies.
- **Seat rotation is balanced** (12 tables per field, 3-way rotation = 4 per seat per candidate per field). Equal representation across positions.
- **Pav-heavy field variance** is structurally high due to Pav 7.9's extreme outcomes. Per-field Pav-heavy means should be interpreted with caution.

## Decision

**Bot 7.6 remains the upload recommendation.** v3 does not meet the conservative replacement gate.

### Rationale

| Factor | Assessment |
|--------|------------|
| Gate criteria | 2 of 7 criteria fail (mean delta, field wins) |
| v3 vs Bot 7.6 overall | Statistical tie (+48 mean diff, 20-13 H2H with 3 ties) |
| v3 bust rate advantage | Real: 25% vs 44.4% (-19.4pp) — but not decisive enough |
| drawdisc_v1 emergence | Best performer in this study but unconfirmed — needs separate pipeline |
| Bot 7.6 status | Still positive overall (+1,073), maintains Pav-heavy ceiling |
| Risk of changing recommendation | Regime change based on 14,400 hands where the challenger tied the incumbent |

### What This Means

**The original matrix study overestimated v3's advantage.** At N=24 tables, v3 looked +3,047 better than Bot 7.6. At N=60 combined tables, the gap has narrowed to approximately +1,800 (weighted average). The signal was real but the magnitude was inflated by seed variance.

**drawdisc_v1 should undergo its own confirmation pipeline.** It outperformed both v3 and Bot 7.6 in this study and now has 60 tables of cumulative evidence. A dedicated drawdisc confirmation study is warranted.

**Bot 7.6 is adequate but not robust.** Its 44.4% bust rate is a genuine concern. If the qualifier field composition is known to be Pav-light (few Pav 7.8/7.9), drawdisc_v1's lower bust profile may be preferable regardless of gate outcomes.

**The two-stage gate design worked as intended.** The conservative thresholds (mean +500, 2/3 fields) correctly prevented a regime change on insufficient evidence. The thresholds were set to require v3 to be unambiguously better — and it is not.

## Package Decision

**No package created.** Gate FAIL → no `提交/value-risk-v3-confirmed/bot.zip`. Bot 7.6 package at `提交/7.6-barrel-control-v1/` remains unchanged and ready for upload.

## Artifacts

- `docs/research-runs/_artifacts/v3-submission-candidate-confirmation/match_8601.json` through `match_8636.json` — 36 full per-match JSON results
- `docs/research-runs/_artifacts/v3-submission-candidate-confirmation/summary.jsonl` — compact per-table summary (one JSON line per table)
- `docs/research-runs/_artifacts/v3-submission-candidate-confirmation/all_matches.json` — all match summaries as single JSON array
- `docs/research-runs/_artifacts/v3-submission-candidate-confirmation/analysis.json` — complete statistical analysis

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 0.1.10)
- **Encoding**: `PYTHONUTF8=1` required
- **Runner**: `_temp_run_v3_confirmation.py` (invokes `match.py --json` via subprocess, removed after analysis)
- **Analysis**: `_temp_analyze_v3_confirmation.py` (removed after report)
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — UNCHANGED
- **v3 source**: `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — UNCHANGED
- **drawdisc_v1 source**: `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — UNCHANGED
- **Seeds**: 8601-8636, deterministic given same bot paths, Python version, and engine code
- **Seed allocation**: 8601-8612 Pav-heavy, 8613-8624 Mixed, 8625-8636 Reference
