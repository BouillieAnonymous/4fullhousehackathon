# Bot 11.0 (Deep Stack Variance Penalty v1) Build and Smoke

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~10:00 +08:00
- **Objective**: Implement Bot 11.0 from approved Bot5 direction report — narrow deep-stack variance penalty threshold adjustment on drawdisc_v1's postflop aggressive-action equity gates. Validate; run 12-seed direct ablation across Pav-heavy/mixed/reference fields to test promotion gate.
- **Branch and HEAD**: `main` @ `ed9cf37` (Study Bot 5 series lineage direction)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10+ via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (eval7)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_11_0_deep_stack_variance_penalty_v1/bot.py` — Bot 11.0 (new, derived from drawdisc_v1)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (baseline)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8 (benchmark)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9 (benchmark)
  - `docs/official-fullhouse-engine/bots/ref_bot_2/bot.py` — ref_bot_2 (benchmark)

## Hypothesis

A single narrow deep-stack variance penalty, derived independently from Bot5's `variance_penalty_factor` mechanism (E3 ablation: `variance_penalty_factor=0.02` best, +17k over zero), can improve drawdisc_v1's deep-stack aggressive discipline. The mechanism tightens equity thresholds for aggressive postflop actions (bet/raise/jam only) by factor ×1.087 (equivalent to 0.92 EV discount) when `pot > 0.40 * stack`. Folds, calls, checks, draw discipline, made-hand safety, opponent modeling, ML, cbet RNG, sizing, and preflop are preserved unchanged. This is a research experiment, not a submission candidate. Detailed specification in [Bot 5 Series Lineage Direction](2026-06-01-bot-5-series-lineage-direction.md#4-decision-a-bot-110-candidate-specification).

## Implementation

### Mechanism

BOT_NAME = `RangeFinderDeepStackVariancePenaltyV1`. Derived byte-for-byte from `mybot_final_drawdiscipline_v1/bot.py` with the following only changes:

1. **Module-level**: Added `_DSV_ACTIVATIONS` counter and `get_dsv_activations()` test-only getter. No runtime file writes in production bot.

2. **`_postflop()`**: After computing `pot` and `stack`, added:
   ```python
   deep_variance = pot > 0.40 * stack if stack > 0 else False
   if deep_variance:
       _inc_dsv()
   var_mult = 1.087 if deep_variance else 1.0
   ```

3. **Seven aggressive-action gate points** — equity thresholds multiplied by `var_mult`:
   - Gate 1 (facing bet, strong made, line ~190): `equity >= 0.78` → `0.78 * var_mult`
   - Gate 2 (facing bet, moderate+, line ~193): `adjusted_required + 0.12` → `adjusted_required + 0.12 * var_mult`
   - Gate 3 (leading, strong, line ~231): `equity >= 0.75` → `0.75 * var_mult`
   - Gate 4 (leading, moderate, line ~234): `equity >= 0.65` → `0.65 * var_mult`
   - Gate 5 (thin value, line ~239): `(0.48 if river else 0.53)` → `(0.48 if river else 0.53) * var_mult`
   - Gate 6 (semi-bluff, line ~243): `equity >= 0.36` → `0.36 * var_mult`
   - Gate 7 (bluff spot, line ~248): `_good_bluff_spot(state, equity, wetness, opponents, position, deep_variance)` — function signature extended with `deep_variance=False` parameter

4. **`_good_bluff_spot()`**: Added `deep_variance=False` parameter; `equity < 0.24` → `equity < 0.24 * (1.087 if deep_variance else 1.0)`.

### Preserved (unchanged)

- Preflop (all logic)
- All fold decisions (lines 150-170, 195-204)
- All ordinary call decisions (lines 178-183, 186-188, 198-199)
- Draw fold discipline (lines 186-199)
- Made-hand safety guards (lines 151-170)
- Opponent modeling (none, unchanged)
- Cbet RNG, sizing, MC equity, all helper functions

### Diff summary

- **Lines added**: ~15 (counter, getter, trigger computation, var_mult)
- **Lines modified**: 8 (7 gate points + `_good_bluff_spot` signature)
- **Lines removed**: 0
- **Total bot size**: ~648 lines (drawdisc_v1: 632)

## Commands

### Validator

```bash
PYTHONUTF8=1 python.exe sandbox/validator.py bots/mybot_11_0_deep_stack_variance_penalty_v1 --json
```
Result: **passed** (4/4 tests: preflop_call_or_fold, postflop_can_check, river_facing_large_bet, short_stack_all_in_decision).

### Direct Ablation (12 seeds, 3 field types)

```bash
for seed in 8801..8812; do
  PYTHONUTF8=1 python.exe sandbox/match.py \
    bots/mybot_11_0_instrumented \
    bots/mybot_final_drawdiscipline_v1 \
    bots/mybot_7_6_barrel_control_v1 \
    bots/mybot_value_risk_v3 \
    <benchmark_bot_1> \
    <benchmark_bot_2> \
    --hands 400 --seed $seed --json
