# MyBot Research Round 1: v3 Routes

日期：2026-05-18

## 本轮假设

- v2 的最大短板是 heads-up 对 `logic_balanced` 仍然亏损。
- `value_v2` 和 `risk_v2` 在 9 人桌有效，但需要检查是否只是场景收益。
- `balanced_v2` 和 `exploit_v2` 在大乱斗强，可能适合作为高 EV 主线。
- `range_v2` 不能原样合并，只能用轻量 margin 修正重新验证。

## 本轮创建的 bot

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v3_core` | `mybot_exploit_v2` | `RangeFinderV3Core` | 合并 value grade、strong draw semi-bluff、turn/river 小幅 risk tax、轻量 exploit。 |
| `mybot_anti_balanced_v1` | `mybot_exploit_v2` | `RangeFinderAntiBalancedV1` | 对 dry board 小注减少过度 fold，强牌 dry board 加入部分 check/trap，减少 wet board 空气 bluff。 |
| `mybot_value_risk_v3` | `mybot_value_v2` | `RangeFinderValueRiskV3` | 保留 value/protection，加入 preflop 大注 gate、fragile made hand 降权、turn/river 更高 margin。 |
| `mybot_balanced_exploit_v3` | `mybot_balanced_v2` | `RangeFinderBalancedExploitV3` | 在低频 bluff/semi-bluff 上加入 opponent profile，calling station/aggro 时压低 bluff。 |
| `mybot_range_light_v3` | `mybot_range_v2` | `RangeFinderRangeLightV3` | 大幅降低 range pressure 权重，只允许小幅修正 pot odds margin。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v3_core` | yes | none | 0.001s |
| `mybot_anti_balanced_v1` | yes | none | 0.001s |
| `mybot_value_risk_v3` | yes | none | 0.001s |
| `mybot_balanced_exploit_v3` | yes | none | 0.001s |
| `mybot_range_light_v3` | yes | none | 0.002s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `1801..1810`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v3_core` | 10 | 18727 | 1872.70 | 3373 | 70.0% | 2 | -6972.00 | 8921.00 | none |
| `mybot_anti_balanced_v1` | 10 | 27151 | 2715.10 | 3246 | 80.0% | 2 | -6282.67 | 10000.00 | none |
| `mybot_value_risk_v3` | 10 | 202 | 20.20 | -540 | 50.0% | 1 | -5702.67 | 6323.00 | none |
| `mybot_balanced_exploit_v3` | 10 | 12600 | 1260.00 | 1597 | 70.0% | 2 | -8244.00 | 8913.33 | none |
| `mybot_range_light_v3` | 10 | 1128 | 112.80 | 2871.5 | 60.0% | 3 | -10000.00 | 10000.00 | none |

Raw deltas:

- `mybot_v3_core`: `[546, 3502, 5588, -10000, 8257, -10000, -916, 3244, 8506, 10000]`
- `mybot_anti_balanced_v1`: `[5130, -10000, 10000, 1203, 10000, -10000, 1362, 1152, 10000, 8304]`
- `mybot_value_risk_v3`: `[93, -3031, 10000, -1236, 7571, -10000, -4077, 1398, 657, -1173]`
- `mybot_balanced_exploit_v3`: `[-4732, 1748, 6328, -10000, 8672, -10000, 1446, 1070, 10000, 8068]`
- `mybot_range_light_v3`: `[3948, -8563, 10000, -10000, 3104, -10000, -10000, 2639, 10000, 10000]`

结论：专项路线有效。`mybot_anti_balanced_v1` 的 avg、positive rate 最好，但仍有 2 次 bust。`mybot_value_risk_v3` 最稳但收益几乎为零。下一轮 anti-balanced 应以 `mybot_anti_balanced_v1` 为基础，加入更硬的 turn/river tail-risk gate。

## 基础 Heads-Up

设置：每个新 bot 分别对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `1811..1813`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v3_core` | 12 | 6246 | 520.50 | 1750 | 83.3% | 1 | -4990.67 | 3081.33 |
| `mybot_anti_balanced_v1` | 12 | 1396 | 116.33 | 1450 | 83.3% | 2 | -6566.67 | 3682.00 |
| `mybot_value_risk_v3` | 12 | 5903 | 491.92 | 1730 | 75.0% | 1 | -5070.67 | 3333.33 |
| `mybot_balanced_exploit_v3` | 12 | -1326 | -110.50 | 1793.5 | 75.0% | 2 | -6701.00 | 3000.00 |
| `mybot_range_light_v3` | 12 | -2241 | -186.75 | 1977 | 75.0% | 2 | -7930.33 | 3109.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v3_core` | 1178.00 | 3000.00 | 2046.67 | -4142.67 |
| `mybot_anti_balanced_v1` | 916.67 | 2933.33 | 1600.00 | -4984.67 |
| `mybot_value_risk_v3` | 1710.00 | 3333.33 | 1995.00 | -5070.67 |
| `mybot_balanced_exploit_v3` | 632.33 | 3000.00 | 1913.33 | -5987.67 |
| `mybot_range_light_v3` | 2360.67 | 3000.00 | 1822.67 | -7930.33 |

结论：基础 HU 中 `mybot_v3_core` 最均衡；但同一组新 seed 下 vs `logic_balanced` 又转负，说明 anti-balanced 改善并不稳定，不能只看 seeds `1801..1810`。

## 9 人混合桌

设置：15 个 bot 循环缺席，9 人桌，seeds `1821..1835`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_value_risk_v3` | 9 | 113645 | 12627.22 | 1881 | 66.7% | 1 | -6628.33 | 37837.67 |
| `mybot_risk_v2` | 9 | 28296 | 3144.00 | 5610 | 55.6% | 3 | -10000.00 | 15687.33 |
| `logic_balanced` | 9 | 21221 | 2357.89 | -6366 | 22.2% | 4 | -10000.00 | 23926.00 |
| `mybot_anti_balanced_v1` | 9 | 20431 | 2270.11 | -10000 | 33.3% | 5 | -10000.00 | 25147.67 |
| `logic_value` | 9 | 15382 | 1709.11 | -930 | 33.3% | 2 | -8960.00 | 15150.33 |
| `mybot_balanced_v2` | 9 | 4918 | 546.44 | -10000 | 11.1% | 7 | -10000.00 | 21639.33 |
| `template` | 9 | -531 | -59.00 | -2500 | 33.3% | 0 | -4436.67 | 6309.33 |
| `mybot_exploit_v2` | 9 | -7888 | -876.44 | -10000 | 22.2% | 6 | -10000.00 | 17370.67 |
| `mybot_v3_core` | 9 | -11526 | -1280.67 | -2790 | 44.4% | 3 | -10000.00 | 8465.33 |
| `mybot_balanced_exploit_v3` | 9 | -16497 | -1833.00 | -10000 | 22.2% | 5 | -10000.00 | 13911.33 |
| `mybot_value_v2` | 9 | -21540 | -2393.33 | -10000 | 33.3% | 6 | -10000.00 | 12820.00 |
| `mybot_range_light_v3` | 9 | -30319 | -3368.78 | -10000 | 11.1% | 7 | -10000.00 | 9893.67 |
| `logic_exploit` | 9 | -31066 | -3451.78 | -5300 | 22.2% | 3 | -10000.00 | 4502.00 |
| `shark` | 9 | -37623 | -4180.33 | -6900 | 22.2% | 4 | -10000.00 | 4975.67 |
| `mybot` | 9 | -46903 | -5211.44 | -10000 | 22.2% | 6 | -10000.00 | 4365.67 |

