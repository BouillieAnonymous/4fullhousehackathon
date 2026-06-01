# Bot 5 Independent Route Compliance Audit — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~07:00 UTC+1 (BST)
- **Objective**: Audit Bot5 peak candidates 5.2.7 and 5.3.4 for an independent architecture route (not a drawdisc mechanism transplant). Determine whether a compliant root-level package can be constructed for a 12-table three-field seat-rotation direct comparison against drawdisc.
- **Branch and HEAD**: `main` @ `32738d6` (Clarify Bot 10 and Bot 11 roadmap)
- **Pre-run git status**: clean
- **Method**: Static source audit, submit mirror inspection, official local validator runs, competition packaging constraint cross-reference. No new matches run. No existing Bot5 source or packages edited.

## Background

Bot 11.x series (11.0/11.1/11.2) attempted to transplant individual Bot5 mechanisms (deep-stack variance penalty, PFR adaptive call widen, cbet frequency RNG gate) into drawdisc_v1. All three were REJECTED — the Bot5→drawdisc bridge is confirmed closed.

This audit evaluates the alternative: running Bot5 as an **independent architecture** against drawdisc in a direct comparison. Rather than porting mechanisms, the full Bot5 EV-pipeline architecture competes head-to-head against drawdisc's formula-based architecture.

## Candidate 1: Bot 5.2.7 (Peak)

### Source Directory

