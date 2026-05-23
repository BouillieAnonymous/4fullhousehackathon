# MyBot 2.1 Behavior Audit

## Summary
| total spots | pass | warning | fail | most concerning issue |
| --- | --- | --- | --- | --- |
| 15 | 9 | 4 | 2 | B2_large_call_nut_flush_turn: strong-hand final decide action is fold |

## Group 1: No-facing-bet equity penalty
| spot | raw_equity | effective_equity | penalty | villain_range_narrowness | raise_confidence | verdict | notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1_no_bet_top_pair_dry_flop | 0.6667 | 0.5482 | 0.1185 | 0.2810 | 0.3247 | pass | within audit thresholds |
| A2_no_bet_strong_draw_flop | 0.5000 | 0.3673 | 0.1327 | 0.2810 | 0.1831 | warning | value/draw no-bet spot has raise_confidence < 0.25 |
| A3_no_bet_air_dry_flop | 0.0556 | 0.0000 | 0.1185 | 0.2810 | 0.0912 | pass | within audit thresholds |

## Group 2: Large call gate
| spot | made_strength | showdown_value | equity_margin | effective_call_risk | safe_intent_for_call | final_action | verdict | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1_large_call_top_set_flop | 0.7100 | 0.8524 | -0.0025 | 0.2800 | call | {"action": "call"} | pass | within audit thresholds |
| B2_large_call_nut_flush_turn | 0.8882 | 0.9162 | -0.1505 | 0.3000 | call | {"action": "fold"} | fail | strong-hand final decide action is fold |
| B3_large_call_marginal_pair_turn | 0.3846 | 0.4641 | -0.5626 | 0.3500 | fold | {"action": "fold"} | pass | within audit thresholds |
| B4_large_call_air_river | 0.1482 | 0.0376 | -0.7015 | 0.3500 | fold | {"action": "fold"} | pass | within audit thresholds |

## Group 3: Turn/River range narrowness
| spot | street | villain_range_narrowness | last_aggressor_strength | pressure_equity_penalty | verdict | notes |
| --- | --- | --- | --- | --- | --- | --- |
| C1_flop_halfpot_bet | flop | 0.8190 | 0.7500 | 0.3105 | warning | flop half-pot narrowness > 0.75 |
| C2_turn_halfpot_bet | turn | 0.9234 | 0.8544 | 0.3747 | pass | within audit thresholds |
| C3_river_halfpot_bet | river | 1.0000 | 0.9538 | 0.4638 | warning | river half-pot narrowness > 0.95 |
| C4_river_allin | river | 1.0000 | 1.0000 | 0.4712 | pass | within audit thresholds |

## Group 4: Value raise confidence
| spot | value_confidence | raise_confidence | raise_prob_sum | board_only_strength | private_contribution_score | verdict | notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1_set_dry_flop_can_bet | 0.7713 | 0.5250 | 0.3400 | 0.1200 | 1.0000 | pass | within audit thresholds |
| D2_two_pair_wet_turn_can_bet | 0.4992 | 0.3326 | 0.3400 | 0.2208 | 0.6758 | warning | value no-bet spot has raise_confidence < 0.35 |
| D3_nut_flush_river_can_bet | 0.8000 | 0.4711 | 0.3400 | 0.2120 | 0.9074 | pass | within audit thresholds |
| D4_board_only_straight_river | 0.1591 | 0.0000 | 0.3400 | 0.9200 | 0.0000 | fail | board-only straight raise_big probability > 0.15 |

## Diagnosis
1. no-facing-bet 是否过度降低 effective_equity: pass: no-facing-bet equity penalty is within audit thresholds
2. large call gate 是否过严: fail: large call safety gate folds at least one strong-hand call
3. turn/river range 是否过强: warning: turn/river range scaling needs review
4. raise_confidence 是否过低: warning: value raise confidence/probability is below audit threshold in at least one spot

## Recommendation
- 是否需要先修 bot.py: yes
- 是否可以进入 tuning: no
- 最优先修复项: 先修 bot.py 中 hard safety / board ownership 的明确工程行为，再进入 tuning。
