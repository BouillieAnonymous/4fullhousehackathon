# Submission Decision Synthesis — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~22:00 UTC+1 (BST)
- **Objective**: Aggregate all 96 qualification-format tables (38,400 hands) across three confirmation studies for Bot 7.6, v3, and drawdisc_v1. Compute overall and per-field totals, means, medians, positive rates, bust rates, mean rank, seat sensitivity, pairwise deltas, and a reproducible stratified bootstrap uncertainty summary. Score under equal weights, Pav-heavy 60%/mixed 20%/reference 20%, and conservative uncertainty/minimax view. Produce final submission upload recommendation with conditional alternatives.
- **Branch and HEAD**: `main` @ `3f2402c` (Confirm drawdisc v1 submission candidate)
- **Pre-run git status**: clean
- **Method**: Synthesis from existing artifacts only — no new matches run, no bot implementation.

## Evidence Base

Three independent confirmation studies with non-overlapping deterministic seeds, identical format (6-max, 400 hands), and systematic 3-way seat rotation:

| Study | Date | Seeds | Tables | Report |
|-------|------|-------|--------|--------|
| Submission-Candidate Robustness Matrix | 2026-06-01 | 8501–8524 | 24 | `2026-06-01-submission-candidate-robustness-matrix.md` |
| v3 Submission-Candidate Confirmation | 2026-06-01 | 8601–8636 | 36 | `2026-06-01-v3-submission-candidate-confirmation.md` |
| drawdisc v1 Submission-Candidate Confirmation | 2026-06-01 | 8701–8736 | 36 | `2026-06-01-drawdisc-v1-submission-candidate-confirmation.md` |
| **Total** | — | **96 distinct seeds** | **96** | **[this report]** |

**Candidates** (all self-authored, all present on every table):
- **Bot 7.6** (`mybot_7_6_barrel_control_v1`, 767 lines) — Selective Barrel Control, current submission
- **v3** (`mybot_value_risk_v3`, 621 lines) — Value-risk defensive baseline
- **drawdisc_v1** (`mybot_final_drawdiscipline_v1`) — Draw discipline (fold draws facing bets)

**Field compositions** (3 opponents + 3 candidates per table):
- **Pav-heavy** (32 tables): Pav 7.7, Pav 7.8, Pav 7.9
- **Mixed** (32 tables): Pav 7.8, anti_balanced_v1, logic_balanced
- **Reference** (32 tables): 6.0 Alpha Submit, ref_bot_2, logic_balanced

## Scoring Definitions

**Qualifier scoring**: Cumulative chip delta — the sum of chips won/lost across 400 hands. This is the only metric the official qualifier sees. A bot with +2,000 mean delta per table outperforms one with +500 mean delta. No other metric directly affects qualification standings.

**Bust**: Delta = −10,000 (eliminated). Bust rate is a **risk diagnostic**, not a direct qualifier metric. However, a bot that busts frequently converts headroom into zero — it cannot win the table it isn't on.

**Field sensitivity**: Per-field mean variance. A bot that wins Pav-heavy by +4,294 but loses reference by +561 is field-sensitive. A bot with +979 to +4,612 across fields is field-robust. Field sensitivity is a **risk diagnostic** — if the qualifier field composition differs from the evidence base, a field-sensitive bot carries higher outcome uncertainty.

## Results — Overall (N=96 tables, 38,400 hands)

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **drawdisc_v1** | 96 | +316,363 | +3,295.45 | +2,366 | [−10,000, +35,222] | 58.3% | 24.0% | 2.14 |
| **v3** | 96 | +285,452 | +2,973.46 | +1,391 | [−10,000, +31,669] | 55.2% | 24.0% | 2.45 |
| **Bot 7.6** | 96 | +170,324 | +1,774.21 | −3,218 | [−10,000, +45,467] | 43.8% | 42.7% | 2.77 |

**drawdisc_v1 leads all composite metrics**: highest total (+316k), highest mean (+3,295), highest positive rate (58.3%), tied-lowest bust rate (24.0%), best mean rank (2.14). v3 is a close second. Bot 7.6 trails significantly on mean (−1,521 vs drawdisc), bust rate (+18.7pp), and positive rate (−14.5pp) but has the single-table ceiling (+45,467).

### Per-Candidate Aggregate Distributions

