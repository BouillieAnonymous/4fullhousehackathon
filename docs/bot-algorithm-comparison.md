# 九个逻辑算法与综合 bot 对比

测试日期：2026-05-17

本文对比九个单一赢牌逻辑 bot，以及前面生成的综合算法 `mybot`。`mybot` 的 bot 名为 `RangeFinder`，路径为 `docs/official-fullhouse-engine/bots/mybot/bot.py`。

## 对比对象

| Bot | 核心逻辑 | 最适合承担的角色 |
|---|---|---|
| `mybot` / RangeFinder | 综合 preflop 分组、equity、pot odds、position、board texture、risk control | 当前主 bot 基底 |
| `logic_pot_odds` | equity + pot odds，重点判断跟注是否划算 | 后翻牌 call/fold 核心 |
| `logic_position` | 位置优先，后位放宽，前位收紧 | preflop/open/c-bet 调参 |
| `logic_texture` | 根据 dry/wet/paired/connected board 调整下注 | 公共牌风险识别 |
| `logic_bluff` | fold equity、semi-bluff、dry board bluff | 有限制的诈唬模块 |
| `logic_value` | value bet 和 protection，少 bluff | 强牌价值下注模块 |
| `logic_risk` | 控池、减少 marginal stack-off | 多人桌生存和风控模块 |
| `logic_exploit` | 用 `match_action_log` 粗略识别对手 aggression | 对手画像模块雏形 |
| `logic_balanced` | GTO-ish 混合 value/bluff/draw | 混合频率和主动性参考 |
| `logic_random` | 完全随机但禁止 all-in 的合法动作和随机 raise 尺寸 | 反例基线，用来衡量无策略噪声 |

## 阶段 1：无随机 bot 的直接同桌测试

我把八个逻辑 bot 和 `mybot` 放在同一张 9 人桌，跑 400 hands，seeds 为 1001 到 1005。这个测试的意义是观察它们互相博弈时谁能更好地利用对手弱点。注意，这不是最终比赛强度的唯一标准，因为这张桌全是实验 bot，生态和官方参考 bot 不一样。

| 排名 | Bot | 5 个 seed 平均 chip delta |
|---:|---|---:|
| 1 | `logic_balanced` | `16109.4` |
| 2 | `logic_bluff` | `9294.8` |
| 3 | `logic_texture` | `3936.6` |
| 4 | `logic_risk` | `900.2` |
| 5 | `logic_value` | `-3507.4` |
| 6 | `logic_position` | `-4109.2` |
| 7 | `logic_exploit` | `-4971.0` |
| 8 | `mybot` / RangeFinder | `-7653.4` |
| 9 | `logic_pot_odds` | `-10000.0` |

直接同桌结果显示，`logic_balanced` 和 `logic_bluff` 在实验 bot 池里非常吃香。原因大概率是这个池里有很多过度保守、容易被 fold equity 压迫的策略。`mybot` 表现靠后，说明它目前更偏稳健和官方参考环境，没有很好利用这类高方差实验桌。`logic_pot_odds` 在这里最差，但这不代表 pot odds 逻辑没用，而是它作为单独 bot 在多人桌里容易被激进下注和大底池波动打穿。

## 阶段 2：允许随机 all-in 的轮换测试

第一版 `logic_random` 是完全随机合法动作基线。它会随机选择 fold、call、check、raise、all-in；如果随机到 raise，金额也随机。因此它既可能主动 all-in，也可能随机 raise 到全部筹码。

新增 `logic_random` 后，总共有 10 个待比较 bot，但官方 `sandbox/match.py` 限制一桌最多 9 个 bot。因此本轮使用“轮换缺席法”：

1. 固定放入 `mybot` 和 `logic_random`。
2. 八个原逻辑 bot 每次轮流少一个。
3. 每张 9 人桌跑 400 hands。
4. 每个缺席组合使用 seeds 1101、1102、1103。
5. 汇总每个 bot 出场时的平均 chip delta。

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

阶段 2 的信号：

1. `logic_random` 24 次出场全部归零，说明完全随机动作在 No-Limit 环境里极弱。
2. 随机 all-in 会把单次错误的代价放大到整个 stack。
3. `mybot` 在这一阶段升到第二，说明它能从乱打/送栈型玩家身上获利。

## 阶段 3：禁止随机 all-in 的轮换测试

