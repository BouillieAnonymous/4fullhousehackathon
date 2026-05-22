# Fullhouse Poker Bot 0 基础数学逻辑学习文档

这份文档写给“刚开始学德州扑克、概率、博弈论和 bot 策略”的读者。它不假设你已经懂 GTO、CFR、equity、range 这些词。读完之后，你应该能看懂这个项目为什么要写这么多 bot、每个 bot 在验证哪一种数学逻辑，以及为什么最后推荐版本不是单纯“最激进”或者“看起来最聪明”的版本。

重要提醒：这个项目是 Fullhouse Hackathon 的 bot 研究项目，目标是学习数学建模、概率估计、策略实验和本地比赛验证。它不代表真实扑克可以稳定赢钱。扑克短期方差很大，即使一个策略长期期望值更高，也可能连续很多局输钱。

## 1. 这个项目到底在做什么

Fullhouse Hackathon 是一个 No-Limit Texas Hold'em，也就是无限注德州扑克 bot 比赛。

比赛时，每次轮到 bot 行动，官方引擎会调用类似这样的函数：

```python
def decide(game_state: dict) -> dict:
    ...
```

bot 只能根据 `game_state` 里公开的信息做决定，例如：

- 自己的两张手牌；
- 当前公共牌；
- 底池大小；
- 当前需要跟注多少钱；
- 自己和对手的筹码；
- 当前合法动作；
- 当前是 preflop、flop、turn 还是 river；
- 有多少玩家还在牌局里；
- 历史行动记录。

bot 不能看对手底牌，不能联网，不能调用外部 AI，运行时不能写文件。官方允许提交只读 `data/`，例如 blueprint、权重或 equity table，但只能在 import 阶段读取，不能在行动时做文件 I/O。完整 GTO/CFR solver 不是官方按名称禁止；本项目第一阶段暂不采用运行时完整求解器，是为了让 bot 在 2 秒限制内稳定返回合法动作。

所以这个项目的核心问题是：

> 在信息不完整、时间有限、对手不确定的情况下，如何用数学规则快速做出长期更好的行动？

## 2. 德州扑克最小背景

德州扑克一手牌大致分 4 个阶段：

| 阶段 | 英文 | 信息 |
|---|---|---|
| 翻牌前 | preflop | 每个玩家只有自己的两张手牌 |
| 翻牌 | flop | 桌面出现 3 张公共牌 |
| 转牌 | turn | 桌面出现第 4 张公共牌 |
| 河牌 | river | 桌面出现第 5 张公共牌 |

每个玩家最终用自己的 2 张手牌和桌面 5 张公共牌组成最好的 5 张牌。

常见动作：

| 动作 | 意思 |
|---|---|
| fold | 弃牌，不再争夺底池 |
| check | 不下注，过牌 |
| call | 跟注，补齐别人下注的金额 |
| raise | 加注，把价格提高 |
| all_in | 全下 |

本项目很多 bot 都不是在问“我这手牌是不是好牌”这么简单，而是在问：

> 以当前价格继续玩，这个选择长期是否划算？

这就是数学策略的入口。

## 3. 一个 poker bot 的基本思考流程

一个比较正常的 poker bot 通常会按下面顺序思考：

1. 我的牌现在大概有多强？
2. 如果现在摊牌，我大约有多少胜率？
3. 如果还没到 river，未来还有多少补牌机会？
4. 跟注需要多少钱？
5. 底池里已经有多少钱？
6. 对手可能是什么范围的牌？
7. 牌面是干燥还是湿润？
8. 我在前位还是后位？
9. 这手牌如果打大底池，会不会很危险？
10. 是应该弃牌、跟注、下注价值、保护、诈唬，还是控制底池？

项目里的不同 bot，本质上就是把这些问题拆开，分别验证哪一种逻辑更重要。

## 4. 核心数学概念

### 4.1 EV：期望值

EV 是 Expected Value，中文可以叫“长期平均收益”。

最简单的公式是：

