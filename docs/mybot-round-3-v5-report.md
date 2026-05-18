# MyBot Research Round 3: v5 Candidate Selection

日期：2026-05-18

## 本轮假设

Round 2 的 `mybot_stable_v4` 是综合最强版本，但还需要确认三件事：

- 稍微恢复 strong draw 主动性能否提升 EV 而不显著增加 bust。
- 进一步压低 bluff/marginal call 能否改善 worst-3。
- 轻量 anti-balanced 调整能否在不牺牲综合性的前提下改善 vs `logic_balanced`。

## 本轮创建的 bot

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v5_candidate` | `mybot_stable_v4` | `RangeFinderV5Candidate` | 增加极低频 strong draw semi-bluff/call，只在少人、后位、低 pressure 下触发。 |
| `mybot_v5_low_variance` | `mybot_stable_v4` | `RangeFinderV5LowVariance` | 收紧 playable preflop、weak steal、draw call、bluff 频率，目标是降低方差。 |
| `mybot_v5_anti_balanced` | `mybot_stable_v4` | `RangeFinderV5AntiBalanced` | 加 flop dry-board 小注防守、少量 dry-board trap、river discipline。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v5_candidate` | yes | none | 0.001s |
| `mybot_v5_low_variance` | yes | none | 0.001s |
| `mybot_v5_anti_balanced` | yes | none | 0.001s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `2001..2010`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v5_candidate` | 10 | 23130 | 2313.00 | 642 | 70.0% | 0 | -3053.33 | 8569.33 | none |
| `mybot_v5_low_variance` | 10 | -2588 | -258.80 | -738 | 30.0% | 0 | -3412.67 | 3998.00 | none |
| `mybot_v5_anti_balanced` | 10 | 18057 | 1805.70 | -274.5 | 50.0% | 0 | -2491.33 | 8199.33 | none |

Raw deltas:

- `mybot_v5_candidate`: `[-3014, 484, 554, -2304, -3842, 5708, 10000, 10000, 730, 4814]`
- `mybot_v5_low_variance`: `[-2795, -554, 502, -922, -3877, 1492, -3377, 10000, -73, -2984]`
- `mybot_v5_anti_balanced`: `[-2326, -1080, 397, -2334, -2814, 2562, 10000, 10000, -946, 4598]`

结论：`mybot_v5_candidate` 是本轮最强 anti-balanced 专项，且 0 bust。`mybot_v5_anti_balanced` worst-3 最好，但 positive rate 只有 50%。`low_variance` 防守过紧，专项收益不足。

## 基础 Heads-Up

设置：每个新 bot 对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `2011..2013`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v5_candidate` | 12 | 18995 | 1582.92 | 1545 | 83.3% | 0 | -69.33 | 3083.33 |
| `mybot_v5_low_variance` | 12 | 14751 | 1229.25 | 1485 | 75.0% | 0 | -1317.33 | 3016.67 |
| `mybot_v5_anti_balanced` | 12 | 20159 | 1679.92 | 1665 | 100.0% | 0 | 380.00 | 3083.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v5_candidate` | 1456.67 | 3083.33 | 1861.00 | -69.33 |
| `mybot_v5_low_variance` | 1256.67 | 3016.67 | 1961.00 | -1317.33 |
| `mybot_v5_anti_balanced` | 1216.67 | 3083.33 | 2027.67 | 392.00 |

结论：`mybot_v5_anti_balanced` 在基础 HU 里最好，所有 12 场正收益且 vs `logic_balanced` 转正；但要看多人环境是否牺牲过大。

## 9 人混合桌

设置：15 个 bot 循环缺席，9 人桌，seeds `2021..2035`，每场 `400` hands。

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `logic_balanced` | 9 | 78857 | 8761.89 | 7024 | 88.9% | 0 | 1576.67 | 18046.00 |
| 2 | `mybot_v5_low_variance` | 9 | 58363 | 6484.78 | 7369 | 77.8% | 1 | -4350.67 | 16208.00 |
| 3 | `mybot_v5_anti_balanced` | 9 | 49222 | 5469.11 | 4646 | 77.8% | 1 | -4411.33 | 16153.00 |
| 4 | `mybot` | 9 | 24983 | 2775.89 | -10000 | 33.3% | 5 | -10000.00 | 25173.00 |
| 5 | `mybot_value_risk_v3` | 9 | 15560 | 1728.89 | -2108 | 44.4% | 4 | -10000.00 | 18111.00 |
| 6 | `mybot_stable_v4` | 9 | 7798 | 866.44 | -3891 | 44.4% | 3 | -10000.00 | 16654.67 |
| 7 | `mybot_risk_v2` | 9 | 4490 | 498.89 | -5788 | 44.4% | 3 | -10000.00 | 14431.33 |
| 8 | `mybot_v5_candidate` | 9 | 2266 | 251.78 | 2397 | 55.6% | 4 | -10000.00 | 11459.33 |

结论：mixed table 最稳定的是 `mybot_v5_low_variance`，其次是 `mybot_v5_anti_balanced`。`v5_candidate` 的 anti-balanced 强，但 mixed table bust 仍偏多。

## 33 Bot 大乱斗

设置：已有 30 bot + Round 3 三个新 bot，9 人循环轮换，seeds `2041..2073`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_value_v2` | 9 | 128284 | 14253.78 | 14550 | 55.6% | 4 | -10000.00 | 43386.67 |
| 2 | `mybot_v5_candidate` | 9 | 76195 | 8466.11 | 3956 | 55.6% | 2 | -7631.00 | 24651.33 |
| 3 | `mybot_v5_anti_balanced` | 9 | 74650 | 8294.44 | -4470 | 44.4% | 4 | -10000.00 | 34014.67 |
| 4 | `mybot_exploit_v2` | 9 | 66010 | 7334.44 | -10000 | 44.4% | 5 | -10000.00 | 33181.33 |
| 5 | `mybot_v5_low_variance` | 9 | 61442 | 6826.89 | 3936 | 55.6% | 3 | -10000.00 | 24804.00 |
| 6 | `mybot_balanced_exploit_v3` | 9 | 61030 | 6781.11 | 3208 | 55.6% | 3 | -10000.00 | 27897.33 |
| 7 | `logic_exploit` | 9 | 47265 | 5251.67 | 346 | 55.6% | 4 | -10000.00 | 27563.33 |
| 8 | `mybot_anti_balanced_v1` | 9 | 41250 | 4583.33 | 5082 | 55.6% | 4 | -10000.00 | 22768.67 |
| 9 | `mybot_value_risk_v3` | 9 | 33845 | 3760.56 | 3046 | 77.8% | 2 | -6257.33 | 14446.67 |
| 10 | `logic_tuning` | 9 | 31992 | 3554.67 | 1134 | 55.6% | 2 | -9885.33 | 20905.33 |
| 11 | `mybot_stable_v4` | 9 | 28218 | 3135.33 | 2339 | 55.6% | 3 | -10000.00 | 18982.00 |
| 12 | `mybot_risk_v2` | 9 | 24029 | 2669.89 | -3920 | 33.3% | 4 | -10000.00 | 23947.00 |

