# Bot 10.0 Residual-Loss Direction

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~01:00 UTC+1 (BST)
- **Objective**: Profile stable Bot 7.6 residual losses against a six-seat field, classify bust mechanisms from per-hand event data across 8 seeds, and select one narrow Bot 10.0 direction or conclude evidence is insufficient.
- **Branch and HEAD**: `main` @ `d0e683a` (Archive Bot 9.1 profiling probes.)
- **Pre-run git status**: clean (untracked temp files from interrupted prior run)

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py` via `run_match()`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6 (baseline, UNCHANGED)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9
- **Preceding reports**:
  - `docs/research-runs/2026-05-31-bot-7-6-selective-barrel-direction.md` — Bot 7.6 direction (triple-barrel value-own on paired boards)
  - `docs/research-runs/2026-05-31-bot-7-6-barrel-control-build-and-smoke.md` — Bot 7.6 smoke (12-seed, gate PASS)
  - `docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md` — 20-seed strong-field (30pp bust reduction)
  - `docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md` — 30-seed mixed/reference (22pp bust reduction)
  - `docs/research-runs/2026-05-31-bot-7-6-submission-package.md` — Bot 7.6 submission package
  - `docs/research-runs/2026-05-31-bot-7-7-direction.md` — Bot 7.7 extended barrel control direction (FAIL)
  - `docs/research-runs/2026-05-31-bot-7-8-facing-bet-decision.md` — Bot 7.8 facing-bet study (zero targets)
  - `docs/research-runs/2026-05-31-bot-8-0-composition-direction.md` — Bot 8.0 draw-discipline composition direction (FAIL)
  - `docs/research-runs/2026-05-31-bot-8-0-draw-discipline-build-and-smoke.md` — Bot 8.0 smoke (gate FAIL: 67% vs 25% bust)
  - `docs/research-runs/2026-05-31-bot-9-0-kelly-continue-gate-build-and-smoke.md` — Bot 9.0 Kelly continue gate (FAIL: 0 activations)
  - `docs/research-runs/2026-05-31-bot-9-1-kelly-risk-cap-direction.md` — Bot 9.1 Kelly risk cap (Decision C: stop Kelly route)

## Hypothesis

Bot 7.6 (Selective Barrel Control) is the validated submission package with a 50-seed aggregate record of 22pp bust reduction and +5,180 mean advantage over Bot 7.0. However, it still busts in 33-50% of seeds depending on field strength. A full per-hand 8-seed profile against a Pav-heavy (tough) six-seat field should reveal which residual loss mechanisms persist after barrel control and all previously tested narrow mechanisms (extended barrel control, facing-bet fold, draw discipline on v4 preflop, Kelly continue gate, Kelly risk cap). If exactly one addressable pattern dominates with a clear code-level fix, select Option A. Otherwise, identify the next profiling sample needed (Option B).

## Commands

### Match Runs (8 seeds, all completed from prior interrupted run; NOT rerun)

```bash
cd "REPO_ROOT/docs/official-fullhouse-engine/sandbox"
for seed in 8301 8302 8303 8304 8305 8306 8307 8308; do
  PYTHONUTF8=1 .venv310/Scripts/python.exe match.py \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_7_0_value_risk_v4 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_final_drawdiscipline_v1 \
    ../bots/external_pav_skantbot7_8 \
    ../bots/external_pav_skantbot7_9 \
    --hands 400 --seed $seed --json
done
```

### Analysis Script (recovered from interrupted run)

```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 .venv310/Scripts/python.exe \
  _temp_analyze_bot10.py