```text
EV = 胜率 * 赢到的钱 - 输率 * 输掉的钱
```

例如：

- 你有 60% 概率赢 100；
- 有 40% 概率输 50。

那么：

```text
EV = 0.60 * 100 - 0.40 * 50
EV = 60 - 20
EV = +40
```

这说明这个选择长期是赚钱的。

但注意，EV 是长期概念，不是单局保证。即使 EV 是正的，下一局也可能输。

### 4.2 Equity：胜率权益

Equity 可以粗略理解成：

> 如果这手牌一直打到摊牌，我平均能赢多少比例的底池？

例如：

- 你的 equity 是 70%，说明长期看你大约能赢 70% 的底池价值；
- equity 是 30%，说明你多数时候落后，但如果跟注价格很便宜，也未必一定要弃。

项目里的 bot 通常会用两种方式估计 equity：

- preflop 用起手牌强度表或分数；
- postflop 用 Monte Carlo 模拟或快速牌力评估。

Monte Carlo 的意思是：随机发很多次未来公共牌和对手手牌，看你赢多少次。它不是精确求解，但足够快，适合 2 秒限制内的 bot。

### 4.3 Pot Odds：底池赔率

Pot odds 是这个项目最重要的基础公式之一。

如果当前底池是 `pot`，你需要跟注 `call_amount`，那么最低需要胜率：

```text
required_equity = call_amount / (pot + call_amount)
```

例子：

```text
pot = 100
call_amount = 25
required_equity = 25 / (100 + 25) = 20%
```

意思是：你只要有超过 20% 的胜率，单纯从底池赔率角度看，跟注就可能是合理的。

如果：

```text
我的 equity = 35%
required_equity = 20%
```

那跟注通常可以考虑。

如果：

```text
我的 equity = 12%
required_equity = 35%
```

那大多数时候应该弃牌。

### 4.4 Margin：安全边际

真实策略不会写成：

```text
equity > required_equity 就永远 call
```

因为 equity 只是估计值，而且对手下注越大，范围可能越强。

所以 bot 会加一个 margin：

```text
equity > required_equity + margin 才 call
```

多人底池、湿牌面、turn/river 大注、对手突然 raise 时，margin 要更高。

这就是 `risk`、`range`、`drawdiscipline` 这些 bot 会做的事情。

### 4.5 Outs：补牌

Outs 是指能让你明显变强的剩余牌。

常见例子：

| 听牌 | 常见 outs |
|---|---:|
| 同花听牌 | 约 9 张 |
| 两头顺听牌 | 约 8 张 |
| 卡顺听牌 | 约 4 张 |
| 两张高牌补顶对 | 约 6 张 |
| 小对子中暗三条 | 约 2 张 |

粗略估算：

```text
flop 到 river: equity ≈ outs * 4%
turn 到 river: equity ≈ outs * 2%
```

例如 flop 有同花听牌，约 9 outs：

```text
9 * 4% = 36%
```

这不是精确值，但对快速 bot 很有用。

### 4.6 Range：范围，而不是猜具体两张牌

德州扑克是不完全信息游戏。你看不到对手底牌。

所以正确问题不是：

> 对手是不是正好 AA？

而是：

> 以他的行动方式，他可能有哪些牌？

这叫 opponent range。

例如：

- UTG 位置翻前 raise，范围通常比较强；
- BTN 位置偷盲 raise，范围可能比较宽；
- flop 小额 c-bet，可能有强牌，也可能是空气牌；
- river 突然大 raise，通常更强；
- 被动 bot 突然加注，要更尊重；
- 随机或激进 bot 乱下注，不能完全相信。

`logic_range`、`mybot_range_v2`、`mybot_range_light_v3` 都是在研究这个方向。

这个方向很重要，但在本项目实验里，range pressure 如果权重太大，会导致 bot 过度跟注或过度开战，bust 风险升高。

### 4.7 Position：位置

位置的核心是：

> 后行动的人拥有更多信息。