结论：`mybot_value_risk_v3` 是本轮最强 9 人桌版本，且 bust count 只有 1。它不是 anti-balanced 最强，但多人稳定性明显更好。

## 27 Bot 大乱斗

设置：已有 22 bot + 本轮 5 bot，9 人循环轮换，seeds `1841..1867`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_balanced_exploit_v3` | 9 | 113245 | 12582.78 | 11390 | 77.8% | 2 | -6024.33 | 32626.67 |
| 2 | `logic_balanced` | 9 | 65506 | 7278.44 | 1498 | 55.6% | 3 | -10000.00 | 27786.67 |
| 3 | `mybot_anti_balanced_v1` | 9 | 52397 | 5821.89 | -163 | 44.4% | 3 | -10000.00 | 24211.00 |
| 4 | `mybot_exploit_v2` | 9 | 50519 | 5613.22 | -1990 | 44.4% | 4 | -10000.00 | 25879.67 |
| 5 | `logic_texture` | 9 | 48640 | 5404.44 | 6134 | 66.7% | 1 | -4700.67 | 15659.00 |
| 6 | `mybot_risk_v2` | 9 | 48430 | 5381.11 | 1668 | 55.6% | 3 | -10000.00 | 24580.33 |
| 7 | `mybot_value_v2` | 9 | 32126 | 3569.56 | -10000 | 33.3% | 5 | -10000.00 | 30457.00 |
| 8 | `mybot_v3_core` | 9 | 29015 | 3223.89 | -10000 | 33.3% | 6 | -10000.00 | 29671.67 |
| 9 | `logic_exploit` | 9 | 25906 | 2878.44 | 5297 | 66.7% | 1 | -6900.00 | 11658.00 |
| 10 | `mybot` | 9 | 24009 | 2667.67 | -10000 | 33.3% | 5 | -10000.00 | 27033.00 |
| 11 | `logic_bluff` | 9 | 22881 | 2542.33 | -3242 | 33.3% | 4 | -10000.00 | 22295.33 |
| 12 | `logic_pot_odds` | 9 | 6703 | 744.78 | -10000 | 22.2% | 6 | -10000.00 | 22234.33 |

New bot bottom notes:

- `mybot_value_risk_v3`: battle avg -1489.89, median -8878, busts 3. Great mixed-table result did not transfer.
- `mybot_range_light_v3`: battle avg -4452.33, median -10000, busts 7. Range route remains weak and should be frozen or removed.

## 失败分析

- `mybot_range_light_v3` 降低了 range 权重，但仍然 bust 多；说明问题不只是 range pressure 太大，也可能是 range 模块让入池/退出边界太不稳定。
- `mybot_v3_core` 把太多模块叠在一起，battle 平均为正但 median 和 bust 很差，不适合当提交主线。
- `mybot_anti_balanced_v1` 在专项 seeds 表现最好，但基础 HU 新 seeds 又不稳；它捕捉到了一些 anti-balanced 逻辑，但仍被 turn/river 大 pot 惩罚。
- `mybot_value_risk_v3` 是本轮 mixed table 最稳定版本，说明 value + risk 在多人桌有效；但大乱斗里遇到极端 bot 时收益转差。
- `mybot_balanced_exploit_v3` 是本轮 battle 明显第一，同时 median 很高、worst-3 也最好，是下一轮最高优先级基础。

## 保留与淘汰

保留：

- `mybot_balanced_exploit_v3`：大乱斗最佳，median 高，positive rate 高。
- `mybot_value_risk_v3`：多人桌最佳，低 bust，适合作稳定分支。
- `mybot_anti_balanced_v1`：anti-balanced 专项最佳，但需要低方差版本。

淘汰/冻结：

- `mybot_range_light_v3`：range 路线继续高 bust。
- `mybot_v3_core`：综合但不够稳，暂不继续作为主线。

## 下一轮计划

- 基于 `mybot_balanced_exploit_v3` 创建 `mybot_v4_high_ev_guarded`：保留高 EV，但降低 bust。
- 基于 `mybot_anti_balanced_v1` 创建 `mybot_anti_balanced_v2`：加入 turn/river 大注 gate 和减少 dry-board trap 过度。
- 基于 `mybot_value_risk_v3` 创建 `mybot_stable_v4`：强化大乱斗环境下的 exploit 防守，保留 mixed-table 稳定性。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。
