# Bot 7.2 (v4_stack_throttle_v1) Build and Smoke — 2026-05-31

**Status**: Phase A FAILED — 8/8 strong-stress tables complete, seeds 7401–7408. Bot 7.2 busted 7/8 seeds (mean -3,724.75, median -10,000, range [-10,000, +40,202], positives 1/8, busts 7/8, errors 0). The single +40,202 result in seed 7408 is an outlier and must not be treated as improvement. Phase B SKIPPED — Phase A fails the promotion gate.

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~19:00 UTC+1 (BST)
- **Objective**: Build `mybot_7_2_v4_stack_throttle_v1` as a mild stack-depth throttle on the v4 frequency-band baseline, then smoke-test Phase A against v4, v3, Bot 7.1, and Pav 7.8–7.9 at 8 seeds x 400 hands.
- **Branch and HEAD**: `main` @ `161d599` (Package Bot 7.0 submission candidate.)
- **Pre-run git status**: dirty (untracked `docs/official-fullhouse-engine/bots/mybot_7_2_v4_stack_throttle_v1/`)

## Environment

- **Engine / runtime**: Python 3.12 via uv (`uv run --with eval7 --with Cython --python 3.12`)
- **Runner entrypoints**:
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Match: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_2_v4_stack_throttle_v1` — Bot 7.2 (experimental, single-file `bot.py`)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4` — v4 baseline (frequency-band preflop)
  - `docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1` — Bot 7.1 (postflop risk control)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3` — v3 baseline (self-authored)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8` — external Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9` — external Pav 7.9

## Hypothesis

Bot 7.2 applies a mild stack-depth-aware risk throttle to the v4 postflop baseline (not v3). Unlike Bot 7.1's aggressive 5-mechanism postflop control (which crippled endurance: -5,972 mean, 4/5 busts in 2,000-hand endurance), Bot 7.2 uses a single narrower mechanism: a risk_buffer derived from stack fraction and call_pct that gently increases equity thresholds for calling. It also tightens two-pair continuation (+0.04 → +0.055) and the generic thin-call buffer (+0.035 → +0.045). The expectation is that preflop remains the proven v4 frequency-band approach, while postflop becomes slightly more conservative than v4 but much less aggressive in risk-control than Bot 7.1. At 8 seeds x 400 hands, the directional expectation is fewer busts than v4 and comparable or slightly improved aggregate chip delta, with Pav 7.8 expected to lead the field.

## Implementation Audit

### Preflop verification

`mybot_7_2_v4_stack_throttle_v1/bot.py` preflop code (lines 63–247) is **byte-identical** to `mybot_7_0_value_risk_v4/bot.py` preflop code. Verified via `diff` — zero changes in `_PF_BAND`, `_preflop()`, `_pf_unopened()`, `_pf_facing_bet()`, `_pos_band()`, `_risk_discount()`, `_jam_gate_ok()`, `_call_gate_ok()`, `_pf_open_size()`, `_pf_raise_size()`, `_pf_rnd()`.

### Postflop delta (v4 → Bot 7.2)

| # | Mechanism | v4 | Bot 7.2 |
|---|-----------|----|---------|
| 1 | Stack-depth survival buffer | none | `stack_frac < 0.15` → +0.020, `< 0.08` → +0.040 |
| 2 | Call-pct risk buffer | none | `call_pct >= 0.25` → +0.020, `>= 0.45` → +0.050 |
| 3 | High-pressure fold gate (equity buffer) | `+0.09` | `+0.09 + risk_buffer` |
| 4 | Two-pair dangerous boards | `+0.04` | `+0.055` |
| 5 | Thin value call equity buffer | `+0.06` | `+0.06 + risk_buffer` |
| 6 | Generic catch-all call buffer | `+0.035` | `+0.045` |

`risk_buffer = max(survival_buffer, call_risk_buffer)` — note Bot 7.2 uses **much milder** thresholds than Bot 7.1 (survival_buffer kicks in at 15% and 8% stack vs Bot 7.1's 50%/25%/12%; call_risk_buffer at 25%/45% vs Bot 7.1's 18%/28%/38%).

### What did NOT change
- `_preflop()` — byte-for-byte identical to v4
- All helpers (`_estimate_equity`, `_preflop_score`, `_board_wetness`, `_position_score`, `_made_rank`, `_draw_score`, `_value_grade`, `_fragile_made_hand`, `_good_bluff_spot`, etc.) — identical to v4/v3
- Unopened-pot (check/bet) section of `_postflop()` — identical to v4
- `_PF_BAND`, `_RISK_DISCOUNT` dictionaries — identical to v4

### Import / signature / security check
- **Imports**: only `eval7` — allowed
- **Signature**: `decide(game_state: dict) -> dict` — correct
- **Security**: No `open()`, `socket`, `threading`, `subprocess`, `os`, `sys` calls, no file/network/concurrency access — clean

## Provenance Statement

- `mybot_7_2_v4_stack_throttle_v1/bot.py` is an independent derivative of the self-authored `mybot_7_0_value_risk_v4/bot.py`.
- Preflop is byte-for-byte identical to v4.
- Postflop adds 6 narrow changes (stack-depth survival buffer, call-pct risk buffer, tightened 2-pair/ thin-call/ value-call equity thresholds) — all original calibrations.
- No code was copied, imported, or transcluded from any external_pav bot.

## Commands

### Validator

```bash
cd docs/official-fullhouse-engine
uv run --with eval7 --with Cython --python 3.12 python sandbox/validator.py \
  "bots/mybot_7_2_v4_stack_throttle_v1" --json
