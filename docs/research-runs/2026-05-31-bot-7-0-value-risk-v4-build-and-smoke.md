# Bot 7.0 (value_risk_v4) Build and Smoke — 2026-05-31

**Status**: Experimental. Bot 7.0 did not outperform v3 in the 4-seed smoke.

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~17:00 UTC+1 (BST)
- **Objective**: Build `mybot_7_0_value_risk_v4` as a narrow derivative of v3 with a deterministic frequency-band preflop pipeline, then smoke-test against v3 + reference opponents at 4 seeds x 400 hands.
- **Branch and HEAD**: `main` @ `1f88301` (Profile Pav 7.8 structural advantage.)
- **Pre-run git status**: clean (pre-build); dirty (post-build with new v4 bot + report)
- **Directory renamed post-run**: `mybot_value_risk_v4` → `mybot_7_0_value_risk_v4` on 2026-05-31 to conform to development-order naming. The actual match was run under the original directory name `mybot_value_risk_v4`; `bot.py` is byte-for-byte identical across the rename.

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4` — Bot 7.0 (experimental, single-file `bot.py`)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3` — v3 baseline (self-authored)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1` — self-authored reference
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7` — external Pav 7.7
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8` — external Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9` — external Pav 7.9

## Hypothesis

v4 replaces the v3 hard-threshold preflop with position-aware frequency bands and conservative stack/risk gates, while preserving the v3 postflop identically. At small sample (4×400 hands), v4 and v3 should show comparable aggregate strength, with v4 potentially exhibiting fewer busts due to the risk gates. However, the Pav 7.8 bot has demonstrated structural advantage in prior profiling and may dominate individual seeds.

**Post-hoc note**: Bot 7.0 is experimental. It did not outperform v3 in this 4-seed smoke. See Interpretation.

## Commands

### Validator (v4) — original run (under `mybot_value_risk_v4`)

```bash
cd docs/official-fullhouse-engine
.venv310/Scripts/python.exe -u sandbox/validator.py "bots/mybot_value_risk_v4" --json
```

### Validator (v4) — re-run post-rename (under `mybot_7_0_value_risk_v4`)

```bash
cd docs/official-fullhouse-engine
set PYTHONUTF8=1 && .venv310/Scripts/python.exe sandbox/validator.py "bots/mybot_7_0_value_risk_v4" --json
```

**Re-run outcome**: PASS — all 4 tests (all_in, check, fold, all_in) passed. 0 errors. Confirmed `bot.py` is byte-for-byte identical after the directory rename.

### Match (4 seeds) — original run (under `mybot_value_risk_v4`)

```bash
cd docs/official-fullhouse-engine
.venv310/Scripts/python.exe -u sandbox/match.py \
  "bots/mybot_value_risk_v4" \
  "bots/mybot_value_risk_v3" \
  "bots/mybot_final_drawdiscipline_v1" \
  "bots/external_pav_skantbot7_7" \
  "bots/external_pav_skantbot7_8" \
  "bots/external_pav_skantbot7_9" \
  --hands 400 --seed <SEED> --json
```

Seeds: 6101, 6102, 6103, 6104

**Note**: The match was run under `mybot_value_risk_v4` and is preserved as-is. Only the directory name changed after the run; `bot.py` is byte-for-byte identical.

## Configuration

- **Seeds**: 6101, 6102, 6103, 6104
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: v3, drawdiscipline_v1, Pav 7.7, Pav 7.8, Pav 7.9

## Implementation Summary

`mybot_7_0_value_risk_v4` is derived from `mybot_value_risk_v3` with the following narrow changes:

1. **Frequency-band preflop pipeline**: Replaced hard if/else threshold decisions with a deterministic frequency lookup table `_PF_BAND[group][pos_band]` providing `[open%, call%, raise%, jam%]` per hand group (premium/strong/playable/weak) and position band (EP/MP/LP).

2. **Deterministic pseudo-random**: All frequency decisions use `_pf_rnd(state, offset)` derived from the existing `_stable_seed` generator (FNV-1a hash of hand_id, seat, pot, action_log) — no Python `random` import.

3. **Conservative stack/risk gates**: Added `_jam_gate_ok`, `_call_gate_ok`, and `_risk_discount` functions that reduce action frequencies when call-pressure, pot-multiples, stack depth, or opponent pressure exceed safe thresholds for a given hand group. Marginal hands fold to heavy pressure.

4. **Postflop unchanged**: The `_postflop` function and all shared helpers (`_preflop_score`, `_estimate_equity`, `_position_score`, etc.) are identical to v3.

5. **Compliance**: Single `bot.py`, imports only `eval7`, single `decide(game_state)` entry point, no file/network/concurrency access.

## Provenance Statement

- `mybot_7_0_value_risk_v4/bot.py` is an independent derivative of the self-authored `mybot_value_risk_v3/bot.py`.
- No code was copied, imported, or transcluded from any external_pav bot.
- The frequency-band strategy (position-aware action mixing with deterministic seeding) was designed and implemented from first principles for this candidate.
- All frequency values, risk-gate thresholds, and sizing formulas are original calibrations.

## Results — Newly Measured Metrics

