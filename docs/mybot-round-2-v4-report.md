# MyBot Research Round 2: v4 Convergence

日期：2026-05-18

## 本轮假设

Round 1 显示：

- `mybot_balanced_exploit_v3` 是 battle royale 最强，但仍有 bust。
- `mybot_value_risk_v3` 是 mixed table 最强，可能是稳定主线。
- `mybot_anti_balanced_v1` 专项表现好，但跨 seed 不稳定。

因此 Round 2 不再发散，而是创建 3 个微调版本：

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v4_high_ev_guarded` | `mybot_balanced_exploit_v3` | `RangeFinderV4HighEVGuarded` | 加 preflop 大注 gate、fragile made hand fold gate，降低强听牌 semi-bluff 频率。 |
| `mybot_anti_balanced_v2` | `mybot_anti_balanced_v1` | `RangeFinderAntiBalancedV2` | 加 turn/river 大注防线，只在 flop dry board 对小注防守，降低 dry-board trap 频率。 |
| `mybot_stable_v4` | `mybot_value_risk_v3` | `RangeFinderStableV4` | 收紧 top pair/overpair 的薄价值和薄跟注，避免 wet/multiway 里过度 value-own。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v4_high_ev_guarded` | yes | none | 0.002s |
| `mybot_anti_balanced_v2` | yes | none | 0.001s |
| `mybot_stable_v4` | yes | none | 0.001s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `1901..1910`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v4_high_ev_guarded` | 10 | -7210 | -721.00 | -493.5 | 50.0% | 0 | -4366.67 | 3038.33 | none |
| `mybot_anti_balanced_v2` | 10 | -2654 | -265.40 | -1677.5 | 40.0% | 2 | -8052.67 | 8114.67 | none |
| `mybot_stable_v4` | 10 | -10605 | -1060.50 | -1049 | 30.0% | 0 | -5118.00 | 3402.33 | none |

Raw deltas:

- `mybot_v4_high_ev_guarded`: `[-6378, 6264, 438, -3128, -3594, 145, 1285, -1132, 1566, -2676]`
- `mybot_anti_balanced_v2`: `[-10000, 10000, -3221, -1854, -4158, 4344, 3736, -1501, 10000, -10000]`
- `mybot_stable_v4`: `[-6106, 8587, 561, -296, -4103, -3064, 1059, -1410, -688, -5145]`

结论：Round 2 的 anti-balanced 没有继续提升。`high_ev_guarded` 和 `stable_v4` 没有 bust，但平均仍为负；`anti_balanced_v2` 虽然 avg 接近 0，但仍有 2 次 bust，说明 turn/river gate 不够，且 flop dry defense 没解决主要 losing spot。

## 基础 Heads-Up

设置：每个新 bot 对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `1911..1913`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v4_high_ev_guarded` | 12 | 2643 | 220.25 | 625 | 83.3% | 0 | -2444.67 | 1900.00 |
| `mybot_anti_balanced_v2` | 12 | 2446 | 203.83 | 702 | 75.0% | 0 | -2944.00 | 2033.33 |
| `mybot_stable_v4` | 12 | 6361 | 530.08 | 492 | 83.3% | 0 | -1520.33 | 2233.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v4_high_ev_guarded` | 976.67 | 1900.00 | 449.00 | -2444.67 |
| `mybot_anti_balanced_v2` | 918.00 | 2033.33 | -37.00 | -2099.00 |
| `mybot_stable_v4` | 730.00 | 2233.33 | 233.67 | -1076.67 |

结论：`mybot_stable_v4` 是基础 HU 最均衡版本，所有基础测试没有 bust，并且 vs `logic_balanced` 亏损最小。

## 9 人混合桌

设置：17 个 bot 循环缺席，9 人桌，seeds `1921..1937`，每场 `400` hands。

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_stable_v4` | 10 | 58780 | 5878.00 | 7051 | 60.0% | 2 | -7571.67 | 17349.33 |
| 2 | `mybot_exploit_v2` | 10 | 44757 | 4475.70 | -2710 | 50.0% | 4 | -10000.00 | 25217.67 |
| 3 | `mybot` | 10 | 40495 | 4049.50 | -10000 | 30.0% | 7 | -10000.00 | 36831.67 |
| 4 | `mybot_v4_high_ev_guarded` | 10 | 39792 | 3979.20 | 3840 | 70.0% | 3 | -10000.00 | 17254.67 |
| 5 | `mybot_anti_balanced_v2` | 10 | 33376 | 3337.60 | -10000 | 30.0% | 7 | -10000.00 | 34458.67 |
| 6 | `mybot_value_risk_v3` | 10 | 10431 | 1043.10 | -5237 | 40.0% | 5 | -10000.00 | 16864.00 |
| 7 | `logic_value` | 9 | 3627 | 403.00 | -1751 | 44.4% | 3 | -10000.00 | 11441.33 |
| 8 | `mybot_balanced_v2` | 10 | -70 | -7.00 | -10000 | 30.0% | 7 | -10000.00 | 23310.00 |