如果你在 BTN 或 CO，通常比 UTG、SB 更舒服，因为你能看到更多人先行动。

位置影响：

- 翻前起手牌范围；
- 是否偷盲；
- 是否 c-bet；
- 是否 bluff；
- 边缘牌是否继续。

简单原则：

| 位置 | 策略倾向 |
|---|---|
| UTG / MP | 更紧 |
| CO / BTN | 更宽，可以偷盲 |
| SB / BB | 有盲注折扣，但翻后位置差 |

`logic_position` 专门验证了位置阈值逻辑。

### 4.8 Board Texture：牌面结构

公共牌不是只看“我有没有对子”，还要看它支持哪些强牌和听牌。

常见分类：

| 牌面 | 例子 | 含义 |
|---|---|---|
| dry board | A72 rainbow | 听牌少，小额 c-bet 有效率 |
| wet board | 987 两张同花 | 顺听、同花听、两对很多 |
| paired board | KK4 | 三条、葫芦风险存在 |
| monotone board | A93 全黑桃 | 已经可能有同花 |
| connected board | T98 | 顺子风险很高 |

牌面越湿，one pair 越不安全，强牌越需要 protection，空气 bluff 越危险。

`logic_texture`、`mybot_value_v2`、`mybot_final_drawdiscipline_v1` 都和这个思想有关。

### 4.9 Value Bet：价值下注

Value bet 的目的不是“吓走对手”，而是：

> 我认为自己领先，而且更差的牌会跟注，所以我要下注拿价值。

例如你有 top pair good kicker，对手可能用更差的 top pair、second pair 或 draw 跟注，这时下注通常有价值。

强价值牌包括：

- overpair；
- top pair good kicker；
- two pair；
- trips；
- straight；
- flush；
- full house。

`logic_value`、`mybot_value_v2`、`mybot_value_risk_v3` 都强调 value bet。

### 4.10 Protection：保护下注

Protection 的目的不是单纯拿价值，而是：

> 我现在可能领先，但未来很多牌会让我被反超，所以我要让对手的听牌付费。

例如你有 overpair，但牌面是：

```text
9♠ 8♠ 7♦
```

这时对手可能有同花听牌、顺子听牌、两对、组合听牌。你不能总是免费给对手看下一张牌。

湿牌面上，强牌下注尺度通常应该更大。

### 4.11 Fold Equity：弃牌权益

诈唬是否赚钱，取决于对手弃牌概率。

纯 bluff 最低需要弃牌率：

```text
minimum_fold_rate = bet_amount / (pot + bet_amount)
```

例如：

```text
pot = 100
bet = 50
minimum_fold_rate = 50 / 150 = 33.3%
```

如果对手超过三分之一概率弃牌，纯 bluff 才可能盈利。

但如果你有 draw，这叫 semi-bluff。即使对手不弃，你也还有补牌赢的机会。

`logic_bluff`、`mybot_balanced_v2`、`mybot_balanced_exploit_v3`、`mybot_v_final_c` 都和这个逻辑有关。

### 4.12 Risk Control：风险控制

无限注德州扑克最危险的地方是：

> 一个错误大底池可能毁掉前面很多小盈利。

所以 bot 不能只看平均收益，还要看 tail risk。

常见风险控制：

- 多人底池中 one pair 降权；
- turn/river 面对大注更谨慎；
- wet board 上 weak two pair 不当成绝对强牌；
- 非坚果听牌面对高压力少跟；
- preflop 面对巨大 raise/all-in 不用普通 AK、AQ、小对子乱跟。

`logic_risk`、`mybot_risk_v2`、`mybot_value_risk_v3`、`mybot_final_drawdiscipline_v1` 都是风险控制方向。

### 4.13 Balance / GTO：不要太容易被读懂

如果一个 bot 永远：

```text
强牌下注，弱牌 check/fold
```

那么强对手会很容易 exploit 它。

Balance 的意思是：

> 在一些位置，用少量 bluff 和 semi-bluff 混进 value bet 里，让对手不能轻易判断你一定有强牌。