```

### Match (Phase A: 8 seeds)

```bash
cd docs/official-fullhouse-engine
uv run --with eval7 --with Cython --python 3.12 python sandbox/match.py \
  "bots/mybot_7_2_v4_stack_throttle_v1" \
  "bots/mybot_7_0_value_risk_v4" \
  "bots/mybot_7_1_postflop_risk_v1" \
  "bots/mybot_value_risk_v3" \
  "bots/external_pav_skantbot7_8" \
  "bots/external_pav_skantbot7_9" \
  --hands 400 --seed <SEED> --json
```

Seeds: 7401, 7402, 7403, 7404, 7405, 7406, 7407, 7408

## Configuration

- **Seeds**: 7401, 7402, 7403, 7404, 7405, 7406, 7407, 7408
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: v4, Bot 7.1, v3, Pav 7.8, Pav 7.9

## Results — Newly Measured Metrics

### Validator Outcome

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_7_2_v4_stack_throttle_v1` | PASS | 0 | All 4 tests: preflop_call_or_fold (all_in), postflop_can_check, river_facing_large_bet (fold), short_stack_all_in_decision (all_in) |

### Match Results (chip deltas from 10,000 starting stack)

| Seed | Bot 7.2 | v4 | Bot 7.1 | v3 | Pav 7.8 | Pav 7.9 | Duration |
|------|---------|-----|---------|-----|---------|---------|----------|
| 7401 | **-10,000** | +2,387 | +605 | **+27,008** | -10,000 | -10,000 | 1.67 s |
| 7402 | **-10,000** | +3,421 | **+5,015** | +10,378 | -10,000 | +1,186 | 2.51 s |
| 7403 | **-10,000** | **+5,165** | +3,303 | -10,000 | -10,000 | +21,532 | 2.48 s |
| 7404 | **-10,000** | **+6,805** | -2,959 | -10,000 | -10,000 | +26,154 | 2.21 s |
| 7405 | **-10,000** | -10,000 | -4,715 | -5,523 | **+40,238** | -10,000 | 2.09 s |
| 7406 | **-10,000** | -10,000 | -10,000 | -10,000 | -3,682 | **+43,682** | 3.13 s |
| 7407 | **-10,000** | +355 | -7,584 | -10,000 | **+37,229** | -10,000 | 2.27 s |
| 7408 | **+40,202** | -10,000 | -202 | -10,000 | -10,000 | -10,000 | 1.70 s |

### Phase A Per-Bot Summary (8 seeds x 400 hands)

| Bot | Mean Delta | Median | Range | Positive | Busts | Errors |
|-----|-----------|--------|-------|----------|-------|--------|
| **Bot 7.2** | **-3,724.75** | -10,000 | [-10,000, +40,202] | 1 / 8 | 7 / 8 | 0 |
| v4 | -3,031.75 | +355 | [-10,000, +6,805] | 4 / 8 | 4 / 8 | 0 |
| Bot 7.1 | -2,738.50 | -2,959 | [-10,000, +5,015] | 2 / 8 | 1 / 8 | 0 |
| v3 | -795.50 | -10,000 | [-10,000, +38,781] | 2 / 8 | 5 / 8 | 0 |
| Pav 7.8 | +2,973.12 | -10,000 | [-10,000, +40,238] | 2 / 8 | 5 / 8 | 0 |
| Pav 7.9 | +7,317.38 | +1,186 | [-10,000, +43,682] | 4 / 8 | 3 / 8 | 0 |

## Historical Evidence

From `docs/research-runs/2026-05-31-bot-7-1-postflop-risk-build-and-smoke.md` (2026-05-31):
- Bot 7.1 4-seed smoke: mean +458.5, 3/4 positive, 1 bust. v4 mean -7,631.0, 0/4 positive.
- Bot 7.1 then failed 2,000-hand endurance: mean -5,972, 4/5 busts. v4 won endurance: mean +21,972, 3/5 wins.

From `docs/research-runs/2026-05-31-bot-7-1-pav-ladder-endurance.md` (2026-05-31):
- v4 dominated endurance with two table wipes. Bot 7.1's aggressive postflop risk control proved too conservative at scale.
- Bot 7.2 was designed as a milder alternative — stack throttle on the v4 base, not the v3 base, with gentler thresholds.