Round 3 new bot notes:

- `mybot_v5_candidate`: battle rank 2 among all, avg `8466.11`, median `3956`, busts `2`, worst-3 `-7631.00`.
- `mybot_v5_low_variance`: mixed rank 2, battle rank 5, avg `6826.89`, median `3936`, busts `3`.
- `mybot_v5_anti_balanced`: basic HU best and battle rank 3, but battle median `-4470` and busts `4`, so it is a specialized branch rather than best submission candidate.

## 失败分析

- `mybot_v5_candidate` improves anti-balanced and battle, but mixed table still has 4 busts. The strong-draw add-back helps in HU and broad pools but can still over-enter multiway pots.
- `mybot_v5_low_variance` is not the highest battle EV, but it dominates mixed-table stability and has strong basic-HU safety. It may be the best conservative tournament submission candidate.
- `mybot_v5_anti_balanced` solves the narrow basic HU `logic_balanced` issue, but the added dry-board defense and trap pattern increase battle volatility.
- `mybot_value_v2` topped this particular battle run, but its historical results include many busts and poor median in previous rounds. Do not overfit to this one battle sample.

## 保留与淘汰

保留:

- `mybot_v5_candidate`: best overall high-EV candidate from new versions.
- `mybot_v5_low_variance`: most stable mixed-table candidate.
- `mybot_v5_anti_balanced`: best basic-HU anti-balanced branch.

淘汰/冻结:

- `mybot_anti_balanced_v2`: failed in Round 2 and should stay frozen.
- `mybot_range_light_v3`: range branch remains frozen.
- `mybot_v4_high_ev_guarded`: guarded version did not beat `stable_v4` or v5.

## 下一步建议

不要继续大范围搜索。建议下一步创建 `mybot_v_final` 时，以 `mybot_v5_candidate` 为主线，但从 `mybot_v5_low_variance` 借用更保守的 multiway/draw gate，再从 `mybot_v5_anti_balanced` 借用 river discipline，而不是完整合并 anti-balanced trap。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。