但本项目第一阶段没有实现完整运行时 GTO solver。这不是官方按名称禁止 GTO/CFR，而是工程取舍：完整实时求解太慢、太复杂，也不适合每次行动 2 秒的稳定性目标。官方允许合规的只读预计算数据，但当前主线先保持 rule-based、equity-based、risk-controlled。

`logic_balanced`、`mybot_balanced_v2`、`mybot_balanced_exploit_v3`、`mybot_v5_candidate` 都在研究轻量混合策略。

### 4.14 Exploit：利用对手错误

Exploit 的意思是：

> 如果对手有明显弱点，就偏离均衡去针对它。

例子：

| 对手类型 | exploit 思路 |
|---|---|
| 太紧 | 多偷盲、多小额 bluff |
| 太松 | 少 bluff，多 value bet |
| 太激进 | 强牌 trap，弱 bluff-catcher 少跟大注 |
| 太被动 | river 大注更可信 |
| 随机 bot | 不要复杂 bluff，等强牌拿价值 |

`logic_exploit`、`mybot_exploit_v2`、`mybot_balanced_exploit_v3` 都是在研究 exploit。

### 4.15 Tuning：用实验结果调参

这个项目不是只靠理论写 bot，而是不断：

```text
提出假设 -> 写版本 -> validator -> match -> 记录数据 -> 分析失败 -> 再写版本
```

这类似轻量版 regret tuning。

不是完整 CFR，但思想相似：

- 哪些行动长期亏？
- 哪些 spot 经常 bust？
- 哪些版本 median 好？
- 哪些版本只靠少数大胜撑平均？
- 哪些版本 6-max 强但 9-max 弱？

`logic_tuning` 和整个实验流程都体现了这个思想。

## 5. 为什么不能只看平均收益

项目里经常记录这些指标：

| 指标 | 含义 |
|---|---|
| total cumulative | 总 chip delta |
| avg match | 平均每场收益 |
| median | 中位数，更能看稳定性 |
| positive rate | 正收益场次比例 |
| bust count | 亏到 -10000 的次数 |
| worst-3 average | 最差 3 场平均 |
| best-3 average | 最好 3 场平均 |
| avg final rank | Swiss 最终平均排名 |
| top-10 finish | 进入前 10 次数 |

为什么 median 很重要？

假设一个 bot 有 10 场：

```text
9 场小亏，1 场超级大赢
```

它的平均值可能很好看，但比赛里不一定可靠。

为什么 bust count 很重要？

因为 Swiss 赛制会把分数接近的人分到同桌。你冲高之后会遇到更强桌，如果尾部风险太大，就可能在强桌崩掉。

所以本项目最后不是只看“谁爆发最高”，而是看：

- 总分高不高；
- median 稳不稳；
- bust 少不少；
- 6-max 和 9-max 是否都能接受；
- 强桌后是否容易 collapse。

## 6. 测试体系的数学意义

### 6.1 Validator

Validator 只检查 bot 是否合法：

- 是否返回合法动作；
- raise 金额是否合法；
- 是否能处理各种 game_state；
- 是否超时或报错。

它不代表策略强，只代表能参赛。

### 6.2 Heads-up

Heads-up 是 1 对 1 测试，适合发现非常明显的策略漏洞。

例如：

- 对 `logic_balanced` 是否过度 fold？
- 对 `shark` 是否过度激进？
- 对 `template` 是否能稳定拿分？

但 heads-up 不等于多人桌表现。

### 6.3 Mixed Table

Mixed table 是把多个 bot 放在同一桌，观察多人环境。

它能测试：

- 多人底池风险；
- 位置价值；
- 抢盲效果；
- 弱 bot 和强 bot 混在一起时的适应性。

### 6.4 Battle Royale

Battle royale 是大量 bot 混合轮换。

优点是覆盖面广，能发现高 EV 版本。

缺点是它不完全等于 Swiss 海选，因为 battle royale 不一定按累计分配强桌。

