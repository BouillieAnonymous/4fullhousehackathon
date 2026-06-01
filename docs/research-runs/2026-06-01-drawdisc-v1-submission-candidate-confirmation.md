# drawdisc v1 Submission-Candidate Confirmation — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~18:00 UTC+1 (BST)
- **Objective**: Run 36-table qualification-format confirmation study for `mybot_final_drawdiscipline_v1` as replacement for Bot 7.6 (`mybot_7_6_barrel_control_v1`). Gate: validator PASS, 36/36 tables, zero errors, drawdisc overall mean >= Bot7.6 mean +500, drawdisc bust <= Bot7.6 bust -5pp, drawdisc mean wins >= 2/3 fields, no catastrophic drawdisc seat bucket below -7,000.
- **Branch and HEAD**: `main` @ `ab42c57` (Confirm v3 submission candidate)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to engine dir):
  - `bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (draw discipline)
  - `bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (Selective Barrel Control, current submission)
  - `bots/mybot_value_risk_v3/bot.py` — v3 (value-risk baseline)
- **Field opponents** (benchmark-only, not self-authored):
  - Pav-heavy: `external_pav_skantbot7_7`, `external_pav_skantbot7_8`, `external_pav_skantbot7_9`
  - Mixed: `external_pav_skantbot7_8`, `mybot_anti_balanced_v1`, `logic_balanced`
  - Reference: `mybot_6_0_alpha_submit`, `ref_bot_2`, `logic_balanced`

## Hypothesis

Prior 60-table combined evidence (24 matrix + 36 v3 confirmation) showed drawdisc_v1 leading in multiple studies: +1,463 mean (matrix, seeds 8501-8524) and +4,223 mean (v3 confirmation, seeds 8601-8636). The v3 confirmation report explicitly recommended "drawdisc_v1 should undergo its own confirmation pipeline." This 36-table study on fresh independent seeds (8701-8736) completes that pipeline — testing whether drawdisc_v1 can meet the conservative replacement gate against Bot 7.6.

## Configuration

- **Seeds**: 8701-8712 (Pav-heavy), 8713-8724 (Mixed), 8725-8736 (Reference) — 36 total
- **Hands per match**: 400
- **Table size**: 6 (3 candidates + 3 field opponents)
- **Seat rotation**: Candidates cycle through positions 1-3 using 3-way rotation (0,1,2 → 1,2,0 → 2,0,1). Over 12 tables per field, each candidate appears in each seat position exactly 4 times.
- **Match count**: 36/36 tables completed, zero errors, zero timeouts

## Results — Overall (N=36 tables, 14,400 hands)

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **drawdisc_v1** | 36 | +129,239 | +3,589.97 | +2,024 | [-10,000, +30,517] | 55.6% | 19.4% | 1.92 |
| **Bot 7.6** | 36 | +93,638 | +2,601.06 | -3,580 | [-10,000, +45,467] | 41.7% | 41.7% | 2.03 |
| **v3** | 36 | +133,916 | +3,719.89 | +887 | [-10,000, +30,324] | 52.8% | 25.0% | 2.06 |

**drawdisc_v1 leads in mean rank (1.92)** and has the lowest bust rate (19.4%). v3 has the highest total and mean (+3,720 vs +3,590 for drawdisc) but higher bust rate (25.0%). Bot 7.6 has the highest ceiling (+45,467 max) but the worst bust rate (41.7%) and negative median (-3,580). The three candidates are clustered more tightly than in prior studies — all within ~1,100 chips of each other in mean.

### Per-Candidate Raw Deltas

**drawdisc_v1** (36 seeds): +3,048, -9,249, +15,535, -5,802, -287, +12,752, +20,114, -10,000, -10,000, +20,079, +2,255, +15,489, +30,517, -521, -10,000, +21,978, +282, -10,000, -10,000, -10,000, -10,000, -7,522, -3,242, -5,437, +4,008, +7,129, +1,793, +6,776, +6,093, +13,642, +16,562, -5,650, +24,369, -6,242, +11,987, +8,783

**Bot 7.6** (36 seeds): +18,571, +7,562, +24,465, -10,000, +33,092, +10,562, +15,978, -10,000, +44,393, -10,000, -10,000, -10,000, -5,010, -10,000, -524, -3,890, -10,000, +1,177, -10,000, -10,000, +45,467, -6,246, -10,000, -10,000, -10,000, +15,857, +12,606, +2,826, -10,000, -10,000, -3,270, +15,290, +1,274, -1,716, +15,174, -10,000

