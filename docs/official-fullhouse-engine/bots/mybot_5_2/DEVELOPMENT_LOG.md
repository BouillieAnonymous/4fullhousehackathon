# MyBot 5.2 Development Log

> Branched from: mybot_5_1 @ commit (HEAD)
> Started: 2026-05-28
> Purpose: ML-enhanced decision points — fold probability model + optimizable range multipliers

## Motivation

5.1 reached a hand-tuning ceiling. Fixes 1-5 were the breakthrough (-45k → +96k aggregate), but Fix 9 and Fix 10a+10b each contributed mere noise-level improvements (+3k, -2k). The root cause: ~30 fold-probability magic numbers and ~80 range-action multipliers, all hand-tuned. A human cannot find the global optimum in a 110-dim parameter space.

5.2 does NOT replace the rule-based pipeline with a neural network. Instead it adds **optional ML weight files** for two high-impact decision points, with the existing heuristic as fallback.

## Architecture Changes (vs 5.1)

### 1. Fold Probability ML Model

**Files:** `decision/ev_engine.py`

- New module-level loading: at import time, checks `data/fold_model.npz` (logistic regression) or `data/fold_model_mlp.npz` (MLP)
- If weights found: `_estimate_fold_probability` uses ML inference (20-dim feature vector → sigmoid probability)
- If weights not found: falls back to existing heuristic formula (identical to 5.1 behavior)
- Feature vector: street(4), log(amount/pot), is_facing_bet, wetness, monotone, connected, blockers(3), opponent vpip/pfr/hands/fold_to_3bet, active_opponents, is_limp_pot, scenario(2)

**Training:** `scripts/train_fold_model.py` — sklearn LogisticRegression/MLP/GBDT, exports .npz weights

### 2. Range Action Multipliers — Externalizable

**Files:** `models/range_current_hand.py`

- 80+ hand-tuned multipliers extracted into `DEFAULT_ACTION_MULTIPLIERS` datastructure
- 10 multiplier tables: check, bet, bet_limp, raise, raise_limp, all_in_turn, all_in_default, all_in_limp, post_raise, post_raise_limp
- At import time, checks `data/action_multipliers.npz` for optimized values
- Falls back to defaults if file not found

**Optimization:** `scripts/optimize_range_multipliers.py` — scipy differential evolution or random search against Swiss benchmark

### 3. Decision Data Collection

**Files:** `diagnostics/trace.py`, `bot.py`

- `DecisionSnapshot` dataclass: captures 20 features + predicted fold probability at each raise/all_in decision
- `record_decision_snapshot()`: called after EV evaluation for top 3 candidates
- `resolve_hand_outcomes()`: determines if opponent actually folded (scans match_action_log on new hand)
- Action dict includes `_fp_features` and `_fp_predicted` keys (preserved through engine action_log)

**Collection:** `scripts/collect_training_data.py` — runs Swiss matches across 4 opponent pools, exports labeled JSON

### 4. Engine Enhancements (shared with all bots)

**Files:** `engine/game.py`, `sandbox/match.py`

- `engine/game.py`: `Action.to_dict()` preserves diagnostic keys (prefixed with `_`)
- `sandbox/match.py`: `match_action_log` entries preserve all action dict keys

Both changes are backward-compatible — bots without diagnostic keys are unaffected.

### 5. Bundle Support for data/

**Files:** `bundle.py`

- Automatically copies `data/` directory to submit directory
- Weights survive the bundling process

## File Structure (new vs 5.1)

```
mybot_5_2/
├── bot.py                    # +tracer integration
├── config.py                 # bot_name="MYBOT_5_2"
├── bundle.py                 # +data/ copy
├── data/                     # NEW: .npz weight files (optional)
│   ├── fold_model.npz        #     LR weights
│   ├── fold_model_mlp.npz    #     MLP weights (alternative)
│   └── action_multipliers.npz #     optimized multipliers
├── diagnostics/
│   └── trace.py              # +DecisionSnapshot, record/resolve methods
├── decision/
│   └── ev_engine.py          # +ML inference, feature extraction, fallback
├── models/
│   └── range_current_hand.py # +DEFAULT_ACTION_MULTIPLIERS, .npz loader
└── ... (all other modules unchanged from 5.1)
```

## New Scripts

| Script | Purpose |
|--------|---------|
| `scripts/collect_training_data.py` | Run Swiss matches, extract labeled fold samples |
| `scripts/train_fold_model.py` | Train sklearn model, export .npz weights |
| `scripts/optimize_range_multipliers.py` | Black-box optimize multipliers via scipy |

## Validation Status

- Validator: PASS (4/4 tests)
- 5.1 tests: 30/30 passed (regression suite applies to shared logic)
- Fallback: deleting data/ dir → bot behaves identically to 5.1

## Usage Workflow

```bash
# 1. Collect training data (long-running)
python scripts/collect_training_data.py --hands 100 --seeds 3

# 2. Train fold model
python scripts/train_fold_model.py --input data/training/fold_samples.json --model all

# 3. (Optional) Optimize multipliers
python scripts/optimize_range_multipliers.py --iterations 50 --pool strong_mix

# 4. Bundle
cd mybot_5_2 && python bundle.py

# 5. Validate
python sandbox/validator.py bots/mybot_5_2_submit/bot.py
```

## Known Limitations

1. **No training data yet** — Phase 1 data collection must be run first
2. **ML model not battle-tested** — Fold model needs Swiss benchmark validation
3. **Multiplier optimization is expensive** — Each eval requires a full Swiss tournament
4. **No online learning** — Weights are static after training (sandbox prohibits file writes)
5. **Feature engineering is fixed** — Adding new features requires re-training and updating both train_fold_model.py and ev_engine.py

## Next Steps

1. Run data collection to gather 10k+ labeled fold samples
2. Train fold model and compare AUC vs heuristic baseline
3. Run Swiss benchmark to verify fold model doesn't regress any pool
4. If successful, proceed with multiplier optimization
5. Consider adding opponent-specific fold models (per-player-type weights)

---

## 2026-05-28: Branch 5.2.1

5.2 is FROZEN at ML fold model + opponent calibration state. The preflop mixed-frequency pipeline (Pav-style chart-driven hero decisions) is developed in 5.2.1.

**Branch:** mybot_5_2_1 continues from this point with:
- Chart-driven hero preflop decisions (RFI/3bet/4bet/HU)
- 6-factor frequency pipeline (_effective_freq)
- Deterministic per-hand RNG (zlib.crc32)
- Stack-aware tightness curve + field-size widening
- Feature flag: enable_mixed_preflop (default True)
- See `mybot_5_2_1/DEVELOPMENT_LOG.md` for details

## 2026-05-28: Branch 5.2.2

5.2.2 is a parallel branch from 5.2 (not from 5.2.1). It adds configurable risk ablation switches to test whether the RiskAssessor is too conservative, independent of preflop strategy changes.

**Branch:** mybot_5_2_2 adds:
- 11 boolean switches to enable/disable individual penalties and hard intercepts
- 7 ablation experiment designs (A-G) from full risk to raw ChipEV
- All defaults True = identical to 5.2 behavior
- See `mybot_5_2_2/DEVELOPMENT_LOG.md` for details