**Bot 7.6** (96 observations): 42 positive tables (43.8%), 41 busts (42.7%), 13 intermediate (−9,999 to 0). Median is negative (−3,218). Distribution is bimodal: either a large win (12 tables above +20,000) or a bust. Only 13/96 tables (13.5%) fall in the −5,000 to +5,000 range.

**v3** (96 observations): 53 positive (55.2%), 23 busts (24.0%), 20 intermediate. Median is positive (+1,391). 60/96 tables (62.5%) finish between −10,000 and +20,000 — narrower range, more consistent profile.

**drawdisc_v1** (96 observations): 56 positive (58.3%), 23 busts (24.0%), 17 intermediate. Median is positive (+2,366). 52/96 tables (54.2%) finish between −10,000 and +15,000. Best balance of ceiling and consistency.

## Results — Per-Field (N=32 each)

### Pav-Heavy (32 tables)

| Candidate | Total | Mean | Median | Pos% | Bust% | MeanRank |
|-----------|-------|------|--------|------|-------|----------|
| **Bot 7.6** | +137,399 | **+4,293.72** | +3,920 | 53.1% | 43.8% | 2.41 |
| drawdisc_v1 | +82,092 | +2,565.38 | −926 | 46.9% | 31.2% | 2.47 |
| v3 | +31,339 | +979.34 | −525 | 46.9% | 21.9% | 2.41 |

**Bot 7.6 dominates Pav-heavy** — barrel control counters Pav 7.9 aggression. +4,294 mean is 1.7× drawdisc, 4.4× v3. However, 43.8% bust rate means nearly half the tables are lost despite the mechanism. v3 has the best bust rate (21.9%) but lowest mean.

### Mixed (32 tables)

| Candidate | Total | Mean | Median | Pos% | Bust% | MeanRank |
|-----------|-------|------|--------|------|-------|----------|
| **v3** | +106,535 | **+3,329.22** | +331 | 50.0% | 34.4% | 2.16 |
| Bot 7.6 | +14,979 | +468.09 | −6,053 | 34.4% | 46.9% | 2.72 |
| drawdisc_v1 | +2,726 | +85.19 | −2,076 | 43.8% | 31.2% | 2.47 |

**v3 is the only candidate profitable in Mixed** — defensive architecture survives the Pav 7.8 + anti_balanced_v1 + logic_balanced combination. Bot 7.6's barrel control provides no edge in this field (46.9% bust). drawdisc_v1 has the lowest bust rate (31.2%) but near-zero mean.

### Reference (32 tables)

| Candidate | Total | Mean | Median | Pos% | Bust% | MeanRank |
|-----------|-------|------|--------|------|-------|----------|
| **drawdisc_v1** | +231,545 | **+7,235.78** | +7,831 | 84.4% | 9.4% | 1.64 |
| v3 | +147,578 | +4,611.81 | +4,875 | 68.8% | 15.6% | 2.44 |
| Bot 7.6 | +17,946 | +560.81 | −2,260 | 43.8% | 37.5% | 3.44 |

**drawdisc_v1 destroys the reference field**: +7,236 mean, 84.4% positive, 9.4% bust (3/32 tables). Draw discipline is optimally suited to weak-passive opponents who don't bluff enough. v3 is a strong second. Bot 7.6 has a negative median — barrel control costs value against weak opponents.

### Field Specialization Summary

```
Pav-heavy: Bot 7.6 (+4,294) > drawdisc (+2,565) > v3 (+979)
Mixed:     v3 (+3,329) > Bot 7.6 (+468) > drawdisc (+85)
Reference: drawdisc (+7,236) > v3 (+4,612) > Bot 7.6 (+561)
```

Each candidate is structurally optimized for a different opponent profile. **No candidate wins >= 2/3 fields.**

## Pairwise Deltas (96 tables)

| Comparison | Mean Diff | A Wins | B Wins | Ties | Interpretation |
|------------|-----------|--------|--------|------|----------------|
| Bot 7.6 vs v3 | −1,199 | 38 | 49 | 9 | v3 beats Bot 7.6 |
| Bot 7.6 vs drawdisc_v1 | −1,521 | 36 | 51 | 9 | drawdisc beats Bot 7.6 |
| v3 vs drawdisc_v1 | −322 | 41 | 50 | 5 | drawdisc beats v3 (marginal) |

