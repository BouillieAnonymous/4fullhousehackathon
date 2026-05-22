# 所有 bot 的数学逻辑说明

测试与阅读日期：2026-05-17

本文解释 `docs/official-fullhouse-engine/bots/` 目录下所有 bot 的数学逻辑。这里的“数学逻辑”不是说每个 bot 都实现了完整 GTO 或完整 CFR，而是说明每个 bot 在 `decide(game_state)` 里用什么变量近似德州扑克决策。

限制口径说明：官方硬限制是 2 秒行动、无网络、运行时只读、不能外部服务、不能读取隐藏信息和资源受限。完整 GTO/CFR solver 不是官方按名称禁止；官方允许合规只读 `data/` 携带 blueprint、权重或 equity table。本项目当前阶段没有采用运行时完整 solver，是为了保证速度、稳定性和可验证性。

## 共同接口

所有 bot 都只需要实现：

```python
def decide(game_state: dict) -> dict:
    ...
```

返回动作是：

```python
{"action": "fold"}
{"action": "check"}
{"action": "call"}
{"action": "raise", "amount": total_bet}
{"action": "all_in"}
```

最常用的公共字段：

| 字段 | 数学含义 |
|---|---|
| `your_cards` | hero 的两张手牌，用来估计起手牌强度或 equity |
| `community_cards` | 公共牌，用来评估 made hand、draw、board texture |
| `pot` | 当前底池，影响 pot odds 和下注尺度 |
| `amount_owed` | 跟注成本，也就是 call amount |
| `current_bet` | 当前街最高下注 |
| `min_raise_to` | 最小合法 raise 到多少 |
| `your_stack` | 剩余筹码，决定 risk of ruin 和 all-in 风险 |
| `seat_to_act` | 位置近似值，用来判断早位/后位 |
| `players` | 公开玩家状态，用来估计活跃对手数量 |
| `action_log` | 本手牌行动历史，用来估计压力和下注轮次 |
| `match_action_log` | 跨手牌公开行动日志，用来做粗略 opponent profiling |

## 通用数学概念

### EV

下注、跟注、弃牌都可以用期望值解释：

```text
EV(call) ≈ equity * final_pot - call_amount
```

如果只看最基本跟注判断，常用条件是：

```text
equity > call_amount / (pot + call_amount)
```

右边就是 required equity，也就是底池赔率要求的最低胜率。

### Pot Odds

如果 `pot = 300`，`amount_owed = 100`：

```text
required_equity = 100 / (300 + 100) = 25%
```

只要 hero 的真实胜率明显高于 25%，跟注长期通常可以接受。`logic_pot_odds`、`mybot`、`mathematician`、`ref_bot_2` 都在不同复杂度上使用了这个思想。

### Equity

equity 是 hero 到摊牌时赢下底池的概率。项目里有两类实现：

1. 精确牌力或粗略 made hand 等级：用 `eval7.evaluate` 和 `eval7.handtype`。
2. Monte Carlo equity：随机补全对手手牌和公共牌，多次模拟摊牌，统计 win/tie/loss。

简化形式：

```text
equity = (win_count + split_pot_share) / samples
```

### Position

代码里位置通常近似为：

```text
position = seat_to_act / (num_players - 1)
```

越接近 1 代表越后位。后位可以更宽 open、更容易 c-bet、更容易偷盲；早位要收紧范围，因为后面还有更多玩家未行动。

### Board Texture

牌面越湿，听牌越多：

| Texture | 数学意义 | 策略影响 |
|---|---|---|
| dry board | 同花和顺子听牌少 | 可以小注 c-bet 或低频 bluff |
| wet board | 两同花、三同花、连张多 | bluff 降频，value/protection 加大 |
| paired board | 公共牌成对 | 对手击中强牌概率变化，two pair 价值要谨慎 |
| connected board | 顺子组合多 | 顶对和两对更容易被反超 |
| monotone board | 三张同花 | 无 blocker 的诈唬风险高 |

### Fold Equity