`mybot_v5_candidate` 在 battle royale 中很强，但 Swiss 测试后发现它不一定是最好提交候选。

### 6.5 Swiss Simulator

Swiss-style qualifier 更接近 Fullhouse 海选。

逻辑是：

1. 每轮按累计 chip delta 排名；
2. 分数接近的 bot 同桌；
3. 强者逐渐遇到强者；
4. 最终按累计 chip delta 排名。

它比普通随机混桌更严格，因为一个 bot 冲上去以后，会被分到更强桌。

### 6.6 Strong-table Endurance

Strong-table endurance 专门研究：

> bot 升入强桌后为什么 collapse？

它关注：

- 第几轮崩；
- 崩之前排名是否很高；
- 对手是谁；
- 是突然 -10000，还是连续小亏；
- 风险控制是否不足。

`mybot_final_drawdiscipline_v1` 就是在这个阶段脱颖而出。

### 6.7 Objective Swiss Benchmark

Objective Swiss benchmark 是目前最大规模的客观样本之一：

- 6-max 50 个 seed；
- 9-max 29 个成功 seed；
- 8 轮；
- 每场 400 hands；
- 1,584,000 hands；
- bot pair coverage 100%。

这个测试显示：

- `mybot_value_risk_v3`：combined #1；
- `mybot_v_final`：combined #2；
- `mybot_stable_v4`：6-max #1；
- `mybot_final_drawdiscipline_v1`：6-max #2。

这说明 value + risk 的朴素组合非常强，而当前 final 仍然是很强的提交候选。

## 7. 各类 bot 的数学逻辑

### 7.1 官方和参考 bot

| Bot | 作用 | 数学意义 |
|---|---|---|
| `template` | 官方最小模板 | 合法性基准，不代表强策略 |
| `shark` | 官方参考 bot | 常用 benchmark opponent |
| `mathematician` | 概率取向参考 | 用来比较纯概率型思路 |
| `ref_bot_2` | 额外参考 bot | 扩大测试池 |
| `aggressor` | 激进对手 | 压测 risk control |

这些 bot 不一定是最终目标，但它们像考试里的“对照组”。

### 7.2 A-J 概念 bot

这些 bot 是为了把复杂策略拆成单独概念。

| Bot | 数学逻辑 | 初学者理解 |
|---|---|---|
| `logic_pot_odds` | equity + pot odds | 主要问“跟注价格划不划算” |
| `logic_range` | range pressure | 根据对手行动估计其范围强弱 |
| `logic_position` | position thresholds | 后位更宽，前位更紧 |
| `logic_texture` | board wetness / texture | 根据牌面干湿调整下注和防守 |
| `logic_bluff` | fold equity / bluff | 问“下注能不能让更好牌弃牌” |
| `logic_value` | value/protection | 强牌下注拿价值或保护 |
| `logic_risk` | risk control | 减少大底池低胜率 spot |
| `logic_exploit` | opponent profile | 根据对手弱点调整 |
| `logic_balanced` | GTO-ish mixed frequency | 低频混合，不让策略太透明 |
| `logic_tuning` | static regret tuning | 根据实验结果修正阈值 |
| `logic_random` | negative control | 随机动作对照组 |

这些 bot 的意义不是都要强，而是帮助回答：

> 哪个数学概念单独拿出来有价值？哪个概念容易出问题？

例如 `logic_random` 很弱，但它很重要，因为它告诉我们“没有策略的下限”大概在哪里。

### 7.3 原始 mybot / RangeFinder

`mybot` 是最早的 baseline。

它不是单一逻辑，而是混合规则：

- preflop 起手牌分数；
- Monte Carlo equity；
- pot odds；
- position；
- board texture；
- risk control；
- 安全 fallback。

它的意义是：

> 建立一个能跑、合法、比模板更合理的基础版本。

后来所有主要版本都从它分叉。

### 7.4 v2 路线探索

v2 的目标是把策略拆成几个方向，看哪条路线有用。