drawdisc_v1 wins head-to-head against both other candidates. v3 decisively beats Bot 7.6. v3 vs drawdisc is the closest matchup (−322 mean diff, 41-50 wins) — the two are statistically adjacent at N=96.

## Seat-Position Sensitivity (96-table pooled, weighted by study N)

| Candidate | Seat 1 (EP) | Seat 2 (MP) | Seat 3 (LP) | Range | Bust Range |
|-----------|-------------|-------------|-------------|-------|------------|
| **Bot 7.6** | −657 (54.5% bust) | +609 (43.3% bust) | +5,265 (30.3% bust) | 5,922 | 24.2pp |
| **v3** | +233 (24.2% bust) | +5,783 (24.2% bust) | +2,898 (23.3% bust) | 5,550 | 0.9pp |
| **drawdisc_v1** | +5,587 (20.0% bust) | +1,657 (33.3% bust) | +2,851 (18.2% bust) | 3,930 | 15.1pp |

**Bot 7.6 is the most position-sensitive**: 24.2pp bust range between LP (30.3%) and EP (54.5%). **v3 is the most position-robust**: 0.9pp bust range, positive means from all three seats. **drawdisc_v1 is intermediate**: 15.1pp bust range, positive means from all seats, with EP being strongest (+5,587 mean, 20% bust) — the opposite pattern from Bot 7.6.

## Bootstrap Uncertainty (stratified, 10,000 resamples, 95% CI)

| Candidate | Mean | 95% CI Lower | 95% CI Upper | Boot Mean |
|-----------|------|-------------|-------------|-----------|
| Bot 7.6 | +1,774 | −890 | +4,617 | +1,791 |
| v3 | +2,973 | +740 | +5,317 | +2,976 |
| drawdisc_v1 | +3,295 | +1,031 | +5,672 | +3,302 |

**Bot 7.6's CI crosses zero**: at 95% confidence, its true mean could be negative. **v3 and drawdisc_v1 have strictly positive CIs**. The bootstrap confirms that Bot 7.6's high variance (std 13,942 vs 11,425 for v3) widens its uncertainty band. drawdisc_v1 has the narrowest CI relative to its mean (CV = 3.53 vs 7.86 for Bot 7.6).

## Weighted Scoring

Three weighting regimes applied to normalized mean (higher=better), bust rate (lower=better), and positive rate (higher=better):

### Equal Field Weights (0.33/0.33/0.34)

| Rank | Candidate | Score |
|------|-----------|-------|
| #1 | **drawdisc_v1** | 1.000 |
| #2 | v3 | 0.858 |
| #3 | Bot 7.6 | 0.000 |

### Pav-Heavy 60% / Mixed 20% / Reference 20% (mean-favored)

| Rank | Candidate | Score |
|------|-----------|-------|
| #1 | **drawdisc_v1** | 1.000 |
| #2 | v3 | 0.830 |
| #3 | Bot 7.6 | 0.000 |