诈唬是否盈利取决于对手弃牌率：

```text
minimum_fold_rate = bet_amount / (pot + bet_amount)
```

如果下注 100 到 200 底池：

```text
minimum_fold_rate = 100 / 300 = 33.3%
```

只要对手弃牌率超过约 1/3，纯 bluff 就可能盈利。`logic_bluff` 和 `logic_balanced` 主要体现这个概念。

## 我们生成的综合 bot

### `mybot` / RangeFinder

路径：`docs/official-fullhouse-engine/bots/mybot/bot.py`

核心数学逻辑：

| 模块 | 逻辑 |
|---|---|
| Preflop score | 对 pocket pair、高张、同花、连张、A-high 加权打分 |
| Position | 后位放宽 open/call，前位收紧 |
| Pressure | 根据 `amount_owed / pot`、preflop raise 次数判断对手强度 |
| Equity | 翻后用 `eval7` Monte Carlo 估计多人 equity |
| Pot odds | `required = amount_owed / (pot + amount_owed)` |
| Risk tax | 多人、湿牌面、river 增加额外 equity 要求 |
| Board texture | wetness、paired board、straight risk 调整下注和防守 |
| Draw | 同花听牌、顺子听牌提高 semi-bluff 和 call 意愿 |
| Bluff | 只在后位、低对手数、dry board、有基本 equity 时低频下注 |

`mybot` 的核心公式可以理解为：

```text
call if estimated_equity >= required_equity + risk_margin
```

其中：

```text
risk_margin = 多人惩罚 + 牌面湿度惩罚 + river 惩罚
```

它不是单纯看“我有没有对子”，而是把 equity、pot odds、位置、对手数量、牌面结构放在一起。优点是稳定，缺点是当前攻击性偏低，对容易弃牌的实验 bot 利用不足。

## A-J 逻辑实验 bot 与随机基线

### A-J 覆盖关系

| 分类 | 逻辑 | Bot |
|---|---|---|
| A | 赔率型逻辑 | `logic_pot_odds` |
| B | Range 型逻辑 | `logic_range` |
| C | 位置型逻辑 | `logic_position` |
| D | 牌面结构型逻辑 | `logic_texture` |
| E | Fold equity / bluff 型逻辑 | `logic_bluff` |
| F | Value / protection 型逻辑 | `logic_value` |
| G | 风险控制型逻辑 | `logic_risk` |
| H | 均衡/GTO 型逻辑 | `logic_balanced` |
| I | Exploit 型逻辑 | `logic_exploit` |
| J | 迭代调参型逻辑 | `logic_tuning` |

`logic_random` 不是 A-J 策略之一，只是无策略反例基线。

### `logic_pot_odds`

路径：`docs/official-fullhouse-engine/bots/logic_pot_odds/bot.py`

核心是 equity 和 pot odds。

Preflop 用起手牌分数近似 equity：

```text
approx_equity = clamp(score / 105, 0.18, 0.88)
```

面对下注：

```text
required = amount_owed / (pot + amount_owed)
call if equity >= required + margin
```

翻后用 Monte Carlo：

1. 从未知牌堆中抽对手手牌。
2. 补全公共牌到 5 张。
3. 用 `eval7.evaluate` 比较 hero 和对手。
4. 统计胜率和 split pot。

数学优势：这是最接近标准 poker equity 决策的 bot。

数学弱点：对手范围被近似为随机手牌，没有根据下注行动收紧 range；多人桌里如果没有风控，会在大底池中波动很大。

### `logic_position`

路径：`docs/official-fullhouse-engine/bots/logic_position/bot.py`

核心是位置带来的信息优势。

位置近似：

```text
p = seat_to_act / (num_players - 1)
```

Preflop open 门槛：

```text
open_threshold = 62 - int(p * 18)
call_threshold = 58 - int(p * 12)
```

后位 `p` 越大，门槛越低，可以玩更多边缘牌。翻后如果后位且牌面 dry，增加小额 c-bet。

数学优势：把信息不完全博弈中的位置优势变成可计算阈值。