结论：`mybot_stable_v4` 是 mixed table 最强，median 高、positive rate 可接受、worst-3 比高方差版本更好。`high_ev_guarded` 也可保留，但仍有 3 bust。

## 30 Bot 大乱斗

设置：已有 27 bot + Round 2 三个新 bot，9 人循环轮换，seeds `1941..1970`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_stable_v4` | 9 | 88515 | 9835.00 | 14764 | 77.8% | 2 | -5582.33 | 21452.00 |
| 2 | `logic_bluff` | 9 | 65171 | 7241.22 | 7141 | 66.7% | 3 | -10000.00 | 24844.67 |
| 3 | `mybot_value_risk_v3` | 9 | 62587 | 6954.11 | 5766 | 66.7% | 2 | -8431.67 | 23557.67 |
| 4 | `mybot_balanced_v2` | 9 | 47728 | 5303.11 | -9301 | 44.4% | 4 | -10000.00 | 31699.00 |
| 5 | `logic_value` | 9 | 40092 | 4454.67 | 300 | 55.6% | 0 | -5061.00 | 17551.33 |
| 6 | `mybot_v4_high_ev_guarded` | 9 | 38923 | 4324.78 | -7680 | 44.4% | 4 | -10000.00 | 26183.00 |
| 7 | `logic_balanced` | 9 | 38707 | 4300.78 | -7074 | 33.3% | 3 | -10000.00 | 28466.67 |
| 8 | `logic_texture` | 9 | 30289 | 3365.44 | 7031 | 55.6% | 4 | -10000.00 | 18672.00 |
| 9 | `mybot_range_v2` | 9 | 22887 | 2543.00 | 4300 | 55.6% | 3 | -10000.00 | 15048.00 |
| 10 | `logic_exploit` | 9 | 18049 | 2005.44 | -3994 | 44.4% | 2 | -9650.00 | 16761.67 |
| 11 | `mybot_v3_core` | 9 | 17552 | 1950.22 | -10000 | 44.4% | 5 | -10000.00 | 20413.67 |
| 12 | `mybot_balanced_exploit_v3` | 9 | 16013 | 1779.22 | -10000 | 44.4% | 5 | -10000.00 | 20465.00 |

Round 2 new bots:

- `mybot_stable_v4`: rank 1, avg `9835`, median `14764`, busts `2`, worst-3 avg `-5582.33`.
- `mybot_v4_high_ev_guarded`: rank 6, avg `4324.78`, median `-7680`, busts `4`.
- `mybot_anti_balanced_v2`: avg `-2507.44`, median `-10000`, busts `7`; route failed.

## 失败分析

- `mybot_anti_balanced_v2` 把专项策略改得更保守，但没有解决 `logic_balanced` 的核心 pressure。它降低了一些 HU bust，但 mixed/battle 崩得很厉害，说明不能把 anti-balanced 逻辑直接作为综合提交路线。
- `mybot_v4_high_ev_guarded` 的基础 HU 和 anti-balanced tail 明显改善，没有 anti HU bust；但 battle median 仍很差，说明高 EV bluff/exploit 框架还是方差过大。
- `mybot_stable_v4` 的薄价值收紧反而带来最强综合结果。它不是 anti-balanced 最强，但是在基础 HU、mixed、battle 三个维度的稳定性最好。

## 保留与淘汰

保留：

- `mybot_stable_v4`：Round 2 明显最佳，是下一轮主线候选。
- `mybot_v4_high_ev_guarded`：作为高 EV 对照保留，但要继续降方差。

淘汰/冻结：

- `mybot_anti_balanced_v2`：专项和综合都不够好。
- `mybot_range_light_v3`：上一轮已失败，本轮不再继续。

## 下一轮计划

Round 3 围绕 `mybot_stable_v4` 做 3 个微调版本：

- `mybot_v5_candidate`: 以 `stable_v4` 为基础，只加一点点强听牌主动性，保持 risk gate。
- `mybot_v5_low_variance`: 进一步压低 bluff 和 marginal call，目标是 best worst-3 和 low bust。
- `mybot_v5_anti_balanced`: 以 `stable_v4` 为底盘，不继承失败的 anti v2，只加入小注防守和更强 river discipline。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。