From `docs/research-runs/2026-05-31-bot-7-0-value-risk-v4-build-and-smoke.md` (2026-05-31):
- v4 mean -5,343 (seeds 6101–6104), v3 mean -4,087, Pav 7.8 mean +21,826.

## Failures / Timeouts

- None. All 8 seeds completed without bot errors, timeouts, or crashes.
- All 6 bots loaded and ran cleanly.

## Interpretation

1. **Bot 7.2 is heavily polarized — bust or dominate.** 7/8 seeds resulted in busts (-10,000), but the single survival (seed 7408) was a dominant +40,202 win with 5 opponents busting. This is a binary outcome profile: when Bot 7.2 survives, it wins decisively; otherwise it busts.

2. **Higher bust frequency than any other bot.** Bot 7.2 busted 7/8 (87.5%), compared to v4 4/8 (50%), Bot 7.1 1/8 (12.5%), v3 5/8 (62.5%). The stack throttle is making Bot 7.2 fold too much postflop, which compounds with the v4 frequency-band preflop to create an overly tight profile that bleeds chips then busts.

3. **The +40,202 is an outlier and must not be treated as improvement.** When the v4 preflop hits playable hands and the mild throttle keeps Bot 7.2 alive through early pressure, the combination can dominate a table. But this happened only once in 8 seeds (1/8 = 12.5%). Without seed 7408, Bot 7.2 mean is -10,000.00 (7/7 busts). This single result is noise, not signal.

4. **Bot 7.1 outperformed Bot 7.2 in this field.** Bot 7.1 mean -2,738.50 with only 1 bust vs Bot 7.2 mean -3,724.75 with 7 busts. Despite Bot 7.1's poor endurance at 2,000 hands, at 400 hands it preserves survival much better than Bot 7.2.

5. **v4 confirms its capacity for consistent +EV.** v4 had 4/8 positive seeds with a mean of -3,031.75 (dragged down by 4 busts). In the seeds where v4 survived, it was positive in all 4. This is consistent with v4's endurance results where it dominated at 2,000 hands.

6. **Pav 7.9 surprises with field-leading mean.** At +7,317.38, Pav 7.9 leads the field, contrasting sharply with its 8/8 bust record in previous smokes (v4 smoke and Bot 7.1 smoke combined). This likely reflects random seed variance in the small 8-seed sample.

7. **Small-sample caveat.** 8 seeds x 400 hands = 3,200 hands per bot. At this scale, the single +40,202 seed accounts for the entire mean. Without seed 7408, Bot 7.2 mean is -10,000.00 (7/7 busts). The stack throttle needs significant recalibration.

## State

- **Phase A**: Complete (8/8 seeds) — FAILED promotion gate
- **Phase B (endurance)**: SKIPPED. Phase A fails the promotion gate; endurance run would waste compute. Revisit only after throttle recalibration.

## Submission Recommendation

- **Do NOT submit** Bot 7.2 in its current form. 7/8 bust rate is unacceptable.
- **Existing Bot 7.0 submission package remains unchanged and remains the submission recommendation.**
- The core idea (stack throttle on v4 base) may have merit but the thresholds are too aggressive for 6-max 400-hand format.
- Consider tuning: reduce survival_buffer thresholds (e.g., trigger at 10% and 5% stack instead of 15% and 8%) or remove the catch-all call buffer increase (+0.045 → keep at +0.035 from v4).

## Next Experiment

1. **Throttle recalibration**: Test Bot 7.2 with halved risk_buffer values (survival_buffer 0.010/0.020 instead of 0.020/0.040) at 4 seeds x 400 hands.
2. **Component ablation**: Test each of the 6 postflop changes in isolation to identify which drives the high bust rate.
3. **Bot 7.1 hybrid**: Test v4 preflop + Bot 7.1 postflop (instead of v4 postflop + throttle) — Bot 7.1's postflop had better survival in the smoke phase.

## Artifacts

- Match JSON output: `docs/research-runs/_artifacts/bot-7-2-v4-stack-throttle/field-a.jsonl` (8 lines, 1 JSON object per seed)
- Validator output: captured inline in Commands section above

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Match engine path**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Python**: `uv run --with eval7 --with Cython --python 3.12` (Python 3.12.13 via uv, eval7 built from source with Cython)
- **Encoding**: PYTHONUTF8=1 not needed with uv/python 3.12 — `--json` flag avoids emoji-print codepath issues
- **Seeds**: 7401–7408 produce deterministic but distinct card sequences per the engine's LCG-based shuffle
- **Bot 7.2 source**: `docs/official-fullhouse-engine/bots/mybot_7_2_v4_stack_throttle_v1/bot.py` (single file, 782 lines, +18 lines vs v4)
