# Bot 7.7 (Extended Barrel Control) Build and Smoke

## Metadata

- **Timestamp / timezone**: `2026-05-31 22:00 +08:00`
- **Objective**: Validate Bot 7.7 build, then run strong-field direct ablation (10 seeds) vs Bot 7.6/7.0/v3/Pav 7.8/7.9 to test the promotion gate.
- **Branch and HEAD**: `main` @ `5b1ec4a498dc8558e5126b85c9f92026b042a772`
- **Pre-run git status**: 3 untracked sandbox helpers from prior direction task cleaned (removed); Bot 7.7 created as new file.

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310`
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to `docs/official-fullhouse-engine/`):
  - `bots/mybot_7_7_barrel_control_v2/bot.py` — **Bot 7.7 (NEW)**
  - `bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 baseline
  - `bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 v4
  - `bots/mybot_value_risk_v3/bot.py` — v3 legacy
  - `bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `bots/external_pav_skantbot7_9/bot.py` — Pav 7.9

## Hypothesis

Widening the river paired-board checkback guard from `made_rank == 3` (trips only) to `made_rank in (2, 3)` (two-pair + trips) should reduce bust rate by avoiding value-owning with two-pair on dangerous paired river boards, while the slight reduction in thin-value betting should cost at most ~500 chips/table in mean profit. The promotion gate from the direction report: `bust_rate_77 <= bust_rate_76 - 2pp AND mean_77 >= mean_76 - 500`.

## Commands

### Validator

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 ../.venv310/Scripts/python.exe validator.py --json ../bots/mybot_7_7_barrel_control_v2
```

### Ablation (per seed, i from 7901 to 7910)

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
  ../bots/mybot_7_7_barrel_control_v2 \
  ../bots/mybot_7_6_barrel_control_v1 \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_value_risk_v3 \
  ../bots/external_pav_skantbot7_8 \
  ../bots/external_pav_skantbot7_9 \
  --hands 400 --seed <seed> --json
```

## Configuration

- **Seeds**: 7901, 7902, 7903, 7904, 7905, 7906, 7907, 7908, 7909, 7910
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.6, Bot 7.0 v4, v3, Pav 7.8, Pav 7.9

## Results — Newly Measured Metrics

10-seed strong-field direct ablation (seeds 7901–7910, 400 hands/table, 6 players):

| Bot | Total | Mean | Median | Range | Positive | Busts | Errors |
|-----|-------|------|--------|-------|----------|-------|--------|
| **Bot 7.7 (BCv2)** | +42,971 | +4,297.1 | +1,651.5 | [-10,000, +26,493] | 60% (6/10) | 30% (3/10) | 0 |
| Bot 7.6 (BCv1) | +56,412 | +5,641.2 | +3,048.5 | [-10,000, +26,695] | 50% (5/10) | 30% (3/10) | 0 |
| Bot 7.0 (VRv4) | -56,654 | -5,665.4 | -10,000.0 | [-10,000, +5,433] | 20% (2/10) | 60% (6/10) | 0 |
| v3 | -6,147 | -614.7 | -1,980.0 | [-10,000, +31,010] | 40% (4/10) | 30% (3/10) | 0 |
| Pav 7.8 | -43,667 | -4,366.7 | -10,000.0 | [-10,000, +13,507] | 30% (3/10) | 70% (7/10) | 0 |
| Pav 7.9 | +7,085 | +708.5 | -10,000.0 | [-10,000, +44,141] | 30% (3/10) | 70% (7/10) | 0 |

All bots: 0 errors across all 10 seeds.

### Promotion Gate

Gate: `bust_rate_77 <= bust_rate_76 - 2pp` AND `mean_77 >= mean_76 - 500`

| Condition | Bot 7.7 | Bot 7.6 | Required | Result |
|-----------|---------|---------|----------|--------|
| Bust rate | 30% | 30% | <= 28% | **FAIL** |
| Mean | +4,297 | +5,641 | >= +5,141 | **FAIL** |

**Gate: FAIL** (both conditions). Small-sample caveat: 10 seeds, high variance — Bot 7.7 has higher positive rate (60% vs 50%) and comparable bust rate. Mean gap is driven by seed 7909 (-8,548 vs +24,648) where Bot 7.6 won a large pot while Bot 7.7 survived but lost.

## Historical Evidence

- [Bot 7.7 Direction Report](2026-05-31-bot-7-7-direction.md): 800-hand full action-log analysis of Bot 7.6 bust seeds (7703, 7823). 96% of river chips lost on paired boards. Specifies widening barrel control to two-pair.
- [Bot 7.6 Build and Smoke](2026-05-31-bot-7-6-barrel-control-build-and-smoke.md): 12-seed strong-field ablation. Bot 7.6 bust rate 41.7% (vs Bot 7.0 at 50%), mean +3,295 (vs +2,925). PASS promotion gate.

## Failures / Timeouts

None. Validator: 4/4 PASS, no errors or warnings. Ablation: 10/10 tables completed, 0 bot errors.

## Interpretation

The widened checkback guard (two-pair + trips) did not separate from the baseline on bust rate (identical 30%) and slightly underperformed on mean (-1,344 chip delta). In this small sample, the two-pair checkbacks saved chips on some boards but also sacrificed thin-value opportunities that Bot 7.6 captured. The 6/10 positive rate (vs 5/10) suggests the wider guard may have a marginal robustness benefit, but the signal is too weak at N=10 to conclude. The gate formally fails.

Bot 7.6 submission package remains the recommended upload candidate.

## Submission Recommendation

**Do not promote.** Bot 7.6 (Selective Barrel Control) submission package `提交/7.6-barrel-control-v1/` remains the primary upload candidate. Bot 7.7 is an experimental derivative that does not meet the promotion gate. Larger confirmation (e.g., 20-seed) is not justified at this time given the gate failure on both conditions.

## Next Experiment

If revisited: larger 20-seed strong-field or mixed-field ablation to reduce variance. Alternatively, investigate narrower guard (e.g., made_rank == 2 only on river paired boards, preserving trips barrel) as a separate ablation variant.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-7-barrel-control-v2/strong-field.jsonl` — 10-seed strong-field ablation results (10 lines, one JSON object per seed).

## Reproducibility Notes

- **Encoding**: `PYTHONUTF8=1` + `--json` flag avoids emoji-print codepath issues on GBK terminals.
- **Working directory**: All match commands run from `docs/official-fullhouse-engine/sandbox/`.
- **OS**: Windows 11, Python 3.10 via `.venv310`.
- **Diff from Bot 7.6**: Only docstring/name changes + river checkback guard `made_rank == 3` → `made_rank in (2, 3)`.
