# MyBot 3.0 Phase 2: Regression Corpus Report

## 1. Corpus Summary

| 指标 | 值 |
|---|---|
| Total fixtures | 37 |
| Positive controls (must allow) | 13 |
| Negative fixtures (should veto/avoid) | 24 |
| Sources | MyBot 2.2 holdout + Core A/B/C replay |

## 2. Fixture Categories

| Category | Count | Description |
|---|---|---|
| `big_loss` | 15 | Hands with delta <= -2000 |
| `raise_fold_big_loss` | 9 | Raise-then-fold large losses |
| `strong_private_value_allow` | 13 | Positive controls: must NOT be vetoed |

## 3. Sources

| Source | Count |
|---|---|
| mybot_2_2 holdout (forensics) | 16 |
| Core A (mybot_v_final_c) replay | 6 |
| Core B (mybot_final_drawdiscipline_v1) replay | 7 |
| Core C (mybot_v5_candidate) replay | 8 |

## 4. Positive Controls

13 positive control hands ensure that safety veto cannot pass by:
- Folding everything (must allow profitable non-showdown wins)
- Killing value raises (must allow showdown wins with strong private value)

| Subcategory | Count |
|---|---|
| non_showdown_win (delta >= 1000) | 8 |
| showdown_win (delta >= 800) | 5 |

## 5. Missing Categories

These categories have 0 fixtures because the underlying data lacks them:

| Category | Reason |
|---|---|
| `all_in_call_loss` | 0 all-in losses in MyBot 2.2 holdout |
| `river_large_bet_call_loss` | Not separately tagged in current extraction |
| `shared_board_overplay` | Requires board state reconstruction |
| `baseline_value_raise_allow` | Covered by strong_private_value_allow |
| `large_non_showdown_loss` | Overlaps with big_loss |

These can be added in future corpus expansions.

## 6. Fixture Format

Each fixture:

```json
{
  "fixture_id": "unique_id",
  "category": "big_loss | raise_fold_big_loss | strong_private_value_allow",
  "positive_control": true/false,
  "expected_veto_class": "raise_fold_disaster | catastrophic_loss | null",
  "expected_action_constraint": "must_allow | null",
  "hand_delta": -5869,
  "core": "core_a",
  "pool": "strong_reference",
  "source": "mybot_2_2_holdout | core_replay"
}
```

## 7. Phase 2 Gate Status

| Gate | Status |
|---|---|
| Fixture format stable | PASS |
| Raise/fold losses covered | PASS (9 fixtures) |
| Positive controls exist | PASS (13 fixtures) |
| Two positive control types | PASS (non-showdown wins + showdown wins) |
| Safety cannot pass by folding everything | PASS (positive controls require profit) |

## 8. Files

```
mybot_3_0/regression/
  corpus-report.md
  corpus_manifest.json
  source_ledger.json
  fixtures/
    all_fixtures.json
    big_loss.json
    raise_fold_big_loss.json
    strong_private_value_allow.json

scripts/
  build_regression_corpus.py
  run_regression.py
```

## 9. Corpus Level: Ledger (Not State-Level Replay)

This corpus is **ledger-level**: each fixture records hand outcome (delta, actions, showdown, street) but does NOT contain the full game state needed for deterministic replay. Full state-level regression would require engine-level checkpointing of all bot states, cards, and action history at the decision point.

**What ledger-level regression CAN do:**
- Re-run baseline and hybrid on the same seeds/pools
- Compare per-hand delta changes
- Count loss_2000, raise_fold_big_loss, all_in_loss changes
- Verify positive controls remain profitable

**What it CANNOT do:**
- Replay the EXACT same hand with the EXACT same state
- Guarantee the same hand will appear (opponent behavior may differ)
- Pinpoint which specific veto triggered on which specific hand

This limitation is acceptable for Phase 2.5/3 because:
- The regression gate checks aggregate metrics (loss_2000 down, rf_loss down, profit stable)
- Positive controls verify the veto doesn't over-block
- If a candidate fails, the failure reason is clear from aggregate metrics

Full state-level replay can be added later if needed.

## 10. Phase 3 Initial Scope

初版 Hybrid V3 只实现两个 veto：

1. **raise_fold_disaster_veto**: baseline 提议 raise → raise_fold_disaster_risk > 阈值 → 降级为 call
2. **catastrophic_loss_veto**: baseline 提议 call/raise → catastrophic_loss_risk > 阈值且保护不足 → 降级为 fold/check

暂不实现：
- river_polarized_call_veto（Forensics 中非主要失败模式）
- shared_board_raise_veto（Forensics 中非主要失败模式）
- all_in_call_veto（2.2 holdout 中 all_in_loss = 0）

## 11. Next

Phase 2.5 gate: regression runner operational, corpus declared as ledger-level.
Ready for Phase 3: implement `mybot_3_0/bot.py` (baseline Core A + raise_fold_disaster veto + catastrophic_loss veto).
