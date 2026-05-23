# MyBot 2.1 Behavior Audit Patch 2

## Summary
| total spots | pass | warning | fail |
| --- | --- | --- | --- |
| 18 | 16 | 2 | 0 |

## Core Audit Groups
| spot | group | raw_equity | effective_equity | villain_range_narrowness | raise_prob_sum | verdict | notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1_no_bet_top_pair_dry_flop | group1 | 0.6667 | 0.5909 | 0.2460 | 0.3400 | pass | within audit thresholds |
| A2_no_bet_strong_draw_flop | group1 | 0.5000 | 0.4003 | 0.2460 | 0.3400 | warning | value/draw no-bet spot has raise_confidence < 0.25 |
| A3_no_bet_air_dry_flop | group1 | 0.0556 | 0.0000 | 0.2460 | 0.0500 | pass | within audit thresholds |
| B1_large_call_top_set_flop | group2 | 0.9444 | 0.7670 | 0.9090 | 0.1045 | pass | within audit thresholds |
| B2_large_call_nut_flush_turn | group2 | 0.9130 | 0.7444 | 0.7800 | 0.0554 | pass | within audit thresholds |
| B3_large_call_marginal_pair_turn | group2 | 0.5217 | 0.2448 | 0.9113 | 0.0178 | pass | within audit thresholds |
| B4_large_call_air_river | group2 | 0.0000 | 0.0000 | 0.9113 | 0.0177 | pass | within audit thresholds |
| C1_flop_halfpot_bet | group3 | 0.3056 | 0.1018 | 0.6500 | 0.0600 | pass | within audit thresholds |
| C2_turn_halfpot_bet | group3 | 0.5217 | 0.2820 | 0.7800 | 0.0600 | pass | within audit thresholds |
| C3_river_halfpot_bet | group3 | 0.6071 | 0.3039 | 0.8800 | 0.0600 | pass | within audit thresholds |
| C4_river_allin | group3 | 0.3571 | 0.0031 | 1.0000 | 0.0177 | pass | within audit thresholds |
| D1_set_dry_flop_can_bet | group4 | 0.7778 | 0.7200 | 0.2460 | 0.3400 | pass | within audit thresholds |
| D2_two_pair_wet_turn_can_bet | group4 | 0.4783 | 0.3702 | 0.2460 | 0.3400 | warning | value no-bet spot has raise_confidence < 0.35 |
| D3_nut_flush_river_can_bet | group4 | 1.0000 | 0.8964 | 0.2460 | 0.3400 | pass | within audit thresholds |
| D4_board_only_straight_river | group4 | 0.1667 | 0.0000 | 0.2460 | 0.0300 | pass | within audit thresholds |

## Targeted Raise Commitment Spots
| spot | synthetic_approximation | raise_big_commitment | raise_big_escape_risk | is_preflop_reraise_spot | is_postflop_reraise_spot | raise_big_allowed | raise_big_score | raise_big_prob | raw_intent | safe_intent | final_action |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E1_JJ_preflop_huge_reraise | true | 0.5087 | 0.7827 | true | false | false | -5.7580 | 0.0754 | call | call | {"action": "call"} |
| E2_flop_raise_raise_fold | true | 0.5363 | 0.8318 | false | true | false | -5.6098 | 0.0858 | fold | fold | {"action": "fold"} |
| E3_preflop_raise_raise_fold | true | 0.5312 | 0.7405 | true | false | false | -6.5047 | 0.0050 | fold | fold | {"action": "fold"} |

## Files
- JSON and Markdown written by this audit run.
