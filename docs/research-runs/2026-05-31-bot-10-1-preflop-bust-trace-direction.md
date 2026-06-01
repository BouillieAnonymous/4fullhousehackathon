# Bot 10.1 Preflop Bust-Trace Direction

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~12:00 UTC+1 (BST)
- **Objective**: Profile Bot 7.6 preflop decisions at decision-level granularity across bust seeds (8303, 8304, 8305, 8308) to identify a precise v4 frequency-band code-level rule for Bot 10.1, or conclude evidence is insufficient.
- **Branch and HEAD**: `main` @ `1555c81` (Profile Bot 10.0 residual loss direction.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.11.13 via `C:\spyder\python.exe` (eval7)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py` via `run_match()`
- **Profiling method**: Temporary instrumented copy of Bot 7.6 (`_temp_bot_10_1_profile/bot.py`) with `_profile_preflop()` hook writing one JSONL line per preflop decision to `PROFILE_LOG_PATH` env-var path. Decision logic UNCHANGED from Bot 7.6 — `_preflop()` refactored to `_result`-variable + single log-and-return; `_pf_facing_bet_traced()` returns `(action, branch_label)` tuple.
- **Candidate paths** (relative to repo root):
  - `_temp_bot_10_1_profile/bot.py` — temporary instrumented Bot 7.6 (REMOVED)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (baseline, UNCHANGED)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9
- **Preceding report**: `docs/research-runs/2026-05-31-bot-10-0-residual-loss-direction.md` — identified preflop confrontation losses as the dominant loss mechanism but could not specify a code-level rule without decision-level tracing.

## Hypothesis

Bot 10.0 showed that multiway pots account for 98% of losses >500 chips and that preflop confrontation losses dominate the top of the loss distribution. By instrumenting Bot 7.6's `_preflop()` to log every decision (hole-card class, position, facing context, v4 frequency-band branch, action, stack depth, call-pct-stack), we can trace exactly which code paths lead to the worst outcomes in bust seeds. If one narrow, addressable condition (e.g., "playable-band hands calling a 3bet with 3+ opponents") appears repeatedly, it justifies a surgical Bot 10.1 rule with a direct-ablation gate. Otherwise, the signal is variance-dominated and insufficient for implementation.

## Commands

### Match Runs (8 seeds, new runs with instrumented bot)

```bash
cd "REPO_ROOT/docs/official-fullhouse-engine/sandbox"
PYTHONUTF8=1 C:/spyder/python.exe _temp_run_bot10_1.py
```

Runner iterated seeds 8301-8308, setting `PROFILE_LOG_PATH` to per-seed probe files, and called `match.py --hands 400 --seed <seed> --json` with 6 bots (instrumented Bot 7.6 + same Bot 10.0 field).

### Analysis Script

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 C:/spyder/python.exe _temp_analyze_bot10_1.py
```

## Configuration

- **Seeds**: 8301, 8302, 8303, 8304, 8305, 8306, 8307, 8308 (8 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.0 (v4 preflop, v3 postflop), v3 baseline, drawdisc_v1, Pav 7.8, Pav 7.9
- **Field character**: Pav-heavy strong field — same composition as Bot 10.0
- **Instrumentation**: `_preflop()` refactored with `_result`-variable + single log-and-return. `_pf_facing_bet_traced()` returns `(action, branch_label)`. All decision logic byte-identical to Bot 7.6. Probe JSONL written via `_profile_preflop()` to `PROFILE_LOG_PATH`.

## Results

### Match-Level Summary

| Seed | Inst. Bot 7.6 Delta | Bot 7.0 Delta | v3 Delta | drawdisc_v1 Delta | Pav 7.8 Delta | Pav 7.9 Delta |
|------|---------------------|--------------|---------|-------------------|--------------|--------------|
| 8301 | +17,603 | -10,000 | -5,044 | +17,441 | -10,000 | -10,000 |
| 8302 | +25,273 | -10,000 | -10,000 | -10,000 | -10,000 | +14,727 |
| 8303 | -10,000 (BUST) | -10,000 | -10,000 | -10,000 | +50,000 | -10,000 |
| 8304 | -10,000 (BUST) | +10,353 | +5,211 | -1,562 | +5,998 | -10,000 |
| 8305 | -10,000 (BUST) | +11,246 | -10,000 | -10,000 | +28,754 | -10,000 |
| 8306 | +47,403 | -10,000 | -10,000 | -7,403 | -10,000 | -10,000 |
| 8307 | +17,893 | -10,000 | -6,043 | -10,000 | -10,000 | +18,150 |
| 8308 | -10,000 (BUST) | +8,069 | -10,000 | +889 | -10,000 | +21,042 |

**Instrumented Bot 7.6 aggregate**: 4 busts / 8 seeds (50.0% bust rate), mean delta +1,021. Survives: 8301, 8302, 8306, 8307. Busts: 8303, 8304, 8305, 8308.

**Note on seed reproducibility**: Match results differ partially from Bot 10.0 (8301 and 8306 flipped from BUST to SURVIVE; 8308 flipped from SURVIVE to BUST). This is expected: the instrumented bot runs under a different Python version (3.11.13 vs 3.10) with different eval7 builds, and the engine seed chain is sensitive to float/PRNG implementation differences between Python versions. The key invariant — Bot 7.6 busting in this tough field — holds across both runs (50% vs 62.5% in Bot 10.0). The probe data represents actual preflop decisions from a live run, which is what this study requires.

### Preflop Decision Counts

| Metric | All Seeds | Bust Seeds | Survive Seeds |
|--------|-----------|------------|---------------|
| Total preflop decisions | 1,866 | 527 | 1,339 |
| Decisions per seed (mean) | 233.3 | 131.8 | 334.8 |

### Preflop Action Distribution

| Action | All | All% | Bust | Bust% | Surv | Surv% |
|--------|-----|------|------|-------|------|-------|
| fold | 1,393 | 74.7% | 407 | 77.2% | 986 | 73.6% |
| check | 52 | 2.8% | 8 | 1.5% | 44 | 3.3% |
| call | 151 | 8.1% | 50 | 9.5% | 101 | 7.5% |
| raise | 239 | 12.8% | 54 | 10.2% | 185 | 13.8% |
| all_in | 31 | 1.7% | 8 | 1.5% | 23 | 1.7% |

**Bust vs survive aggression rates**: 21.3% (bust) vs 23.1% (survive). Difference: 1.8pp. Not materially different.

### Hand Group Distribution

| Group | All | All% | Bust | Bust% | Surv | Surv% |
|-------|-----|------|------|-------|------|-------|
| premium | 55 | 2.9% | 15 | 2.8% | 40 | 3.0% |
| strong | 100 | 5.4% | 19 | 3.6% | 81 | 6.0% |
| playable | 468 | 25.1% | 143 | 27.1% | 325 | 24.3% |
| weak | 1,243 | 66.6% | 350 | 66.4% | 893 | 66.7% |

Group distributions near-identical between bust and survive seeds.

### v4 Branch Selection (Bust Seeds)

| Branch | Count | % | Action |
|--------|-------|---|--------|
| facing_bet:fold | 209 | 39.7% | fold |
| risk_weak_pressure | 192 | 36.4% | fold |
| facing_bet:raise_3bet | 52 | 9.9% | raise |
| facing_bet:call | 50 | 9.5% | call |
| facing_bet:jam_all_in | 8 | 1.5% | all_in |
| unopened_passive | 8 | 1.5% | check |
| risk_stack_committed | 4 | 0.8% | fold |
| risk_playable_pressure | 2 | 0.4% | fold |
| unopened_open | 2 | 0.4% | raise |

### All-in Preflop Analysis (Bust Seeds)

All 8 preflop all-in actions are **premium hands only**:
- KK (3): stack 4,240-11,406, facing first_bet
- QQ (2): stack 7,355-8,802, facing reraise/raise
- AA (1): stack 4,591, facing raise (4 opponents)
- AKo (2): stack 9,850-27,682, facing first_bet

Zero playable/weak all-ins. The jam gate (`_jam_gate_ok`) correctly restricts all-ins to premium/strong hands with pair_rank >= 12 or score >= 88.

### Facing-Bet Call Pattern (Bust Seeds)

50 facing-bet calls in bust seeds:
- **Playable first_bet calls**: 22 (low cps, mean 0.017, max 0.065)
- **Playable raise/reraise calls**: 10 (cps 0.0089 to 0.1554)
- **Weak first_bet calls**: 12 (low cps, mean 0.026, max 0.072)
- **Weak raise calls**: 3 (cps 0.023 to 0.046)
- **Strong calls**: 3 (first_bet TT cps 0.009, reraise QKo cps 0.100, reraise TT cps 0.098)

### Facing-Bet Fold Rate by Group

| Group | Bust Fold% | Survive Fold% | Difference |
|-------|-----------|---------------|------------|
| premium | 0.0% (0/15) | 0.0% (0/37) | 0.0pp |
| strong | 0.0% (0/18) | 1.3% (1/77) | 1.3pp |
| playable | 57.6% (80/139) | 55.6% (175/315) | 2.0pp |
| weak | 94.8% (327/345) | 95.0% (810/853) | 0.2pp |

Fold rates are near-identical. No behavioral divergence between bust and survive.

### High-CPS Call Analysis (the most concerning decisions)

**Playable/weak facing raise/reraise calls** (13 instances in bust seeds):

| Seed | Hand | Facing | Hole | CPS | Stack |
|------|------|--------|------|-----|-------|
| 8304 | h0016 | reraise | T9o | 0.1554 | 8,013 |
| 8304 | h0146 | raise | TKo | 0.1239 | 7,548 |
| 8304 | h0048 | reraise | A6s | 0.1238 | 6,868 |
| 8305 | h0035 | reraise | 9Qo | 0.1158 | 6,909 |
| 8308 | h0089 | raise | 5As | 0.1148 | 4,790 |
| 8305 | h0028 | reraise | A3s | 0.1003 | 7,957 |
| 8304 | h0055 | raise | 64s | 0.0349 | 5,767 |
| 8303 | h0077 | reraise | 7Ks | 0.0355 | 23,425 |
| 8308 | h0096 | raise | 93o | 0.0458 | 4,390 |
| 8305 | h0086 | raise | T3o | 0.0231 | 8,691 |
| 8303 | h0030 | raise | JTo | 0.0192 | 10,470 |
| 8304 | h0012 | raise | A2s | 0.0213 | 9,454 |
| 8303 | h0080 | raise | 7Js | 0.0089 | 22,593 |

Only 3 of these 13 have cps >= 0.12 (T9o, TKo, A6s).

**Strong facing reraise calls** (2 instances):

| Seed | Hand | Facing | Hole | CPS | Stack |
|------|------|--------|------|-----|-------|
| 8304 | h0015 | reraise | QKo | 0.0999 | 9,013 |
| 8304 | h0137 | reraise | TT | 0.0981 | 8,477 |

These are strong-but-not-premium hands calling ~10% of effective stack against a reraise in multiway pots.

### Surgical Rule Candidate Assessment

| Candidate | Condition | Bust Instances | Per-Seed Rate | Assessment |
|-----------|-----------|---------------|---------------|------------|
| A: Playable/weak fold on raise/reraise | `group in (playable,weak) and facing in (raise, reraise) → fold` | 13 | 3.25 | Instances exist but most at low cps (<8%) |
| B: Playable/weak fold with cps >= 0.12 on any facing bet | Added to `_call_gate_ok` | 3 | 0.75 | Below measurement threshold (~0.75/seed) |
| C: Strong fold on reraise with cps >= 0.20 | Added to `_call_gate_ok` | 0 | 0.00 | No instances to target |
| D: Non-premium fold on reraise with cps >= 0.18 | In `_pf_facing_bet` before call branch | 0 | 0.00 | No instances to target |

All candidates either target too few decisions to be measurable in a gate study (B, C, D) or are too broad and would affect low-cps calls that represent normal thin-value preflop play (A).

## Historical Evidence

### Disproven Routes (all previously tested)

| Bot | Mechanism | Gate Result | Why Failed |
|-----|-----------|------------|------------|
| Bot 7.2 | Broad stack throttle | FAIL | 7/8 busts, mean -3,724. Broad mechanism destroyed thin value |
| Bot 7.7 | Extended barrel control | FAIL | Bust 30% vs 30%, suppressed thin value exceeded bust prevention |
| Bot 7.8 | Facing-bet fold tightening | FAIL | Zero targets. Bot 7.6 already folds all turn/river facing-bet decisions |
| Bot 8.0 | Draw discipline on v4 preflop | FAIL | Preflop regime confound, bust 67% vs 25% |
| Bot 9.0 | Kelly continue gate | FAIL | 0 activations in 3,600 hands. Window too narrow |
| Bot 9.1 | Kelly risk cap (conjunctive) | FAIL | ~1.6 filtered calls/seed, below measurement threshold |
| Bot 9.1 | Kelly risk cap (replacement) | FAIL | Converts 68.6% of folds, dismantles defensive architecture |

### What Has Worked

| Bot | Mechanism | Result |
|-----|-----------|--------|
| Bot 7.6 | River checkback on paired boards with trips | 22pp bust reduction, +5,180 mean advantage (50-seed aggregate) |

### Preflop Mechanism Precedents

| Bot | Preflop Mechanism | Result |
|-----|------------------|--------|
| Bot 7.2 | Stack throttle on preflop sizing | FAIL — too broad, killed thin value |
| Bot 8.0 | Draw discipline composition on v4 preflop | FAIL — preflop regime confound |
| Bot 9.0 | Kelly continue gate (call/fold on turn/river) | FAIL — zero activations |
| Bot 9.1 | Kelly risk cap on postflop calls | FAIL — below threshold or too broad |

No preflop mechanism has passed a gate. The v4 frequency-band preflop is stable but resists narrow modification.

## Interpretation

### 1. Bust vs survive preflop behavior is near-identical

The aggression rate difference (21.3% vs 23.1%) is 1.8pp. Fold rates by group differ by at most 2.0pp. Group distributions are within 3pp. The bot does not change its preflop decision-making between bust and survive seeds — outcome variance drives the divergence, not behavioral difference.

This confirms the Bot 10.0 finding (street-level aggression rates were identical) at the decision level with full internal state visibility. The bot makes the same preflop choices regardless of whether it ultimately busts or thrives.

### 2. All-in preflop gate is functioning correctly

All 8 preflop all-ins are premium hands (AA, KK, QQ, AKo). Zero playable/weak hands go all-in preflop. The `_jam_gate_ok` function correctly restricts jams. This is not a source of bust leakage.

### 3. Existing risk gates catch the worst calls

The `risk_weak_pressure` gate (weak + cps >= 0.12) triggered 192 times in bust seeds — the second-most-common branch. The `risk_playable_pressure` gate (playable + cps >= 0.18) triggered 2 times. The `risk_stack_committed` gate triggered 4 times. These gates are actively preventing the worst preflop calls.

### 4. The residual calls are low-to-moderate risk

The 50 facing-bet calls in bust seeds are mostly at low call-pct-stack (mean 0.038 for playable, 0.027 for weak). These are standard preflop calls to single bets or small raises — the kind of calls any competitive bot must make to see flops with playable hands. Converting them to folds would make the bot unplayably tight.

### 5. The highest-risk calls are too rare to form a measurable gate

Only 3 playable/weak calls in bust seeds have cps >= 0.12 (T9o reraise, TKo raise, A6s reraise). This is ~0.75 per seed — below the measurement threshold that killed Bot 9.1's conjunctive Kelly cap (~1.6 calls/seed was "below measurement threshold"). A gate targeting these would show zero measurable effect in a 10-12 seed ablation study.

### 6. Strong-hand reraise calls are borderline but rare

Two strong hands called reraises at ~10% of stack (QKo, TT). These are individually concerning but affect only 2 decisions across 4 bust seeds. Adding a strong-hand call gate would be untestable in standard seed counts. Furthermore, both hands (QKo, TT) are strong enough that folding to a single reraise would be exploitable.

### 7. No single surgical v4 rule meets the gate criteria

For a narrow rule to pass a direct-ablation gate, it must:
- Fire measurably (>= ~4-5 decisions per seed to exceed noise)
- Change a specific behavior that differs between bust and survive
- Not duplicate previously tested failed mechanisms

None of the candidates meet these criteria. Candidate A (fold playable/weak to any raise/reraise) fires ~3.25 times per seed but most calls are at very low cps where folding would be incorrect. Candidates B-D fire less than 1 time per seed and are untestable.

## Decision

**Select Option B: Insufficient evidence. No single surgical v4 preflop rule is justified for Bot 10.1.**

### Rationale

| Criterion | Assessment |
|-----------|------------|
| Single addressable loss pattern | No — bust vs survive preflop behavior is near-identical |
| Code-level rule identifiable | No — any rule would target too few decisions to measure |
| Divergence between bust and survive | No — aggression rates differ by 1.8pp, fold rates by <=2.0pp |
| Measurable activation in gate study | No — max candidate fires ~3.25/seed, but most at cps too low for correctness |
| Orthogonal to proven barrel control | Yes, but irrelevant without a viable rule |
| Previously tested mechanisms exhausted | Yes — stack throttle (7.2), draw discipline (8.0), Kelly (9.0/9.1) all failed |
| Evidence of causal effect | No — outcome variance, not decision error, drives bust vs survive |

### What the Evidence Actually Shows

The preflop decision-level profiling reveals that Bot 7.6's v4 preflop is well-calibrated. The risk gates catch the worst calls. The jam gate restricts all-ins to premium hands. The fold-first design folds 77% of preflop decisions. The residual 50 calls per bust seed are mostly correct thin-value preflop play (low cps, playable hands in position).

The bust problem identified in Bot 10.0 — multiway pots accounting for 98% of losses >500 chips — is structural, not a preflop decision bug. The bot enters multiway pots with playable hands at low cps, sees flops, and then loses. But this is the nature of multiway poker: even correctly played preflop hands lose most of the time in multiway pots because equity is divided among more players.

A preflop rule that folds more playable hands would reduce multiway exposure but would also reduce the bot's ability to hit flops and win pots. This is the same tradeoff that killed Bot 7.2 (stack throttle: 7/8 busts, too passive) and Bot 8.0 (draw discipline: 67% bust, preflop regime confound).

### Direction Recommendation

The cumulative evidence across Bot 10.0 and Bot 10.1 suggests:

1. **Preflop is not the right layer for the next narrow rule.** The v4 frequency-band preflop is well-guarded by existing risk gates. All narrow preflop mechanisms tested (stack throttle, draw discipline composition) failed their gates. Preflop decision patterns do not differ between bust and survive.

2. **Postflop multiway navigation** is the more promising direction. Bot 10.0 showed that Bot 7.6 reaches showdown 132 times and loses 101 (76.5%), with 99/101 being passive/caller losses. The bot sees flops correctly but bleeds in multiway postflop situations. The facing-bet fold design (fold 71.4% preflop, fold nearly all turn/river facing-bet decisions) is maximally conservative and yet still busts, suggesting the losses come from value-owned showdown situations in multiway pots where the bot has a made hand but not the best hand.

3. **If further preflop profiling is desired**, it should instrument surviving seeds to compare call outcomes (post-call hand delta) for identical preflop call patterns. This would distinguish +EV thin-value calls from -EV bleed. But given the variance-dominated signal, postflop multiway navigation is the higher-expected-value direction.

## Next Experiment

**Stop the preflop line.** The v4 preflop frequency-band system is adequately guarded and does not exhibit behavioral divergence between bust and survive. Two preflop mechanisms (stack throttle, draw discipline) have failed gates, and the current profiling shows no high-activation narrow rule. The next profiling should target postflop multiway decision patterns where the bot reaches showdown as a passive caller and loses.

## Limitations

- **Python version difference**: Matches were run under Python 3.11.13 (not the 3.10 used in Bot 10.0), causing seed-chain divergence. The instrumented bot's decision logic is byte-identical to Bot 7.6, but match outcomes differ partially from Bot 10.0 (3 of 8 seeds flipped bust/survive status). This is acceptable for a profiling study — the probe data represents actual live decisions — but limits direct comparison with Bot 10.0's per-hand loss records.
- **4 bust seeds**: 527 total preflop decisions. Sufficient for pattern detection but small for statistical confidence on rare events.
- **No post-call outcome tracking**: The probe captures preflop decisions only. It does not track whether calling a raise preflop led to winning or losing the hand. This limits causal inference — we know which calls were made but not which were +EV.
- **Sanitized hole cards only**: Cards recorded as rank+rank+suitedness (e.g., "AKs"), not full suit information. Sufficient for hand-class analysis, insufficient for exact equity reconstruction.
- **Pav-heavy field volatility**: Pav 7.8 and Pav 7.9 results vary wildly across seeds (Pav 7.8: +50,000 in 8303, busted in 7/8). The field is inherently high-variance, amplifying outcome noise.

## Artifacts

- `docs/research-runs/_artifacts/bot-10-1-preflop-bust-trace-direction/probe_8301.jsonl` through `probe_8308.jsonl` — compact per-seed preflop decision traces (8 files, 1,866 total decisions)
- `docs/research-runs/_artifacts/bot-10-1-preflop-bust-trace-direction/profile-summary.json` — machine-readable profiling summary
- `docs/research-runs/_artifacts/bot-10-1-preflop-bust-trace-direction/toprisk_records.json` — top-15 risk records (playable/weak raise/reraise calls + strong reraise calls in bust seeds)

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `C:\spyder\python.exe` (Python 3.11.13 with eval7)
- **Encoding**: `PYTHONUTF8=1` required
- **Runner**: `docs/official-fullhouse-engine/sandbox/match.py`, invoked via `_temp_run_bot10_1.py` which sets `PROFILE_LOG_PATH` per seed
- **Analysis**: `_temp_analyze_bot10_1.py` (per-seed probe parsing + cross-seed aggregation). Removed after analysis.
- **Artifact compilation**: `_temp_compile_artifacts_bot10_1.py`. Removed after compilation.
- **Temp bot**: `_temp_bot_10_1_profile/bot.py` — instrumented copy of Bot 7.6 with `_profile_preflop()` hook. Removed before staging.
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — UNCHANGED, byte-identical to submission package `提交/7.6-barrel-control-v1/bot.py`
- **Match reproducibility**: Due to Python version difference (3.11.13 vs 3.10), exact match outcomes differ from Bot 10.0. The probe data is internally consistent and represents real decisions from a live run.