数学弱点：位置只是修正项，不足以单独决定一手牌的 EV。

### `logic_texture`

路径：`docs/official-fullhouse-engine/bots/logic_texture/bot.py`

核心是 board texture。

wetness 大致计算：

```text
三同花或更多: +2
两同花: +1
有连张风险: +1
公共牌成对: -1
wetness clamp to 0..3
```

下注尺度：

```text
强牌下注 ≈ pot * (0.6 + 0.12 * wetness)
湿牌面两对以上更倾向 protection bet
dry board 可以小额 c-bet
```

数学优势：把“被反超概率”和“保护权益”纳入 sizing。

数学弱点：它不直接估计 equity，所以会高估某些 made hand，也可能低估对手强 range。

### `logic_bluff`

路径：`docs/official-fullhouse-engine/bots/logic_bluff/bot.py`

核心是 fold equity 和 semi-bluff。

有听牌时：

```text
draw_score >= 2 and pressure <= 0.38
```

可以 call 或在后位 raise。没有成牌时，只在 dry board、对手少、后位、混合频率命中时下注：

```text
if dry and opponents <= 2 and position > 0.45 and mix(45%):
    bet ≈ 33% pot
```

数学优势：能利用对手过度弃牌，尤其是 dry board 小额下注。

数学弱点：如果对手不弃牌，或者对手 strong range 多，bluff 的 EV 会变负。

### `logic_value`

路径：`docs/official-fullhouse-engine/bots/logic_value/bot.py`

核心是 value bet 和 protection。

牌力等级来自 `eval7.handtype`：

```text
High Card = 0
Pair = 1
Two Pair = 2
Trips = 3
Straight = 4
Flush = 5
Full House = 6
Quads = 7
Straight Flush = 8
```

下注逻辑：

```text
straight+ bet ≈ 70% pot + wetness adjustment
two pair/trips bet ≈ 50% pot + wetness adjustment
top pair heads-up/small field bet ≈ 42% pot
```

数学优势：当 hero 的牌明显领先对手继续范围时，主动扩大底池。

数学弱点：诈唬少，容易被观察后弃牌；面对强反击时可能缺少 range 保护。

### `logic_risk`

路径：`docs/official-fullhouse-engine/bots/logic_risk/bot.py`

核心是 risk control 和 pot control。

Preflop：

```text
只有 QQ+ 级别 pocket pair 才愿意面对 all-in
call 需要 score >= 62
owed <= 32% pot
owed <= 8% stack
```

Postflop：

```text
trips+ 面对不超过 70% pot 的下注可以 call
pair 只面对不超过 18% pot 的小注 call
无强牌多 check/fold
```

数学优势：减少大底池 marginal call，降低破产概率。

数学弱点：过度保守，放弃了一些正 EV bluff 和 thin value。

### `logic_range`

路径：`docs/official-fullhouse-engine/bots/logic_range/bot.py`

核心是 Range 型逻辑：不猜对手具体两张牌，而是估计对手范围强弱。

Range strength 输入：

```text
raise_count
last_aggressor_position
amount_owed / pot
street
match_action_log 中的 aggression ratio
```

简化规则：

```text
早位 raise 比后位 raise 更强
raise 次数越多，range 越强
turn/river 大注比 flop c-bet 更强
passive 对手突然 raise，range 强度额外上调
频繁激进对手下注，range 强度略微下调
```

行动逻辑：

```text
range_strength 越高，call margin 越高
range_strength 越高，thin value 越少
range_strength 越高，空气 bluff 越少
```

数学优势：开始把对手行动映射到 range，而不是假设对手随机两张牌。

数学弱点：range 仍是粗略标量，没有完整 combo 计数，也没有真正按 blocker 移除组合。

### `logic_exploit`

路径：`docs/official-fullhouse-engine/bots/logic_exploit/bot.py`

核心是 opponent profiling。

它从 `match_action_log` 统计某个对手的攻击频率：

```text
profile = raise_or_all_in_count / total_action_count
```

