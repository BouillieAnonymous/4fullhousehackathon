# MyBot 2.1 Patch 2 Test Report

## Checks
- py_compile bot.py: pass
- validator: pass
- behavior audit patch2 path: `docs/official-fullhouse-engine/bots/mybot_2_1/behavior-audit-v21-patch2.md`
- behavior audit patch2 counts: pass=16, warning=2, fail=0

## Smoke Results
| table | seed | mybot_2_1 delta | final_stacks |
| --- | --- | --- | --- |
| template | 2101 | 1250 | `{"mybot_2_1": 11250, "template": 8750}` |
| shark | 2102 | 498 | `{"mybot_2_1": 10498, "shark": 9502}` |
| 6-max | 3101 | -5527 | `{"mybot_2_1": 4473, "aggressor": 0, "mathematician": 6950, "template": 7755, "shark": 25639, "mybot_v_final": 15183}` |

## Full Swiss Logger Patch 2 Ranking By Seed
| seed | delta | rank | bust_count | min_hand_delta | max_hand_delta |
| --- | --- | --- | --- | --- | --- |
| 3201 | -4091 | 6 | 0 | -1443 | 1650 |
| 3202 | -6972 | 5 | 0 | -1513 | 1407 |
| 3203 | -1512 | 6 | 0 | -322 | 1366 |
| 3204 | 4662 | 4 | 0 | -1700 | 9157 |
| 3205 | -2573 | 5 | 0 | -664 | 588 |

## Top 10 Biggest Loss Hands
| seed | round | match_seed | hand_num | hand_delta | pot | mybot_actions |
| --- | --- | --- | --- | --- | --- | --- |
| 3204 | 2 | 5205 | 52 | -1700 | 9900 | preflop:call:100; preflop:raise:1700; preflop:fold:0 |
| 3202 | 2 | 5203 | 60 | -1513 | 4826 | preflop:raise:200; preflop:raise:1413; flop:raise:100; turn:check:0; turn:fold:0 |
| 3201 | 2 | 5202 | 86 | -1443 | 5986 | preflop:check:0; flop:check:0; flop:call:336; turn:check:0; turn:call:1007; river:check:0; river:fold:0 |
| 3201 | 1 | 4202 | 29 | -1100 | 2200 | preflop:check:0; flop:call:300; turn:call:400; river:call:300 |
| 3201 | 1 | 4202 | 90 | -1048 | 3856 | preflop:check:0; flop:raise:336; flop:call:612; turn:fold:0 |
| 3201 | 1 | 4202 | 30 | -1000 | 2300 | preflop:call:550; flop:check:0; flop:call:400; turn:check:0; river:check:0; river:fold:0 |
| 3201 | 1 | 4202 | 23 | -700 | 3750 | preflop:call:100; preflop:raise:700; preflop:fold:0 |
| 3202 | 2 | 5203 | 17 | -359 | 4071 | preflop:call:100; flop:call:259; turn:fold:0 |
| 3203 | 1 | 4204 | 44 | -316 | 4363 | preflop:call:100; preflop:call:216; flop:fold:0 |
| 3205 | 2 | 5206 | 85 | -252 | 13292 | preflop:call:100; preflop:call:152; flop:fold:0 |

## Top 10 Biggest Win Hands
| seed | round | match_seed | hand_num | hand_delta | pot | mybot_actions |
| --- | --- | --- | --- | --- | --- | --- |
| 3204 | 1 | 4206 | 23 | 9157 | 18314 | preflop:raise:200; flop:raise:100; turn:raise:396; turn:raise:1344; river:raise:2170; river:call:5343 |
| 3201 | 1 | 4202 | 38 | 1650 | 3250 | preflop:call:100; preflop:call:700; flop:check:0; turn:raise:800; river:check:0 |
| 3201 | 2 | 5202 | 41 | 1425 | 3591 | preflop:call:100; flop:call:140; turn:call:344; river:raise:1582 |
| 3202 | 1 | 4203 | 64 | 1407 | 2714 | preflop:call:50; flop:check:0; turn:raise:198; river:raise:459; river:call:550 |
| 3203 | 1 | 4204 | 48 | 1366 | 2532 | preflop:call:100; flop:check:0; turn:check:0; river:raise:100; river:raise:1066 |
| 3201 | 1 | 4202 | 8 | 1350 | 2650 | preflop:call:100; preflop:call:700; flop:check:0; turn:call:200; river:call:300 |

## Files Written
- `docs/official-fullhouse-engine/bots/mybot_2_1/behavior-audit-v21-patch2.md`
- `docs/official-fullhouse-engine/bots/mybot_2_1/behavior-audit-v21-patch2.json`
- `docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger_patch2/full-swiss-log-report.md`
- `docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger_patch2/extracted/aggregate_by_seed.json`
- `docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger_patch2/extracted/aggregate_by_table.json`
- `docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger_patch2/extracted/big_loss_hands.json`
- `docs/official-fullhouse-engine/bots/mybot_2_1/swiss-loss-analysis/full_swiss_logger_patch2/extracted/big_win_hands.json`