| Bot | Parent | 路线 | 结论 |
|---|---|---|---|
| `mybot_value_v2` | `mybot` | value/protection | 价值下注和保护下注很重要 |
| `mybot_risk_v2` | `mybot` | safety gates / tail risk | 风控很重要，尤其多人桌 |
| `mybot_balanced_v2` | `mybot` | low-frequency aggression | 低频主动性有价值，但有波动 |
| `mybot_exploit_v2` | `mybot` | opponent profile | 利用弱对手有价值，但不能覆盖主判断 |
| `mybot_range_v2` | `mybot` | range pressure | 想法重要，但该版本 bust 太高，冻结 |

v2 的重要发现：

> 单独看，value 和 risk 是最稳定的两个模块。

### 7.5 v3 路线

v3 开始把 v2 的模块合并。

| Bot | 合并逻辑 | 数学含义 | 结论 |
|---|---|---|---|
| `mybot_v3_core` | value + risk + balanced + exploit | 什么都想要 | 模块太多，行为不稳定 |
| `mybot_value_risk_v3` | value + risk | 价值下注 + 风控 | objective Swiss combined #1 |
| `mybot_balanced_exploit_v3` | balanced + exploit | 主动性 + 针对对手 | 有高 EV 信号，但波动较大 |
| `mybot_range_light_v3` | lighter range pressure | range 只做小幅修正 | 仍然没有打赢更安全路线 |
| `mybot_anti_balanced_v1` | anti logic_balanced | 专门针对 balanced bot | 有诊断价值，但不适合作 broad final |

最关键结论：

> 很多模块叠加，不一定更强。简单、稳定、互相不冲突的模块组合反而更好。

### 7.6 v4 收敛

| Bot | 路线 | 结论 |
|---|---|---|
| `mybot_stable_v4` | stable Swiss base | objective Swiss 6-max #1 |
| `mybot_v4_high_ev_guarded` | guarded high EV | 有参考价值，但不是主线 |
| `mybot_anti_balanced_v2` | anti-balanced v2 | 专项逻辑泛化不足，冻结 |

v4 的意义是：

> 从“探索很多想法”转向“找一个 Swiss 稳定基础”。

`mybot_stable_v4` 很重要，因为它说明 Swiss 赛制下稳定性比单纯爆发更重要。

### 7.7 v5 分支

| Bot | 路线 | 结论 |
|---|---|---|
| `mybot_v5_candidate` | battle strong, Swiss weaker | battle royale 强，但 Swiss 不够稳 |
| `mybot_v5_low_variance` | low variance attempt | 降低风险但 EV 不够 |
| `mybot_v5_anti_balanced` | anti-balanced HU | 专项分支，不适合广谱提交 |

v5 的关键教训：

> 一个 bot 在大乱斗里强，不代表它在 Swiss 海选里最优。

原因是 Swiss 会让强者逐渐遇到强者，尾部风险会被放大。

### 7.8 Swiss final A/B/C

这组三个版本都是从 `mybot_stable_v4` 出发做 final 尝试。

| Bot | 路线 | 结论 |
|---|---|---|
| `mybot_v_final_a` | low-variance gates | EV 降低太多 |
| `mybot_v_final_b` | conservative endurance | 部分降低尾部，但总分不够 |
| `mybot_v_final_c` | high EV semi-bluff | 9-max 有 upside，6-max 不够稳 |

这里的教训是：

> “更保守”不一定更好，因为你可能少拿太多价值；“更激进”也不一定更好，因为会增加 collapse。

### 7.9 Strong-table endurance 小分支

这些分支只做很小的改动，目标是研究强桌 collapse。

| Bot | 改动 | 数学含义 | 结论 |
|---|---|---|---|
| `mybot_final_pressure_v1` | turn/river 大注 call gate | 高压力下少用边缘 made hand 跟注 | 9-max stress 强，但不是 6-max final |
| `mybot_final_potcontrol_v1` | 减少 thin value / protection | 控制底池，降低 marginal spot | 有改善但被其他版本压过 |
| `mybot_final_drawdiscipline_v1` | 高压力 draw call 更严格 | 非坚果听牌别在贵 spot 乱追 | endurance winner，6-max objective #2 |