done >> artifacts/ablation.jsonl
```

For activation counting, a temporary instrumented copy (`mybot_11_0_instrumented/bot.py`) was used with `_inc_dsv()` modified to append to `dsv_activations.log`. The instrumented copy and log were removed after counting.

## Configuration

| Parameter | Value |
|-----------|-------|
| Seeds | 8801–8812 (12 independent) |
| Hands per match | 400 |
| Table size | 6 |
| Total hands | 4,800 |
| Field Pav-heavy (4 seeds) | Bot11.0, drawdisc_v1, Bot7.6, v3, Pav7.8, Pav7.9 |
| Field Mixed (4 seeds) | Bot11.0, drawdisc_v1, Bot7.6, v3, Pav7.9, ref_bot_2 |
| Field Reference (4 seeds) | Bot11.0, drawdisc_v1, Bot7.6, v3, Pav7.8, ref_bot_2 |

## Results

### Deep-Stack Variance Activations

**38 activations** across 4,800 hands (12 tables × 400 hands). Average ~3.2 activations per table. The trigger condition `pot > 0.40 * stack` fires reliably but infrequently — consistent with a narrow, scoped mechanism.

### Overall Metrics (12 tables)

| Bot | Mean | Median | Min | Max | Pos% | Bust% |
|-----|------|--------|-----|-----|------|-------|
| **Bot 11.0** | **+2,043** | +2,187 | -10,000 | +22,197 | 50.0% | 25.0% |
| drawdisc_v1 | +4,834 | +5,159 | -10,000 | +21,446 | 83.3% | 16.7% |
| Bot 7.6 | -1,848 | -3,909 | -10,000 | +26,234 | 33.3% | 41.7% |
| v3 | -6,374 | -8,080 | -10,000 | +1,642 | 8.3% | 50.0% |
| Pav 7.8 (8) | +5,426 | +2,049 | -10,000 | +32,937 | 62.5% | 37.5% |
| Pav 7.9 (8) | +2,558 | +5,735 | -10,000 | +23,527 | 50.0% | 50.0% |
| ref_bot_2 (8) | -5,967 | -5,614 | -10,000 | -3,755 | 0.0% | 12.5% |

### Bot 11.0 vs drawdisc Delta

| Metric | Bot 11.0 | drawdisc_v1 | Delta |
|--------|----------|-------------|-------|
| Mean | +2,043 | +4,834 | **-2,791** |
| Bust rate | 25.0% | 16.7% | **+8.3 pp** |
| Positive rate | 50.0% | 83.3% | -33.3 pp |

### Per-Field Breakdown

| Field | Bot 11.0 Mean | drawdisc Mean | Bot 11.0 Bust | drawdisc Bust | Mean Delta | Bust Delta |
|-------|---------------|---------------|---------------|---------------|------------|------------|
| **Pav-heavy** | **+9,639** | +3,738 | 25.0% | 0.0% | **+5,900** | +25.0 pp |
| Mixed | +1,760 | +1,464 | 25.0% | 50.0% | +295 | -25.0 pp |
| Reference | -5,270 | +9,300 | 25.0% | 0.0% | -14,570 | +25.0 pp |

### Per-Seed Detail

| Seed | Field | Bot 11.0 | drawdisc | Bot 7.6 | v3 | Pav 7.8 | Pav 7.9 | ref_bot_2 |
|------|-------|----------|----------|---------|-----|---------|---------|-----------|
| 8801 | Pav-heavy | +9,329 | +6,563 | -10,000 | -10,000 | -10,000 | +14,108 | — |
| 8802 | Pav-heavy | +17,029 | +2,974 | -9,914 | -370 | +281 | -10,000 | — |
| 8803 | Pav-heavy | -10,000 | +284 | -10,000 | -3,221 | +32,937 | -10,000 | — |
| 8804 | Pav-heavy | +22,197 | +5,132 | -3,909 | -3,420 | -10,000 | -10,000 | — |
| 8805 | Mixed | +10,228 | -10,000 | -10,000 | -10,000 | — | +23,527 | -3,755 |
| 8806 | Mixed | +4,624 | -10,000 | +7,999 | +1,642 | — | +5,735 | -10,000 |
| 8807 | Mixed | -10,000 | +21,446 | +7,967 | -3,035 | — | -10,000 | -6,378 |
| 8808 | Mixed | +2,187 | +4,412 | -10,000 | -8,080 | — | +17,095 | -5,614 |
| 8809 | Reference | -10,000 | +5,784 | -3,197 | -10,000 | +23,209 | — | -5,796 |
| 8810 | Reference | -5,407 | +5,159 | +26,234 | -10,000 | -10,000 | — | -5,986 |
| 8811 | Reference | -5,051 | +15,130 | -10,000 | -10,000 | +14,933 | — | -5,012 |
| 8812 | Reference | -622 | +11,126 | +2,645 | -10,000 | +2,049 | — | -5,198 |

Errors: 0. Zero runtime errors across all 12 tables.

## Gate Decision

| Criterion | Threshold | Actual | Result |
|-----------|-----------|--------|--------|
| Validator pass | Required | 4/4 passed | **PASS** |
| Table count | >=10 | 12 | **PASS** |
| Zero errors | Required | 0 | **PASS** |
| Activation >0 | >0 | 38 | **PASS** |
| Bot11 mean >= baseline-500 | >= +4,334 | +2,043 | **FAIL** |
| Bot11 bust <= baseline | <= 16.7% | 25.0% | **FAIL** |
| Meaningful improvement | mean +500 OR bust -5pp | neither | **FAIL** |

### Decision: REJECT

Bot 11.0 fails all three substantive gate criteria:
- Mean -2,791 chips below drawdisc baseline (threshold: >= baseline - 500 = +4,334)
- Bust rate +8.3pp above baseline (25.0% vs 16.7%)
- No meaningful improvement on either metric

The mechanism is not neutral — it is directionally harmful in aggregate, despite a promising +5,900 mean delta in Pav-heavy fields.

## Analysis

### Field Dependence

The deep-stack variance penalty shows extreme field dependence:

- **Pav-heavy (+5,900 mean advantage)**: The penalty helps against aggressive Pav opponents (7.8, 7.9) who create large pots and pressure situations. Tightening aggressive thresholds in deep-stack pots prevents marginal bets/raises that Pav would exploit.

- **Reference (-14,570 mean deficit)**: Against ref_bot_2 and Pav 7.8 in reference configuration, the penalty causes Bot 11.0 to systematically under-bet and miss value opportunities. The tightened thresholds mean Bot 11.0 checks back or calls instead of betting/raising in situations where drawdisc would extract value.

- **Mixed (+295, essentially tied)**: Mixed field is a compromise where Bot 11.0's Pav-heavy advantage and reference-field disadvantage partially cancel.

This field dependence mirrors Bot5's own history: `variance_penalty_factor=0.02` (lighter penalty) was optimal in the E3 ablation sweep; the original 0.08 was too aggressive. Here, the ×1.087 multiplier may be too aggressive for mixed/reference fields but well-calibrated for Pav-heavy.

### Why Pav-Heavy Benefits

Pav 7.8 and 7.9 are aggressive bots that build large pots and apply pressure. In Pav-heavy fields:
- Deep-stack pots form more frequently (aggressive betting builds pots faster relative to stacks)
- The variance penalty fires in exactly the spots where marginal aggression is most dangerous
- Tightening equity thresholds selectively removes the worst aggressive actions while preserving strong hands and draws

### Why Reference Suffers

ref_bot_2 is a passive, straightforward bot. In reference fields:
- Pots grow more slowly (fewer aggressive raises)
- When the variance penalty does fire, it's in spots where drawdisc's standard aggression would extract value from passive opponents
- The penalty becomes a value tax: Bot 11.0 checks back hands that drawdisc would bet for value

### Root Cause

The 0.40 * stack trigger threshold and 1.087 multiplier were derived from Bot5's `variance_penalty_factor=0.08` calibration, which the E3 ablation showed was suboptimal (0.02 was best). The current parameters may be:
- Too aggressive (1.087 is too large a discount)
- Too broad (0.40 * stack catches too many pots)
- Missing field-context adaptation (no opponent modeling to adjust the penalty by field composition)

### Potential Next Steps (Not Implemented)

If this line were to continue:
1. **Parameter sweep**: Test multiplier ∈ {1.03, 1.05, 1.087, 1.12} and trigger ∈ {0.30, 0.35, 0.40, 0.45, 0.50} across field types
2. **Field-adaptive trigger**: Adjust `var_mult` based on opponent aggression observed in early hands
3. **Directional split**: Apply the penalty only vs. aggressive opponents (detected via bet frequency), not passive ones
4. **Threshold-only approach**: Use a binary gate (skip marginal aggression entirely when deep) rather than continuous ×1.087 scaling

## Conclusion

The deep-stack variance penalty mechanism from Bot5's `variance_penalty_factor` lineage is **not viable as a standalone narrow addition to drawdisc_v1** with the current parameters (trigger = 0.40 * stack, multiplier = 1.087). It fails all substantive promotion gate criteria in 12-table direct ablation.

The Pav-heavy field result (+5,900 mean advantage) is a genuine positive signal, suggesting the mechanism has merit in aggressive-field contexts. However, the reference-field collapse (-14,570 mean deficit) makes the aggregate result clearly negative.

**Decision: REJECT**. Bot 11.0 is not promoted. drawdisc_v1 submission package unchanged. The experiment validates the Bot5 Direction report's risk assessment: "Over-tightening costs +EV in multiway where pot grows fast" (Risk: Medium) and "0.40 stack threshold catches too many/few pots" (Risk: Medium) both materialized.

**Small sample caveat**: N=12 tables (4 per field type) is minimal. The per-field results are directional only and subject to high variance. The Pav-heavy result in particular may be a sampling artifact (seed 8803: Bot11.0 bust -10,000, drawdisc +284 with Pav7.8 +32,937; seed 8804: Bot11.0 +22,197, drawdisc +5,132).

## Artifacts

- `docs/research-runs/_artifacts/bot-11-0-deep-stack-variance-penalty/ablation.jsonl` — Full 12-match JSONL results
- `docs/research-runs/_artifacts/bot-11-0-deep-stack-variance-penalty/summary.json` — Compact summary metrics

---

*Report generated from 12-table 400-hand direct ablation of Bot 11.0 (deep-stack variance penalty) vs drawdisc_v1 baseline in Pav-heavy, mixed, and reference field configurations. Temporary instrumented copy used for activation counting only; removed after counting. No production bots modified. drawdisc_v1 submission package unchanged.*