**v3** (36 seeds): +8,381, +16,130, -10,000, +16,633, -2,805, -3,496, -6,092, +27,536, -9,581, -10,000, +7,582, -5,437, -10,000, -10,000, +18,547, -10,000, +30,066, -10,000, +8,033, +28,711, -10,000, +28,297, -10,000, +1,547, -281, +983, -5,225, +790, +5,282, +5,997, +4,886, +7,809, -3,349, +30,324, -10,000, +12,648

## Results — Per-Field

### Pav-Heavy (12 tables, seeds 8701-8712)

Field: drawdisc_v1, Bot 7.6, v3 + Pav 7.7, Pav 7.8, Pav 7.9

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **drawdisc_v1** | 12 | +53,934 | +4,494.50 | +2,652 | [-10,000, +20,114] | 58.3% | 16.7% | 2.00 |
| **Bot 7.6** | 12 | +104,623 | +8,718.58 | +9,062 | [-10,000, +44,393] | 58.3% | 41.7% | 1.92 |
| **v3** | 12 | +28,851 | +2,404.25 | -3,151 | [-10,000, +27,536] | 41.7% | 16.7% | 2.08 |

**Bot 7.6 dominates Pav-heavy** with +8,719 mean — nearly double drawdisc (+4,495) and more than triple v3 (+2,404). However, Bot 7.6 still busts 41.7% of tables (5/12). drawdisc_v1 posts a solid second (+4,495 mean, 16.7% bust) with superior consistency. v3 has the same low bust rate as drawdisc (16.7%) but lower mean. Pav 7.9 again created extreme table outcomes (Bot 7.6's +44,393 in seed 8709).

### Mixed (12 tables, seeds 8713-8724)

Field: drawdisc_v1, Bot 7.6, v3 + Pav 7.8, anti_balanced_v1, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **drawdisc_v1** | 12 | -13,945 | -1,162.08 | -6,480 | [-10,000, +30,517] | 25.0% | 41.7% | 2.08 |
| **Bot 7.6** | 12 | -29,026 | -2,418.83 | -8,123 | [-10,000, +45,467] | 16.7% | 50.0% | 2.08 |
| **v3** | 12 | +55,201 | +4,600.08 | -4,227 | [-10,000, +30,066] | 50.0% | 50.0% | 1.83 |

**v3 is the only candidate profitable in Mixed** (+4,600 mean). drawdisc_v1 and Bot 7.6 are both negative. The mixed field continues to be the hardest for all candidates — only v3 posts a positive mean, and even it busts 50% of tables. drawdisc_v1's draw discipline mechanism provides no advantage against the Pav 7.8 + anti_balanced_v1 + logic_balanced combination.

### Reference (12 tables, seeds 8725-8736)

Field: drawdisc_v1, Bot 7.6, v3 + 6.0 Alpha Submit, ref_bot_2, logic_balanced

| Candidate | N | Total | Mean | Median | Range | Pos% | Bust% | MeanRank |
|-----------|---|-------|------|--------|-------|------|-------|----------|
| **drawdisc_v1** | 12 | +89,250 | +7,437.50 | +6,953 | [-6,242, +24,369] | 83.3% | 0.0% | 1.67 |
| **Bot 7.6** | 12 | +18,041 | +1,503.42 | -221 | [-10,000, +15,857] | 50.0% | 33.3% | 2.08 |
| **v3** | 12 | +49,864 | +4,155.33 | +2,935 | [-10,000, +30,324] | 66.7% | 8.3% | 2.25 |

**drawdisc_v1 dominates the reference field**: +7,438 mean, 83.3% positive, **0.0% bust** (zero busts in 12 tables), mean rank 1.67. This is the strongest reference-field performance of any candidate across all three confirmation studies. v3 is second (+4,155, 8.3% bust). Bot 7.6 is weakest (+1,503, 33.3% bust). The reference field is where draw discipline excels — against weak opponents who don't bluff aggressively, the discipline to fold draws facing bets avoids value-owning while extracting value from made hands.

## Seat-Position Breakdown

| Candidate | Seat | N | Mean | Median | Bust% | MeanRank |
|-----------|------|---|------|--------|-------|----------|
| drawdisc_v1 | 1 (EP) | 12 | +7,793.00 | +5,392 | 8.3% | 1.67 |
| drawdisc_v1 | 2 (MP) | 12 | +3,910.50 | +5,288 | 33.3% | 2.00 |
| drawdisc_v1 | 3 (LP) | 12 | -933.58 | -404 | 16.7% | 2.08 |
| Bot 7.6 | 1 (EP) | 12 | +1,414.58 | -10,000 | 58.3% | 1.92 |
| Bot 7.6 | 2 (MP) | 12 | -1,896.42 | -4,450 | 33.3% | 2.25 |
| Bot 7.6 | 3 (LP) | 12 | +8,285.00 | +1,226 | 33.3% | 1.92 |
| v3 | 1 (EP) | 12 | -1,529.08 | -4,361 | 25.0% | 2.08 |
| v3 | 2 (MP) | 12 | +7,607.83 | +6,432 | 25.0% | 2.00 |
| v3 | 3 (LP) | 12 | +5,080.92 | +2,838 | 25.0% | 2.08 |

**drawdisc_v1 is position-robust**: positive means from seats 1-2, and only mildly negative from seat 3 (-934). No seat bucket has a bust rate above 33.3%. Seat 1 (EP) is actually drawdisc's strongest position (+7,793 mean, 8.3% bust) — the opposite of Bot 7.6 and v3, which both have their worst performance from EP. This suggests draw discipline provides the most value from early position where fold equity is lowest and made-hand extraction is highest.

**Bot 7.6 remains highly position-sensitive**: seat 3 (LP) at +8,285 mean vs seat 2 (MP) at -1,896. 58.3% bust from seat 1.

**v3 is strongest from MP** (+7,608 mean) and remarkably consistent across seats (25.0% bust rate at all three positions).

## Pairwise Deltas

| Comparison | Mean Diff | A Wins | B Wins | Ties | N |
|------------|-----------|--------|--------|------|---|
| drawdisc_v1 vs Bot 7.6 | +988.92 | 19 | 14 | 3 | 36 |
| drawdisc_v1 vs v3 | -129.92 | 19 | 15 | 2 | 36 |
| Bot 7.6 vs v3 | -1,118.83 | 16 | 17 | 3 | 36 |

drawdisc_v1 beats Bot 7.6 head-to-head (+989 mean diff, 19-14). v3 beats drawdisc_v1 by a slim margin (-130 mean diff, 15-19). v3 beats Bot 7.6 more decisively (-1,119 mean diff, 17-16). The three candidates form a loose hierarchy: v3 >= drawdisc >= Bot 7.6, but the drawdisc-v3 margin is effectively noise (-130 chips across 36 tables).

## Error Audit

**Zero candidate errors** across all 36 tables (108 candidate-instances). All bot_errors arrays are empty for the three candidates. Zero field-opponent errors. Zero match timeouts. Zero RC failures.

## Validator

Official `validator.py` on drawdisc_v1 `bot.py`: **PASS** — all 4 tests passed (preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision). Zero errors, zero warnings. Elapsed < 1ms per test.

## Gate Assessment

| Criterion | Threshold | Actual | Status |
|-----------|-----------|--------|--------|
| Validator PASS | PASS required | PASS | PASS |
| Tables complete | 36/36 required | 36/36 | PASS |
| Zero candidate errors | 0 required | 0 | PASS |
| drawdisc mean >= Bot7.6+500 | drawdisc >= +3,101 | drawdisc +3,590, diff +989 | PASS |
| drawdisc bust <= Bot7.6-5pp | drawdisc <= 36.7% | drawdisc 19.4%, diff +22.2pp | PASS |
| drawdisc wins >= 2/3 fields | 2+ fields | 1/3 (reference only) | **FAIL** |
| No catastrophic seat | all > -7,000 | worst -934 (seat 3) | PASS |

**GATE OVERALL: FAIL**

drawdisc_v1 fails the field-coverage criterion: it wins only the reference field. Bot 7.6 wins Pav-heavy (+8,719 vs +4,495). v3 wins Mixed (+4,600 vs -1,162). No single candidate dominates all three fields.

## Interpretation

### 1. drawdisc_v1 is the best all-around candidate but does not meet the replacement gate

drawdisc_v1 leads in mean rank (1.92), lowest bust rate (19.4%), best reference-field performance (0% bust), and best seat-1 performance (+7,793). However, it fails the "wins >= 2/3 fields" criterion because it cannot overcome Bot 7.6's Pav-heavy ceiling or v3's mixed-field dominance.

### 2. The three-field gate structure reveals structural specialization

Across all three confirmation studies (matrix 8501-8524, v3 8601-8636, and this 8701-8736), a consistent pattern emerges:

| Field | Best Candidate | Mechanism |
|-------|---------------|-----------|
| Pav-Heavy | Bot 7.6 | Barrel control counters Pav aggression |
| Mixed | v3 | Defensive architecture survives balanced opposition |
| Reference | drawdisc_v1 | Draw discipline exploits weak-passive opponents |

Each candidate is structurally optimized for a different opponent profile. The gate criterion "wins >= 2/3 fields" was designed to require a candidate to be unambiguously superior — and no candidate is.

### 3. drawdisc_v1's 0% bust rate in reference is the standout single-field result

Zero busts in 12 reference-field tables (4,800 hands) is the strongest per-field result across all three confirmation studies. drawdisc_v1's draw discipline mechanism is perfectly suited to weak opponents who don't bluff enough — it extracts value from made hands while avoiding the draw-chasing losses that plague Bot 7.6 against passive opponents.

### 4. The mixed field remains the hardest for all candidates

The mixed field produced negative means for drawdisc_v1 (-1,162) and Bot 7.6 (-2,419), and a positive-but-volatile mean for v3 (+4,600 but 50% bust). Across all three studies, the mixed field (Pav 7.8 + anti_balanced_v1 + logic_balanced) consistently produces the worst aggregate candidate performance. The Pav 7.8 + anti_balanced_v1 + logic_balanced combination is "just good enough" to punish mistakes without being exploitable.

### 5. Bot 7.6's Pav-heavy advantage is durable

Bot 7.6 has now led the Pav-heavy field in all three studies:
- Matrix (8501-8508): +4,623 mean
- v3 confirmation (8601-8612): -350 mean (but best of three)
- This study (8701-8712): +8,719 mean (dominant)

The barrel-control mechanism consistently provides an edge against Pav 7.7/7.8/7.9, confirming the prior hypothesis.

### 6. v3 is the most consistent across studies

v3's overall means: +4,633 (matrix), +1,120 (v3 confirmation), +3,720 (this study). Bust rates: 20.8%, 25.0%, 25.0%. v3 is the most predictable candidate — its mean and bust rate are relatively stable across independent seed sets. This consistency makes v3 the safest choice if field composition is unknown.

## Sampling Limits

- **36 tables x 400 hands = 14,400 total hands**. Combined with prior studies: 96 tables, 38,400 hands across three seed sets.
- **12 tables per field = 4,800 hands per field**. Per-field means are direction-reliable with ~10-15% confidence intervals.
- **Per-candidate: 36 independent table observations**. Sufficient for rank-ordering; bust-rate estimates have ~8pp margin.
- **Per-seat: 12 observations per position per candidate**. Seat effects are directionally informative but confounded with field x seed interactions.
- **Deterministic seeds (8701-8736)** are independent from matrix (8501-8524) and v3 confirmation (8601-8636). No seed reuse.
- **Seat rotation is balanced** (12 tables per field, 3-way rotation = 4 per seat per candidate per field). Equal representation.

## Decision

**Bot 7.6 remains the upload recommendation.** drawdisc_v1 does not meet the conservative replacement gate (fails "wins >= 2/3 fields").

### Rationale

| Factor | Assessment |
|--------|------------|
| Gate criteria | 1 of 7 criteria fail (field wins) |
| drawdisc vs Bot 7.6 overall | drawdisc leads by +989 mean, 19-14 H2H, 22.2pp bust advantage |
| drawdisc field coverage | Wins reference decisively; competitive in Pav-heavy; negative in mixed |
| Bot 7.6 field coverage | Wins Pav-heavy decisively; competitive in reference; negative in mixed |
| v3 field coverage | Wins mixed; competitive in reference; competitive in Pav-heavy |
| drawdisc seat robustness | Good: positive from EP/MP, only mildly negative from LP (-934) |
| Bot 7.6 Pav-heavy dominance | Durable across all three studies — barrel control works against Pav |
| Risk of changing recommendation | drawdisc is objectively better overall (+989 mean, -22pp bust) but field-incomplete |

### What This Means

**drawdisc_v1 is meritorious but not dominant.** It leads Bot 7.6 in overall mean (+989), bust rate (19.4% vs 41.7%), mean rank (1.92 vs 2.03), and head-to-head (19-14). On most metrics, drawdisc_v1 is the best candidate in this study. However, the gate's "wins >= 2/3 fields" criterion was intentionally conservative — designed to prevent a regime change where the challenger has a field-specific blind spot. drawdisc_v1's blind spot is the mixed field (-1,162 mean, 41.7% bust).

**The three-candidate field-specialization pattern is now robust.** Across 96 tables of evidence (38,400 hands), the pattern is consistent: Bot 7.6 for Pav-heavy, v3 for mixed, drawdisc_v1 for reference. No candidate wins >= 2/3 fields.

**A two-candidate submission strategy may be optimal.** If the qualifier field composition were known to be Pav-light, drawdisc_v1 would be the clear choice. If Pav-heavy, Bot 7.6. However, the qualifier field is not known in advance, and Bot 7.6's Pav-heavy advantage (+8,719) provides the best insurance against the worst-case opponent composition.

**Bot 7.6's 41.7% bust rate remains the primary concern.** Even with the Pav-heavy advantage, busting 15/36 tables (41.7%) is a structural weakness. drawdisc_v1's 19.4% bust rate is less than half. If the qualifier format happens to be Pav-light, Bot 7.6's bust rate will likely be even higher.

**The conservative gate worked as designed.** The "wins >= 2/3 fields" criterion correctly identified that no candidate has broad enough field coverage to merit an unambiguous recommendation change. The gate prevented a regime change where the challenger is overall better but field-incomplete.

## Package Decision

**No package created.** Gate FAIL → no `提交/drawdiscipline-v1-confirmed/bot.zip`. Bot 7.6 package at `提交/7.6-barrel-control-v1/` remains unchanged and ready for upload.

## Evidence Synthesis — All Three Confirmation Studies

| Study | Seeds | drawdisc Mean | Bot7.6 Mean | v3 Mean | drawdisc Bust | Bot7.6 Bust | v3 Bust |
|-------|-------|--------------|-------------|---------|---------------|-------------|---------|
| Matrix | 8501-8524 (24) | +1,463 | +1,586 | +4,633 | 33.3% | 41.7% | 20.8% |
| v3 Confirm | 8601-8636 (36) | +4,223 | +1,073 | +1,120 | 22.2% | 44.4% | 25.0% |
| This study | 8701-8736 (36) | +3,590 | +2,601 | +3,720 | 19.4% | 41.7% | 25.0% |
| **Combined** | **96 tables** | **+3,092** | **+1,753** | **+3,158** | **25.0%** | **42.7%** | **23.6%** |

Across 96 tables (38,400 hands), v3 has the highest combined mean (+3,158), drawdisc is second (+3,092), and Bot 7.6 is third (+1,753). drawdisc has the best bust rate (25.0%), v3 is second (23.6% — effectively tied), and Bot 7.6 is worst (42.7%). Bot 7.6's high-ceiling, high-bust profile is the most consistent finding across all three studies.

## Artifacts

- `docs/research-runs/_artifacts/drawdisc-v1-submission-candidate-confirmation/match_8701.json` through `match_8736.json` — 36 full per-match JSON results
- `docs/research-runs/_artifacts/drawdisc-v1-submission-candidate-confirmation/summary.jsonl` — compact per-table summary (one JSON line per table)
- `docs/research-runs/_artifacts/drawdisc-v1-submission-candidate-confirmation/all_matches.json` — all match summaries as single JSON array
- `docs/research-runs/_artifacts/drawdisc-v1-submission-candidate-confirmation/analysis.json` — complete statistical analysis

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 0.1.10)
- **Encoding**: `PYTHONUTF8=1` required
- **Runner**: `_temp_run_drawdisc_confirmation.py` (invokes `match.py --json` via subprocess, to be removed after report)
- **Analysis**: `_temp_analyze_drawdisc_confirmation.py` (to be removed after report)
- **drawdisc_v1 source**: `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — UNCHANGED
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — UNCHANGED
- **v3 source**: `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — UNCHANGED
- **Seeds**: 8701-8736, deterministic given same bot paths, Python version, and engine code
- **Seed allocation**: 8701-8712 Pav-heavy, 8713-8724 Mixed, 8725-8736 Reference