这个阶段的核心发现：

> 很多 collapse 不是因为 preflop 太弱，而是因为高压力下继续追非坚果听牌或边缘牌。

### 7.10 当前候选

| Bot | 状态 | 数学解释 |
|---|---|---|
| `mybot_v_final` | current final candidate | stable_v4 基础 + draw discipline，objective combined #2 |
| `mybot_value_risk_v3` | strongest objective Swiss branch | value + risk 组合极强，objective combined #1 |
| `mybot_stable_v4` | strong stable base | objective 6-max #1 |
| `mybot_final_drawdiscipline_v1` | endurance winner | 6-max #2，高压力听牌纪律有效 |

当前最重要的新结论是：

> `mybot_v_final` 仍然是干净、完整、强的提交候选，但大样本 objective Swiss 显示 `mybot_value_risk_v3` 的 value + risk 路线非常值得继续研究。

下一步如果继续优化，不应该重新发散很多路线，而应该窄研究：

```text
mybot_v_final
vs
mybot_value_risk_v3 的 value/risk 控制思想
```

也就是比较：

- final 的 draw discipline 是否保留；
- value_risk_v3 的价值下注和风控是否更好；
- 两者能否小范围合并；
- 合并后是否降低 bust，同时不损失太多 cumulative EV。

## 8. 用一个生活化例子理解所有 bot

可以把每个 bot 想成不同性格的玩家。

| Bot 类型 | 像什么人 |
|---|---|
| pot odds bot | 每次都拿计算器算价格 |
| range bot | 喜欢猜对手范围 |
| position bot | 很在意自己坐哪里 |
| texture bot | 很会看桌面危险不危险 |
| value bot | 有好牌就努力收钱 |
| risk bot | 不想在危险局面输大锅 |
| bluff bot | 研究什么时候能吓走别人 |
| balanced bot | 不想让别人读懂自己 |
| exploit bot | 盯着对手弱点打 |
| tuning bot | 根据复盘不断改阈值 |
| random bot | 没脑子乱按按钮，用来当下限 |
| final bot | 把稳定性、胜率、风控组合起来 |

真正强的 bot 通常不是某一个性格极端，而是：

```text
能拿价值 + 懂赔率 + 会控制风险 + 不乱诈唬 + 能适应赛制
```

## 9. 初学者如何阅读这个项目

推荐顺序：

1. 先读这份文档，理解基本数学概念；
2. 打开 `docs/bot-technology-map.md`，看每个 bot 的路线表；
3. 打开 `docs/bot-lineage.html`，看 React Flow 技术路线图；
4. 打开 Streamlit dashboard：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m streamlit run tools\research_dashboard.py
```

5. 在 dashboard 里看：

- Technology Route Map；
- Swiss Rank Movement；
- Cumulative Delta；
- Collapse Explorer；
- Format Compare。

6. 再去读具体研究报告：

- `docs/fullhouse-research-archive.md`
- `docs/swiss-objective-benchmark/objective-swiss-benchmark.md`
- `docs/research-source-docs/mybot-final-strong-table-endurance.md`

## 10. 最终一句话总结

这个项目的数学逻辑可以压缩成一句话：

> 用 equity 和 pot odds 判断单次行动是否划算，用 range、position、board texture 修正判断，用 value/protection 把领先优势变成收益，用 risk control 降低尾部崩盘，用 Swiss 测试验证策略是否真的适合比赛结构。

不同 bot 的意义不是“每个都要成为最终答案”，而是它们共同构成了一条研究路线：

```text
概念拆解 -> 单路验证 -> 多路合并 -> Swiss 重评估 -> 强桌耐压 -> 大样本客观比较
```

这正是这个 Fullhouse poker bot 项目最有学习价值的地方。