第二版 `logic_random` 仍然随机 fold、check、call、raise，但不选择显式 `all_in`，也不选择会把自己推成 all-in 的 call/raise。这个阶段是为了区分两件事：随机策略本身是否很差，以及随机 all-in 是否只是额外放大风险。

新增 `logic_random` 后，总共有 10 个待比较 bot，但官方 `sandbox/match.py` 限制一桌最多 9 个 bot。因此本轮使用“轮换缺席法”：

1. 固定放入 `mybot` 和 `logic_random`。
2. 八个原逻辑 bot 每次轮流少一个。
3. 每张 9 人桌跑 400 hands。
4. 每个缺席组合使用 seeds 1101、1102、1103。
5. 汇总每个 bot 出场时的平均 chip delta。

`mybot` 和 `logic_random` 各出场 24 次；每个原逻辑 bot 各出场 21 次。

| 排名 | Bot | 平均 chip delta | 出场数 |
|---:|---|---:|---:|
| 1 | `logic_balanced` | `6702.6` | 21 |
| 2 | `logic_position` | `5099.1` | 21 |
| 3 | `mybot` / RangeFinder | `4349.8` | 24 |
| 4 | `logic_bluff` | `4129.3` | 21 |
| 5 | `logic_texture` | `707.0` | 21 |
| 6 | `logic_value` | `-186.9` | 21 |
| 7 | `logic_exploit` | `-2268.5` | 21 |
| 8 | `logic_risk` | `-3102.0` | 21 |
| 9 | `logic_pot_odds` | `-4623.3` | 21 |
| 10 | `logic_random` | `-10000.0` | 24 |

阶段 3 的信号：

1. `logic_random` 禁止 all-in 后仍然 24 次全部打到 `-10000`，说明随机策略的问题不只是 all-in，而是不估计 EV、equity、pot odds、range 和下注压力。
2. `mybot` 在这组 no-all-in 随机桌中平均仍为正，说明综合稳健框架能从无策略玩家身上获利，但单局方差仍然很大。
3. `logic_balanced` 仍然第一，说明混合 value/bluff/draw 的主动性很有价值；`logic_position` 在本轮样本中大幅上升，但这种轮换多人桌方差很高，不能只凭这一轮把 position 逻辑升为主策略。

## 参考环境表现

已有实验文档 `docs/logic-bot-experiments.md` 里记录了三类参考测试：

| 环境 | 表现最好 | 关键结论 |
|---|---|---|
| heads-up vs `shark` | `logic_pot_odds`，平均 `10000.0` | 单挑强参考 bot 时，equity + pot odds 是最硬的基础逻辑 |
| heads-up vs `template` | `logic_pot_odds`、`logic_balanced`、`logic_texture` | 对弱 bot，主动下注和合理权益判断都能稳定扩大优势 |
| heads-up vs `mybot` | `logic_value` 小样本领先 | `value/protection` 对综合 bot 有威胁，值得并入主 bot |
| 参考 bot 混合 9 人桌 | `logic_pot_odds`、`logic_exploit`、`logic_risk` | 面对官方参考混合池，纯激进不一定稳，pot odds、风控和对手适应更重要 |

## 单项逻辑评价

`mybot` / RangeFinder：
当前最适合作为提交版本的基础架构。它已经把 preflop、equity、pot odds、位置、牌面结构和风控放在同一个决策框架里。弱点是攻击性不足，在一桌实验 bot 里没有充分利用对手过度弃牌和过度控池的问题。

`logic_pot_odds`：
数学基础最扎实。它在 heads-up vs `shark` 和参考混合桌里表现很好，说明 equity 和 pot odds 是主 bot 必须保留的底层判断。但它作为独立策略太单线条，多人桌里如果没有风控、位置和对手范围修正，会出现高方差 bust。

`logic_balanced`：
直接同桌测试第一。它的优势是不会一直按同一种模式行动，能混合 value、draw 和 bluff。问题是它的“平衡”还不是完整 GTO，只是轻量混合频率，如果缺少 equity/range 支撑，在官方参考混合桌里也会 bust。

`logic_bluff`：
在实验 bot 池里很强，因为它能惩罚过度弃牌和被动策略。缺点也很明显：面对 `shark` 这种偏 tight/value 的策略会被抓。它应该被当作低频、带 blocker 或 draw 条件的模块，而不是主策略。

