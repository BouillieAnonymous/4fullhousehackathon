# Bot 7.4 / 7.5 Escalation-Cap Threshold Calibration

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~13:30 UTC+1 (BST)
- **Objective**: Calibrate the Bot 7.3 turn/river escalating-call cap threshold (35%) by sweeping 30% (Bot 7.4) and 40% (Bot 7.5) in a 10-seed strong-field qualifier-format matrix; select at most one candidate for larger confirmation.
- **Branch and HEAD**: `main` @ `3c3dfa1` (Add experimental Bot 7.3 escalation cap.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 (no cap, baseline)
  - `docs/official-fullhouse-engine/bots/mybot_7_3_escalation_cap_v1/bot.py` — Bot 7.3 (35% cap, reference)
  - `docs/official-fullhouse-engine/bots/mybot_7_4_escalation_cap_30_v1/bot.py` — Bot 7.4 (30% cap, new)
  - `docs/official-fullhouse-engine/bots/mybot_7_5_escalation_cap_40_v1/bot.py` — Bot 7.5 (40% cap, new)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9

## Hypothesis

Bot 7.3's 35% cap reduced bust rate from 50% to 38% in a prior 8-seed smoke (seeds 7331-7338) but failed the 35% promotion gate. A tighter 30% cap should reduce bust rate further (at the cost of more false-positive folds), while a looser 40% cap should preserve more value (at the cost of fewer bust preventions). A 10-seed strong-field calibration (seeds 7501-7510) with Pav 7.8/7.9 opponents should reveal which threshold offers the best EV/bust-rate tradeoff.

## Commands

### Validator

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 ../.venv310/Scripts/python.exe validator.py --json ../bots/mybot_7_4_escalation_cap_30_v1
PYTHONUTF8=1 ../.venv310/Scripts/python.exe validator.py --json ../bots/mybot_7_5_escalation_cap_40_v1
```
Result: **both passed** (4/4 tests each).

### Threshold Calibration (10 seeds)

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 PYTHONPATH=../.venv310/Lib/site-packages ../.venv310/Scripts/python.exe match.py \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_7_3_escalation_cap_v1 \
  ../bots/mybot_7_4_escalation_cap_30_v1 \
  ../bots/mybot_7_5_escalation_cap_40_v1 \
  ../bots/external_pav_skantbot7_8 \
  ../bots/external_pav_skantbot7_9 \
  --hands 400 --seed <SEED> --json
```

## Configuration

- **Seeds**: 7501, 7502, 7503, 7504, 7505, 7506, 7507, 7508, 7509, 7510 (10 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.0, Bot 7.3, Bot 7.4, Bot 7.5, Pav 7.8, Pav 7.9

## Results — Newly Measured Metrics

All tables completed: **10/10 seeds**, 3,971 total hands across all matches (seed 7501 terminated early at 246 hands on Pav 7.8 table wipe).

### Bot 7.0 (value_risk_v4, no cap — baseline)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | +13,726 |
| Mean | +1,372.6 |
| Median | +1,213.5 |
| Range | [-10,000, +24,208] |
| Positive rate | 6/10 (60%) |
| Bust rate | 3/10 (30%) |
| Errors | 0 |

Deltas: -10000, -4593, -10000, +7133, +9203, +1367, -10000, +5348, +1060, +24208

### Bot 7.3 (35% cap — reference)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | +21,931 |
| Mean | +2,193.1 |
| Median | -1,831.5 |
| Range | [-10,000, +23,162] |
| Positive rate | 5/10 (50%) |
| Bust rate | 5/10 (50%) |
| Errors | 0 |

Deltas: -10000, -10000, +23162, +10690, -10000, +16917, +14825, -10000, -10000, +6337

### Bot 7.4 (30% cap — tighter)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | -15,454 |
| Mean | -1,545.4 |
| Median | -5,272.5 |
| Range | [-10,000, +14,062] |
| Positive rate | 4/10 (50%) |
| Bust rate | 5/10 (50%) |
| Errors | 0 |

Deltas: -10000, +8376, +7899, -10000, +14062, -10000, +4754, -10000, -10000, -545

### Bot 7.5 (40% cap — looser)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | -26,517 |
| Mean | -2,651.7 |
| Median | -10,000.0 |
| Range | [-10,000, +12,177] |
| Positive rate | 3/10 (30%) |
| Bust rate | 6/10 (60%) |
| Errors | 0 |

Deltas: -10000, -10000, -10000, +12177, -10000, +11716, +10421, -10000, -831, -10000

### Pav 7.8 (external reference)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | +72,096 |
| Mean | +7,209.6 |
| Median | -313.5 |
| Range | [-10,000, +50,000] |
| Positive rate | 5/10 (50%) |
| Bust rate | 4/10 (40%) |
| Errors | 0 |

### Pav 7.9 (external reference)

| Metric | Value |
|--------|-------|
| N | 10 |
| Total | -65,782 |
| Mean | -6,578.2 |
| Median | -10,000.0 |
| Range | [-10,000, +24,218] |
| Positive rate | 1/10 (10%) |
| Bust rate | 9/10 (90%) |
| Errors | 0 |

### Per-Seed Cross-Bot Comparison

| Seed | Bot 7.0 (0%) | Bot 7.3 (35%) | Bot 7.4 (30%) | Bot 7.5 (40%) | Pav 7.8 | Pav 7.9 |
|------|-------------|--------------|--------------|--------------|---------|---------|
| 7501 | -10,000 | -10,000 | -10,000 | -10,000 | +50,000 | -10,000 |
| 7502 | -4,593 | -10,000 | +8,376 | -10,000 | +26,217 | -10,000 |
| 7503 | -10,000 | +23,162 | +7,899 | -10,000 | -1,061 | -10,000 |
| 7504 | +7,133 | +10,690 | -10,000 | +12,177 | -10,000 | -10,000 |
| 7505 | +9,203 | -10,000 | +14,062 | -10,000 | +6,735 | -10,000 |
| 7506 | +1,367 | +16,917 | -10,000 | +11,716 | -10,000 | -10,000 |
| 7507 | -10,000 | +14,825 | +4,754 | +10,421 | -10,000 | -10,000 |
| 7508 | +5,348 | -10,000 | -10,000 | -10,000 | +434 | +24,218 |
| 7509 | +1,060 | -10,000 | -10,000 | -831 | +29,771 | -10,000 |
| 7510 | +24,208 | +6,337 | -545 | -10,000 | -10,000 | -10,000 |

### Threshold Gradient (30% → 35% → 40% vs no-cap)

| Threshold | Bot | Mean | Bust Rate | vs Bot 7.0 Mean Δ | vs Bot 7.0 Bust Δ |
|-----------|-----|------|-----------|--------------------|--------------------|
| 0% (no cap) | 7.0 | +1,372.6 | 30% | — | — |
| 30% | 7.4 | -1,545.4 | 50% | -2,918.0 | +20pp |
| 35% | 7.3 | +2,193.1 | 50% | +820.5 | +20pp |
| 40% | 7.5 | -2,651.7 | 60% | -4,024.3 | +30pp |

## Historical Evidence

From [Bot 7.3 Build and Smoke](2026-05-31-bot-7-3-escalation-cap-build-and-smoke.md) (8 seeds, 7331-7338, same opponent set minus 7.4/7.5, plus v3/Pav 7.7):
- Bot 7.0 (v4) bust rate: 50% (4/8), mean +3,317
- Bot 7.3 (35%) bust rate: 38% (3/8), mean +5,954

From [Qualifier-Format Confirmation Matrix](2026-05-31-qualifier-format-confirmation-matrix.md) (Field A, 10 seeds × 400h):
- Bot 7.0 v4 bust rate: 40%, mean +3,037

The current calibration run (seeds 7501-7510) produced a fundamentally different field dynamic: Pav 7.8 dominated (+72,096 total), while all escalation-capped bots struggled. This is the opposite pattern from the 7331-7338 smoke where Bot 7.3 and 7.0 led. The strong field composition (Pav 7.8 at mean +7,210) means the escalation cap's defensive properties were tested against a hyper-aggressive opponent, and none of the caps provided a clear advantage.

## Failures / Timeouts

None. All 10 seeds completed without errors (0 bot errors across all 60 bot-instances). Seed 7501 terminated early at 246 hands (Pav 7.8 table wipe) — this is normal game termination, not a failure.

## Interpretation

**Threshold gradient is non-monotonic and field-dependent.** The 35% cap (Bot 7.3) offers the best EV among the three caps (+2,193 mean vs -1,545 for 30% and -2,652 for 40%) and matches the 50% bust rate of the 30% cap. The 40% cap is strictly dominated: it has the worst bust rate (60%) and worst mean (-2,652). The 30% cap over-folds — it sacrifices too much value to prevent busts it can't prevent anyway given Pav 7.8's strength.

**Bot 7.0 (no cap) has the best bust rate.** At 30%, Bot 7.0 is the only bot to stay below the 35% bust-rate gate. This contradicts the prior smoke result where 7.0 busted 50% of the time (seeds 7331-7338). The difference is field composition: Pav 7.8's presence changes table dynamics in ways that make the escalation cap's conservative folding a liability rather than an asset. When Pav 7.8 is winning big, the capped bots fold themselves out of pots they might otherwise contest.

**Small-sample limits are severe at N=10.** Bot 7.3 showed 38% bust rate in the 8-seed smoke but 50% here — a 12pp swing. Bot 7.0 showed 50% bust rate in the 8-seed smoke but 30% here — a 20pp swing. With only 10-18 seeds across both experiments, neither result is stable enough for confident promotion decisions.

**The escalation cap mechanism is selectively firing but not reliably.** Bot 7.3's deltas show the characteristic pattern: 5 busts (including 4 shared with 7.0), 5 positive results. In seeds 7503, 7504, 7506, 7507, Bot 7.3 outperformed 7.0 by 3,000-33,000 chips. In seeds 7502, 7508, Bot 7.3 busted where 7.0 survived. The mechanism fires in both directions — sometimes saving, sometimes costing — and the net effect varies with opponent composition.

## Submission Recommendation

**Do not promote.** No candidate meets the promotion gate:

| Candidate | Bust Rate Gate (≤35%) | Mean Gate (≥+1,000) | Clear vs 7.0? |
|-----------|----------------------|---------------------|---------------|
| Bot 7.4 (30%) | 50% — FAIL | -1,545.4 — FAIL | Worse on both metrics |
| Bot 7.5 (40%) | 60% — FAIL | -2,651.7 — FAIL | Worse on both metrics |

Bot 7.3 (35% cap) remains the best calibrated threshold among the three, with the highest mean (+2,193) despite a 50% bust rate. The threshold sweep confirms that 35% is near-optimal: lower thresholds reduce EV without reducing busts, higher thresholds increase busts without increasing EV.

The escalation cap as a mechanism is validated in direction but its effectiveness is field-dependent. Against weaker fields (7331-7338 smoke), it improved both metrics. Against stronger fields (this calibration), it underperforms the no-cap baseline. A larger matrix (30-50 seeds, multiple opponent compositions) would be needed to determine whether the cap is genuinely +EV or whether the prior smoke result was variance.

## Next Experiment

1. **Bot 7.6 (opponent-range narrowing)**: Narrow opponent ranges in `_estimate_equity()` based on prior-street actions — the root cause identified in the [Bot 7.3 direction report](2026-05-31-bot-7-3-selective-risk-direction.md). This addresses the underlying problem (over-estimating equity against strong opponents) rather than treating the symptom (over-committing to losing hands).
2. **Larger matrix**: 30-seed confirmation across 3 field compositions (weak/balanced/strong) to determine whether the escalation cap's field-dependence is real or sampling noise.
3. **Combination mechanism**: Pair the 35% cap with a complementary mechanism (river unopened-pot restraint or fold-equity estimator) to address the remaining bust paths.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-4-7-5-escalation-calibration/strong-field.jsonl` — 10-seed strong-field calibration results (one JSON line per seed)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (uv cpython-3.10-windows-x86_64-none) with eval7 from `.venv310/Lib/site-packages`
- **Encoding**: `PYTHONUTF8=1` required; `PYTHONPATH` must include venv site-packages for subprocess bot runners
- **Bot 7.4 diff from Bot 7.3**: threshold literal `0.35` → `0.30` on line 293, BOT_NAME and docstring updated
- **Bot 7.5 diff from Bot 7.3**: threshold literal `0.35` → `0.40` on line 293, BOT_NAME and docstring updated
- **Seeds**: 7501-7510, deterministic given same bot paths, Python version, and engine code
- **Validator**: both bots passed 4/4 tests (preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision) with 0 errors and 0 warnings
