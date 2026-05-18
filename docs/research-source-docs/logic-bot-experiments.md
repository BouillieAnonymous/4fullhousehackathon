# 不同赢牌逻辑 Bot 实验

测试日期：2026-05-17

## 实验目标

把德州扑克常见赢牌逻辑拆成多个独立 bot，观察每种逻辑在官方 Fullhouse 环境里的表现。实验目的不是证明某个 bot 一定赢钱，而是比较不同策略模块的优缺点，为最终综合 bot 提供调参依据。

## 创建的 bot

| Bot | 路径 | 核心逻辑 |
|---|---|---|
| LogicPotOdds | `docs/official-fullhouse-engine/bots/logic_pot_odds/bot.py` | equity + pot odds，后翻牌用 `eval7` 做轻量 Monte Carlo |
| LogicPosition | `docs/official-fullhouse-engine/bots/logic_position/bot.py` | 位置优先：前位紧、后位偷盲和 c-bet |
| LogicTexture | `docs/official-fullhouse-engine/bots/logic_texture/bot.py` | 根据 dry/wet/paired/connected board 调整下注 |
| LogicBluff | `docs/official-fullhouse-engine/bots/logic_bluff/bot.py` | fold equity、semi-bluff、dry board bluff |
| LogicValue | `docs/official-fullhouse-engine/bots/logic_value/bot.py` | value bet 和 protection，少 bluff |
| LogicRisk | `docs/official-fullhouse-engine/bots/logic_risk/bot.py` | 风险控制、控制底池、减少 stack-off |
| LogicRange | `docs/official-fullhouse-engine/bots/logic_range/bot.py` | 根据位置、下注尺度、street、历史 aggression 推断对手 range |
| LogicExploit | `docs/official-fullhouse-engine/bots/logic_exploit/bot.py` | 使用 `match_action_log` 粗略识别对手 aggression |
| LogicBalanced | `docs/official-fullhouse-engine/bots/logic_balanced/bot.py` | GTO-ish 混合：value/bluff/draw 半随机混合 |
| LogicTuning | `docs/official-fullhouse-engine/bots/logic_tuning/bot.py` | 静态 regret-tuned 阈值：根据历史亏损 spot 调整 margin/sizing |
| LogicRandom | `docs/official-fullhouse-engine/bots/logic_random/bot.py` | 完全随机但禁止 all-in 的合法动作和随机 raise 尺寸 |

## Validator 结果

全部通过官方 validator，0 errors：

```text
logic_pot_odds   PASS
logic_position   PASS
logic_texture    PASS
logic_bluff      PASS
logic_value      PASS
logic_risk       PASS
logic_range      PASS
logic_exploit    PASS
logic_balanced   PASS
logic_tuning     PASS
logic_random     PASS
```

## A-J 逻辑覆盖关系

| 分类 | 逻辑 | Bot |
|---|---|---|
| A | 赔率型逻辑 | LogicPotOdds |
| B | Range 型逻辑 | LogicRange |
| C | 位置型逻辑 | LogicPosition |
| D | 牌面结构型逻辑 | LogicTexture |
| E | Fold equity / bluff 型逻辑 | LogicBluff |
| F | Value / protection 型逻辑 | LogicValue |
| G | 风险控制型逻辑 | LogicRisk |
| H | 均衡/GTO 型逻辑 | LogicBalanced |
| I | Exploit 型逻辑 | LogicExploit |
| J | 迭代调参型逻辑 | LogicTuning |

原先八个 bot 覆盖 A、C、D、E、F、G、H、I。本轮补齐了 B 和 J。

## Heads-up 对 Shark