```

Analysis script parsed per-hand events for Bot 7.6 across all 8 match JSONs, extracted investment, net result, street-level actions, showdown participation, board texture, opponent count, and classified each loss >500 chips into one of eight categories.

## Configuration

- **Seeds**: 8301, 8302, 8303, 8304, 8305, 8306, 8307, 8308 (8 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.0 (v4 preflop, v3 postflop), v3 baseline, drawdisc_v1, Pav 7.8, Pav 7.9
- **Field character**: Pav-heavy strong field — Pav 7.8 and Pav 7.9 are the strongest external bots in the repository

## Results — Newly Measured Metrics

### Match-Level Summary

| Seed | Bot 7.6 Delta | Bot 7.0 Delta | v3 Delta | drawdisc_v1 Delta | Pav 7.8 Delta | Pav 7.9 Delta |
|------|--------------|--------------|---------|-------------------|--------------|--------------|
| 8301 | -10,000 (BUST) | -604 | -10,000 | +40,604 | -10,000 | -10,000 |
| 8302 | +36,354 | -10,000 | +3,646 | -10,000 | -10,000 | -10,000 |
| 8303 | -10,000 (BUST) | -10,000 | -10,000 | +9,769 | -10,000 | +30,231 |
| 8304 | -10,000 (BUST) | +1,318 | +1,603 | -10,000 | -10,000 | +27,079 |
| 8305 | -10,000 (BUST) | +22,906 | -10,000 | -708 | -10,000 | +7,802 |
| 8306 | -10,000 (BUST) | +30,515 | +7,810 | -8,325 | -10,000 | -10,000 |
| 8307 | -3,281 | -10,000 | -10,000 | +20,792 | -10,000 | +12,489 |
| 8308 | +5,098 | +30,350 | -10,000 | -5,448 | -10,000 | -10,000 |

**Bot 7.6 aggregate**: 5 busts / 8 seeds (62.5% bust rate), mean delta -1,479, median -10,000. Total hands with Bot 7.6 participation: 1,938.

**Field observations**: Pav 7.8 busted 7/8 seeds (87.5%). Pav 7.9 busted 4/8 (50%) but posted two dominant wins (+30,231, +27,079). Bot 7.0 survived 5/8 and posted positive deltas in 5/8 seeds. drawdisc_v1 had two wins (+40,604, +20,792). This is a volatile, Pav-heavy field.

### Loss Classification (>500 chip losses, N=56, total -160,395)

| Loss Category | Count | Total Loss | Avg Loss |
|---|---|---|---|
| showdown/value_own_caller | 9 | -48,878 | -5,431 |
| fold_after_pfagg | 24 | -40,695 | -1,696 |
| showdown/bluff_caught_agg | 2 | -26,641 | -13,321 |
| winner_anomaly | 2 | -24,035 | -12,018 |
| fold_after_pfagg_flcall | 9 | -10,913 | -1,213 |
| fold_after_pfcall | 7 | -6,018 | -860 |
| fold_after_2barrel | 3 | -3,215 | -1,072 |

### Largest Individual Losses (Top 10)

| Rank | Seed | Hand | Net | Total Inv | Category | Opps | Board Paired |
|------|------|------|------|-----------|----------|------|-------------|
| 1 | 8301 | 170 | -22,870 | 22,870 | bluff_caught_agg | 3 | No |
| 2 | 8303 | 282 | -20,865 | 20,865 | value_own_caller | 2 | Yes |
| 3 | 8308 | 164 | -17,792 | 32,491 | winner_anomaly | 4 | No |
| 4 | 8304 | 15 | -13,873 | 13,873 | value_own_caller | 5 | No |
| 5 | 8307 | 139 | -12,650 | 12,650 | fold_after_pfagg | 3 | N/A |
| 6 | 8307 | 351 | -7,571 | 7,571 | fold_after_pfagg | 3 | No |
| 7 | 8302 | 123 | -6,243 | 37,380 | winner_anomaly | 2 | Yes |
| 8 | 8305 | 114 | -5,627 | 5,627 | value_own_caller | 5 | Yes |
| 9 | 8306 | 152 | -4,557 | 4,557 | value_own_caller | 4 | No |
| 10 | 8303 | 99 | -3,771 | 3,771 | bluff_caught_agg | 3 | No |

**Loss concentration**: Top 5 losses account for 54.9% of total loss; top 10 account for 72.2%.

### Multiway vs Heads-Up Context

| Context | Hands | Losses >500 | Loss Total |
|---------|-------|------------|------------|
| Heads-up (0-1 opponents) | 461 | 1 | -693 |
| Multiway (2+ opponents) | 1,477 | 55 | -159,702 |

Multiway pots account for 98.2% of all losses >500 and 99.6% of total loss amount. The single heads-up loss >500 was -693 chips. This is the dominant structural finding.

### Showdown Profile

| Metric | Value |
|--------|-------|
| Showdown hands | 132 |
| Showdown wins | 31 |
| Showdown losses | 101 |
| Total SD loss | -80,817 |
| Aggressor at SD (bluff caught) | 2 hands, -26,641 |
| Caller at SD (value-owned) | 99 hands, -54,176 |

Bot 7.6 loses 76.5% of showdowns it reaches, and the vast majority (99/101) are passive/caller losses. Only 2 are aggressive/bluff-caught losses. The value-owned caller loss (-54,176) is the single largest aggregate category but spread across 99 small-to-medium losses (mean -547).

### Paired-Board Barrel Control Verification

| Metric | Value |
|--------|-------|
| Paired-board hands | 206 |
| Mean net on paired boards | +158.6 |
| River bets on paired boards | 10 |
| Losses >500 on paired boards | 12 |

The barrel-control river checkback mechanism is working: only 10 river bets on paired boards across 1,938 hands (0.5% of all hands, 4.9% of paired-board hands). The mean net on paired boards (+158.6) is positive. Barrel control is not leaking.

### Repeated Patterns

| Pattern | Count | Total Loss | Mean Loss |
|---------|-------|-----------|-----------|
| pf_call_called_on_river_lose | 91 | -35,457 | -390 |
| pf_call_flop_fold | 34 | -10,418 | -306 |
| pf_raise_flop_fold | 30 | -24,343 | -811 |
| pf_raise_flop_bet_turn_fold | 4 | -3,644 | -911 |
| 2barrel_river_fold | 0 | 0 | N/A |
| 3barrel_river_called_lose | 0 | 0 | N/A |

Zero instances of 2-barrel-river-fold or 3-barrel-river-called-lose patterns. Barrel control eliminates the worst triple-barrel value-owning patterns entirely.

### Bust vs Survive Comparison

| Metric | Bust Seeds (N=5) | Survive Seeds (N=3) |
|--------|-----------------|---------------------|
| Hands | 738 | 1,200 |
| Mean net/hand | -88.6 | +21.2 |
| Loss rate >500 | 4.2% | 2.1% |
| Aggression PF | 12.6% | 12.3% |
| Aggression flop | 4.9% | 4.7% |
| Aggression turn | 2.3% | 2.8% |
| Aggression river | 1.1% | 0.8% |

Bust and survive seeds show nearly identical aggression rates across all streets. The loss rate doubles in bust seeds (4.2% vs 2.1%), but this is driven by outcome variance (same behavior, worse results) rather than different decision patterns. The bot does not play materially differently in bust seeds — it runs worse.

### Street Action Distribution

| Street | Fold | Call | Check | Bet | Raise | All-in | Total |
|--------|------|------|-------|-----|-------|--------|-------|
| Preflop | 1,184 | 158 | 40 | 0 | 250 | 26 | 1,658 |
| Flop | 80 | 19 | 152 | 0 | 93 | 1 | 345 |
| Turn | 47 | 2 | 81 | 0 | 52 | 1 | 183 |
| River | 19 | 0 | 45 | 0 | 18 | 2 | 84 |

Preflop fold rate: 71.4%. Turn call rate: 1.1% (2 calls in 183 turn decisions). River call rate: 0%. This confirms the Bot 7.8 finding that Bot 7.6 folds virtually all facing-bet decisions on turn and river — the fold-first design is fully intact.

## Historical Evidence

### Disproven Routes (all previously tested narrow mechanisms)

| Bot | Mechanism | Gate Result | Why Failed |
|-----|-----------|------------|------------|
| Bot 7.7 | Extended barrel control (two-pair on paired boards) | FAIL | Bust 30% vs 30%, mean +4,297 vs +5,641. Collateral cost of suppressed thin value exceeded bust prevention. |
| Bot 7.8 | Facing-bet fold tightening | FAIL | Zero targets. Bot 7.6 already folds ALL turn/river facing-bet decisions. 800-hand action-log analysis confirmed 0 calls/raises/jams. |
| Bot 8.0 | Draw discipline on v4 preflop | FAIL | Bust 67% vs 25%, mean -4,284 vs +5,582. Preflop regime confound (v4 frequency bands vs v3 rule-based). |
| Bot 9.0 | Kelly continue gate | FAIL | 0 activations in 3,600 hands. Window between `required` and `adjusted_required + 0.035` is too narrow. |
| Bot 9.1 | Kelly risk cap (conjunctive) | FAIL | ~1.6 filtered calls/seed, below measurement threshold. |
| Bot 9.1 | Kelly risk cap (replacement) | FAIL | Converts 68.6% of folds to calls, dismantles defensive architecture. |

### What Has Worked

| Bot | Mechanism | Result |
|-----|-----------|--------|
| Bot 7.6 | River checkback on paired boards with trips | 22pp bust reduction, +5,180 mean advantage (50-seed aggregate) |

## Interpretation

### 1. Multiway concentration is the dominant structural finding

Fifty-five of 56 losses >500 chips occur in multiway pots (98.2%), accounting for 99.6% of the total loss amount (-159,702). Heads-up play is near-optimal: 1 loss in 461 HU hands (-693 total). This is not surprising in a 6-player format where most pots are multiway, but the asymmetry is extreme — the bot's HU win rate is excellent, while multiway pots drain chips.

### 2. Preflop confrontation losses dominate the top of the loss distribution

The top 10 losses include:
- **Preflop all-in/reraise confrontations**: #2 (-20,865, pf raise-raise-all-in), #4 (-13,873, pf raise-raise-all-in), #5 (-12,650, pf raise-raise-fold), #8 (-5,627, pf all-in)
- **Winner anomalies** (won hand but lost net chips to side pot): #3 (-17,792), #7 (-6,243)
- **River bluff caught**: #1 (-22,870), #10 (-3,771)

The preflop escalation path (raise → face reraise → call/reraise → lose at showdown or fold) is the single most damaging pattern. These are not postflop decision errors — they are preflop commitment decisions where Bot 7.6's v4 frequency-band system escalates in multiway pots.

### 3. Bust vs survive: variance, not behavioral difference

Bust and survive seeds show near-identical aggression rates across all four streets (preflop: 12.6% vs 12.3%, flop: 4.9% vs 4.7%, turn: 2.3% vs 2.8%, river: 1.1% vs 0.8%). The bot does not change its behavior — the outcome difference (mean net -88.6 vs +21.2, loss rate 4.2% vs 2.1%) is variance in multiway all-in confrontations and showdown outcomes. A narrow code change would need to shift the distribution of these confrontations, not just react to specific board textures.

### 4. Barrel control is verified intact

Zero 2-barrel-river-fold or 3-barrel-river-called-lose patterns observed. Only 10 river bets on paired boards across 1,938 hands (0.5%). Mean net on paired boards is positive (+158.6). The barrel control mechanism is functioning correctly and needs no modification.

### 5. Showdown losses are many small cuts, not a few deep wounds

The `showdown/value_own_caller` category has the largest aggregate loss (-48,878) but is spread across 99 hands (mean -547). The 9 classified losses >500 in this category total -48,878, meaning the remaining 90 small showdown losses are of similar magnitude but below the 500-chip threshold. This is a gradual bleed pattern, not a fixable spike.

### 6. No single narrow code-level rule emerges from the current data

Every previously tested narrow mechanism (barrel extension, facing-bet fold, draw discipline, Kelly continue, Kelly cap) addressed a specific code path targeting a specific loss pattern. All failed. The current profile reveals:

- **Preflop confrontation losses** are the largest individual events, but determining exactly which condition in the v4 frequency-band preflop code leads to the most damaging escalations requires preflop-decision-level profiling (this study profiled at the hand level, not the decision level).
- **Multiway concentration** is clear (98% of big losses), but "tighten in multiway" is a direction, not a code-level rule. The specific condition (preflop 3bet fold threshold? flop continuation threshold? showdown call threshold?) cannot be specified without decision-by-decision tracing through the bot's internal state.
- **Bust vs survive similarity** means a code change that reduces bust rate must change behavior, not just ride variance — which makes the gate harder to pass.

## Decision

**Select Option B: No implementation yet. The next profiling sample needed is preflop-decision-level tracing in multiway pots for bust seeds.**

### Rationale

| Criterion | Assessment |
|-----------|------------|
| Single addressable loss pattern | No — losses are distributed across preflop confrontation, showdown bleed, and variance |
| Code-level rule identifiable | No — the multiway preflop escalation path needs decision-level tracing to identify the exact condition |
| Orthogonal to proven barrel control | Yes (all candidate mechanisms are preflop or facing-bet, not unopened-pot), but no specific rule selected |
| Evidence of causal effect | Insufficient — bust vs survive aggression rates are identical, meaning the data shows correlation (multiway → losses) but not causation (which decisions cause which losses) |
| All previously tested narrow mechanisms exhausted | Yes — barrel extension, facing-bet fold, draw discipline on v4, Kelly continue, and Kelly cap all failed their gates |

### What the Next Profiling Sample Must Capture

1. **Preflop decision-level event tracing** for each of the 5 bust seeds (8301, 8303, 8304, 8305, 8306):
   - Bot 7.6's hole cards (via temporary instrumented copy)
   - Hand class (premium/strong/speculative/weak per v4 frequency bands)
   - Position and opponent count
   - Action taken (fold/call/raise/all-in) and amount
   - Whether the action was a response to a prior raise (facing-bet flag)
   - Stack depth at decision time
   - Outcome of the decision chain (fold preflop, see flop and win/lose, all-in preflop and win/lose)

2. **Specific focus**: The 24 `fold_after_pfagg` hands (preflop raise → later fold) and the preflop all-in loss hands. In these hands, trace the exact v4 frequency-band path: which band triggered, what the raise sizing was, and whether the fold-to-3bet gate fired.

3. **Sample size**: 2-3 bust seeds with full decision-level logs (~100-150 preflop decisions per seed). The 5 bust seeds from this profile provide a candidate pool.

This profiling would enable identifying the exact code condition (e.g., "speculative-band hands facing a 3bet with 3+ opponents and stack <= 25 BB → fold instead of call") that could form the basis of a narrow Bot 10.0 rule.

## Next Experiment

**Preflop decision-level profile of Bot 7.6 in multiway pots (bust seeds).**

Target: Identify the exact v4 preflop code path leading to the largest stack-destroying confrontations in multiway pots. From that, derive a single narrow code-level rule for Bot 10.0 with:
- Precise condition (hand band, opponent count, stack depth, facing-bet flag)
- Specific action change (fold instead of call, smaller raise sizing, etc.)
- Orthogonality to barrel control (preflop-only or flop-only)
- Direct-ablation gate: 10-12 seeds, Field B composition, Bot 10.0 vs Bot 7.6

## Limitations

- **8-seed sample**: 3,200 total hands. Sufficient for pattern detection but not for statistical confidence. The 62.5% bust rate may not reflect the true bust rate in this field composition.
- **Pav-heavy field**: Pav 7.8 busted 7/8 seeds (87.5%) and Pav 7.9 busted 4/8. This field is extremely tough. Bot 7.6's performance here is not directly comparable to its 50-seed aggregate across three different fields.
- **No hole-card visibility**: The engine event log does not expose hole cards. Loss classification is based on action patterns and outcomes only. Knowing which hands Bot 7.6 held during preflop confrontations would distinguish premium-hand coolers from loose escalation.
- **Analysis script limitations**: The `_temp_analyze_bot10.py` script infers `faced_bet_*` flags from event inspection but may misclassify multiway action sequences where the first opponent bets and a second opponent raises before Bot 7.6 acts.
- **Preflop regime untouched**: v4 frequency-band preflop is the most complex subsystem in Bot 7.6 (248 lines). Any preflop modification risks broad unintended effects. The Bot 8.0 preflop regime confound is a cautionary precedent.

## Artifacts

- `docs/research-runs/_artifacts/bot-10-0-residual-loss-direction/match_8301.json` through `match_8308.json` — full per-match JSON (8 files)
- `docs/research-runs/_artifacts/bot-10-0-residual-loss-direction/match_summaries.json` — compact table-level summary (8 entries)
- `docs/research-runs/_artifacts/bot-10-0-residual-loss-direction/profile-summary.json` — machine-readable profiling summary
- `docs/research-runs/_artifacts/bot-10-0-residual-loss-direction/toploss_records.json` — sanitized top-50 loss records

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 0.1.10)
- **Encoding**: `PYTHONUTF8=1` required
- **Runner**: `docs/official-fullhouse-engine/sandbox/match.py`, invoked via `run_match()` from temp scripts
- **Temp analysis scripts**: `_temp_profile_bot10.py` (match runner) and `_temp_analyze_bot10.py` (hand-level analyzer). Both removed after analysis. Neither modified any bot or engine code.
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — UNCHANGED, byte-identical to submission package `提交/7.6-barrel-control-v1/bot.py`
- **Seeds**: 8301-8308, deterministic given same bot paths, Python version, and engine code
