# Bot 5.2.7 Independent Route Direct Comparison — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~08:40 UTC+1 (BST)
- **Objective**: Run 12-table qualification-format head-to-head comparison of Bot5.2.7 (EV-pipeline architecture) against drawdisc_v1 (formula-based architecture), Bot7.6 (barrel control), and v3 (value-risk baseline) on fresh seeds 9101-9112. Gate Bot5.2.7 for larger confirmation only if validator PASS, zero errors, mean >= drawdisc-500, bust <= drawdisc, and meaningful signal.
- **Branch and HEAD**: `main` @ `35be5c0` (Audit Bot 5 independent route compliance)
- **Pre-run git status**: clean

## Background

Bot 11.x series (11.0/11.1/11.2) attempted to transplant individual Bot5 mechanisms into drawdisc_v1. All three were REJECTED — the Bot5→drawdisc bridge is confirmed closed. The Bot5 Independent Route Compliance Audit (same date) specified this 12-table comparison as Decision A: run Bot5.2.7 as a full independent architecture against drawdisc, rather than porting individual mechanisms. Bot5.2.7 passed local validator (4/4 tests, 0 errors).

This study completes that gate. Bot5.2.7 is the peak Bot5 version (+138,034 #2/24 Swiss) with GTO preflop charts, 11-dim Bayesian opponent model, EV pipeline, and light risk (variance + bust only).

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to engine dir):
  - `bots/mybot_5_2_7_submit` — Bot5.2.7 (EV pipeline, 4,672 lines bundled + data/)
  - `bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (draw discipline, 632 lines)
  - `bots/mybot_7_6_barrel_control_v1/bot.py` — Bot7.6 (barrel control, 767 lines)
  - `bots/mybot_value_risk_v3/bot.py` — v3 (value-risk baseline, 621 lines)
- **Field opponents** (benchmark-only, not self-authored):
  - Pav-heavy: `external_pav_skantbot7_8`, `external_pav_skantbot7_9`
  - Mixed: `mybot_anti_balanced_v1`, `logic_balanced`
  - Reference: `ref_bot_2`, `logic_balanced`

## Hypothesis

Bot5.2.7's EV-pipeline architecture (GTO charts + Bayesian opponent model + full EV calculation + risk assessment) should be competitive against drawdisc_v1's simple formula-based approach when run as an independent architecture. Prior Swiss results (+138,034 #2/24) suggest Bot5.2.7 has peak performance among the Bot5 lineage. However, the unknown field composition of the qualifier format introduces field-dependence risk — Bot5.2.7's 11-dim opponent model and complex pipeline may not calibrate well against unfamiliar opponents.

## Configuration

- **Seeds**: 9101-9104 (Pav-heavy), 9105-9108 (Mixed), 9109-9112 (Reference) — 12 total
- **Hands per match**: 400
- **Table size**: 6 (4 self-authored candidates + 2 field-specific benchmarks)
- **Seat rotation**: 4-way Latin square over seats 0-3; benchmarks fixed at seats 4-5. Each candidate appears in each of seats 0-3 exactly once per field (3 times per seat position overall).
- **Match count**: 12/12 tables completed, zero errors, zero timeouts

## Results — Overall (N=12 tables, 4,800 hands)

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.2.7** | 12 | -5,853 | -487.75 | -10,000 | [-10,000, +50,000] | 25.0% | 75.0% | 3.83 |
| **drawdisc_v1** | 12 | +101,655 | +8,471.25 | +2,616 | [-10,000, +45,914] | 58.3% | 33.3% | 2.58 |
| **Bot7.6** | 12 | +31,301 | +2,608.42 | -5,161 | [-10,000, +50,000] | 41.7% | 50.0% | 3.25 |
| **v3** | 12 | -6,582 | -548.50 | -5,486 | [-10,000, +31,954] | 41.7% | 50.0% | 2.92 |

**drawdisc_v1 dominates overall** (+8,471 mean, 58.3% positive, 33.3% bust). Bot5.2.7 is worst across nearly every metric: -488 mean, 25.0% positive, 75.0% bust, and worst mean rank (3.83). Bot7.6 is a distant second (+2,608 mean). v3 is close to Bot5.2.7 in mean (-549) but with substantially lower bust rate (50.0% vs 75.0%).

### Per-Candidate Raw Deltas

**Bot5.2.7** (12 seeds): +28,141, -10,000, +50,000, -10,000, -10,000, -10,000, +6,006, -10,000, -10,000, -10,000, -10,000, -10,000

**drawdisc_v1** (12 seeds): -10,000, +16,417, -10,000, +45,914, -6,199, +34,136, +2,490, -10,000, -10,000, +2,741, +24,985, +21,171

**Bot7.6** (12 seeds): +432, +1,011, -10,000, -10,000, -10,000, -10,000, +15,595, +50,000, -322, +24,585, -10,000, -10,000

**v3** (12 seeds): -10,000, -971, -10,000, -10,000, +12,063, +889, -10,000, -10,000, +31,954, +2,660, +6,823, -10,000

Bot5.2.7's profile is bimodal: 3 large wins (+28,141, +50,000, +6,006) but 9 busts. The two massive wins come in Pav-heavy field (seeds 9101, 9103). In Reference field, Bot5.2.7 busts all 4 tables — ranked last (6/6) in every Reference match.

## Results — Per-Field

### Pav-Heavy (4 tables, seeds 9101-9104)

Field: Bot5.2.7, drawdisc_v1, Bot7.6, v3 + Pav 7.8, Pav 7.9

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.2.7** | 4 | +58,141 | +14,535.25 | +9,071 | [-10,000, +50,000] | 50.0% | 50.0% | 2.75 |
| **drawdisc_v1** | 4 | +42,331 | +10,582.75 | +3,209 | [-10,000, +45,914] | 50.0% | 50.0% | 2.50 |
| **Bot7.6** | 4 | -18,557 | -4,639.25 | -4,784 | [-10,000, +1,011] | 50.0% | 50.0% | 3.25 |
| **v3** | 4 | -30,971 | -7,742.75 | -10,000 | [-10,000, -971] | 0.0% | 75.0% | 3.75 |

**Bot5.2.7 leads Pav-heavy** (+14,535 mean, mean rank 2.75) but with extreme variance: two massive wins (+28,141 at seed 9101, +50,000 at seed 9103) offset by two busts (-10,000 at seeds 9102, 9104). The +50,000 at seed 9103 is a full table sweep — all opponents busted and Bot5.2.7 took the maximum 60,000 chips. drawdisc_v1 is strong second (+10,583 mean) with similar bimodal distribution. Both candidates have 50% bust rate in this field. v3 is worst — busted 3/4 tables, zero positive tables.

### Mixed (4 tables, seeds 9105-9108)

Field: Bot5.2.7, drawdisc_v1, Bot7.6, v3 + anti_balanced_v1, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.2.7** | 4 | -23,994 | -5,998.50 | -10,000 | [-10,000, +6,006] | 25.0% | 75.0% | 3.75 |
| **drawdisc_v1** | 4 | +20,427 | +5,106.75 | -1,855 | [-10,000, +34,136] | 50.0% | 25.0% | 3.00 |
| **Bot7.6** | 4 | +45,595 | +11,398.75 | +2,798 | [-10,000, +50,000] | 50.0% | 50.0% | 3.00 |
| **v3** | 4 | -7,048 | -1,762.00 | -4,556 | [-10,000, +12,063] | 50.0% | 50.0% | 2.50 |

**Bot7.6 dominates Mixed** (+11,399 mean) with one massive win (+50,000 at seed 9108). drawdisc_v1 posts solid +5,107 mean with only 25% bust rate (lowest in this field). Bot5.2.7 wins only 1/4 tables (+6,006 at seed 9107) with 75% bust rate. The anti_balanced_v1 + logic_balanced combination appears particularly hostile to Bot5.2.7's EV pipeline.

### Reference (4 tables, seeds 9109-9112)

Field: Bot5.2.7, drawdisc_v1, Bot7.6, v3 + ref_bot_2, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.2.7** | 4 | -40,000 | -10,000.00 | -10,000 | [-10,000, -10,000] | 0.0% | 100.0% | 5.00 |
| **drawdisc_v1** | 4 | +38,897 | +9,724.25 | +11,956 | [-10,000, +24,985] | 75.0% | 25.0% | 2.25 |
| **Bot7.6** | 4 | +4,263 | +1,065.75 | -5,161 | [-10,000, +24,585] | 25.0% | 50.0% | 3.50 |
| **v3** | 4 | +31,437 | +7,859.25 | +4,742 | [-10,000, +31,954] | 75.0% | 25.0% | 2.50 |

**Bot5.2.7 catastrophically fails Reference**: 0.0% positive, 100.0% bust (4/4 tables), mean rank 5.00 — ranked last or second-to-last in every Reference table. **drawdisc_v1 dominates Reference** (+9,724 mean, 75% positive, 25% bust, mean rank 2.25) — consistent with drawdisc's established dominance in reference fields (0% bust in the drawdisc v1 confirmation study at 12 Reference tables). v3 is second (+7,859 mean). Bot7.6 is mixed.

The Reference field is the most diagnostic — against ref_bot_2 + logic_balanced, the ability to fold draws facing bets (drawdisc's core mechanism) provides more consistent value than Bot5.2.7's complex EV pipeline. Bot5.2.7's 11-dim opponent model and fold-probability ML model appear completely miscalibrated against these opponents, leading to systematic busts.

## Seat-Position Breakdown

| Candidate | Seat | N | Mean | Bust% |
|-----------|------|---|------|-------|
| Bot5.2.7 | 0 | 3 | +2,713.7 | 66.7% |
| Bot5.2.7 | 1 | 3 | -10,000.0 | 100.0% |
| Bot5.2.7 | 2 | 3 | +15,335.3 | 33.3% |
| Bot5.2.7 | 3 | 3 | -10,000.0 | 100.0% |
| drawdisc_v1 | 0 | 3 | +17,764.7 | 0.0% |
| drawdisc_v1 | 1 | 3 | -8,733.0 | 66.7% |
| drawdisc_v1 | 2 | 3 | +19,028.3 | 33.3% |
| drawdisc_v1 | 3 | 3 | +5,825.0 | 33.3% |
| Bot7.6 | 0 | 3 | -1,468.3 | 66.7% |
| Bot7.6 | 1 | 3 | +5,198.7 | 33.3% |
| Bot7.6 | 2 | 3 | -3,296.7 | 33.3% |
| Bot7.6 | 3 | 3 | +10,000.0 | 66.7% |
| v3 | 0 | 3 | -10,000.0 | 100.0% |
| v3 | 1 | 3 | -4,392.3 | 66.7% |
| v3 | 2 | 3 | +859.3 | 0.0% |
| v3 | 3 | 3 | +11,339.0 | 33.3% |

**Bot5.2.7 is extremely seat-sensitive**: seats 0 and 2 are profitable (+2,714 and +15,335 mean), but seats 1 and 3 are catastrophic (100% bust rate at both). This pattern — good from certain seats, instant bust from others — suggests the EV pipeline is highly sensitive to relative position. By contrast, drawdisc_v1 is relatively seat-robust: positive means from 3 of 4 seats, only seat 1 is negative.

**Small-sample alert**: Only 3 observations per candidate per seat (one per field). The seat-sensitivity signal should be treated as directional, not conclusive.

## Pairwise Deltas (Head-to-Head)

| Comparison | Mean Diff | A Wins | B Wins | Ties | N |
|------------|-----------|--------|--------|------|---|
| Bot5.2.7 vs drawdisc_v1 | -8,959.0 | 3 | 7 | 2 | 12 |
| Bot5.2.7 vs Bot7.6 | -3,096.2 | 2 | 5 | 5 | 12 |
| Bot5.2.7 vs v3 | +60.8 | 3 | 6 | 3 | 12 |

**Bot5.2.7 loses head-to-head vs all three other candidates**: -8,959 vs drawdisc, -3,096 vs Bot7.6, and effectively tied with v3 (+61). The "5 ties" vs Bot7.6 reflect mutual bust scenarios where both finish at -10,000.

### Pairwise by Field

| Comparison | Pav-heavy | Mixed | Reference |
|------------|-----------|-------|-----------|
| Bot5.2.7 vs drawdisc_v1 | **+3,952.5** (2-2-0) | -11,105.2 (1-2-1) | -19,724.2 (0-3-1) |
| Bot5.2.7 vs Bot7.6 | **+19,174.5** (2-1-1) | -17,397.2 (0-2-2) | -11,065.8 (0-2-2) |
| Bot5.2.7 vs v3 | **+22,278.0** (2-1-1) | -4,236.5 (1-2-1) | -17,859.2 (0-3-1) |

**Bot5.2.7 wins in Pav-heavy against all three opponents**, but loses in Mixed and Reference against all three. The Pav-heavy advantage is real — Bot5.2.7's EV pipeline handles Pav opponents better than any other candidate — but the Mixed and Reference disadvantages are so large they erase the Pav-heavy advantage entirely at the overall level.

## Field Sensitivity

| Field | Bot5.2.7 Mean | drawdisc_v1 Mean |
|-------|---------------|------------------|
| Pav-heavy | +14,535.2 | +10,582.8 |
| Mixed | -5,998.5 | +5,106.8 |
| Reference | -10,000.0 | +9,724.2 |

Bot5.2.7 field mean range: 24,535.2 (extreme). drawdisc field mean range: 5,476.0 (moderate).

Bot5.2.7 is the most field-sensitive candidate by a wide margin. It excels against Pav opponents (where its GTO charts and EV pipeline are well-calibrated) but collapses against Mixed and Reference fields. The Reference field collapse (100% bust) is particularly concerning — against weak opponents who don't bluff aggressively, Bot5.2.7's complex opponent model appears to systematically mis-calibrate, leading to over-aggression and busts.

drawdisc_v1 is the most field-robust candidate — profitable in all three fields (even Mixed at +5,107 mean, despite historic difficulty in mixed fields).

## Gate Criteria

| Criterion | Threshold | Value | Result |
|-----------|-----------|-------|--------|
| Validator PASS | Required | 4/4 tests, 0 errors | **PASS** |
| Table count | >=10 valid tables | 12/12 tables, 0 errors | **PASS** |
| Zero runtime errors | Required | 0 errors across 12 tables | **PASS** |
| Mean vs drawdisc | Bot5.2.7 mean >= drawdisc mean - 500 | -487.8 >= +7,971.2 | **FAIL** |
| Bust vs drawdisc | Bot5.2.7 bust rate <= drawdisc bust rate | 75.0% <= 33.3% | **FAIL** |
| Meaningful signal | mean +500 OR bust -5pp | neither | **FAIL** |

**ALL GATES: FAIL** (PASS + PASS + FAIL + FAIL + FAIL).

## Decision

### Decision A: REJECT — Bot5.2.7 independent route not viable

**Rationale:**

1. **Catastrophic gate failure**: Bot5.2.7 fails 3 of 5 gate criteria. Mean -488 vs drawdisc's +8,471 (gap of -8,959, far beyond the -500 tolerance). Bust rate 75.0% vs 33.3% (41.7pp gap).

2. **Extreme field sensitivity**: Bot5.2.7 wins Pav-heavy (+14,535 mean, beats all three opponents head-to-head) but catastrophically fails Reference (100% bust, last place in all 4 tables). The field mean range of 24,535 demonstrates that Bot5.2.7's performance is entirely determined by the opponent mix — a fatal flaw for an unknown-field submission.

3. **Reference field collapse mirrors Root C**: The lineage report identified "structural disadvantage vs simple formulas" as Root C of Bot5 failure. The Reference field — ref_bot_2 + logic_balanced, both simple formula bots — confirms this: Bot5.2.7's complex EV pipeline loses systematically to simple opponents. The 11-dim opponent model and ML fold-probability model are miscalibrated against these opponents, driving over-aggression and busts.

4. **Bust rate disqualifying**: 75.0% bust rate means Bot5.2.7 finishes near-last in 9 of 12 tables. This is not a marginal underperformance — it's a structural failure. A submission with 75% bust rate would be eliminated early in any qualifier format.

5. **Pav-heavy advantage is real but insufficient**: Bot5.2.7's +14,535 Pav-heavy mean is the best of any candidate in that field, confirming that the GTO charts + EV pipeline work well against Pav opponents. However, this single-field advantage cannot compensate for systematic failure in the other two fields — a submission must be field-robust, not field-dependent.

6. **Complexity confirmed as liability**: Bot5.2.7's 4,672 lines (bundled) vs drawdisc's 632 lines. The 7.4x code multiplier does not produce proportional performance improvement — it produces extreme field sensitivity and catastrophic bust rates in non-Pav fields. The Root C diagnosis (complexity ≠ good) is confirmed.

### Decision Matrix Outcome

Bot5.2.7 independent route is **REJECTED**. The bridge from Bot5→drawdisc was closed in Bot 11.x (all three mechanism transplants REJECTED). This study closes the reverse direction: running Bot5 as a standalone architecture against drawdisc is also non-viable. **drawdisc_v1 remains the primary submission candidate.**

## Small-Sample Limitations

This is a 12-table (4,800-hand) gate study — the minimum sufficient for a preliminary REJECT/PROMOTE decision. Limitations:

1. **Per-field N=4**: Only 4 tables per field type. Per-field statistics have wide confidence intervals.
2. **Per-seat N=3**: Only 3 observations per candidate per seat position.
3. **12 seeds**: The seed set is small enough that a single extreme outcome (+50,000 at seed 9103) meaningfully shifts Pav-heavy means.
4. **Benchmark selection**: Only 2 benchmarks per field (vs 3 in prior 36-table studies). The specific Pav 7.8 + 7.9 pairing may not represent all Pav opponents.
5. **No confirmation run**: Gate failure is decisive enough (75% bust, -8,959 mean diff) that a larger confirmation study would not change the decision.

## Evidence Sources

| Source | Path |
|--------|------|
| Bot5.2.7 Submit Mirror | `docs/official-fullhouse-engine/bots/mybot_5_2_7_submit/` |
| drawdisc_v1 | `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` |
| Bot7.6 | `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` |
| v3 | `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` |
| Bot5 Compliance Audit | `docs/research-runs/2026-06-01-bot-5-independent-route-compliance-audit.md` |
| drawdisc Package Report | `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md` |
| Bot5 Lineage Report | `docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md` |
| Bot 11.0 Build & Smoke | `docs/research-runs/2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md` |
| drawdisc Confirmation | `docs/research-runs/2026-06-01-drawdisc-v1-submission-candidate-confirmation.md` |

## Artifacts

- `docs/research-runs/_artifacts/bot-5-2-7-independent-direct-comparison/match_*.json` — 12 per-table results
- `docs/research-runs/_artifacts/bot-5-2-7-independent-direct-comparison/raw_results.json` — Aggregate raw results
- `docs/research-runs/_artifacts/bot-5-2-7-independent-direct-comparison/compute_metrics.py` — Metrics computation script
- `docs/research-runs/_artifacts/bot-5-2-7-independent-direct-comparison/run_comparison.py` — Match orchestration script

---

*Gate completed with 12 fresh-seed qualification-format tables. Bot5.2.7 independent route REJECTED. drawdisc_v1 primary submission candidate confirmed by elimination of the only remaining alternative architecture route.*