分类：

```text
loose_aggro if profile >= 0.50
passive if profile <= 0.18
default otherwise
```

策略：

| 对手类型 | 调整 |
|---|---|
| passive | 更宽 open，更敢 value bet |
| loose aggressive | 强牌多 call 诱导，边缘牌少硬碰 |
| unknown | 用默认 tight-aggressive 规则 |

数学优势：开始接近 range-based exploit，不再假设所有对手一样。

数学弱点：样本小的时候统计噪声很大；只看 raise/all-in 频率还不足以区分 bluff、value、tilt 和短筹码被迫 all-in。

### `logic_balanced`

路径：`docs/official-fullhouse-engine/bots/logic_balanced/bot.py`

核心是轻量混合策略。

它使用：

1. made hand rank。
2. drawish 判断。
3. wetness 惩罚。
4. deterministic mix 频率。

粗略 equity：

```text
base_equity = table_by_hand_rank[rank]
if draw: base_equity += 0.12
base_equity -= 0.04 * extra_opponents
base_equity -= 0.03 * wetness
```

下注频率：

```text
two pair+ 有较高 value 频率
draw 有 semi-bluff 频率
dry board 空气牌有低频 bluff
```

数学优势：不像纯规则 bot 那样完全透明，有一定 range protection。

数学弱点：它只是 GTO-ish，不是 solver 结果；混合频率没有经过 regret minimization 校准。

### `logic_tuning`

路径：`docs/official-fullhouse-engine/bots/logic_tuning/bot.py`

核心是迭代调参型逻辑，也就是轻量 regret tuning。

它不在比赛时写文件，也不在线学习；所有调参都在代码里静态固化。来源是前面 match 观察到的亏损模式：

```text
多人底池 one pair 太贵跟注 -> 提高多人 margin
湿牌面和 river 大注 bluff-catch 亏损 -> 提高 wet/river margin
preflop 多次 raise 后 marginal hand 亏损 -> 收紧 3-bet pot call
强牌在湿牌面需要收费 -> 保留 protection sizing
完全不 bluff 太透明 -> 保留低频 dry-board bluff
```

核心公式仍然是：

```text
call if tuned_equity >= required_equity + tuned_margin
```

其中：

```text
tuned_margin = base + wetness_tax + multiway_tax + river_tax + pressure_tax
```

数学优势：不用完整 CFR，也能把“后悔最多”的动作逐步修掉。

数学弱点：阈值来自小样本实验，可能过拟合当前参考 bot 池。

### `logic_random`

路径：`docs/official-fullhouse-engine/bots/logic_random/bot.py`

核心是完全随机但禁止 all-in 的合法动作。

它构造一个当前可用动作集合：

```text
base actions = fold
if can_check: add check
if amount_owed == 0 or amount_owed < your_stack: add call
if your_stack + already_bet - 1 >= min_raise_to: add raise
```

如果随机到 raise，就在不会全下的合法总下注区间内随机选一个金额：

```text
raise_amount = randint(min_raise_to, your_stack + your_bet_this_street - 1)
```

数学意义：`logic_random` 不估计 EV、equity、pot odds、range 或 board texture。它是一个无策略噪声基线，用来回答“只保证动作合法、不做任何扑克数学，会发生什么”。当前版本刻意排除了 all-in，用来区分“随机策略本身很差”和“随机 all-in 额外放大风险”这两个因素。

数学弱点：虽然去掉了 all-in，随机跟注和随机大注仍然会让负 EV 行动频率极高。它不看 pot odds，所以会用弱牌跟不划算的大注；它不看牌力和牌面，所以也会错过 value bet 或在危险牌面乱下注。

## 官方和参考 bot

### `template`

路径：`docs/official-fullhouse-engine/bots/template/bot.py`

官方模板是最基础规则：

```text
AA/KK raise big
can_check -> check
amount_owed < 25% pot -> call
otherwise fold
```

数学逻辑很简单：只用 premium hand、免费 check、小注 pot odds 三条规则。它是合法接口示例，不是强策略。

