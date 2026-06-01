# Bot 5.3.4 Independent Route Direct Comparison — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~12:30 UTC+1 (BST)
- **Objective**: Complete Bot5 architecture evaluation by running 12-table qualification-format direct comparison of Bot5.3.4 (parameter-tuned EV-pipeline architecture) against drawdisc_v1 (formula-based architecture), Bot7.6 (barrel control), and v3 (value-risk baseline) on fresh seeds 9201-9212. Gate Bot5.3.4 for larger confirmation only if validator PASS, zero errors, mean >= drawdisc-500, bust <= drawdisc, and meaningful signal.
- **Branch and HEAD**: `main` @ `31f75b8` (Compare Bot 5.2.7 independent route)
- **Pre-run git status**: clean

## Background

Bot 5.2.7 independent route was REJECTED (same date): 12 tables, mean -488 vs drawdisc +8,471, bust 75.0%, extreme field sensitivity (+14,535 Pav-heavy, -10,000 Reference 100% bust). Bot5.3.4 is the second Bot5 peak candidate, representing the parameter-tuned architecture (+48,499 #1/101 Swiss via E1-E6 ablation tuning of the 5.3.3 base). The compliance audit identified Bot5.3.4 as architecturally bloaty (Pav 7.9 port: river MDF/V2B, barrel exploit, match standing, cold-start caution, reraise blending) but structurally compliant.

This study completes the Bot5 architecture evaluation — both peak candidates (5.2.7 clean architecture, 5.3.4 parameter-tuned architecture) are independently tested against the drawdisc_v1 baseline.

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to engine dir):
  - `bots/mybot_5_3_4_submit` — Bot5.3.4 (EV pipeline, 5,381 lines bundled + data/)
  - `bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (draw discipline, 632 lines)
  - `bots/mybot_7_6_barrel_control_v1/bot.py` — Bot7.6 (barrel control, 767 lines)
  - `bots/mybot_value_risk_v3/bot.py` — v3 (value-risk baseline, 621 lines)
- **Field opponents** (benchmark-only, not self-authored):
  - Pav-heavy: `external_pav_skantbot7_8`, `external_pav_skantbot7_9`
  - Mixed: `mybot_anti_balanced_v1`, `logic_balanced`
  - Reference: `ref_bot_2`, `logic_balanced`

## Hypothesis

Bot5.3.4's parameter-tuned architecture (rescued from -30k to +48k in 101-bot Swiss through E1-E6 ablation) may show different field sensitivity than 5.2.7's clean architecture. The Pav 7.9 port features (river MDF/V2B, barrel exploit, match standing awareness, cold-start caution) may provide better calibration against non-Pav opponents, potentially reducing the extreme Pav-only dependency seen in 5.2.7. However, the same Root C diagnosis (complexity disadvantage vs simple formulas) should still apply — the Reference field remains the acid test.

## Configuration

- **Seeds**: 9201-9204 (Pav-heavy), 9205-9208 (Mixed), 9209-9212 (Reference) — 12 total
- **Hands per match**: 400
- **Table size**: 6 (4 self-authored candidates + 2 field-specific benchmarks)
- **Seat rotation**: 4-way Latin square over seats 0-3; benchmarks fixed at seats 4-5. Each candidate appears in each of seats 0-3 exactly once per field (3 times per seat position overall).
- **Match count**: 12/12 tables completed, zero errors, zero timeouts

## Results — Overall (N=12 tables, 4,799 hands)

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.3.4** | 12 | -983 | -81.92 | -10,000 | [-10,000, +50,000] | 33.3% | 66.7% | 2.58 |
| **drawdisc_v1** | 12 | +4,625 | +385.42 | -6,441 | [-10,000, +33,131] | 33.3% | 50.0% | 2.25 |
| **Bot7.6** | 12 | +12,481 | +1,040.08 | -10,000 | [-10,000, +25,795] | 41.7% | 58.3% | 2.58 |
| **v3** | 12 | -10,620 | -885.00 | -10,000 | [-10,000, +36,650] | 25.0% | 58.3% | 2.58 |

**Bot5.3.4 is marginally negative** (-82 mean) with 66.7% bust rate. drawdisc_v1 posts a modest +385 mean but with 50% bust — unusually poor for drawdisc (historically +3,295 to +8,471 mean in larger studies). Bot7.6 leads overall at +1,040 mean but with 58.3% bust. The field in this seed set appears broadly hostile — only Bot7.6 posts a positive mean above +500, and all candidates show elevated bust rates.

Key observation: Bot5.3.4's mean (-82) is much closer to drawdisc (+385) than 5.2.7 was (-488 vs +8,471). The gap of -467 is within the -500 tolerance — a dramatic improvement over 5.2.7's -8,959 gap. However, the 66.7% bust rate remains disqualifying.

### Per-Candidate Raw Deltas

**Bot5.3.4** (12 seeds): -10,000, +5,844, -10,000, +16,304, +50,000, -10,000, +6,869, -10,000, -10,000, -10,000, -10,000, -10,000

**drawdisc_v1** (12 seeds): -10,000, -10,000, +17,349, -10,000, -10,000, -10,000, +33,131, +15,032, -2,882, -10,000, -519, +2,514

**Bot7.6** (12 seeds): +9,816, -10,000, -10,000, -10,000, -10,000, -10,000, -10,000, +11,936, -10,000, +13,275, +21,659, +25,795

**v3** (12 seeds): -10,000, -10,000, -3,578, -10,000, -10,000, -10,000, -10,000, -10,000, +36,650, +25,547, +6,735, -5,974

Bot5.3.4 profile: 4 positive tables (3 large wins: +5,844, +16,304, +50,000, +6,869), 8 busts. The +50,000 at seed 9205 (Mixed r0) is a full table sweep. Unlike 5.2.7 (which had 2 huge Pav-heavy wins), Bot5.3.4's wins are split between Pav-heavy (2 wins) and Mixed (2 wins). Reference: 4/4 busts — same catastrophic pattern as 5.2.7.

## Results — Per-Field

### Pav-Heavy (4 tables, seeds 9201-9204)

Field: Bot5.3.4, drawdisc_v1, Bot7.6, v3 + Pav 7.8, Pav 7.9

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.3.4** | 4 | +2,148 | +537.00 | -2,078 | [-10,000, +16,304] | 50.0% | 50.0% | 2.50 |
| **drawdisc_v1** | 4 | -12,651 | -3,162.75 | -10,000 | [-10,000, +17,349] | 25.0% | 75.0% | 2.50 |
| **Bot7.6** | 4 | -20,184 | -5,046.00 | -10,000 | [-10,000, +9,816] | 25.0% | 75.0% | 3.00 |
| **v3** | 4 | -33,578 | -8,394.50 | -10,000 | [-10,000, -3,578] | 0.0% | 75.0% | 3.25 |

**Bot5.3.4 is best in Pav-heavy** (+537 mean, mean rank 2.50 1st-tied) — a stark contrast to 5.2.7's +14,535 Pav-heavy dominance. Bot5.3.4 wins 2/4 tables but with only moderate magnitude (+5,844, +16,304). drawdisc_v1 is worst among candidates (-3,163). v3 busts 3/4 and is never positive. The Pav 7.9 port features in 5.3.4 (river MDF/V2B, barrel exploit) appear to have DILUTED rather than enhanced Pav-heavy performance — 5.2.7's clean GTO pipeline was +14,535 in this same field with the same Pav opponents, while 5.3.4's feature-rich pipeline manages only +537.

### Mixed (4 tables, seeds 9205-9208)

Field: Bot5.3.4, drawdisc_v1, Bot7.6, v3 + anti_balanced_v1, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.3.4** | 4 | +36,869 | +9,217.25 | -1,566 | [-10,000, +50,000] | 50.0% | 50.0% | 1.75 |
| **drawdisc_v1** | 4 | +28,163 | +7,040.75 | +2,516 | [-10,000, +33,131] | 50.0% | 50.0% | 1.75 |
| **Bot7.6** | 4 | -18,064 | -4,516.00 | -10,000 | [-10,000, +11,936] | 25.0% | 75.0% | 3.00 |
| **v3** | 4 | -40,000 | -10,000.00 | -10,000 | [-10,000, -10,000] | 0.0% | 100.0% | 3.75 |

**Bot5.3.4 dominates Mixed** (+9,217 mean, mean rank 1.75) — a dramatic reversal from 5.2.7's -5,999 Mixed performance. This is the most important difference between the two Bot5 candidates. Bot5.3.4's parameter tuning (E1-E6 ablation, balanced_risk_factor=0.50, cold-start caution) appears to have successfully calibrated against anti_balanced_v1 + logic_balanced — opponents that crushed 5.2.7. The +50,000 at seed 9205 is a full table sweep. drawdisc_v1 is second (+7,041) with similar pattern. v3 catastrophically fails — 4/4 busts, zero positive tables.

### Reference (4 tables, seeds 9209-9212)

Field: Bot5.3.4, drawdisc_v1, Bot7.6, v3 + ref_bot_2, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **Bot5.3.4** | 4 | -40,000 | -10,000.00 | -10,000 | [-10,000, -10,000] | 0.0% | 100.0% | 4.50 |
| **drawdisc_v1** | 4 | -10,887 | -2,721.75 | -6,701 | [-10,000, +2,514] | 25.0% | 25.0% | 2.50 |
| **Bot7.6** | 4 | +50,729 | +12,682.25 | +17,467 | [-10,000, +25,795] | 75.0% | 25.0% | 1.75 |
| **v3** | 4 | +62,958 | +15,739.50 | +16,141 | [-5,974, +36,650] | 75.0% | 0.0% | 1.25 |

**Bot5.3.4 catastrophically fails Reference**: 0.0% positive, 100.0% bust (4/4 tables), mean rank 4.50 — near-last in every Reference table. This is IDENTICAL to 5.2.7's Reference collapse (100% bust, mean rank 5.0). **Bot7.6 dominates Reference** (+12,682 mean, 75% positive, 25% bust). v3 is even stronger (+15,739 mean, 0% bust) — the first time v3 has posted a 0% bust rate in any field at this table size.

The Reference field is the definitive diagnostic: both Bot5 peak candidates fail 100% against ref_bot_2 + logic_balanced. The parameter tuning that rescued Mixed performance does nothing for Reference — the Root C defect (structural disadvantage vs simple formula bots) is immune to parameter adjustment. Bot5.3.4's 5,381 lines cannot beat drawdisc_v1's 632 lines in this simplest field.

## Seat-Position Breakdown

| Candidate | Seat | N | Mean | Bust% |
|-----------|------|---|------|-------|
| Bot5.3.4 | 0 | 3 | +10,000.0 | 66.7% |
| Bot5.3.4 | 1 | 3 | -4,718.7 | 66.7% |
| Bot5.3.4 | 2 | 3 | -4,377.0 | 66.7% |
| Bot5.3.4 | 3 | 3 | -1,232.0 | 66.7% |
| drawdisc_v1 | 0 | 3 | +2,515.3 | 33.3% |
| drawdisc_v1 | 1 | 3 | -7,627.3 | 66.7% |
| drawdisc_v1 | 2 | 3 | -10,000.0 | 100.0% |
| drawdisc_v1 | 3 | 3 | +16,653.7 | 0.0% |
| Bot7.6 | 0 | 3 | +553.0 | 66.7% |
| Bot7.6 | 1 | 3 | +9,243.7 | 33.3% |
| Bot7.6 | 2 | 3 | -3,394.7 | 66.7% |
| Bot7.6 | 3 | 3 | -2,241.7 | 66.7% |
| v3 | 0 | 3 | +1,849.0 | 66.7% |
| v3 | 1 | 3 | -2,281.0 | 33.3% |
| v3 | 2 | 3 | -8,658.0 | 67.7% |
| v3 | 3 | 3 | +5,550.0 | 66.7% |

**Bot5.3.4 is seat-sensitive but differently from 5.2.7**: Seat 0 is profitable (+10,000 mean) but seats 1-3 are all negative. The 66.7% bust rate is consistent across all seats — unlike 5.2.7's extreme 100% bust at seats 1 and 3 vs 33.3% at seat 2. Bot5.3.4's seat pattern is more uniform but uniformly poor (3 of 4 seats negative).

**Small-sample alert**: Only 3 observations per candidate per seat (one per field).

## Pairwise Deltas (Head-to-Head)

| Comparison | Mean Diff | A Wins | B Wins | Ties | N |
|------------|-----------|--------|--------|------|---|
| Bot5.3.4 vs drawdisc_v1 | -467.3 | 3 | 6 | 3 | 12 |
| Bot5.3.4 vs Bot7.6 | -1,122.0 | 4 | 5 | 3 | 12 |
| Bot5.3.4 vs v3 | +803.1 | 4 | 5 | 3 | 12 |

**Bot5.3.4 loses to drawdisc_v1** by -467 mean diff (3W-6L-3T) — but the margin is dramatically narrower than 5.2.7's -8,959. **Loses to Bot7.6** by -1,122. **Edges v3** by +803. The drawdisc gap is within the -500 tolerance gate, which 5.2.7 failed by -8,459 — this is the key difference between the two Bot5 candidates.

### Pairwise by Field

| Comparison | Pav-heavy | Mixed | Reference |
|------------|-----------|-------|-----------|
| Bot5.3.4 vs drawdisc_v1 | **+3,699.8** (2-2-0) | **+2,176.5** (1-1-2) | -7,278.3 (0-3-1) |
| Bot5.3.4 vs Bot7.6 | **+5,583.0** (2-1-1) | **+13,733.2** (2-2-0) | -22,682.2 (0-2-2) |
| Bot5.3.4 vs v3 | **+8,931.5** (2-2-0) | **+19,217.2** (2-2-0) | -25,739.5 (0-1-3) |

**Bot5.3.4 beats all three opponents in Pav-heavy AND Mixed fields** — a fundamentally different profile from 5.2.7 (which beat opponents only in Pav-heavy). Bot5.3.4's Pav 7.9 port features and parameter tuning successfully extended competitiveness into Mixed field. **But Reference still kills it**: loses to all three opponents by massive margins (-7,278 to -25,740).

This split — wins Pav-heavy + Mixed, loses Reference catastrophically — is the opposite of 5.2.7 (wins only Pav-heavy). The parameter tuning fundamentally reoriented Bot5's field sensitivity, but the Reference firewall remains impenetrable.

## Field Sensitivity

| Field | Bot5.3.4 Mean | drawdisc_v1 Mean |
|-------|---------------|------------------|
| Pav-heavy | +537.0 | -3,162.8 |
| Mixed | +9,217.3 | +7,040.8 |
| Reference | -10,000.0 | -2,721.8 |

Bot5.3.4 field mean range: 19,217.3 (extreme, but narrower than 5.2.7's 24,535). drawdisc field mean range: 10,203.5 (wider than usual — this seed set is unusually hostile for drawdisc in Pav-heavy).

Bot5.3.4 is still the most field-sensitive candidate, but its sensitivity is compressed compared to 5.2.7. The Reference collapse (-10,000) vs Mixed peak (+9,217) spans the full gamut. drawdisc is more field-robust (range 10,204) but unusually negative in Pav-heavy (-3,163) — the only field where drawdisc has posted a negative mean across all studies.

## Gate Criteria

| Criterion | Threshold | Value | Result |
|-----------|-----------|-------|--------|
| Validator PASS | Required | 4/4 tests, 0 errors | **PASS** |
| Table count | >=10 valid tables | 12/12 tables, 0 errors | **PASS** |
| Zero runtime errors | Required | 0 errors across 12 tables | **PASS** |
| Mean vs drawdisc | Bot5.3.4 mean >= drawdisc mean - 500 | -81.9 >= -114.6 | **PASS** |
| Bust vs drawdisc | Bot5.3.4 bust rate <= drawdisc bust rate | 66.7% <= 50.0% | **FAIL** |
| Meaningful signal | mean +500 OR bust -5pp | neither | **FAIL** |

**ALL GATES: FAIL** (PASS + PASS + PASS + PASS + FAIL + FAIL).

Gate 3 is the key improvement over 5.2.7: Bot5.3.4's mean -82 is within 500 of drawdisc's +385 (gap -467). 5.2.7 failed this gate by -8,459. Gate 4 (bust parity) is the killer — 66.7% vs 50.0%, a 16.7pp gap that cannot be attributed to noise. The bust rate is 2 of the last 3 tables (or in the Reference field, 4/4).

## Decision

### Decision: REJECT — Bot5.3.4 independent route not viable. Bot5 architecture evaluation COMPLETE.

**Rationale:**

1. **Gate failure**: Bot5.3.4 fails 2 of 5 gate criteria (bust parity, meaningful signal). Despite passing the mean-parity gate (a significant improvement over 5.2.7), the 66.7% bust rate is disqualifying.

2. **Reference field firewall**: Both Bot5 peak candidates (5.2.7 and 5.3.4) catastrophically fail Reference field — 100% bust, zero positive tables for both. Root C (structural disadvantage vs simple formula bots) is confirmed as a fundamental architecture-level defect, not a parameter-level issue. Neither architecture variant (clean GTO or tuned Pav 7.9 port) can handle ref_bot_2 + logic_balanced.

3. **Parameter tuning reorients but doesn't rescue**: Bot5.3.4's E1-E6 ablation tuning successfully extended competitiveness from Pav-heavy into Mixed (+9,217 vs 5.2.7's -5,999), proving the parameter tuning has real effect. But this reorientation came at the cost of Pav-heavy dominance (+537 vs 5.2.7's +14,535) — confirming the parameter miscalibration risk identified in the compliance audit.

4. **Bust rate disqualifying across both candidates**: 66.7% (5.3.4) and 75.0% (5.2.7) bust rates mean both candidates finish near-last in the majority of tables. A submission with these bust rates would be eliminated early in any qualifier format.

5. **Mean parity is misleading**: Bot5.3.4's -82 mean vs drawdisc +385 appears respectable (gap -467), but this is driven by 4 large wins (+5,844 to +50,000) offsetting 8 busts. The bimodal distribution (great when it works, catastrophic when it doesn't) is the defining characteristic of both Bot5 candidates — not a reliable submission profile.

6. **Bot5 architecture evaluation complete**: Both Bot5 candidates (5.2.7 clean architecture, 5.3.4 parameter-tuned architecture) independently tested. Both REJECTED. The Bot5→drawdisc bridge was closed in Bot 11.x. The Bot5 independent route is now closed in both directions. **drawdisc_v1 remains the primary submission candidate.**

### Decision Matrix Outcome

Bot5.3.4 independent route is **REJECTED**. Bot5 architecture evaluation is **COMPLETE** — both peak candidates tested, both rejected. The Bidirectional closure (Bot5→drawdisc mechanism transplant AND Bot5 standalone architecture) is confirmed with multi-table evidence. **No further Bot5 studies warranted.**

## Small-Sample Limitations

This is a 12-table (4,799-hand) gate study. Limitations:

1. **Per-field N=4**: Only 4 tables per field type. Per-field statistics have wide confidence intervals.
2. **Per-seat N=3**: Only 3 observations per candidate per seat position.
3. **12 seeds**: The seed set is small enough that a single extreme outcome (+50,000 at seed 9205) meaningfully shifts Mixed means.
4. **Hostile seed set for drawdisc**: drawdisc_v1's +385 mean is unusually low (historically +3,295 to +8,471 in larger studies). This seed set appears generally hostile — only Bot7.6 posts a mean above +1,000. The field composition may be unusually difficult.
5. **Gate 3 PASS is fragile**: The -467 mean gap to drawdisc passes the -500 tolerance by only 33 chips. A different seed set could easily flip this gate.
6. **No confirmation run**: Gate failure on bust rate is decisive (66.7% vs 50.0%), and the Reference field collapse (100% bust) is identical to 5.2.7's pattern. A larger confirmation study would not change the decision.

## Comparison: 5.2.7 vs 5.3.4

| Metric | Bot5.2.7 | Bot5.3.4 |
|--------|----------|----------|
| Overall mean | -487.75 | -81.92 |
| Overall bust | 75.0% | 66.7% |
| Pav-heavy mean | +14,535.25 | +537.00 |
| Mixed mean | -5,998.50 | +9,217.25 |
| Reference mean | -10,000.00 | -10,000.00 |
| Reference bust | 100.0% | 100.0% |
| Mean vs drawdisc gap | -8,959.0 | -467.3 |
| Field range | 24,535.2 | 19,217.3 |
| Seat 0 mean | +2,713.7 | +10,000.0 |
| Seat 1 mean | -10,000.0 | -4,718.7 |

Key structural differences:
- Parameter tuning reorients field sensitivity: Pav-heavy → Mixed
- Reference collapse is invariant — immune to both architecture and parameter changes
- Absolute bust rate improves marginally (75% → 66.7%) but remains disqualifying
- Mean parity dramatically improves (-8,959 gap → -467 gap) but bust parity unchanged

## Evidence Sources

| Source | Path |
|--------|------|
| Bot5.3.4 Submit Mirror | `docs/official-fullhouse-engine/bots/mybot_5_3_4_submit/` |
| drawdisc_v1 | `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` |
| Bot7.6 | `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` |
| v3 | `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` |
| Bot5 Compliance Audit | `docs/research-runs/2026-06-01-bot-5-independent-route-compliance-audit.md` |
| Bot5.2.7 Comparison | `docs/research-runs/2026-06-01-bot-5-2-7-independent-direct-comparison.md` |
| drawdisc Package Report | `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md` |
| Bot5 Lineage Report | `docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md` |

## Artifacts

- `docs/research-runs/_artifacts/bot-5-3-4-independent-direct-comparison/match_*.json` — 12 per-table results
- `docs/research-runs/_artifacts/bot-5-3-4-independent-direct-comparison/metrics_summary.json` — Aggregate metrics
- `docs/research-runs/_artifacts/bot-5-3-4-independent-direct-comparison/run_comparison.py` — Match orchestration script
- `docs/research-runs/_artifacts/bot-5-3-4-independent-direct-comparison/compute_metrics.py` — Metrics computation script
- `docs/research-runs/_artifacts/bot-5-3-4-independent-direct-comparison/run_summary.json` — Run metadata

---

*Gate completed with 12 fresh-seed qualification-format tables. Bot5.3.4 independent route REJECTED. Bot5 architecture evaluation COMPLETE — both peak candidates (5.2.7 and 5.3.4) independently tested and rejected. Bot5 bidirectional closure confirmed. drawdisc_v1 primary submission candidate with Bot7.6 Pav-heavy fallback and v3 minimax reserve.*
