# 随机 bot 允许 all-in 的历史基线

历史快照：2026-05-17，`logic_random` 第一版。

第一版 `logic_random` 会在以下动作中完全随机：

```text
fold
call
check
raise, amount=random legal total
all_in
```

其中 `all_in` 是显式随机动作，`raise` 也可能随机到全部筹码。

## Validator

```text
logic_random PASS
errors: 0
warnings: 0
```

## 轮换 9 人桌结果

由于官方 `match.py` 限制一桌最多 9 个 bot，加入 `logic_random` 后不能把 10 个 bot 全部放到同一桌。本轮使用轮换缺席法：

- 固定参赛：`mybot`、`logic_random`
- 轮换参赛：八个原逻辑 bot 每次少一个
- 每桌：400 hands
- seeds：1101, 1102, 1103

| 排名 | Bot | 平均 chip delta | 出场数 |
|---:|---|---:|---:|
| 1 | `logic_balanced` | `5566.7` | 21 |
| 2 | `mybot` / RangeFinder | `5345.0` | 24 |
| 3 | `logic_exploit` | `5137.3` | 21 |
| 4 | `logic_bluff` | `4791.9` | 21 |
| 5 | `logic_value` | `4111.2` | 21 |
| 6 | `logic_texture` | `-996.9` | 21 |
| 7 | `logic_risk` | `-2203.5` | 21 |
| 8 | `logic_pot_odds` | `-3992.9` | 21 |
| 9 | `logic_position` | `-7093.7` | 21 |
| 10 | `logic_random` | `-10000.0` | 24 |

## 历史结论

`logic_random` 24 次出场全部归零，说明完全随机动作在 No-Limit 环境里极弱。最明显的问题是随机 all-in 会把单次错误的代价放大到整个 stack。

这个历史版本后来被替换为 no-all-in 随机基线：仍随机选择动作，但不选择显式 all-in，也不选择会让自己全下的 call/raise。