### `shark`

路径：`docs/official-fullhouse-engine/bots/shark/bot.py`

核心是 tight preflop + position-aware value。

Preflop：

```text
AA, KK, QQ, JJ, TT, AK, AQ, AJ, KQ = strong
高张或同花 = medium
其他 = weak
```

策略：

```text
strong raise
medium only late position and cheap call
weak fold/check
```

Postflop：

```text
late position 40% 频率下注 60% pot
owed / pot <= 25% late position call
owed / pot <= 15% early position call
```

数学逻辑是 tight-aggressive，位置越好越愿意下注和跟小注。

### `aggressor`

路径：`docs/official-fullhouse-engine/bots/aggressor/bot.py`

核心是随机高攻击频率：

```text
70% 概率 raise
raise_to = min_raise_to * random(2..4)
不能 raise 时 check/call
```

数学上它主要依赖 fold equity，但没有牌力过滤。它能惩罚过度弃牌的对手，也会被 tight value bot 捕捉。

### `mathematician`

路径：`docs/official-fullhouse-engine/bots/mathematician/bot.py`

核心是固定 pot odds：

```text
pot_odds = pot / amount_owed
call if pot_odds >= 3.0
```

这等价于：

```text
amount_owed / (pot + amount_owed) <= 25%
```

它不估计自己的真实 equity，只要价格便宜就 call。

### `ref_bot_2`

路径：`docs/official-fullhouse-engine/bots/ref_bot_2/bot.py`

逻辑和 `mathematician` 基本一样：

```text
can_check -> check
pot / owed >= 3 -> call
otherwise fold
```

它是 pot-odds caller 的极简版本。

## 数学复杂度分层

| 层级 | Bot | 数学方法 |
|---|---|---|
| 接口模板 | `template` | premium hand + cheap call |
| 固定赔率 | `mathematician`, `ref_bot_2` | 3:1 pot odds |
| 完全随机 | `logic_random` | uniform random non-all-in legal action |
| 随机攻击 | `aggressor` | fold equity 的粗暴近似 |
| 紧凶规则 | `shark` | 起手牌范围 + 位置 + 小注防守 |
| 单项逻辑 | `logic_position`, `logic_texture`, `logic_bluff`, `logic_value`, `logic_risk`, `logic_range`, `logic_exploit` | 分别突出一个扑克数学概念 |
| Equity 核心 | `logic_pot_odds` | Monte Carlo equity + required equity |
| 混合策略 | `logic_balanced` | 粗略 equity + mixed frequency |
| 迭代调参 | `logic_tuning` | static regret-tuned thresholds |
| 综合策略 | `mybot` | equity + pot odds + position + texture + risk + bluff gate |

## 下一版主 bot 应该吸收的数学逻辑

最推荐的合并路线：

1. 保留 `mybot` 的综合结构和安全 fallback。
2. 把 `logic_pot_odds` 的 equity/pot-odds 判断作为所有 call/fold 的核心。
3. 把 `logic_range` 的 range pressure 加入 equity margin 和 bluff/value 决策。
4. 把 `logic_value` 的 value/protection sizing 加入强牌下注。
5. 把 `logic_texture` 的 wetness 作为下注大小和 bluff 频率修正。
6. 把 `logic_risk` 的大注防守阈值加入 turn/river。
7. 把 `logic_tuning` 的静态 regret-tuned 阈值作为默认安全参数。
8. 从 `logic_bluff` 和 `logic_balanced` 加少量有条件 bluff，不要高频乱 bluff。
9. 把 `logic_exploit` 改成轻量调参项，只有样本足够时才影响决策。

最终目标不是让 bot 变得最激进，而是让它在每个节点都尽量满足：

```text
action = argmax estimated_EV(action)
```

在 2 秒限制内，第一版可行近似是：

```text
estimated_EV = equity edge + range adjustment + fold equity + position bonus - texture risk - stack-off risk
```

这就是当前项目里所有 bot 共同指向的数学方向。