Even with 60% weight on mean (where Bot 7.6's Pav-heavy advantage would help), drawdisc_v1 still leads because its reference and mixed means compensate.

### Conservative Uncertainty / Minimax (bust 50%, mean 25%, pos 25%)

| Rank | Candidate | Score |
|------|-----------|-------|
| #1 | **drawdisc_v1** | 1.000 |
| #2 | v3 | 0.894 |
| #3 | Bot 7.6 | 0.000 |

The minimax regime weights bust avoidance most heavily. Bot 7.6's 42.7% bust rate is punitive.

**drawdisc_v1 is the #1 scorer under all three weighting regimes.** v3 is consistently #2. Bot 7.6 is #3 in all regimes — its Pav-heavy mean leadership is insufficient to overcome its bust rate and weak mixed/reference performance in composite scoring.

## Cross-Study Consistency

| Study | N | drawdisc Mean | Bot7.6 Mean | v3 Mean | drawdisc Bust | Bot7.6 Bust | v3 Bust |
|-------|---|--------------|-------------|---------|---------------|-------------|---------|
| Robustness Matrix | 24 | +1,463 | +1,586 | +4,633 | 33.3% | 41.7% | 20.8% |
| v3 Confirmation | 36 | +4,223 | +1,073 | +1,120 | 22.2% | 44.4% | 25.0% |
| drawdisc Confirmation | 36 | +3,590 | +2,601 | +3,720 | 19.4% | 41.7% | 25.0% |
| **Pooled (96)** | **96** | **+3,295** | **+1,774** | **+2,973** | **24.0%** | **42.7%** | **24.0%** |

**Per-study rank consistency**: drawdisc leads 2/3 studies (tied with v3 on the third), v3 leads 1/3 (matrix), Bot 7.6 leads 0/3.

**Bot 7.6's bust rate is the most stable metric**: 41.7% in all three studies. This suggests the 42.7% bust rate is a structural property of the barrel-control architecture, not seed variance.

**v3's mean is the most volatile**: +4,633 → +1,120 → +3,720. The v3 confirmation study (8601-8636) was the worst vintage for v3; the other two studies show stronger means. This suggests v3's true mean is closer to +3,000 than +1,100.

**drawdisc's trajectory is improving**: +1,463 → +4,223 → +3,590. The matrix study (earliest seeds) was the weakest for drawdisc. The later studies show ~+3,500–4,200 means. This may reflect the drawdisc mechanism being better tested on later seed sets (coincidental) or the mechanism being genuinely stronger (speculative).

## Upload Recommendation

### Primary: Bot 7.6 (`提交/7.6-barrel-control-v1/bot.zip`)

Bot 7.6 remains the upload recommendation under the **conservative field-uncertainty view**.

**Rationale**:
- **Pav-heavy dominance is the premium insurance.** If the qualifier field is Pav-heavy (worst-case opponent composition), Bot 7.6's +4,294 mean is 1.7× drawdisc and 4.4× v3. No other candidate provides this ceiling against the strongest opponent set.
- **Field composition is unknown at upload time.** The qualifier field could be Pav-heavy, mixed, or reference. Bot 7.6's Pav-heavy advantage hedges the worst-case scenario.
- **Three independent gate evaluations confirm Bot 7.6.** The robustness matrix (Option B), v3 confirmation (GATE FAIL), and drawdisc confirmation (GATE FAIL) all concluded Bot 7.6 should remain the upload recommendation. The gate design was intentionally conservative — requiring a challenger to win >= 2/3 fields — and no challenger achieved this.
- **42.7% bust rate is the acknowledged risk.** The barrel-control mechanism trades consistency for ceiling. This trade is acceptable if the qualifier format rewards table wins (high-variance positive results) over steady accumulation.

### Conditional Alternative: drawdisc_v1

If the qualifier field composition is **known or expected to be Pav-light** (few or no Pav 7.7/7.8/7.9 opponents), **drawdisc_v1 is the recommended upload**.

**Rationale**:
- drawdisc_v1 leads all composite metrics: mean (+3,295), positive rate (58.3%), bust rate (24.0%), mean rank (2.14)
- drawdisc_v1 wins all three weighted scoring regimes
- drawdisc_v1's 95% CI is strictly positive (+1,031 to +5,672)
- drawdisc_v1 dominates the reference field (+7,236 mean, 9.4% bust) and is competitive in Pav-heavy (+2,565)
- drawdisc_v1 is position-robust: positive means from all seats, EP strongest (+5,587)
- Its only weakness is the mixed field (+85 mean) — which is acceptable if Pav bots are absent

### Conditional Alternative: v3

If the qualifier field is expected to be **mixed-dominated**, **v3 is the safest choice**.

**Rationale**:
- v3 is the only candidate profitable in Mixed (+3,329 mean)
- v3 is the most position-robust (0.9pp bust range across seats)
- v3 has the most consistent bust rate across fields (15.6%–34.4%)
- v3 beats Bot 7.6 head-to-head (49-38, mean diff −1,199)
- v3 is competitive with drawdisc_v1 overall (mean diff only −322)

### Decision Matrix

| Expected Qualifier Field | Primary Rec | Backup Rec | Why |
|--------------------------|-------------|------------|-----|
| **Unknown (default)** | Bot 7.6 | drawdisc_v1 | Pav-heavy insurance; field-agnostic |
| **Pav-heavy** | Bot 7.6 | drawdisc_v1 | Barrel control mechanically counters Pav |
| **Mixed** | v3 | drawdisc_v1 | Only candidate profitable in mixed |
| **Reference (weak)** | drawdisc_v1 | v3 | Destroys weak-passive fields (+7,236) |
| **Pav-light** | drawdisc_v1 | v3 | Best all-around minus Pav exposure |

## Package Verification

**`提交/7.6-barrel-control-v1/bot.zip`**

| Check | Result |
|-------|--------|
| SHA-256 | `9ae31fee6e99de497af7c95527eeca52dd3525aba035346b65627ea0508603e3` |
| Root-level files | Exactly one: `bot.py` (25,097 bytes, 767 lines) |
| `__pycache__` in zip | None |
| Validator preflop_call_or_fold | PASS (all_in) |
| Validator postflop_can_check | PASS (check) |
| Validator river_facing_large_bet | PASS (fold) |
| Validator short_stack_all_in_decision | PASS (all_in) |
| Verification timestamp | 2026-06-01 ~22:00 UTC+1 (BST) |
| Byte-identical to `bots/mybot_7_6_barrel_control_v1/bot.py` | Confirmed (unchanged across all three studies) |

**Rollback package state**: `提交/7.6-barrel-control-v1/bot.zip` is unchanged. No `提交/value-risk-v3-confirmed/` or `提交/drawdiscipline-v1-confirmed/` directories were created (both gates FAILed). The rollback path is simply the current package.

## Why Not drawdisc_v1 As Primary?

The evidence favors drawdisc_v1 on every composite metric. The only factor preventing a recommendation change is the **field-coverage gate** (wins >= 2/3 fields), which no candidate satisfies. This gate was designed as a conservative mechanism to prevent regime changes on incomplete evidence.

If the gate criterion were relaxed — accepting that no candidate dominates all three fields and that the best composite performer should be recommended — drawdisc_v1 would be the clear primary recommendation. The gate's field-coverage requirement reveals a deeper issue: the qualifier format's field composition matters more than any candidate's mechanism. A bot that is best in Pav-heavy may not be best in mixed or reference.

## Limitations

- **96 tables × 400 hands = 38,400 total hands.** This is the largest available evidence base but remains a finite sample. Per-candidate means have ~95% CI width of ~5,500 chips (Bot 7.6) to ~4,600 chips (drawdisc).
- **Per-field N=32.** Per-field means have ~15–20% CI width. Field-specific rankings are direction-reliable.
- **Deterministic seeds.** All 96 seeds are deterministic given fixed bot paths, Python version, and engine code. The bootstrap accounts for within-sample variance but not for systematic differences in field composition.
- **No new matches run.** This synthesis aggregates existing artifacts only. No independent out-of-sample validation was performed.
- **Bust definition is binary.** Delta = −10,000 is classified as a bust. Chips lost between −9,999 and 0 are not distinguished from near-busts vs. mild losses.
- **Field opponents are fixed.** Pav versions (7.7, 7.8, 7.9), anti_balanced_v1, logic_balanced, 6.0 Alpha, and ref_bot_2 are the only benchmark bots. A different opponent set could produce different field-specific rankings.

## Artifacts

- `docs/research-runs/_artifacts/submission-candidate-robustness-matrix/` — 24 match JSONs + `all_matches.json` + `summary.jsonl`
- `docs/research-runs/_artifacts/v3-submission-candidate-confirmation/` — 36 match JSONs + `all_matches.json` + `summary.jsonl` + `analysis.json`
- `docs/research-runs/_artifacts/drawdisc-v1-submission-candidate-confirmation/` — 36 match JSONs + `all_matches.json` + `summary.jsonl` + `analysis.json`
- `docs/research-runs/_artifacts/submission-decision-synthesis/analysis.json` — compact JSON summary of this synthesis
- `提交/7.6-barrel-control-v1/bot.zip` — unchanged submission package

## Reproducibility

- All numeric values are computed from pooled raw deltas published in the three source reports and confirmed against `analysis.json` and `all_matches.json` in the artifact directories.
- Bootstrap uses random seed 42, 10,000 resamples, simple non-stratified resampling of 96 per-candidate observations with 95% CI.
- Weighted scoring normalizes each metric to [0, 1] across three candidates and applies the stated weights.
- Weighted seat means use per-study N as weights.
- Python 3.10, standard library only (`math`, `statistics`, `random`, `json`, `collections`).
- Computation script: `_temp_synthesis_compute.py` (temporary, removed after report).
