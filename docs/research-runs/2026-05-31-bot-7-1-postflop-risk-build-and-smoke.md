# Bot 7.1 (postflop_risk_v1) Build and Smoke — 2026-05-31

**Status**: Experimental. Bot 7.1 positive mean (+458.5) in 4-seed smoke, outperforming v3 (-2,744.5) and v4 (-7,631.0). Directional signal supports postflop risk control.

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~18:30 UTC+1 (BST)
- **Objective**: Build `mybot_7_1_postflop_risk_v1` as a narrow postflop-risk derivative of v3, then smoke-test against v3, v4, and Pav 7.7–7.9 at 4 seeds x 400 hands.
- **Branch and HEAD**: `main` @ `82784e7` (Profile Bot 7.1 postflop risk direction.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1` — Bot 7.1 (experimental, single-file `bot.py`)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3` — v3 baseline (self-authored)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4` — v4 baseline (self-authored)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7` — external Pav 7.7
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8` — external Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9` — external Pav 7.9

## Hypothesis

Bot 7.1 adds postflop tournament-life risk control to the v3 baseline: higher call equity buffer, stack-depth-aware call gating, jam-or-fold near-commitment behavior, tightened two-pair calls on dangerous boards, and conservative stack-depth scaling. These mechanisms should reduce bust frequency compared to v3 while preserving value continuation. At small sample (4x400 hands), the directional expectation is fewer busts and comparable or slightly improved aggregate chip delta relative to v3, with Pav 7.8 expected to dominate individual seeds.

## Commands

### Validator

```bash
cd docs/official-fullhouse-engine
set PYTHONUTF8=1 && .venv310/Scripts/python.exe sandbox/validator.py "bots/mybot_7_1_postflop_risk_v1" --json
```

### Match (4 seeds)

```bash
cd docs/official-fullhouse-engine
set PYTHONUTF8=1 && .venv310/Scripts/python.exe sandbox/match.py \
  "bots/mybot_7_1_postflop_risk_v1" \
  "bots/mybot_value_risk_v3" \
  "bots/mybot_7_0_value_risk_v4" \
  "bots/external_pav_skantbot7_7" \
  "bots/external_pav_skantbot7_8" \
  "bots/external_pav_skantbot7_9" \
  --hands 400 --seed <SEED> --json
```

Seeds: 7101, 7102, 7103, 7104

## Configuration

- **Seeds**: 7101, 7102, 7103, 7104
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: v3, v4, Pav 7.7, Pav 7.8, Pav 7.9

## Implementation Summary

`mybot_7_1_postflop_risk_v1` is derived from `mybot_value_risk_v3` with **five narrow postflop-only changes** in `_postflop()`. All preflop logic, helpers, and utilities are byte-for-byte identical to v3.

### Diff summary (v3 → Bot 7.1)

| # | Mechanism | v3 | Bot 7.1 |
|---|-----------|----|---------|
| 1 | Catch-all call equity buffer | `+0.035` | `+0.055 + risk_buffer` |
| 2 | Stack-depth call risk gating | none | `call_pct` tiers at 18%/28%/38% → `call_risk_buffer` 0.015/0.035/0.060 |
| 3 | Jam-or-fold near-commitment | none | `call_pct >= 0.40` gate: jam with strong hands (flush+ always, trips+ equity>=0.72, clean 2-pair equity>=0.82), fold otherwise |
| 4 | Two-pair dangerous boards | `+0.04` | `+0.07 + risk_buffer` |
| 5 | Stack-depth survival scaling | none | `stack_frac` tiers at 50%/25%/12% of 10k → `survival_buffer` 0.015/0.035/0.060 |

`risk_buffer = max(survival_buffer, call_risk_buffer)` — applies to all call-path equity thresholds, not raise/aggression paths.

### What did NOT change
- `_preflop()` — byte-for-byte identical to v3
- All helpers (`_estimate_equity`, `_preflop_score`, `_board_wetness`, `_position_score`, `_made_rank`, `_draw_score`, `_value_grade`, `_fragile_made_hand`, `_good_bluff_spot`, etc.)
- Unopened-pot (check/bet) section of `_postflop()` — identical to v3
- No opponent modeling, no preflop changes, no broad refactors

## Provenance Statement

- `mybot_7_1_postflop_risk_v1/bot.py` is an independent derivative of the self-authored `mybot_value_risk_v3/bot.py`.
- No code was copied, imported, or transcluded from any external_pav bot.
- The five postflop risk-control mechanisms were designed and implemented from first principles.
- All thresholds and buffer values are original calibrations.

## Results — Newly Measured Metrics

### Validator Outcome

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_7_1_postflop_risk_v1` | PASS | 0 | All 4 tests: preflop_call_or_fold (raise 600), postflop_can_check, river_facing_large_bet (fold), short_stack_all_in_decision (all_in) |

### Match Results (chip deltas from 10,000 starting stack)

| Seed | 7.1 | v3 | v4 | Pav 7.7 | Pav 7.8 | Pav 7.9 | Duration |
|------|-----|----|----|---------|---------|---------|----------|
| 7101 | **-10,000** | -10,000 | -10,000 | **+28,851** | +11,149 | -10,000 | 4.89 s |
| 7102 | **+1,063** | -10,000 | -10,000 | -10,000 | **+38,937** | -10,000 | 2.83 s |
| 7103 | **+9,377** | -813 | -6,643 | **+18,079** | -10,000 | -10,000 | 3.80 s |
| 7104 | **+1,394** | **+9,835** | -3,881 | -10,000 | **+12,652** | -10,000 | 3.41 s |

**Summary (mean + range):**

| Bot | Mean Delta | Range | Positive | Busts | Errors |
|-----|-----------|-------|----------|-------|--------|
| **7.1** | **+458.5** | [-10,000, +9,377] | 3 / 4 | 1 / 4 | 0 |
| v3 | -2,744.5 | [-10,000, +9,835] | 1 / 4 | 2 / 4 | 0 |
| v4 | -7,631.0 | [-10,000, -3,881] | 0 / 4 | 2 / 4 | 0 |
| Pav 7.7 | +6,732.5 | [-10,000, +28,851] | 2 / 4 | 2 / 4 | 0 |
| Pav 7.8 | +13,184.5 | [-10,000, +38,937] | 3 / 4 | 1 / 4 | 0 |
| Pav 7.9 | -10,000.0 | [-10,000, -10,000] | 0 / 4 | 4 / 4 | 0 |

## Historical Evidence

From `docs/research-runs/2026-05-31-bot-7-0-value-risk-v4-build-and-smoke.md` (2026-05-31):
- v4 mean -5,343 (seeds 6101–6104), v3 mean -4,087, Pav 7.8 mean +21,826. Same field composition.
- Pav 7.9 4/4 busts across both runs — consistent structural underperformance.

From `docs/research-runs/2026-05-31-bot-7-1-direction-bust-profile.md` (2026-05-31):
- Code-inspection bust profiling of v3 identified frequent bust causes: flat-calling into commitment spots, calling two-pair on paired/connected boards, insufficient stack-depth awareness.
- Recommended single-mechanism postflop risk control as the Bot 7.1 scope.

## Failures / Timeouts

- None. All 4 seeds completed without bot errors, timeouts, or crashes.
- All bots loaded and ran cleanly.

## Interpretation

1. **Bot 7.1 is the only mybot with a positive mean in this smoke** (+458.5 chips, ~1.1 BB/100). Both v3 (-2,744.5) and v4 (-7,631.0) are net negative. This is a directional improvement consistent with the hypothesis.

2. **Bust frequency improved vs v3.** Bot 7.1 busted 1/4 seeds (7101), compared to v3 2/4 and v4 2/4. The single bust was a field-wide collapse where 3 mybots + Pav 7.9 all busted to Pav 7.7/7.8.

3. **Survival-to-positive conversion rate is strong.** In seeds where Bot 7.1 survived (7102, 7103, 7104), it was net positive in all 3. v3 survived 2 seeds but was positive in only 1. This suggests the risk controls improve the quality of surviving stacks.

4. **Seed 7104 shows the cost of conservatism.** v3 (+9,835) significantly outperformed 7.1 (+1,394) in the same seed. The tighter call/fold thresholds likely folded some +EV spots that v3 called profitably. This is the expected trade-off of risk-averse play.

5. **Pav 7.8 remains the field leader** (mean +13,184.5, 3/4 positive) though its dominance is less extreme than in the v4 smoke (mean +21,826). Pav 7.8 busted in seed 7103, showing it is not invulnerable in this field composition.

6. **Pav 7.9 is consistently the weakest bot.** 4/4 busts here and 4/4 busts in the v4 smoke (seeds 6101–6104). 8/8 total across both runs. This likely reflects a strategy mismatch with the 6-max format rather than random variance.

7. **Small-sample caveat.** 4 seeds x 400 hands = 1,600 hands per bot. Random seed has outsized impact at this scale. The +458.5 mean for 7.1 could easily reverse with different seeds. The directional signal (improved survival, positive surviving stacks) is more informative than the point estimate.

## Submission Recommendation

- Bot 7.1 deserves an **endurance run** (5 seeds x 2,000 hands, same field) to confirm the directional signal at scale.
- If endurance confirms positive mean and reduced bust frequency, Bot 7.1 could be considered as a tournament-specialist candidate.
- Do NOT submit based on this 4-seed smoke alone — the sample is too small for statistical confidence.

## Next Experiment

1. **Endurance run**: 5 seeds x 2,000 hands (7105–7109), same 6-bot field, same PYTHONUTF8=1 --json. Expected ~5-10 minutes runtime.
2. **Calibration sweep**: If the +0.055 catch-all buffer proves too conservative at endurance scale, test +0.045 and +0.050 as intermediate values.
3. **Component ablation**: Isolate which of the 5 mechanisms drives the improvement — test each in isolation at 4 seeds x 400 hands.

## Artifacts

Match JSON output captured inline. No separate artifact files saved — the 4 seeds' results are fully captured in the Results table.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Match engine path**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 installed via Cython<3 workaround)
- **Encoding**: `PYTHONUTF8=1` + `--json` flag avoids emoji-print codepath issues on GBK terminals
- **Seeds**: 7101–7104 produce deterministic but distinct card sequences per the engine's LCG-based shuffle
- **7.1 source**: `docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1/bot.py` (single file, 621 lines, +18 lines vs v3)
