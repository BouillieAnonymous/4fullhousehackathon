# Research Runs

Every research or test run that produces quantitative results MUST be recorded as a dated report in this directory using the [TEMPLATE.md](TEMPLATE.md).

## Policy

- One markdown file per run, named `YYYY-MM-DD-<slug>.md`.
- All fields in the template must be filled. Mark `N/A` if genuinely inapplicable.
- Link the report from the index below immediately after creating it.
- Never delete or rename old reports — they are the permanent record of experimental history.

## Index

- [2026-05-31: Bot 7.7 Direction — Extended Barrel Control](2026-05-31-bot-7-7-direction.md) — 800-hand full action-log analysis of Bot 7.6 bust seeds (7703, 7823). 96% of river chips lost on paired boards. Extends proven barrel control to two-pair (made_rank in (2, 3)) on paired river boards. Specifies Bot 7.7 (Extended Barrel Control) and 10-seed ablation gate.
- [2026-05-31: Bot 7.7 (Extended Barrel Control) Build and Smoke](2026-05-31-bot-7-7-barrel-control-v2-build-and-smoke.md) — 10-seed strong-field direct ablation: bust rate 30% (vs 30%), mean +4,297 (vs +5,641). Gate FAIL (both conditions). Bot 7.6 submission package unchanged.
- [2026-05-31: Bot 7.6 Selective Barrel Direction](2026-05-31-bot-7-6-selective-barrel-direction.md) — triple-barrel value-own analysis from 2,400-hand artifact scan: all 6 observed losses on paired boards with trips. Selects Mechanism A (river checkback on paired boards, made_rank == 3). Specifies Bot 7.6 (Selective Barrel Control) implementation and 8-seed ablation gate.
- [2026-05-31: Bot 7.6 (Selective Barrel Control) Build and Smoke](2026-05-31-bot-7-6-barrel-control-build-and-smoke.md) — 12-seed strong-field direct ablation of river checkback rule (trips on paired boards) vs Bot 7.0/v3/Pav 7.7/7.8/7.9. Bust rate 41.7% (vs 50%), mean +3,295 (vs +2,925). Passes promotion gate (8.3pp bust reduction, +370 mean delta). PROMOTE to larger confirmation.
- [2026-05-31: Bot 7.6 Strong-Field Confirmation](2026-05-31-bot-7-6-strong-field-confirmation.md) — 20-seed strong-field confirmation (seeds 7701-7720) vs Bot 7.0/v3/Pav 7.7/7.8/7.9. Bust rate 50% (vs 80%), mean +1,789 (vs -6,203). 30pp bust reduction, +7,992 mean advantage. PASS. Pav 7.8 dominates field (+128,393). Submission candidate pending mixed/reference confirmation.
- [2026-05-31: Bot 7.6 Mixed/Reference-Field Confirmation](2026-05-31-bot-7-6-mixed-reference-confirmation.md) — 30-seed mixed/reference-field confirmation (Field B: 7801-7815, Field C: 7821-7835) vs Bot 7.0/v3/drawdisc_v1/anti/Pav 7.8/6.0Alpha/logic/ref_bot_2. Combined B+C: Bot 7.6 mean +2,479 (bust 33%) vs Bot 7.0 mean -814 (bust 50%). 3-field aggregate (N=50): +5,180 mean advantage, 22pp bust reduction. PASS. Replace Bot 7.0 with Bot 7.6 submission package.
- [2026-05-31: Bot 7.6 Submission Package](2026-05-31-bot-7-6-submission-package.md) — primary submission candidate `提交/7.6-barrel-control-v1/`: byte-for-byte copy, SHA-256 verified, zip payload constructed, official local validator PASS. Bot 7.6 replaces Bot 7.0 as upload recommendation; Bot 7.0 package preserved as rollback.
- [2026-05-31: Bot 7.6 Contextual Escalation Cap Direction](2026-05-31-bot-7-6-contextual-cap-direction.md) — 4-seed × 400-hand per-hand analysis of Bot 7.0 vs Bot 7.3 turn/river decisions. Zero call decisions observed across 1,600 hands; cap mechanism is orthogonal to actual bot behavior (triple-barrel aggression). Recommends D (abandon call cap).
- [2026-05-31: Bot 7.4 / 7.5 Escalation-Cap Threshold Calibration](2026-05-31-bot-7-4-7-5-escalation-threshold-calibration.md) — 10-seed strong-field threshold sweep (30%/35%/40%) vs Pav 7.8/7.9. No promotion: 35% is near-optimal but field-dependent; both 30% and 40% underperform. No-capped Bot 7.0 posts best bust rate (30%) in strong field.
- [2026-05-31: Bot 7.3 (escalation_cap_v1) Build and Smoke](2026-05-31-bot-7-3-escalation-cap-build-and-smoke.md) — Field A 8-seed direct ablation of turn/river escalating-call cap vs Bot 7.0. Bust rate 38% (vs 50%), mean +5,954 (vs +3,317). Fails 35% promotion gate but validates mechanism direction.
- [2026-05-31: Bot 7.3 Selective Risk Direction](2026-05-31-bot-7-3-selective-risk-direction.md) — bust-path analysis of Bot 7.0 v4 from 2-seed per-hand probe reruns; recommends single selective mechanism C (turn/river escalating-call cap after prior-street investment).
- [2026-05-31: Bot 7.2 (v4_stack_throttle_v1) Build and Smoke](2026-05-31-bot-7-2-v4-stack-throttle-build-and-smoke.md) — mild stack-depth throttle on v4 baseline; Phase A 8-seed smoke vs v4/Bot 7.1/v3/Pav 7.8/Pav 7.9. Phase A failed (7/8 busts, mean -3,724.75), Phase B skipped.
- [2026-05-31: Qualifier-Format Confirmation Matrix](2026-05-31-qualifier-format-confirmation-matrix.md) — 3-field × 20-seed × 400-hand qualifier-format matrix: Bot 7.0 v4 vs Bot 7.1 vs v3 across Pav ladder / mixed finalist / weak proxy fields.
- [2026-05-31: Bot 7.0 Submission Package](2026-05-31-bot-7-0-submission-package.md) — primary submission candidate `提交/7.0-value-risk-v4/`: byte-for-byte copy, SHA-256 verified, zip payload constructed and validated. Bot 7.0 v4.
- [2026-05-31: Bot 7.1 Direction — Bust-Cause Profiling](2026-05-31-bot-7-1-direction-bust-profile.md) — scoped bust-cause profiling pass across v3/drawdisc_v1/Bot 7.0; code-inspection + 2-seed per-hand probe; recommends postflop stack/pot risk control and call/jam caps as single mechanism for Bot 7.1.
- [2026-05-31: Bot 7.1 (postflop_risk_v1) Build and Smoke](2026-05-31-bot-7-1-postflop-risk-build-and-smoke.md) — narrow postflop-risk derivative of v3 with 5 risk-control mechanisms; 6-player validation + 4-seed smoke vs v3/v4/Pav 7.x. Mean +458.5, 3/4 positive, 1 bust.
- [2026-05-31: Bot 7.0 (value_risk_v4) Build and Smoke](2026-05-31-bot-7-0-value-risk-v4-build-and-smoke.md) — experimental frequency-band preflop derivative of v3, 6-player validation + 4-seed smoke vs Pav 7.x. Did not outperform v3.
- [2026-05-31: Hard-Field Comparison](2026-05-31-hard-field-comparison.md) — 5 mybots + Pav 7.9/8.1, 6-player fixed hard-field, 4 seeds × 400 hands
- [2026-05-31: Submission Candidate Smoke](2026-05-31-submission-candidate-smoke.md) — anti_balanced_v1 vs 6.0 Alpha, 6-player 400-hand validation, 3 seeds
- [2026-05-31: Pav Ladder Endurance](2026-05-31-pav-ladder-endurance.md) — value_risk_v3 + drawdisc_v1 + anti_balanced_v1 vs Pav 7.x ladder, 6-player 2,000-hand endurance, 5 seeds
- [2026-05-31: Pav 7.8 Structural Profile](2026-05-31-pav78-structural-profile.md) — code-inspection comparison of Pav 7.8 vs 3 mybot candidates, provenance review, structural-edge analysis, recommended v4 derivative + ablation design
- [2026-05-31: Bot 7.1 Pav Ladder Endurance](2026-05-31-bot-7-1-pav-ladder-endurance.md) — 5-seed 2,000-hand endurance of Bot 7.1/v3/v4 vs Pav 7.x ladder. v4 dominates (+21,972 mean, 3/5 wins, two table wipes). Bot 7.1 fails endurance (-5,972 mean, 4/5 busts). 400-hand smoke signal was variance. Best bot: v4.
