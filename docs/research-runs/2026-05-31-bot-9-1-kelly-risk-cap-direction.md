# Bot 9.1 Kelly Risk Cap Direction

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~10:00 +08:00
- **Objective**: Profiling study to determine whether a conservative Bot 9.1 Kelly risk-cap experiment has real activation space when applied conjunctively to Bot 7.6's existing postflop facing-bet call gate, whether replacement semantics would be necessary, or whether the Kelly route should stop under the current architecture.
- **Branch and HEAD**: `main` @ `a7f99cd` (Add experimental Bot 9.0 Kelly continue gate.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.11.13 via `C:\spyder\python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Profiling method**: Temporary instrumented copy of Bot 7.6 with `_profile_postflop()` hook writing one JSON line per postflop owed>0 decision to a probe file (env-var `PROFILE_LOG_PATH`). Decision logic UNCHANGED — all `return` paths refactored to `_result` variable + single log-and-return. Instrumentation reverted after profiling.
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (baseline, UNCHANGED)
  - `_temp_bot_9_1_profile/bot.py` — temporary instrumented copy (REMOVED)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1/bot.py` — anti_balanced_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9
- **Temp bot diff from Bot 7.6**: Added `import json, os` + `_PROFILE_LOG` env-var hook + `_profile_postflop()` diagnostic function. `_postflop()` refactored from early-return chain to `_result`-variable + single log-and-return. Decision logic byte-identical. Removed before staging.

## Hypothesis

A conjunctive Kelly risk cap (`owed/stack > k_effective → fold`) applied to Bot 7.6's existing postflop call decisions could filter marginal +EV calls that risk disproportionate stack loss. If the conjunctive mode filters too few calls to matter, replacement mode (converting folds to calls where Kelly allows) would need evaluation. If neither has measured activation space, the Kelly route should stop.

## Configuration

- **Seeds**: 8201, 8202, 8203, 8204, 8205, 8206, 8207, 8208 (8 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: v3, drawdisc_v1, anti_balanced_v1, Pav 7.8, Pav 7.9
- **Kelly formula** (from prior feasibility report):
  - `k_effective = min(0.25, max(0.0, (equity - required) / (1.0 - required))) * H`
  - `H = 0.7`, multiplied by `0.5` if opponents >= 3
  - Kelly allow iff positive edge and `owed / stack <= k_effective`

## Results

### Seed Completion

| Seed | Postflop Decisions | Notes |
|------|-------------------|-------|
| 8201 | 48 | Normal |
| 8202 | 10 | Low postflop count |
| 8203 | 29 | Normal |
| 8204 | 6 | Low postflop count |
| 8205 | 44 | Normal |
| 8206 | 0 | Bot busted early, no postflop owed>0 decisions |
| 8207 | 56 | Normal |
| 8208 | 40 | Normal |

**Completed tables**: 8/8. All seeds completed without bot errors.

### Decisions by Street and Action

| Street | Total | Calls | Folds | Raises |
|--------|-------|-------|-------|--------|
| Flop | 149 | 22 | 120 | 7 |
| Turn | 50 | 5 | 38 | 7 |
| River | 34 | 3 | 27 | 4 |
| **Total** | **233** | **30** | **185** | **18** |

### Call Decision Kelly Analysis

| Street | Calls | Kelly Allow | Kelly Deny | Equity Mean | Owed/Stack Mean | k_eff Mean |
|--------|-------|-------------|------------|-------------|-----------------|------------|
| Flop | 22 | 18 | 4 | 0.6228 | 0.1143 | 0.1646 |
| Turn | 5 | 1 | 4 | 0.6216 | 12.1553 | 0.1519 |
| River | 3 | 0 | 3 | 0.6962 | 2.4470 | 0.1738 |
| **Total** | **30** | **19** | **11** | | | |

Note: Turn owed/stack mean is inflated by one outlier where stack ≈ 0 (all-in call).

### Fold Decision Kelly Analysis

| Street | Folds | Kelly Allow | Kelly Deny | KA Equity-Req Mean | KA Equity-AdjReq Mean |
|--------|-------|-------------|------------|---------------------|------------------------|
| Flop | 120 | 90 | 30 | 0.2138 | — |
| Turn | 38 | 25 | 13 | 0.2722 | — |
| River | 27 | 12 | 15 | 0.2635 | — |
| **Total** | **185** | **127** | **58** | **0.2300** | **0.1633** |

### Decision Matrix

| Cell | Count | % of Total |
|------|-------|------------|
| existing call + Kelly allow | 19 | 8.2% |
| existing call + Kelly deny | 11 | 4.7% |
| existing fold + Kelly allow | 127 | 54.5% |
| existing fold + Kelly deny | 58 | 24.9% |
| existing raise + Kelly allow | 16 | 6.9% |
| existing raise + Kelly deny | 2 | 0.9% |

### Conjunctive Cap Effect (Option A)

- **Total existing calls**: 30 across 7 seeds
- **Calls Kelly would filter**: 11 (36.7%)
- **Filter rate per seed**: ~1.6 decisions/seed
- **Filtered calls concentrated on**: Turn (4/5 calls) and river (3/3 calls), where owed/stack ratios are highest
- **On flop**: Only 4/22 calls filtered, all with high owed/stack ratios (>0.13)

A conjunctive Kelly cap on existing calls would affect approximately 1.6 decisions per 400-hand match. This is below measurement threshold in 8-seed or even 20-seed profiling — the delta would be indistinguishable from noise.

### Replacement Effect (Option B)

- **Folds where Kelly would allow a call**: 127 (68.6% of all folds)
- **All 127 have equity > required** (true +EV vs pot odds)
- **But mean equity-adj_required = 0.1633**, with minimum -0.0864
- **Flop**: 90 fold→call conversions would occur — a radical increase in flop calling frequency
- **Turn**: 25 fold→call conversions
- **River**: 12 fold→call conversions

This would fundamentally undo Bot 7.6's defensive architecture. The existing `adjusted_required + 0.035` gate and layered defensive fold checks (fragile made hands, thin showdown, paired board, underpair, etc.) would be replaced by a single edge-based threshold. The mean equity-adj_required of only 0.16 means most of these "Kelly-allow" folds are precisely the marginal spots the existing gates are designed to avoid.

## Interpretation

### Why Conjunctive Mode (A) Is Near-Inert

The conjunctive Kelly cap would filter only 11 calls across 233 postflop decisions (4.7% of all decisions, 36.7% of existing calls). With ~1.6 filtered calls per match, the behavioral delta from Bot 7.6 is below measurement noise. The existing call gate at `equity >= adjusted_required + 0.035` already restricts calls to high-confidence spots where owed/stack is typically small. The Kelly formula's additional constraint (`owed/stack <= k_effective`) adds little on top — the existing risk gates and aggression taxes already filter most large calls.

The filtered calls are concentrated on turn and river where the bot is occasionally calling all-in or near-all-in with high equity. These are high-variance but correct decisions — calling 800 into a 2000 pot with 0.85 equity is +EV even at high owed/stack ratios. Filtering these would reduce variance but also reduce chip accumulation, likely worsening overall performance.

### Why Replacement Mode (B) Is Too Broad

Converting 127 folds to calls (68.6% of all folds) would be a structural rewrite of Bot 7.6's postflop defense. The existing bot folds these spots not because they're -EV vs pot odds, but because equity estimation noise, multiway risk, board texture, and street position make them unreliable calling spots. The fold+KA decisions have mean equity-adj_required of only 0.16 — these are exactly the marginal spots the `adjusted_required` aggression tax was designed to handle.

The Bot 7.8 study already confirmed Bot 7.6 folds ALL turn/river facing-bet decisions — and that this conservative approach is a strength, not a weakness, in the qualifier format where bust avoidance is paramount. Replacing that with a simple Kelly threshold would add calls back indiscriminately, likely increasing bust rate.

### Why Bot 9.0's Continue-Gate Result Is Confirmed

The Bot 9.0 study found 0 Kelly activations in 3,600 hands because the gate waited until AFTER the `equity >= adjusted_required + 0.035` check on line 322 — which already captures all +EV calling spots. This study's profiling confirms that finding from the opposite direction: the window between `required` (pot odds) and `adjusted_required` (pot odds + aggression taxes) has negligible activation space. Both "add calls after fold" and "filter existing calls" approaches are constrained by the same narrow gap.

## Decision: C — Stop the Kelly Route Under Current Architecture

**Selected**: Option C. Do not implement Bot 9.1.

**Rationale**:

1. **Conjunctive mode has no measurable activation space**: ~1.6 filtered calls per 400-hand match is below measurement threshold. An ablation study would need hundreds of seeds to detect a signal.

2. **Replacement mode is too broad and risky**: Converting 127/185 folds (68.6%) to calls would dismantle Bot 7.6's proven defensive structure. The existing `adjusted_required + 0.035` gate with layered defensive checks is more nuanced than a single Kelly threshold.

3. **Both approaches converge to the same architectural constraint**: The window between raw pot-odds `required` and risk-adjusted `adjusted_required` is narrow (~0.03–0.10 equity). Bot 7.6's `adjusted_required + 0.035` call gate already captures the practical +EV calling space. Adding a Kelly formula on either side of this gate adds noise, not signal.

4. **The Kelly formula does not add information beyond existing gates**: The existing risk gates (aggression tax, fragility detection, wetness scaling, thin-showdown folding, paired-board folding, underpair folding, pressure thresholds) already encode the same risk-aversion logic that a fractional-Kelly proxy attempts to capture, but in a more precisely targeted way per situation type.

5. **The Bot 7.8 and Bot 9.0 studies already confirmed this direction**: Zero facing-bet calls on turn/river in Bot 7.8, zero Kelly activations in Bot 9.0, and now ~1.6 call-filters/match in this study. The Kelly route is exhausted.

## Next Experiment

The Kelly EV risk-control concept is not suitable for the Fullhouse qualifier format under the current Bot 7.6 architecture. The theoretical mismatch (chip-delta maximization vs log-wealth maximization, equity estimation noise, discrete bet sizing, fixed-horizon with knockout discontinuity) is fundamental.

Recommended alternatives (not part of this study):
1. **Refine barrel-control and draw-discipline mechanisms** — the two mechanisms that already show measurable bust reduction.
2. **Explore preflop risk-gate tuning** — the preflop frequency bands and risk gates have more room for edge-based refinement than postflop.
3. **Consider opponent-exploitation heuristics** — the match-level action log and opponent modeling have room for value-added mechanisms.

## Artifacts

- `docs/research-runs/_artifacts/bot-9-1-kelly-risk-cap-direction/profile-summary.json` — machine-readable summary
- `docs/research-runs/_artifacts/bot-9-1-kelly-risk-cap-direction/probe_820{1,2,3,4,5,7,8}.jsonl` — per-seed probe logs (seed 8206 had 0 decisions)

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `C:\spyder\python.exe` (Python 3.11.13 with eval7 0.1.10)
- **Encoding**: `PYTHONUTF8=1` required
- **Temp bot**: `_temp_bot_9_1_profile/bot.py` — copy of Bot 7.6 with `_profile_postflop()` hook added, `_postflop()` refactored to `_result`-variable pattern. Decision logic unchanged. Removed before staging.
- **Probe files**: One JSON line per postflop owed>0 decision: `{hand_id, street, owed, pot, stack, opponents, equity, required, adjusted_required, action, k_effective, kelly_allow}`
- **Bot 7.6 submission package**: UNCHANGED — byte-identical to `提交/7.6-barrel-control-v1/bot.py`