命令模式：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\match.py bots\<bot>\bot.py bots\shark\bot.py --hands 400 --seed <seed> --json
```

测试 seeds：801, 802, 803。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicPotOdds | `10000, 10000, 10000` | `10000.0` |
| LogicBalanced | `2476, 5196, -210` | `2487.3` |
| LogicRisk | `300, 450, -9500` | `-2916.7` |
| LogicTexture | `-8800, 750, -6950` | `-5000.0` |
| LogicValue | `-7800, 600, -9000` | `-5400.0` |
| LogicBluff | `-8900, 750, -9200` | `-5783.3` |
| LogicPosition | `-10000, 700, -8100` | `-5800.0` |
| LogicExploit | `-9200, 600, -9200` | `-5933.3` |

结论：

- 单挑环境里，纯 `pot odds + equity` 是最强单逻辑。
- `balanced` 也比较稳，因为它不会只走一条线。
- 纯 position、pure bluff、pure exploit 都容易被 shark 这种 tight/value bot 惩罚。

## Heads-up 对 Template

测试 seeds：805, 806, 807。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicPotOdds | `6850, 5300, 3850` | `5333.3` |
| LogicBalanced | `5000, 5750, 4450` | `5066.7` |
| LogicTexture | `3550, 3900, 3050` | `3500.0` |
| LogicPosition | `3350, 2750, 3000` | `3033.3` |
| LogicValue | `2550, 1800, 1750` | `2033.3` |
| LogicBluff | `1200, 600, 900` | `900.0` |
| LogicExploit | `750, 600, 750` | `700.0` |
| LogicRisk | `750, 450, 450` | `550.0` |

结论：

- template 较弱，所有逻辑 bot 都能赢。
- pot odds / balanced / texture 对 template 优势最大。
- risk-control 虽然稳定，但赢得慢。

## Heads-up 对当前综合 mybot

测试 seeds：805, 806, 807。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicValue | `612, 5254, 78` | `1981.3` |
| LogicTexture | `-10000, 10000, -1002` | `-334.0` |
| LogicBalanced | `-10000, 414, 5203` | `-1461.0` |
| LogicPosition | `-1580, -3910, -1630` | `-2373.3` |
| LogicRisk | `-2000, -3450, -1900` | `-2450.0` |
| LogicBluff | `-1546, -5634, -704` | `-2628.0` |
| LogicExploit | `-5786, -6108, 2995` | `-2966.3` |
| LogicPotOdds | `10000, -10000, -10000` | `-3333.3` |

结论：

- 综合 bot 对单逻辑 bot 通常更稳。
- LogicValue 在这个小样本里表现不错，说明 value/protection 逻辑值得融入主 bot。
- LogicPotOdds 方差很大：能碾压，也会被综合风险控制抓住。

## 逻辑 bot 互相 8 人桌

测试 seeds：901, 902, 903，400 hands。

```text
seed=901
  logic_exploit      +13533
  logic_texture      +12142
  logic_balanced     +12025
  logic_risk           -300
  logic_value         -7400
  logic_pot_odds     -10000
  logic_position     -10000
  logic_bluff        -10000

seed=902
  logic_exploit      +15504
  logic_bluff         +8482
  logic_balanced      +5347
  logic_risk          +2900
  logic_position      -2233
  logic_pot_odds     -10000
  logic_value        -10000
  logic_texture      -10000

seed=903
  logic_pot_odds     +40862
  logic_position     +11484
  logic_risk          -2346
  logic_balanced     -10000
  logic_exploit      -10000
  logic_texture      -10000
  logic_bluff        -10000
  logic_value        -10000
