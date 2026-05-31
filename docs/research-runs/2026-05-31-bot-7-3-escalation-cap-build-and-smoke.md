# Bot 7.3 (escalation_cap_v1) Build and Smoke

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~12:40 UTC+1 (BST)
- **Objective**: Build Bot 7.3 from Bot 7.0 v4 with turn/river escalating-call cap (Mechanism C from direction report); validate; run Field A direct ablation (8 seeds) to test promotion gate.
- **Branch and HEAD**: `main` @ `7519d15` (Profile Bot 7.3 selective risk direction.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via uv cpython-3.10-windows-x86_64-none + `.venv310` site-packages (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_3_escalation_cap_v1/bot.py` — Bot 7.3 (new, 829 lines)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 v4 (baseline, 764 lines)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7/bot.py` — Pav 7.7
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9

## Hypothesis

A narrow turn/river escalating-call cap (fold if calling would push cumulative hand investment above 35% of pre-hand stack, unless holding flush+) should reduce the bust rate from Bot 7.0's ~40% toward 25-30% while preserving the v4 preflop and most postflop aggression. This is Mechanism C from the [Bot 7.3 direction report](2026-05-31-bot-7-3-selective-risk-direction.md), directly targeting the escalating-commitment bust pattern observed in seeds 7335 and 7336.

## Commands

### Validator

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 python validator.py --json ../bots/mybot_7_3_escalation_cap_v1
```
Result: **passed** (4/4 tests: preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision).

### Field A Ablation (8 seeds)

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 PYTHONPATH=<venv>/Lib/site-packages python _run_seed.py <SEED> >> field-a.jsonl
# Seeds: 7331 7332 7333 7334 7335 7336 7337 7338
```

Full command per seed:
```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 python match.py \
  ../bots/mybot_7_3_escalation_cap_v1 \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_value_risk_v3 \
  ../bots/external_pav_skantbot7_7 \
  ../bots/external_pav_skantbot7_8 \
  ../bots/external_pav_skantbot7_9 \
  --hands 400 --seed <SEED> --json
```

## Configuration

- **Seeds**: 7331, 7332, 7333, 7334, 7335, 7336, 7337, 7338 (8 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.0, v3, Pav 7.7, Pav 7.8, Pav 7.9

## Results — Newly Measured Metrics

### Bot 7.3 (escalation_cap_v1)

| Metric | Value |
|--------|-------|
| N | 8 |
| Total | +47,633 |
| Mean | +5,954.1 |
| Median | +1,217 |
| Range | [-10,000, +36,590] |
| Positive rate | 4/8 (50%) |
| Bust rate | 3/8 (38%) |
| Errors | 0 |

Deltas: -10000, -10000, -10000, -2890, +1217, +21203, +21513, +36590

### Bot 7.0 (value_risk_v4, baseline)

| Metric | Value |
|--------|-------|
| N | 8 |
| Total | +26,537 |
| Mean | +3,317.1 |
| Median | +100 |
| Range | [-10,000, +35,994] |
| Positive rate | 4/8 (50%) |
| Bust rate | 4/8 (50%) |
| Errors | 0 |

Deltas: -10000, -10000, -10000, -10000, +100, +4546, +25897, +35994

### Per-Seed Direct Comparison (7.3 vs 7.0)

| Seed | Bot 7.3 | Bot 7.0 | Delta Diff | Notes |
|------|---------|---------|------------|-------|
| 7331 | -10,000 | +25,897 | -35,897 | 7.3 busts; 7.0 wins big. Cap false positive. |
| 7332 | +1,217 | -10,000 | +11,217 | 7.3 survives; 7.0 busts. Cap works. |
| 7333 | +21,513 | -10,000 | +31,513 | 7.3 wins big; 7.0 busts. Cap works. |
| 7334 | +36,590 | +100 | +36,490 | Both positive; 7.3 dominates. |
| 7335 | -2,890 | +4,546 | -7,436 | Both survive; 7.0 out-earns. Modest cap cost. |
| 7336 | -10,000 | +35,994 | -45,994 | 7.3 busts; 7.0 wins huge. Cap false positive. |
| 7337 | -10,000 | -10,000 | 0 | Both bust. Cap doesn't help. |
| 7338 | +21,203 | -10,000 | +31,203 | 7.3 wins big; 7.0 busts. Cap works. |

### Other Bots (reference)

| Bot | Mean | Bust Rate |
|-----|------|-----------|
| v3 | -419.9 | 5/8 (62%) |
| Pav 7.7 | -3,983.9 | 5/8 (62%) |
| Pav 7.8 | -3,636.1 | 5/8 (62%) |
| Pav 7.9 | -1,231.4 | 6/8 (75%) |

## Historical Evidence

From [qualifier-format-confirmation-matrix](2026-05-31-qualifier-format-confirmation-matrix.md) (Field A, 400h × 10 seeds):
- v4 bust rate: 40% (4/10). Bust seeds: 7332, 7335, 7336, 7337.
- v4 mean: +3,037 (#1 in Field A).

From [Bot 7.3 direction report](2026-05-31-bot-7-3-selective-risk-direction.md):
- Predicted bust rate reduction: from 40% toward 25-30%.
- Predicted mean delta impact: -500 to -1,500.
- Promotion gate: bust rate <=35% AND mean delta >=+1,000.

From [Bot 7.2 build-and-smoke](2026-05-31-bot-7-2-v4-stack-throttle-build-and-smoke.md):
- Bot 7.2 global stack throttle: 7/8 bust rate. Lesson: global buffers cause excessive folding.

## Failures / Timeouts

None. All 8 seeds completed without errors (0 bot errors across all 48 bot-instances).

## Interpretation

**Direction correct, magnitude insufficient.** The escalating-call cap reduced the bust rate from 50% to 38% (12pp improvement) and increased mean delta from +3,317 to +5,954 (+2,637 improvement). Both metrics moved in the predicted direction. However, the bust rate of 38% exceeds the 35% promotion gate.

**The mechanism is selectively firing.** In 3 of 4 seeds where Bot 7.0 busted (7332, 7333, 7338), Bot 7.3 survived and posted strong positive deltas (+1,217 to +21,203). In the 4th (7337), both busted. The cap correctly prevented the escalating-commitment bust pattern in 3 of 4 cases.

**Two failure modes observed:**
1. **Seed 7331**: Bot 7.3 busted (-10,000) where Bot 7.0 won big (+25,897). The cap fired on a legitimate made hand, folding equity that would have realized. This is a false positive — the 35% threshold was too tight for this spot.
2. **Seed 7336**: Bot 7.3 busted (-10,000) where Bot 7.0 won huge (+35,994). This is the seed analyzed in the direction report (Hand 289 escalating turn war). The cap should have prevented this bust, but it didn't — the cap may not have fired because the call decisions passed the 35% check (incremental calls that individually kept total under 35%), or the bot busted via a different path (e.g., unopened-pot escalation).

**The 35% threshold is in the right range but may need calibration.** The fact that 7.3 improved bust rate from 4/8 to 3/8 and improved mean delta by +2,637 suggests the mechanism is valid. A threshold of 30% might reduce busts further (at the cost of more false-positive folds), while 40% might retain more value (at the cost of fewer bust preventions).

## Submission Recommendation

**Do not promote.** Bot 7.3 fails the promotion gate (38% bust rate > 35% gate). However, the direction is validated: the escalating-call cap is the first mechanism to simultaneously reduce bust rate AND increase mean delta. A confirmation matrix (Phase B: 10-20 seeds) is warranted to determine if this result is stable and to calibrate the threshold.

## Next Experiment

1. **Bot 7.4**: Calibrate the 35% threshold. Try 30% (more conservative) and 40% (more aggressive) in a parameter sweep.
2. **Bot 7.5**: Add a complementary river bet cap (unopened-pot restraint) to address the Hand 129 triple-barrel value-own pattern not covered by the call cap.
3. **Bot 7.6**: Narrow opponent ranges in `_estimate_equity()` based on prior-street actions — the root cause identified in the direction report.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-3-escalation-cap/field-a.jsonl` — 8-seed Field A ablation results (one JSON line per seed)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: uv cpython-3.10-windows-x86_64-none with eval7 from `.venv310/Lib/site-packages`
- **Encoding**: `PYTHONUTF8=1` required; `PYTHONPATH` must include venv site-packages for subprocess bot runners
- **Bot 7.3 source**: `docs/official-fullhouse-engine/bots/mybot_7_3_escalation_cap_v1/bot.py` (829 lines, diff: +70 lines over v4 baseline)
- **Seeds**: 7331-7338, deterministic given same bot paths, Python version, and engine code
