# Bot 11.1 PFR-Adaptive Call-Widen Direction

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~14:00 +08:00
- **Objective**: Feasibility study for the second Bot5 mechanism only — PFR-adaptive preflop call widen (`_call_widen_pfr_mult` from mybot_5_2_7). Determine whether a narrow independently reimplemented PFR-adaptive call-widen mechanism has a clean insertion point and measurable activation space on drawdisc_v1 without importing Bot5 opponent model complexity.
- **Branch and HEAD**: `main` @ `46a891f` (Add experimental Bot 11.0 deep stack variance penalty)
- **Pre-run git status**: clean
- **Preceding reports**: [Bot 5 Series Lineage Direction](2026-06-01-bot-5-series-lineage-direction.md) (Decision A — Bot 11.0 candidate), [Bot 11.0 Build & Smoke](2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md) (REJECT — deep-stack variance penalty)

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (eval7)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Profiling method**: Temporary instrumented copy of drawdisc_v1 (`_temp_bot_11_1_profile/bot.py`) with:
  - `_compute_pfr_map(match_action_log, players)` — rolling per-seat PFR from `state["match_action_log"]`
  - `_identify_preflop_opener(action_log, hero_seat)` — opener seat and raise count from current-hand `action_log`
  - `_probe_call_situation()` — probe JSONL logging with `BOT11_1_PROBE_PATH` env var
  - Decision logic **UNCHANGED** from drawdisc_v1
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/_temp_bot_11_1_profile/bot.py` — TEMP instrumented (REMOVED after profiling)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (baseline, UNCHANGED)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9
  - `docs/official-fullhouse-engine/bots/ref_bot_2/bot.py` — ref_bot_2

## Hypothesis

Bot5 5.2.7's PFR-adaptive call-widen mechanism (`_call_widen_pfr_mult`, `actions.py:136-151`) contributed +30k aggregate by scaling call-chart widening by observed opponent PFR: higher PFR = wider call range. The hypothesis is that this concept can be independently reimplemented on drawdisc_v1 as a narrow preflop rule — adjusting price/pressure thresholds at drawdisc's call decision points based on a rolling observed PFR per opponent tracked from `state["match_action_log"]` — without importing Bot5's full opponent model, GTO charts, or EV pipeline.

## State Analysis

### What `game_state` Exposes

| Field | Source | Content |
|-------|--------|---------|
| `action_log` | Engine, current hand | All actions in the current hand up to this decision |
| `match_action_log` | Engine, cross-hand | Last 200 action entries across all hands: `hand_num`, `seat`, `bot_id`, `action`, `amount`, `street` |
| `players` | Engine | Per-player: `seat`, `bot_id`, `stack`, `is_folded`, `state` |

### PFR Tracking Feasibility

**Verdict: STATE IS SUFFICIENT.** `match_action_log` provides cross-hand per-seat action data. A minimal rolling PFR per opponent can be computed by counting `raise`/`all_in` preflop actions per seat divided by preflop opportunities (unique hand_nums where the opponent acted preflop). No files, network, or external data required.

### Opener Identification

The last preflop raiser seat is reliably identifiable from the current hand's `action_log` when a raise exists. Diagnostic confirmed: **100% identification rate** when there IS an actual raise in the action_log. Cases with `opener_seat=null` are unopened pots (hero hasn't posted blinds), not identification failures.

## Profile Configuration

| Parameter | Value |
|-----------|-------|
| Seeds | 8901–8906 (6 independent) |
| Hands per match | 400 |
| Table size | 6 |
| Total hands | 2,400 |
| Field Pav-heavy (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.8, Pav7.9 |
| Field Mixed (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.9, ref_bot_2 |
| Field Reference (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.8, ref_bot_2 |

## Proposed Mechanism (for profiling)

**Narrow rule**: At drawdisc_v1 preflop call decision points facing a single opener, adjust price/pressure thresholds by a PFR multiplier:

| Opener PFR | Bucket | Multiplier | Effect |
|------------|--------|------------|--------|
| <= 0.10 | nit | 0.85 | Tighten call thresholds 15% |
| 0.10–0.35 | mid | 1.00 | No change |
| >= 0.35 | loose | 1.20–1.25 | Widen call thresholds 20-25% |

**Insertion points** (4 decision points in `_preflop()`):
1. **Pressure gate** (line 66): Relax `pressure >= 2 or call_pressure >= 0.18 or owed > pot * 1.20` for strong hands vs loose opener
2. **Strong call** (line 88): Widen/narrow `owed <= pot * (0.66 + position * 0.28)` and `call_pressure <= 0.10`
3. **Playable call** (line 99): Widen/narrow `cheap` condition (`owed <= pot * (0.35 + position * 0.25) or call_pressure <= 0.07`) and position gate (`position > 0.35 or is_pair`)
4. **Weak call** (line 109): Widen/narrow `owed <= pot * 0.16 and position > 0.7 and score >= 42`

## Results

### Match-Level Summary (6 tables)

| Seed | Field | Instrumented | drawdisc_v1 | Bot 7.6 | v3 | Pav 7.8 | Pav 7.9 | ref_bot_2 |
|------|-------|-------------|-------------|---------|-----|---------|---------|-----------|
| 8901 | Pav-heavy | +1,147 | -10,000 | +38,853 | -10,000 | -10,000 | -10,000 | — |
| 8902 | Pav-heavy | -10,000 | +6,083 | -1,312 | +21,476 | -6,247 | -10,000 | — |
| 8903 | Mixed | -10,000 | +5,486 | +34,442 | -10,000 | — | -10,000 | -9,928 |
| 8904 | Mixed | +1,125 | +14,970 | +4,078 | -2,872 | — | -10,000 | -7,301 |
| 8905 | Reference | -10,000 | +33,076 | -10,000 | +4,044 | -10,000 | — | -7,120 |
| 8906 | Reference | +4,729 | -10,000 | -488 | -10,000 | +23,300 | — | -7,541 |

Errors: 0. Zero runtime errors across all 6 tables.

### Preflop Decision Profile

| Metric | Count |
|--------|-------|
| Total preflop probe entries | 1,816 |
| Unique hands | 1,732 |
| True facing-raise decisions (opener identified) | 453 |
| Unopened pot decisions (no raise, blinds not posted) | 1,198 |
| Free decisions (owed=0) | 165 |

### Action Distribution (all preflop)

| Action | Count | % |
|--------|-------|---|
| fold | 1,265 | 69.7% |
| call | 334 | 18.4% |
| check | 129 | 7.1% |
| raise | 87 | 4.8% |
| all_in | 1 | 0.1% |

### Group Distribution

| Group | Count | % |
|-------|-------|---|
| weak | 1,157 | 63.7% |
| playable | 509 | 28.0% |
| strong | 98 | 5.4% |
| premium | 52 | 2.9% |

### Opener PFR Bucket Distribution (true facing-raise only, n=453)

| Bucket | Count | % |
|--------|-------|---|
| nit (PFR <= 0.10) | 48 | 10.6% |
| mid (0.10 < PFR < 0.35) | 374 | 82.6% |
| loose (PFR >= 0.35) | 31 | 6.8% |

PFR statistics: min=0.036, max=1.000, mean=0.224, median=0.209.

### PFR Convergence

PFR-known decisions per hand range:
- Hands 0-99: ~163 (PFR accumulates from match_action_log)
- Hands 200-299: ~87 (rolling window begins cycling)
- Hands 300-399: ~49 (older entries rotate out)

The rolling 200-entry window in `match_action_log` degrades PFR data quality in later hands as preflop entries from early hands rotate out.

### Candidate Call Decisions by Group (single raiser, facing-bet)

| Group | Total | Calls | Folds | Would-Differ |
|-------|-------|-------|-------|-------------|
| premium | 32 | 2 | 0 | 0 |
| strong | 67 | 67 | 0 | 0 |
| playable | 345 | 184 | 161 | 2 |
| weak | 801 | 0 | 801 | 0 |

### Would-Differ Analysis

**3 total would-differ decisions** across 6 tables (2,400 hands):

| Hand | Group | Action | Opener PFR | Bucket | Direction |
|------|-------|--------|------------|--------|-----------|
| local_b168a8ba_h0037 | playable | call | 0.0526 | nit | Narrow: call→fold |
| local_a5f8fb1c_h0157 | playable | call | 0.0870 | nit | Narrow: call→fold |
| local_55d82aa7_h0005 | strong | fold | 0.6667 | loose | Widen: fold→call |

- Widen candidates (loose opener): **1** (0.17/table)
- Narrow candidates (nit opener): **2** (0.33/table)
- Per-table rate: **0.5**
- Would-differ rate among true facing-raise: 3/453 = **0.66%**

### Multi-Raise Context

| Context | Count |
|---------|-------|
| Single raise (facing one opener) | 1,245 |
| Multi-raise (3bet/4bet etc.) | 120 |

Only 120/1,816 (6.6%) preflop decisions involve multi-raise contexts.

### Key Structural Observations

1. **Strong hands never fold facing a single raiser**: 67/67 calls. No narrowing opportunity here.
2. **Weak hands never call facing a single raiser**: 801/801 folds. No widening opportunity here (weak hands don't meet even relaxed position/score thresholds).
3. **Playable hands are the only group with mixed behavior**: 184 calls, 161 folds. But only 22 of 345 have a known non-mid PFR opener.
4. **82.6% of identified openers have mid-range PFR**: In the 0.10-0.35 range where no behavioral change applies.
5. **PFR data degrades over hands**: The 200-entry rolling window means early-hand PFR data rotates out, reducing the mechanism's reach in later hands.

## Decision

**Select Decision B: REJECT.** The PFR-adaptive preflop call-widen mechanism from Bot5 5.2.7 cannot be independently reimplemented on drawdisc_v1 with a measurable activation space.

### Decision Matrix

| Criterion | Threshold | Actual | Result |
|-----------|-----------|--------|--------|
| State exposes enough history | Required | `match_action_log` provides cross-hand data | PASS |
| Opener identification reliable | >80% of true raises | 100% (453/453) | PASS |
| Measurable activation space | >= ~4-5 decisions/table | 0.5 | **FAIL** |
| Non-mid PFR buckets have reach | >= ~15% of facing-raise | 17.4% (nit + loose) | PASS (marginal) |
| Would-differ rate exceeds noise | >1% of decisions | 0.66% | **FAIL** |
| Per-seed sensitivity meets gate threshold | >= ~4/seed | 0.5 | **FAIL** |

### Root Cause Analysis

**Why the activation window is so narrow:**

1. **drawdisc preflop is structurally different from Bot5's GTO-chart preflop.** Bot5 5.2.7 used GTO preflop charts (`CALL_VS_OPEN`, `THREEBET_FREQS`) where every hand had a continuous call frequency (0.0–1.0) that could be scaled by a PFR multiplier. drawdisc uses discrete formula-based gates: binary fold/call decisions based on thresholds. A ×1.20 multiplier on a binary threshold only changes the decision when the hand falls in the narrow band between the old and new thresholds.

2. **Strong always calls, weak always folds.** In the strong group, 67/67 single-raiser decisions are calls — there's nothing to widen. In the weak group, 801/801 are folds and none meet even relaxed position/score criteria. Only playable hands have mixed behavior, but the PFR-sensitive band within playable is extremely narrow.

3. **Most opponents have mid-range PFR.** In a 6-max Swiss field (400 hands), opponent PFR converges toward a 0.15–0.30 range for most bots. Only 17.4% of identified openers fall outside the mid bucket where no change applies. Among those, the per-hand would-differ rate is 0.66% — below the noise floor.

4. **The 200-entry match_action_log window limits PFR data quality.** As hands progress, early-hand preflop entries rotate out, reducing PFR precision. PFR-known decisions drop from ~163 (hands 0-99) to ~49 (hands 300-399).

### Comparison with Prior Failed Narrow Mechanisms

| Bot | Mechanism | Activation | Gate Result |
|-----|-----------|------------|-------------|
| Bot 9.0 | Kelly continue gate | 0/3,600 hands | FAIL |
| Bot 9.1 | Kelly risk cap (conjunctive) | ~1.6 calls/seed | FAIL |
| Bot 10.1 | Preflop surgical rule | ~0.75 calls/seed | FAIL — below measurement threshold |
| **Bot 11.1** | **PFR-adaptive call widen** | **0.5 decisions/table** | **FAIL — below measurement threshold** |
| Bot 11.0 | Deep-stack variance penalty | 38/4,800 hands (3.2/table) | FAIL — harmful in aggregate |

Bot 11.1 has the narrowest activation window of any studied mechanism — narrower even than Bot 9.1's conjunctive Kelly cap (~1.6/seed) which was deemed untestable.

## Conclusion

The PFR-adaptive preflop call-widen mechanism from Bot5 5.2.7 is **architecturally incompatible with drawdisc_v1's formula-based preflop.** Bot5's chart-based preflop (continuous call frequencies applied to every hand in every position) provided a large surface area for PFR-adaptive scaling. drawdisc's formula-based preflop (binary fold/call gates with hard thresholds) provides a tiny surface area where a PFR multiplier can change an actual decision.

The state infrastructure (`match_action_log`) is adequate. The opener identification is reliable. But the activation window — 0.5 decisions per 400-hand table — is an order of magnitude below the measurement threshold. A 12-table gate study would see ~6 would-differ decisions total, which is noise.

**Both Bot5 mechanisms have now been evaluated for independent reimplementation on drawdisc_v1:**
1. Deep-stack variance penalty (Bot 11.0): REJECT — harmful in aggregate (mean -2,791)
2. PFR-adaptive call widen (Bot 11.1): REJECT — activation window too narrow (0.5/table)

**The Bot5→drawdisc bridge is closed.** No further Bot5 mechanisms are candidates for independent reimplementation on drawdisc_v1.

## Next Direction

The cumulative evidence across Bot 9.x, 10.x, and 11.x suggests that **narrow threshold-adjustment mechanisms on drawdisc_v1's existing decision points have exhausted their activation space.** Future mechanisms should either:

1. **Add new decision points** (not adjust existing thresholds) — a new branch in the decision tree with its own activation logic
2. **Target a different architectural layer** — postflop multiway navigation (identified in Bot 10.0 as the dominant loss mechanism: 98% of losses >500 chips in multiway pots)
3. **Accept drawdisc_v1 as the local optimum** for the formula-based narrow-mechanism approach and focus on field-composition adaptation (e.g., detecting Pav-heavy vs reference fields and switching strategies)

## Artifacts

- `docs/research-runs/_artifacts/bot-11-1-pfr-adaptive-call-widen-direction/profile_summary.json` — Compact profile summary
- `docs/research-runs/_artifacts/bot-11-1-pfr-adaptive-call-widen-direction/probe_samples.jsonl` — Sanitized sample of 100 probe entries (first 100 from seed 8901)
- `docs/research-runs/_artifacts/bot-11-1-pfr-adaptive-call-widen-direction/match_results.json` — 6-table match results

## Cleanup

- `docs/official-fullhouse-engine/bots/_temp_bot_11_1_profile/` — REMOVED
- `docs/official-fullhouse-engine/sandbox/_temp_run_bot11_1.py` — REMOVED
- `docs/official-fullhouse-engine/sandbox/_temp_analyze_bot11_1.py` — REMOVED
- `docs/official-fullhouse-engine/sandbox/_temp_bot11_1_probes/` — REMOVED
- drawdisc_v1 and all benchmark bots **UNCHANGED**

---

*Report generated from 6-table 400-hand instrumented profile of drawdisc_v1 with PFR-adaptive call-widen candidate rule. Temporary instrumented bot, runner, analyzer, and probe files removed after analysis. No production bots modified.*