### Validator Outcome

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_value_risk_v4` (original run) | PASS | 0 | All 4 tests: all_in, check, fold, all_in |
| `mybot_7_0_value_risk_v4` (post-rename re-run) | PASS | 0 | All 4 tests passed; byte-for-byte identical bot.py |

### Match Results (chip deltas from 10,000 starting stack)

| Seed | v4 | v3 | drawdisc_v1 | Pav 7.7 | Pav 7.8 | Pav 7.9 | Duration |
|------|----|----|-------------|---------|---------|---------|----------|
| 6101 | **-10,000** | -10,000 | -5,792 | -10,000 | **+45,792** | -10,000 | 2.19 s |
| 6102 | **-1,582** | +2,397 | -10,000 | **+29,185** | -10,000 | -10,000 | 2.87 s |
| 6103 | **+210** | +1,255 | **+17,022** | -10,000 | +1,513 | -10,000 | 2.12 s |
| 6104 (367h) | **-10,000** | -10,000 | -10,000 | -10,000 | **+50,000** | -10,000 | 1.53 s |

**Summary (mean ± range):**

| Bot | Mean Delta | Range | Positive | Busts | Errors |
|-----|-----------|-------|----------|-------|--------|
| v4 | **-5,343** | [-10,000, +210] | 1 / 4 | 2 / 4 | 0 |
| v3 | **-4,087** | [-10,000, +2,397] | 2 / 4 | 2 / 4 | 0 |
| drawdisc_v1 | **-2,193** | [-10,000, +17,022] | 1 / 4 | 2 / 4 | 0 |
| Pav 7.7 | **-454** | [-10,000, +29,185] | 1 / 4 | 3 / 4 | 0 |
| Pav 7.8 | **+21,826** | [-10,000, +50,000] | 3 / 4 | 1 / 4 | 0 |
| Pav 7.9 | **-10,000** | [-10,000, -10,000] | 0 / 4 | 4 / 4 | 0 |

## Historical Evidence

From `docs/research-runs/2026-05-31-pav78-structural-profile.md` (2026-05-31):
- Pav 7.8 was profiled as having structural advantages (broader preflop opening ranges, multi-street aggression, adaptive sizing) over the v3-class bots.

From `docs/research-runs/2026-05-31-pav-ladder-endurance.md` (2026-05-31):
- value_risk_v3 showed competitive but volatile performance against the Pav 7.x ladder at 2,000 hands per seed (5 seeds).

## Failures / Timeouts

- None. All 4 seeds completed without bot errors, timeouts, or crashes.
- Seed 6104 terminated early at 367 hands (Pav 7.8 acquired all 60,000 chips), which is normal match behavior when only one player has chips remaining.

## Interpretation

1. **Bot 7.0 (v4) is experimental and did not outperform v3 in this 4-seed smoke.** v4 mean -5,343 vs v3 mean -4,087 — a difference of ~1,256 chips (3.1 BB/100) that is well within 400-hand variance. Directionally, v4 is slightly behind but the range overlap is complete.

2. **Pav 7.8 dominates the field as expected.** Three wins (seeds 6101, 6104) and one near-positive (seed 6103, +1,513) confirm the structural advantage noted in prior profiling. The mean +21,826 is +55 BB/100.

3. **The frequency-band preflop does not meaningfully change v4-vs-v3 relative strength in this test.** The two bots bust together (seeds 6101, 6104) and survive together (seeds 6102, 6103) in all 4 seeds. This is consistent with the design goal of "narrow preflop-only improvement" — the risk gates and frequency mixing shift decision edges but do not radically alter the bot's overall equity profile at 400 hands.

4. **Pav 7.9 is the field's weakest bot** (4/4 busts, mean -10,000). This is extreme even for a Pav-series bot and warrants a separate structural investigation.

5. **Random seed has an outsized impact.** Pav 7.7 goes from -10,000 (bust) in 3 seeds to +29,185 (dominating) in seed 6102. At 400 hands with 6 players, a single large-pot cooler can determine the entire match outcome.

6. **This is only a small sample.** Four seeds at 400 hands each = 1,600 hands total. No statistical significance should be inferred. Directional consistency with prior profiling (Pav 7.8 dominance) is the strongest signal.

## Next Experiment

1. Run v4 vs v3 in a 2-player heads-up match (no Pav interference) at 4 seeds x 1,000 hands to isolate the frequency-band preflop effect without cross-contamination from multi-way dynamics and external bot variance.

2. If v4 underperforms v3 in heads-up, calibrate the `_PF_BAND` frequency values upward for premium/strong groups (current premium open 88-94% could be raised to 93-97%).

3. Investigate Pav 7.9's extreme bust rate — 4/4 busts here and consistent underperformance in prior runs suggests either a configuration bug or a strategy mismatch with the 6-max format.

## Artifacts

Match JSON output captured inline in commands above. No separate artifact files saved — the 4 seeds' results are fully captured in the Results table.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Match engine path**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 installed via Cython<3 workaround)
- **Encoding**: `--json` flag avoids emoji-print codepath issues on GBK terminals
- **Seeds**: 6101–6104 produce deterministic but distinct card sequences per the engine's LCG-based shuffle
- **v4 source**: `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` (single file, 503 lines)