```

结论：

- 多人桌方差巨大，单一逻辑容易直接 bust。
- exploit 和 balanced 在多个 seed 中有不错表现，但并不稳定。
- pot odds 在某些局中爆发力极强，但多人桌里也可能被大底池打穿。

## 参考 bot 混合 9 人桌

参赛 bot：

- logic_pot_odds
- logic_balanced
- logic_risk
- logic_exploit
- shark
- template
- mathematician
- aggressor
- ref_bot_2

结果，400 hands seed 904：

```text
logic_pot_odds   +14140
logic_exploit    +10442
logic_risk        +5254
mathematician     -1100
shark             -2250
template          -3236
ref_bot_2         -3250
logic_balanced   -10000
aggressor        -10000
```

结论：

- 在这局参考混合桌里，pot odds、exploit、risk 都跑赢官方参考 bot。
- balanced 单局 bust，说明“混合策略”如果没有足够准确的 equity/range 支撑，也会在多人桌里被方差打穿。

## 随机 bot 轮换 9 人桌流水账

由于官方 `match.py` 限制一桌最多 9 个 bot，加入 `logic_random` 后不能把 10 个 bot 全部放到同一桌，所以随机 bot 对比都使用轮换缺席法。

更完整的流水记录，包括命令模式、阶段 1 逐 seed 输出、阶段 2/3 的原始 delta 向量，写在 `bot-algorithm-comparison.md`。本节保留实验结论和主表，方便快速回看。

### 阶段 2：允许随机 all-in

第一版 `logic_random` 随机 fold/call/check/raise/all-in，raise 金额也随机。

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

| Bot | 平均 chip delta | 出场数 |
|---|---:|---:|
| LogicBalanced | `5566.7` | 21 |
| mybot / RangeFinder | `5345.0` | 24 |
| LogicExploit | `5137.3` | 21 |
| LogicBluff | `4791.9` | 21 |
| LogicValue | `4111.2` | 21 |
| LogicTexture | `-996.9` | 21 |
| LogicRisk | `-2203.5` | 21 |
| LogicPotOdds | `-3992.9` | 21 |
| LogicPosition | `-7093.7` | 21 |
| LogicRandom | `-10000.0` | 24 |

结论：`logic_random` 允许 all-in 时 24 次全部 bust，说明随机 all-in 会迅速放大无策略错误。

### 阶段 3：禁止随机 all-in

当前 `logic_random` 是 no-all-in 版本：随机 fold/check/call/raise，但不选择显式 all-in，也不选择会导致全下的 call/raise。

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

- 固定参赛：`mybot`、`logic_random`
- 轮换参赛：八个原逻辑 bot 每次少一个
- 每桌：400 hands
- seeds：1101, 1102, 1103

汇总结果：

| Bot | 平均 chip delta | 出场数 |
|---|---:|---:|
| LogicBalanced | `6702.6` | 21 |
| LogicPosition | `5099.1` | 21 |
| mybot / RangeFinder | `4349.8` | 24 |
| LogicBluff | `4129.3` | 21 |
| LogicTexture | `707.0` | 21 |
| LogicValue | `-186.9` | 21 |
| LogicExploit | `-2268.5` | 21 |
| LogicRisk | `-3102.0` | 21 |
| LogicPotOdds | `-4623.3` | 21 |
| LogicRandom | `-10000.0` | 24 |

结论：

- `logic_random` 禁止 all-in 后仍然在 24 次出场里全部 bust，说明完全随机动作是非常差的 No-Limit 策略基线。
- `mybot` 在加入 no-all-in 随机玩家后仍然平均为正，说明稳健综合策略能从乱打玩家身上获利。
- `logic_balanced` 仍然表现最好，说明主 bot 下一版需要吸收更多主动性和混合频率。
- `logic_position` 本轮排名明显上升，但多人轮换桌方差很高，应把它看成重要调参项，而不是独立主策略。

## 总体结论

按实测结果，赢牌逻辑的优先级可以这样排序：

1. `equity + pot odds` 是最强基础模块，必须保留。
2. `range pressure` 是下一版必须补强的模块，因为真实对手不是随机两张牌。
3. `value/protection` 是综合 bot 的稳定收益来源，尤其对弱 bot。
4. `risk control` 在多人桌中很重要，能减少被 aggressor 一手打穿。
5. `regret tuning` 适合把长期亏损 spot 固化成阈值调整。
6. `opponent exploit` 有潜力，但需要更多历史统计，否则容易误判。
7. `position` 单独不够强，但作为 preflop/open/c-bet 调整项很有价值。
8. `board texture` 单独方差高，但对 turn/river 风控非常重要。
9. `bluff/fold equity` 必须谨慎使用，不能做成主策略。
10. `balanced/GTO-ish` 需要和真实 equity/range 结合，否则只是“看起来混合”。
11. `random` 只适合作为反例基线，不适合作为比赛策略；禁止 all-in 也不能解决它的根本问题。

## 对主 bot 的建议

当前最值得合并进主 bot 的改动：

- 从 `logic_pot_odds` 取更直接的 equity/pot-odds call/fold 框架。
- 从 `logic_range` 取 range pressure，用对手位置、下注尺度和 street 调整 margin。
- 从 `logic_value` 取 top pair/two pair/trips 的 value/protection sizing。
- 从 `logic_risk` 取 preflop stack-off 限制和 underpair 风控。
- 从 `logic_tuning` 取静态 regret-tuned 阈值，用来修掉反复亏损 spot。
- 从 `logic_exploit` 取 `match_action_log` 的 aggression profiling，但只作为轻微调参，不作为主判断。
- 从 `logic_texture` 取 wet/paired/connected board 的降权逻辑。

不建议直接合并：

- `logic_bluff` 的高频 bluff。
- `logic_position` 的过度后位偷盲。
- `logic_balanced` 中没有 equity 支撑的混合 bluff。
- `logic_random` 的随机 call 和随机大注；前一个 all-in 版本更差，结果已经写在上面的流水账里。

## 补齐 A-J 后新增 bot 测试

新增 bot：

- `logic_range`：B 类 Range 型逻辑。
- `logic_tuning`：J 类迭代调参型逻辑。

Validator：

```text
logic_range    PASS
logic_tuning   PASS
```

Heads-up match，400 hands，seeds 1301、1302、1303：

| Bot | Opponent | Chip deltas | 平均 |
|---|---|---:|---:|
| LogicRange | Template | `300, 750, 150` | `400.0` |
| LogicRange | Shark | `9900, 150, -500` | `3183.3` |
| LogicRange | mybot | `-1940, -2760, -2730` | `-2476.7` |
| LogicTuning | Template | `600, 1150, 600` | `783.3` |
| LogicTuning | Shark | `10000, -50, -690` | `3086.7` |
| LogicTuning | mybot | `-2004, -1666, -4929` | `-2866.3` |

结论：

- 两个新 bot 都能稳定通过 validator 和 match。
- 对 template 小赢，对 shark 三 seed 平均为正。
- 对 mybot 落后，说明它们更适合作为主 bot 的模块，而不是直接替换综合策略。