`logic_texture`：
直接同桌第三，对 template 也不错。它说明 board texture 很重要，尤其是 dry board 小额 c-bet、wet board 减少空气诈唬、paired board 控制下注尺度。它不应该单独决定行动，但应该影响下注大小和 bluff 频率。

`logic_risk`：
收益上限低，但多人桌表现相对耐活。它适合给主 bot 加上 stack-off 限制、turn/river 大注防守阈值、弱成牌控池逻辑。比赛里稳定不报错、不轻易送栈很重要。

`logic_value`：
对 `mybot` 的 heads-up 小样本里表现最好，说明 value/protection 模块有实际价值。它的问题是过于诚实，独立运行时容易被会弃牌或会反击的策略压制。应该把它并入强牌下注和湿牌面保护下注。

`logic_position`：
单独强度一般，但位置逻辑仍然必要。它更像一个权重项：BTN/CO 放宽 open，SB/BB 谨慎，前位收紧，后位提高 c-bet 和 steal 频率。

`logic_exploit`：
潜力大，但当前实现太粗。`match_action_log` 可以帮助识别对手是否激进、是否经常 fold、是否喜欢大注，但样本很小时容易误判。下一版应该让 exploit 只做轻微参数修正，不要一票否决 equity 和 pot odds。

`logic_random`：
完全随机 no-all-in 合法动作基线。它随机 fold、call、check、raise，raise 金额也随机，但不会选择显式 all-in，也不会选择会把自己推成 all-in 的 call/raise。它不是为了赢，而是为了提供“没有策略时会怎样”的下界。实际测试里它 24 次轮换桌全部输光，说明 No-Limit 德州扑克里动作合法不等于策略合理；即使去掉 all-in，随机 call 和随机大注仍然会迅速产生负 EV。

## 总体排序

如果只看旧的直接 9 人实验桌，排序是：

1. `logic_balanced`
2. `logic_bluff`
3. `logic_texture`
4. `logic_risk`
5. `logic_value`
6. `logic_position`
7. `logic_exploit`
8. `mybot`
9. `logic_pot_odds`

如果看加入 no-all-in `logic_random` 后的轮换 9 人桌，排序是：

1. `logic_balanced`
2. `logic_position`
3. `mybot`
4. `logic_bluff`
5. `logic_texture`
6. `logic_value`
7. `logic_exploit`
8. `logic_risk`
9. `logic_pot_odds`
10. `logic_random`

如果按“适合进入最终提交 bot 的价值”排序，我会改成：

1. `mybot` 作为主架构
2. `logic_pot_odds` 的 equity/pot-odds 决策
3. `logic_value` 的 value/protection sizing
4. `logic_texture` 的 board texture 修正
5. `logic_risk` 的 stack-off 和大注风控
6. `logic_balanced` 的混合频率
7. `logic_bluff` 的低频 fold-equity 进攻
8. `logic_position` 的位置权重
9. `logic_exploit` 的轻量对手画像
10. `logic_random` 只作为测试基线，不并入主策略

## 对下一版主 bot 的建议

不建议直接把 `mybot` 换成直接同桌测试第一的 `logic_balanced`。更好的路线是保留 `mybot` 的综合架构，然后吸收其他 bot 的强模块：

1. 用 `logic_pot_odds` 强化所有面对下注时的 call/fold 阈值。
2. 用 `logic_value` 改进 top pair+、two pair+、trips+ 的 value bet 和 protection sizing。
3. 用 `logic_texture` 降低 wet/monotone/connected board 上的空气 bluff。
4. 用 `logic_risk` 限制 turn/river marginal hand 面对大注时的 stack-off。
5. 从 `logic_balanced` 和 `logic_bluff` 引入少量有条件进攻，尤其是 dry board、后位、强 draw、有 blocker 的 spot。
6. 让 `logic_exploit` 只做小幅度调参，例如对明显 overfold 的对手增加小注 bluff，对明显 aggressive 的对手降低 marginal call。

一句话结论：`mybot` 是最适合继续开发的底盘；`logic_balanced` 和 `logic_bluff` 暴露了当前主 bot 攻击性不足；`logic_pot_odds`、`logic_value`、`logic_texture`、`logic_risk` 是下一版最应该合并进去的核心模块；`logic_random` 证明了无策略随机动作在这个比赛环境里几乎没有生存能力，即使禁止 all-in 也一样。