- **Path**: `docs/official-fullhouse-engine/bots/mybot_5_2_7/`
- **Layout**: Multi-file package — bot.py (entrypoint), config.py, bundle.py, core/ (context, situation, actions), models/ (opponent, range, equity, hero_hand), decision/ (ev_engine, strategy_adapter, risk_assessor, selector), diagnostics/ (trace), data/ (8 .npz/.json files), experiments/, tests/
- **Source lines**: bot.py 236 + config.py 167 + core/*.py + models/*.py + decision/*.py + diagnostics/*.py ≈ 4,364 total

### Submit Mirror

- **Path**: `docs/official-fullhouse-engine/bots/mybot_5_2_7_submit/`
- **Layout**: bot.py (4,672 lines bundled) + data/ (519 KB, 8 files)
- **data/ contents**: fold_model.npz, fold_model_mlp.npz, fold_model_coef.npz, fold_model_intercept.npz, fold_model_scaler.npz, fold_model_metrics.json, training/fold_samples.json, training/fold_samples_test.json

### Imports (Bundled)

```
dataclasses, os, numpy (np), eval7, math, random, itertools, collections (defaultdict, Counter), sys, json, typing
```

All imports: stdlib + numpy + eval7. No forbidden modules. Validator AST check passes.

### Data/Model Dependencies

- `fold_model.npz` — Logistic regression fold-probability model (coef, intercept, scaler_mean, scaler_scale)
- `fold_model_mlp.npz` — MLP neural network fallback (loaded if LR model unavailable)
- `fold_model_coef.npz` / `fold_model_intercept.npz` — Individual LR components
- `fold_model_scaler.npz` — Feature scaler parameters
- `fold_model_metrics.json` — Model performance metadata
- `training/fold_samples.json` / `training/fold_samples_test.json` — Training/test data (not loaded at runtime)

**Graceful degradation**: If data/ files are not found, the bot falls back to heuristic fold-probability estimates. The ML model enhances accuracy but is not required for operation.

### Entrypoint

```python
def decide(game_state: dict) -> dict:
```

Standard Fullhouse engine entrypoint. No warmup required (returns `{"action": "check"}` for warmup type). Fail-safe returns check/call/fold on exception.

### Architecture

```
Context → Situation → Opponent → Range → Equity → EV → Risk → Action
```

- GTO preflop charts (mixed-frequency pipeline: RFI/3bet/4bet tightness per scenario)
- 11-dim Bayesian opponent model (VPIP, PFR primary; 9 auxiliary stats)
- eval7 Monte Carlo equity (200/250/300 sims flop/turn/river)
- Full EV pipeline: chip_ev + risk_adjusted_ev
- RiskAssessor: variance penalty + bust penalty only (5.2.2 Experiment F optimal — "Pav-style light risk")
- StrategyAdapter: confidence-gated exploitation
- Config: 167 lines, clean parameter set

### Performance History

| Metric | Value |
|--------|-------|
| 24-bot Swiss | **+138,034 (#2/24)** |
| Core features | PFR adaptive call widen + cbet wiring + turn overbet |
| Lines | 4,364 source / 4,672 bundled |

### Validator Results (Submit Mirror)

Run: `PYTHONUTF8=1 .venv310/Scripts/python.exe sandbox/validator.py bots/mybot_5_2_7_submit --json`

| Test | Result | Action |
|------|--------|--------|
| preflop_call_or_fold | PASS | raise 225 |
| postflop_can_check | PASS | raise 150 |
| river_facing_large_bet | PASS | raise 4000 |
| short_stack_all_in_decision | PASS | all_in |

**Overall**: PASS (0 errors, 0 warnings, 4/4 tests)

### Compliance Notes

1. **DATA_DIR fallback**: Uses `os.path.join(os.path.dirname(__file__), "..", "data")` — diverges from official pattern `os.path.join(os.path.dirname(__file__), "data")`. Moot in competition (BOT_DATA_DIR always set by engine). Standalone validator degrades gracefully (ML model not loaded, heuristic fallback used). Minor fix needed for canonical compliance: change `"..", "data"` to `"data"`.

2. **Multi-file source → single-file submit**: bundle.py inlines all modules in dependency order, strips internal imports. Produces valid single-file bot.py. Proven workflow (16 submit mirrors exist across Bot5 series).

3. **data/ co-packaging**: bundle.py copies data/ directory to submit mirror. Validator accepts directory submissions with bot.py + data/. Official competition accepts .zip with bot.py + data/.

4. **Package size**: bot.py ~200 KB (limit 5 MB), data/ 519 KB (limit 200 MB), total <1 MB (limit 250 MB). Well within all limits.

5. **No forbidden patterns**: No network/filesystem/threading/subprocess imports. No eval/exec/compile. Validator AST check clean.

## Candidate 2: Bot 5.3.4 (Parameter Tuned)

### Source Directory

- **Path**: `docs/official-fullhouse-engine/bots/mybot_5_3_4/`
- **Layout**: Same multi-file structure as 5.2.7
- **Source lines**: Similar scale (~5,000+ across modules)

### Submit Mirror

- **Path**: `docs/official-fullhouse-engine/bots/mybot_5_3_4_submit/`
- **Layout**: bot.py (5,381 lines bundled) + data/ (519 KB, 8 files)
- **data/ contents**: Same .npz files as 5.2.7

### Imports (Bundled)

Same set as 5.2.7: stdlib + numpy + eval7. No forbidden modules.

### Data/Model Dependencies

Same .npz files as 5.2.7. Same graceful degradation behavior.

### Entrypoint

Same `decide(game_state: dict) -> dict` signature.

### Architecture

Same pipeline as 5.2.7 but with significant additions inherited from 5.3.0 (Pav 7.9 port):

- River MDF/V2B decision module (`enable_river_mdf`, `enable_river_v2b`)
- Barrel exploit knobs (bluff frequency vs cbet/2barrel/3barrel folders)
- Match standing awareness (tanh scaling on chip delta)
- Cold-start caution (opponent-unknown gate)
- HU preflop specialization
- Reraise frequency-aware range narrowing
- balanced_risk_factor = 0.50 (halves risk penalties vs balanced opponents)
- Ablation env var overrides (E1-E6)
- Config: 246 lines, significantly more complex

### Performance History

| Metric | Value |
|--------|-------|
| 24-bot Swiss (5.3.3 base) | -30,475 (#19/24) |
| 101-bot Swiss (5.3.4 tuned) | **+48,499 (#1/101)** |
| Parameter rescue | +192,540 over 5.3.3 baseline via E1-E6 tuning |

Note: 5.3.4 achieved #1 in 101-bot Swiss through parameter tuning ONLY (no code changes from 5.3.3). However, the 5.3.3 architecture it tunes carries all three root causes identified in the lineage report: Root A (parameter mismatch — partially fixed by tuning), Root B ("exploit everyone by default" architecture causing systematic over-folding), Root C (structural disadvantage vs simple formulas — logic_balanced 128 lines > all 5.3.x).

### Validator Results (Submit Mirror)

Run: `PYTHONUTF8=1 .venv310/Scripts/python.exe sandbox/validator.py bots/mybot_5_3_4_submit --json`

| Test | Result | Action |
|------|--------|--------|
| preflop_call_or_fold | PASS | raise 225 |
| postflop_can_check | PASS | raise 150 |
| river_facing_large_bet | PASS | raise 4000 |
| short_stack_all_in_decision | PASS | all_in |

**Overall**: PASS (0 errors, 0 warnings, 4/4 tests)

### Compliance Notes

Same DATA_DIR fallback issue as 5.2.7. Same packaging approach valid. Additional concerns:

1. **Architecture bloat**: 5.3.4 carries Pav 7.9 port features (river MDF/V2B, barrel exploit, match standing, cold-start caution, reraise blending) identified as Root B/C in the lineage report. The 101-bot Swiss #1 result came from parameter tuning on top of an architecturally flawed base.

2. **Config complexity**: 246 lines vs 5.2.7's 167. More parameters → more surfaces for miscalibration in an unknown field.

3. **RiskAssessor divergence**: 5.3.4 enables `hard_intercept_river_bluff` (vs False in 5.2.7), adding a hard gate that could behave differently in mixed vs Pav-heavy fields.

## Submission Rules Cross-Reference

### Official Competition Rules (from `docs/official-fullhouse-engine/README.md`)

| Rule | 5.2.7 | 5.3.4 |
|------|-------|-------|
| bot.zip with bot.py at root | Compliant (bundle.py produces this) | Compliant |
| Optional data/ directory | Compliant (519 KB, 8 .npz/.json files) | Compliant |
| data/ ≤ 200 MB | 519 KB — well within | 519 KB — well within |
| bot.py ≤ 5 MB | ~200 KB — well within | ~240 KB — well within |
| Total package ≤ 250 MB | <1 MB — well within | <1 MB — well within |
| No .py files in data/ | Compliant (only .npz and .json) | Compliant |
| data/ accessed via BOT_DATA_DIR | os.environ.get("BOT_DATA_DIR", fallback) | Same pattern |
| No forbidden imports | Compliant (stdlib + numpy + eval7) | Compliant |
| decide(game_state) entrypoint | Compliant | Compliant |
| 2-second timeout | 0.003-0.016s on validator tests | 0.004-0.008s on validator tests |
| No file writes at runtime | Compliant (read-only data loading at import) | Compliant |
| No threading/async | Compliant | Compliant |
| No network | Compliant | Compliant |

### Local Validator: Directory Submission

| Check | 5.2.7 | 5.3.4 |
|-------|-------|-------|
| bot.py at root | Yes | Yes |
| Only bot.py + data/ at root | Yes | Yes |
| No .py in data/ | Yes | Yes |
| No symlinks | Yes | Yes |
| Static analysis (AST) | Clean | Clean |
| Runtime tests (4/4) | PASS | PASS |

Both candidates are **locally validator-compliant** and **structurally compliant** with official submission rules. Multi-file packages with data/ directories are explicitly permitted.

## Package Construction Approach (Both Candidates)

```
1. Run bundle.py in source directory
   → Produces single bot.py (all modules inlined, internal imports stripped)
2. Copy data/ directory alongside bot.py
   → data/ contains .npz model files + .json metadata
3. Fix DATA_DIR fallback (cosmetic): "..", "data" → "data"
4. Package as bot.zip:
   bot.zip
   ├── bot.py
   └── data/
       ├── fold_model.npz
       ├── fold_model_mlp.npz
       ├── fold_model_coef.npz
       ├── fold_model_intercept.npz
       ├── fold_model_scaler.npz
       ├── fold_model_metrics.json
       └── training/
           ├── fold_samples.json
           └── fold_samples_test.json
5. Validate: PYTHONUTF8=1 python sandbox/validator.py bot.zip --json
```

No external code or architecture rewrites needed. The bundle.py workflow is proven (16 submit mirrors exist across Bot5 series). The only modification needed is the DATA_DIR fallback path alignment — a one-character change that doesn't affect competition behavior (BOT_DATA_DIR always set).

## Decision

### Decision A: 5.2.7 is the candidate for independent route

**Rationale**:

1. **Peak performance**: +138,034 Swiss 24-bot #2 — the highest-performing Bot5 version across the entire lineage.
2. **Cleaner architecture**: 5.2.7 predates the Pav 7.9 port bloat (river MDF/V2B, barrel exploit, match standing, cold-start caution) that introduced Root B/C defects in 5.3.x. RiskAssessor uses only variance + bust penalties (Experiment F optimal).
3. **Simpler config**: 167 lines vs 5.3.4's 246. Fewer parameters → fewer miscalibration surfaces in an unknown field.
4. **Proven mechanism combination**: PFR adaptive call widen (+30k) + GTO mixed frequency + cbet wiring + turn overbet — all validated together in the peak version.
5. **5.3.4's 101-bot #1 is misleading**: The +48,499 came from parameter tuning of an architecturally flawed base (5.3.3 at -30,475). The tuning rescued it but the underlying architecture (Root B: over-folding, Root C: complexity disadvantage) remains unchanged. 5.2.7's peak was achieved with the architecture as-designed, not as-rescued.
6. **Better independent-route story**: 5.2.7 represents the Bot5 philosophy at its best — GTO charts + EV pipeline + light risk. 5.3.4 represents the philosophy in decline — Pav 7.9 port + parameter rescue. An independent route should compare the strongest version of the architecture, not a patched derivative.

### Candidate Specification

| Parameter | Value |
|-----------|-------|
| **Candidate** | Bot 5.2.7 (`mybot_5_2_7`) |
| **Source directory** | `docs/official-fullhouse-engine/bots/mybot_5_2_7/` |
| **Submit mirror** | `docs/official-fullhouse-engine/bots/mybot_5_2_7_submit/` |
| **Package approach** | bundle.py → bot.py + data/ → bot.zip |
| **DATA_DIR fix needed** | Change `"..", "data"` to `"data"` in fallback path |
| **Lines (bundled)** | 4,672 |
| **Package size** | ~720 KB total |

### Gate: 12-Table Three-Field Seat-Rotation Direct Comparison

| Parameter | Value |
|-----------|-------|
| Tables | 12 (min 10 valid) |
| Hands per table | 400 |
| Seeds | 12 independent |
| Field composition | 3 drawdisc_v1 + 2 Pav (7.8, 7.9) + 1 reference (ref_bot_2) |
| Comparison | Bot 5.2.7 vs drawdisc_v1 baseline, same seeds, same field rotation |
| Total hands | 4,800 minimum |

### Gate Criteria

| Criterion | Threshold |
|-----------|-----------|
| Validator pass | Required |
| Table count | ≥10 valid tables |
| Zero runtime errors | Required |
| Mean delta vs drawdisc | Must not exceed -500 (i.e., Bot5 mean ≥ drawdisc mean - 500) |
| Bust rate | Must not exceed drawdisc bust rate |
| Meaningful improvement | mean +500 OR bust -5pp (at least one) |

### Decision Matrix

| Outcome | Action |
|---------|--------|
| ALL criteria PASS, meaningful improvement | PROMOTE to 20-seed confirmation |
| ALL criteria PASS, no meaningful improvement (mean ±500 AND bust ±5pp) | INCONCLUSIVE — architecture may be neutral; consider parameter sweep |
| ANY criterion FAIL | REJECT — Bot5 independent route not competitive vs drawdisc |

### Risks

| Risk | Mitigation |
|------|------------|
| Bot5's complexity disadvantage (Root C) confirmed — loses to simpler drawdisc | Gate criteria quantify this; REJECT if confirmed |
| 5.2.7's Pav-weak H2H (-20k vs Pav 7.9) drags overall mean | Field includes Pav opponents; this is measured in the gate |
| 11-dim Bayesian model noisy in 400-hand tables | Profile confidence metric tracks this; bot degrades to heuristic when confidence is low |
| DATA_DIR fallback divergence causes validator issues in edge cases | Fix path before constructing final package; BOT_DATA_DIR handles competition case |
| Bot5 EV pipeline slower than drawdisc formula approach | Validator tests show 0.003-0.016s response times — well within 2s budget |

## Evidence Sources

| Source | Path |
|--------|------|
| 5.2.7 Source | `docs/official-fullhouse-engine/bots/mybot_5_2_7/` |
| 5.2.7 Submit Mirror | `docs/official-fullhouse-engine/bots/mybot_5_2_7_submit/` |
| 5.3.4 Source | `docs/official-fullhouse-engine/bots/mybot_5_3_4/` |
| 5.3.4 Submit Mirror | `docs/official-fullhouse-engine/bots/mybot_5_3_4_submit/` |
| Official Validator | `docs/official-fullhouse-engine/sandbox/validator.py` |
| Competition Rules | `docs/official-fullhouse-engine/README.md` (lines 100-148) |
| Bot5 Lineage Report | `docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md` |
| drawdisc Package Report | `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md` |
| Root README | `README.md` |
| Research Runs Index | `docs/research-runs/README.md` |

## Artifacts

- `docs/research-runs/_artifacts/bot-5-independent-route-compliance-audit/analysis.json` — Compact JSON summary

---

*Audit conducted from static source inspection, submit mirror analysis, official local validator runs, and competition packaging constraint cross-reference. No existing Bot5 source or packages edited. No matches run.*
