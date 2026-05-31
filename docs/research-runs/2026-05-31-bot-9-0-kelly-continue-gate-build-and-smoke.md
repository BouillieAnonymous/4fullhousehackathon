# Bot 9.0 (Kelly Continue Gate v1) Build and Smoke

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~09:00 +08:00
- **Objective**: Build Bot 9.0 from Bot 7.6 with a single narrow Kelly-style continue gate on turn/river facing-bet fold decisions; validate; run 12-seed mixed-field direct ablation to test promotion gate.
- **Branch and HEAD**: `main` @ `a80ff39` (Add experimental Bot 8.0 draw discipline.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.11.13 via `C:\spyder\python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_9_0_kelly_continue_gate_v1/bot.py` — Bot 9.0 (new, derived from Bot 7.6)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (baseline)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1/bot.py` — anti_balanced_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8

## Hypothesis

A narrow fractional-Kelly continue gate inserted immediately before the final fold in the postflop facing-bet path should selectively add calls in high-edge turn/river spots that Bot 7.6 would fold. The gate uses the formula `k_effective = min(0.25, max(0.0, (equity - required) / (1.0 - required))) * H` with H = 0.7 × 0.5 multiway, and calls only when `owed / stack <= k_effective`. This is Experiment B from the [Kelly feasibility report](2026-05-31-kelly-style-risk-control-feasibility.md). The Bot 7.8 study confirmed that Bot 7.6 already folds ALL turn/river facing-bet decisions, so the gate starts from a blank slate — adding back selective calls.

## Commands

### Validator

```bash
PYTHONUTF8=1 python.exe sandbox/validator.py --json ../bots/mybot_9_0_kelly_continue_gate_v1
```
Result: **passed** (4/4 tests: preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision).

### Mixed-Field Ablation (12 seeds)

```bash
for seed in 8101 8102 8103 8104 8105 8106 8107 8108 8109 8110 8111 8112; do
  PYTHONUTF8=1 python.exe match.py \
    ../bots/mybot_9_0_kelly_continue_gate_v1 \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_final_drawdiscipline_v1 \
    ../bots/mybot_anti_balanced_v1 \
    ../bots/external_pav_skantbot7_8 \
    --hands 400 --seed $seed --json
done >> ../../research-runs/_artifacts/bot-9-0-kelly-continue-gate/mixed-field.jsonl
```

### Kelly Branch Activation Detection (9 seeds)

```bash
for seed in 8190 8106 8107 8108 8113 8114 8115 8116 8117; do
  PYTHONUTF8=1 python.exe match.py ... --hands 400 --seed $seed --json
done
```
Temporarily instrumented bot wrote activation events to a diagnostic log file. Log file removed after counting. Instrumentation reverted before staging.

## Configuration

- **Seeds**: 8101, 8102, 8103, 8104, 8105, 8106, 8107, 8108, 8109, 8110, 8111, 8112 (12 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.6, v3, drawdisc_v1, anti_balanced_v1, Pav 7.8

## Results — Newly Measured Metrics

### Bot 9.0 (Kelly Continue Gate v1)

| Metric | Value |
|--------|-------|
| N | 12 |
| Total | -3,798 |
| Mean | -316.50 |
| Median | -10,000 |
| Range | [-10,000, +33,890] |
| Positive rate | 4/12 (33.3%) |
| Bust rate | 7/12 (58.3%) |
| Errors | 0 |

Deltas: +2,331, -1,916, -10,000, -10,000, -10,000, +33,890, +20,280, +11,617, -10,000, -10,000, -10,000, -10,000

### Bot 7.6 (Barrel Control v1, baseline)

| Metric | Value |
|--------|-------|
| N | 12 |
| Total | -59,011 |
| Mean | -4,917.58 |
| Median | -8,744 |
| Range | [-10,000, +9,185] |
| Positive rate | 3/12 (25.0%) |
| Bust rate | 6/12 (50.0%) |
| Errors | 0 |

Deltas: -7,489, -10,000, -10,000, -6,060, -10,000, +443, -10,000, -10,000, +9,185, +7,327, -2,417, -10,000

### Per-Seed Direct Comparison (Bot 9.0 vs Bot 7.6)

| Seed | Bot 9.0 | Bot 7.6 | Delta Diff | Notes |
|------|---------|---------|------------|-------|
| 8101 | +2,331 | -7,489 | +9,820 | Both survive; Bot 9.0 ahead |
| 8102 | -1,916 | -10,000 | +8,084 | Bot 9.0 survives; Bot 7.6 busts |
| 8103 | -10,000 | -10,000 | 0 | Both bust |
| 8104 | -10,000 | -6,060 | -3,940 | Bot 9.0 busts; Bot 7.6 survives |
| 8105 | -10,000 | -10,000 | 0 | Both bust |
| 8106 | +33,890 | +443 | +33,447 | Both survive; Bot 9.0 dominates |
| 8107 | +20,280 | -10,000 | +30,280 | Bot 9.0 wins; Bot 7.6 busts |
| 8108 | +11,617 | -10,000 | +21,617 | Bot 9.0 wins; Bot 7.6 busts |
| 8109 | -10,000 | +9,185 | -19,185 | Bot 9.0 busts; Bot 7.6 wins |
| 8110 | -10,000 | +7,327 | -17,327 | Bot 9.0 busts; Bot 7.6 wins |
| 8111 | -10,000 | -2,417 | -7,583 | Bot 9.0 busts; Bot 7.6 survives |
| 8112 | -10,000 | -10,000 | 0 | Both bust |

### Other Bots (reference)

| Bot | Mean | Bust Rate |
|-----|------|-----------|
| v3 | -1,580.25 | 4/12 (33.3%) |
| drawdisc_v1 | +3,859.08 | 3/12 (25.0%) |
| anti_balanced_v1 | +9,026.83 | 3/12 (25.0%) |
| Pav 7.8 | -6,071.58 | 10/12 (83.3%) |

### Kelly Branch Activation

**Activation count: 0** across 9 instrumented matches (3,600 hands). The Kelly continue gate never fired.

**Root cause**: The effective window for the gate is extremely narrow. The gate activates only when equity falls strictly between `required` (pot-odds threshold, `owed/(pot+owed)`) and `adjusted_required + 0.035` (the existing call threshold on line 322). With `adjusted_required = required + aggression_tax`, the aggression tax on the river is `0.04 * max(0, opponents-1) + 0.035 * wetness + 0.06`, creating a minimum gap of ~0.06 in equity terms. On the turn it is similar. Additionally, `k_effective_max = 0.25 * 0.7 = 0.175` (0.0875 multiway), so the call must cost less than ~17.5% of remaining stack even when the edge condition is met.

The existing equity-based call gate at line 322 (`equity >= adjusted_required + 0.035`) already covers essentially all +EV calling spots, leaving zero decisions for the Kelly gate to convert.

## Historical Evidence

From [Bot 7.8 Facing-Bet Decision Study](2026-05-31-bot-7-8-facing-bet-decision.md):
- Zero turn/river facing-bet calls/raises/jams observed in 800-hand action-log analysis.
- Bot 7.6's existing fold code is already maximally conservative on turn/river.

From [Kelly feasibility report](2026-05-31-kelly-style-risk-control-feasibility.md):
- Experiment B recommended only as post-8.0 exploration.
- Key concern flagged: "edge estimation noise dominates" and the effective window between `required` and `adjusted_required` is very narrow.
- The report's concerns are confirmed: the Kelly gate has zero practical activation in this implementation.

From [Bot 8.0 Draw Discipline Build and Smoke](2026-05-31-bot-8-0-draw-discipline-build-and-smoke.md):
- Bot 8.0 gate FAIL: bust 67% (vs 25%), mean -4,284 (vs +5,582). Preflop regime confound confirmed.
- Bot 8.0 was an isolated failed experiment and was NOT used as a base for Bot 9.0.

## Failures / Timeouts

None. All 12 seeds completed without errors (0 bot errors across all 72 bot-instances).

## Interpretation

**The Kelly continue gate as implemented has negligible practical effect.** Across 9 instrumented matches (3,600 hands, ~1,500+ turn/river facing-bet decisions), the gate activated zero times. The observed +4,601 mean advantage of Bot 9.0 over Bot 7.6 is attributable to match variance, not the mechanism.

**Why the gate never fires:**

1. The existing `equity >= adjusted_required + 0.035` call gate (line 322) already captures virtually all +EV calling spots. The Kelly gate's window is strictly below this threshold (`equity > required` but `equity < adjusted_required + 0.035`), a gap of typically <0.10 in equity terms.

2. Even when equity falls in this window, the `k_effective` constraint further limits activation: the maximum call size is 17.5% of remaining stack (8.75% multiway). Many facing-bet situations involve larger bet sizes relative to the remaining stack.

3. The Bot 7.8 study's finding that Bot 7.6 folds ALL turn/river facing-bet decisions still holds — but the Kelly gate does not add calls back because the conditions for calling are too stringent.

**The four Bot 9.0 positive seeds (8101, 8106, 8107, 8108) are variance-driven.** Seeds 8106-8108 form a three-seed cluster where Bot 9.0 ran well (+33,890, +20,280, +11,617), but the Kelly gate was confirmed inactive in all three instrumented re-runs. The Bot 9.0 vs Bot 7.6 delta in these seeds comes from different run-to-run Monte Carlo equity noise or opponent action cascades, not from the gate.

## Promotion Decision

**DO NOT PROMOTE.** Gate assessment:

| Criterion | Result | Status |
|-----------|--------|--------|
| Validator PASS | Pass | ✓ |
| Completed tables >= 10 | 12/12 | ✓ |
| Zero errors | 0 errors | ✓ |
| Branch activation > 0 | 0 activations in 3,600 hands | ✗ (INCONCLUSIVE) |
| Bot 9.0 bust rate <= Bot 7.6 | 58.3% vs 50.0% (+8.3pp) | ✗ |
| Bot 9.0 mean >= Bot 7.6 mean - 500 | -316 vs -4,918 (+4,601) | ✓ |
| Bust reduction >= 5pp OR mean >= +500 | Bust: -8.3pp ✗, Mean: +4,601 ✓ | Mixed |

**Small-sample caveat**: The 12-seed set shows an unusually harsh field for barrel-control bots (Bot 7.6 mean -4,918 vs historical strong-field mean +1,789). The Kelly gate's zero activation rate means Bot 9.0 is behaviorally identical to Bot 7.6 in practice. The mean advantage is within noise. Bot 7.6 submission package remains unchanged.

**Larger confirmation is NOT justified** because the mechanism never fires — there is nothing to confirm.

## Next Experiment

The Kelly continue gate route (Experiment B) is exhausted for the turn/river facing-bet path under the current architecture. The existing `adjusted_required + 0.035` equity gate already covers the +EV calling space. Future directions:
1. **Widen the Kelly window**: lower the existing call threshold (e.g., from `+0.035` to `+0.00`) so the Kelly gate has room to operate. This would require a different architectural approach.
2. **Apply the Kelly concept to preflop or flop**: where equity estimates have larger variance and the existing gates leave more room.
3. **Abandon the Kelly route** (Experiment D in the feasibility report) and pursue higher-priority mechanisms.

## Artifacts

- `docs/research-runs/_artifacts/bot-9-0-kelly-continue-gate/mixed-field.jsonl` — 12-seed mixed-field ablation results (one JSON line per seed)

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `C:\spyder\python.exe` (Python 3.11.13 with eval7 0.1.10)
- **Encoding**: `PYTHONUTF8=1` required
- **Bot 9.0 source**: `docs/official-fullhouse-engine/bots/mybot_9_0_kelly_continue_gate_v1/bot.py` (derived from Bot 7.6, diff: BOT_NAME + docstring + 9-line Kelly gate)
- **Diff from Bot 7.6**: BOT_NAME change (RangeFinderBarrelControlV1 → RangeFinderKellyContinueGateV1), docstring update, +9-line Kelly continue gate before final `return {"action": "fold"}` in `_postflop()` facing-bet branch
- **Activation detection**: Temporary file-based instrumentation on 9 seeds (8190, 8106-8108, 8113-8117), removed before staging. Zero activations observed.
- **Seeds**: 8101-8112, deterministic given same bot paths, Python version, and engine code
