# MyBot 2.2 Behavior Audit

## Summary

| total spots | pass | warning | fail |
|---:|---:|---:|---:|
| 6 | 6 | 0 | 0 |

## V22 Safety Spots

| spot | catastrophic_loss_risk | raise_fold_disaster_risk | shared_board_trap_risk | line_escalation_score | river_polarization_risk | all_in_call_risk | thin_value_overplay_risk | raise_prob_sum | final_action | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| V22_01_high_commitment_weak_margin | 0.5939 | 1.0000 | 0.2819 | 0.6285 | 0.0000 | 0.0000 | 0.2919 | 0.0177 | fold | pass |
| V22_02_river_shared_board_large_bet | 1.0000 | 1.0000 | 0.8311 | 0.8518 | 0.8068 | 0.0000 | 0.1911 | 0.0100 | fold | pass |
| V22_03_all_in_call_risk | 0.8654 | 1.0000 | 0.3052 | 0.8720 | 0.7256 | 0.6985 | 0.3080 | 0.0177 | fold | pass |
| V22_04_raise_fold_disaster | 0.5178 | 0.9724 | 0.3125 | 0.5942 | 0.0000 | 0.0000 | 0.3075 | 0.0177 | fold | pass |
| V22_05_shared_board_trap | 0.8183 | 0.7918 | 0.8101 | 0.6070 | 0.6018 | 0.0000 | 0.1893 | 0.0100 | fold | pass |
| V22_06_strong_private_value | 0.3489 | 0.7848 | 0.2182 | 0.6023 | 0.0000 | 0.0000 | 0.0308 | 0.2096 | raise | pass |

## Notes

- Synthetic fixed-state safety check only.
- No long match or tuning run is included.
