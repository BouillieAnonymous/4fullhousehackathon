# A-J 逻辑算法与综合 bot 对比

测试日期：2026-05-17

本文对比 A-J 十类赢牌逻辑 bot、随机反例基线，以及前面生成的综合算法 `mybot`。`mybot` 的 bot 名为 `RangeFinder`，路径为 `docs/official-fullhouse-engine/bots/mybot/bot.py`。

记录原则：

- 本文是研究流水账，不再把历史结果拆到单独目录。
- 新实验只追加和解释，不删除旧实验结论。
- 同一个平均排名可能会因为参赛池变化而改变，所以每个阶段都保留自己的上下文、命令和解释。
- 扑克短期方差很大，下面结果用于策略比较和调参，不代表稳定赢钱能力。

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
| `logic_range` | 根据位置、下注尺度、street、历史 aggression 推断对手 range | Range 调整模块 |
| `logic_exploit` | 用 `match_action_log` 粗略识别对手 aggression | 对手画像模块雏形 |
| `logic_balanced` | GTO-ish 混合 value/bluff/draw | 混合频率和主动性参考 |
| `logic_tuning` | 把前面 match 的亏损模式固化成阈值调整 | 轻量 regret tuning 模块 |
| `logic_random` | 完全随机但禁止 all-in 的合法动作和随机 raise 尺寸 | 反例基线，用来衡量无策略噪声 |

## A-J 覆盖关系

你列出的 A-J 逻辑和当前 bot 的对应关系如下：

| 分类 | 逻辑 | 当前对应 bot | 状态 |
|---|---|---|---|
| A | 赔率型逻辑 | `logic_pot_odds` | 已覆盖 |
| B | Range 型逻辑 | `logic_range` | 本轮新增 |
| C | 位置型逻辑 | `logic_position` | 已覆盖 |
| D | 牌面结构型逻辑 | `logic_texture` | 已覆盖 |
| E | Fold equity / bluff 型逻辑 | `logic_bluff` | 已覆盖 |
| F | Value / protection 型逻辑 | `logic_value` | 已覆盖 |
| G | 风险控制型逻辑 | `logic_risk` | 已覆盖 |
| H | 均衡/GTO 型逻辑 | `logic_balanced` | 已覆盖，轻量 GTO-ish |
| I | Exploit 型逻辑 | `logic_exploit` | 已覆盖 |
| J | 迭代调参型逻辑 | `logic_tuning` | 本轮新增 |

原先八个逻辑 bot 主要覆盖 A、C、D、E、F、G、H、I。`logic_exploit` 有一点 range 思想，但它重点是 exploit，不是完整 B；`mybot` 也有一些调参后的综合阈值，但不是独立 J。因此本轮补了 `logic_range` 和 `logic_tuning`。

## 阶段 1：无随机 bot 的直接同桌测试

我把八个逻辑 bot 和 `mybot` 放在同一张 9 人桌，跑 400 hands，seeds 为 1001 到 1005。这个测试的意义是观察它们互相博弈时谁能更好地利用对手弱点。注意，这不是最终比赛强度的唯一标准，因为这张桌全是实验 bot，生态和官方参考 bot 不一样。

命令模式：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\match.py `
  bots\mybot\bot.py `
  bots\logic_pot_odds\bot.py `
  bots\logic_position\bot.py `
  bots\logic_texture\bot.py `
  bots\logic_bluff\bot.py `
  bots\logic_value\bot.py `
  bots\logic_risk\bot.py `
  bots\logic_exploit\bot.py `
  bots\logic_balanced\bot.py `
  --hands 400 --seed <seed> --json
```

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

逐 seed 结果：

```text
seed=1001
  logic_texture      +29580
  logic_balanced     +18848
  logic_bluff         +1659
  logic_position      -3663
  logic_exploit       -6424
  mybot              -10000
  logic_risk         -10000
  logic_pot_odds     -10000
  logic_value        -10000

seed=1002
  logic_risk         +18409
  logic_texture      +14012
  logic_value           +22
  logic_exploit        -150
  logic_balanced      -2603
  logic_position      -3446
  logic_bluff         -6244
  mybot              -10000
  logic_pot_odds     -10000

seed=1003
  logic_balanced     +14785
  logic_bluff        +13858
  logic_exploit       +1719
  logic_risk           -458
  mybot                -527
  logic_texture       -3909
  logic_position      -5468
  logic_value        -10000
  logic_pot_odds     -10000

seed=1004
  logic_balanced     +24972
  logic_value        +12441
  logic_bluff         +9351
  logic_risk          -2750
  logic_position      -4014
  mybot              -10000
  logic_exploit      -10000
  logic_texture      -10000
  logic_pot_odds     -10000

seed=1005
  logic_bluff        +27850
  logic_balanced     +24545
  logic_risk           -700
  logic_position      -3955
  mybot               -7740
  logic_exploit      -10000
  logic_value        -10000
  logic_pot_odds     -10000
  logic_texture      -10000
```

直接同桌结果显示，`logic_balanced` 和 `logic_bluff` 在实验 bot 池里非常吃香。原因大概率是这个池里有很多过度保守、容易被 fold equity 压迫的策略。`mybot` 表现靠后，说明它目前更偏稳健和官方参考环境，没有很好利用这类高方差实验桌。`logic_pot_odds` 在这里最差，但这不代表 pot odds 逻辑没用，而是它作为单独 bot 在多人桌里容易被激进下注和大底池波动打穿。

## 阶段 2：允许随机 all-in 的轮换测试

第一版 `logic_random` 是完全随机合法动作基线。它会随机选择 fold、call、check、raise、all-in；如果随机到 raise，金额也随机。因此它既可能主动 all-in，也可能随机 raise 到全部筹码。

当时的随机 bot 逻辑：

```text
候选动作 = fold, call, all_in
如果 can_check: 加入 check
如果可 raise: 加入 raise，amount 在 min_raise_to 到 stack+already 之间随机
最后从候选动作中均匀随机选择
```

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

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

逐 bot 原始 delta 向量：

```text
logic_balanced   avg=  5566.7 n=21 [-10000, -10000, 12363, -10000, 8692, 5381, -10000, 36901, 29727, -2211, 21722, 6507, -10000, 24302, 5089, -10000, 15680, -10000, -10000, 15700, 17047]
mybot            avg=  5345.0 n=24 [-10000, 9554, -10000, 21931, 6611, 10169, 38560, -10000, -6655, -10000, -10000, 35188, 18059, -10000, 8081, 13916, 1684, 40858, -10000, -10000, -4873, -10000, 16480, 8716]
logic_exploit    avg=  5137.3 n=21 [42964, -10000, -10000, 18114, 1582, -10000, 21756, -9028, -10000, 13836, 4891, -10000, 20440, 5432, -10000, 18870, 5722, -1149, 11029, 11193, 2231]
logic_bluff      avg=  4791.9 n=21 [-847, 5178, 11420, -10000, 9735, 17170, -10000, 2251, 1364, 14442, 8505, 14903, 15175, 10605, 609, -10000, -10000, 19279, -10000, -10000, 30840]
logic_value      avg=  4111.2 n=21 [5074, 30903, 19726, -8678, 10530, 9430, -7696, 11426, 157, -6648, 11625, 4121, -10000, -10000, -1202, 3454, 1687, 1587, 14563, 7147, -871]
logic_texture    avg=  -996.9 n=21 [-8323, -10000, -10000, 11640, -10000, -10000, -4830, 4612, -3116, -7631, 4861, 926, -5191, 6309, -3724, 4397, 13422, 6960, -7710, 7380, -916]
logic_risk       avg= -2203.5 n=21 [-10000, -2575, -1200, -3007, -7150, -2150, -10000, -1550, 10432, 1315, -2850, -2700, -10000, -3100, 6800, 6493, 700, -10000, 6468, -2200, -10000]
logic_pot_odds   avg= -3992.9 n=21 [-10000, -10000, -10000, -10000, -10000, -10000, 26353, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, 35656, 8491, -10000, 15650, -10000, -10000]
logic_position   avg= -7093.7 n=21 [1132, -3060, -2309, -2620, -10000, -5025, -7815, -10000, -10000, -5310, -10000, -5799, -2770, -10000, -5392, -10000, -10000, -10000, -10000, -10000, -10000]
logic_random     avg=-10000.0 n=24 [-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
```

阶段 2 的信号：

1. `logic_random` 24 次出场全部归零，说明完全随机动作在 No-Limit 环境里极弱。
2. 随机 all-in 会把单次错误的代价放大到整个 stack。
3. `mybot` 在这一阶段升到第二，说明它能从乱打/送栈型玩家身上获利。

## 阶段 3：禁止随机 all-in 的轮换测试

第二版 `logic_random` 仍然随机 fold、check、call、raise，但不选择显式 `all_in`，也不选择会把自己推成 all-in 的 call/raise。这个阶段是为了区分两件事：随机策略本身是否很差，以及随机 all-in 是否只是额外放大风险。

当前随机 bot 逻辑：

```text
候选动作 = fold
如果 can_check: 加入 check
如果 amount_owed == 0 或 amount_owed < your_stack: 加入 call
如果 your_stack + already_bet - 1 >= min_raise_to: 加入 raise
raise_amount = randint(min_raise_to, your_stack + already_bet - 1)
最后从候选动作中均匀随机选择
```

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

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

逐 bot 原始 delta 向量：

```text
logic_balanced   avg=  6702.6 n=21 [-10000, 25964, 7869, 12714, -10000, 8635, 6726, 14654, 29017, 20718, 21271, 9750, -10000, -10000, 24436, -1315, -10000, 4856, -10000, -4892, 20352]
logic_position   avg=  5099.1 n=21 [27133, 7536, -10000, -10000, 27500, -3090, -9, 29959, -1944, -10000, 4200, -4428, -10000, 13428, -10000, 23379, 11599, 1018, 11456, 13240, -3896]
mybot            avg=  4349.8 n=24 [-10000, -10000, -10000, -10000, -10000, 6152, -10000, 1374, 22574, -10000, -10000, 18955, -10000, 22097, 3726, -10000, 2142, 17908, 18506, 1086, 19239, 20800, 2433, 47403]
logic_bluff      avg=  4129.3 n=21 [10190, -10000, 26674, 4288, -10000, -3193, 14753, -6865, -10000, -10000, 24681, 3843, -10000, 14749, 17197, -10000, 32651, -10000, 10632, 17116, -10000]
logic_texture    avg=   707.0 n=21 [-10000, 11830, 8547, -10000, 32988, 12085, 15006, -7780, -9774, 8976, -6628, -2669, 5097, -7683, -773, -10000, -5442, -2151, -10000, -4253, 7471]
logic_value      avg=  -186.9 n=21 [-10000, 1808, 6910, -4078, 3609, 9127, 289, -10000, -5231, -10000, -10000, 4861, 3598, 17364, 812, -10000, -5002, 1542, -19, 11464, -978]
logic_exploit    avg= -2268.5 n=21 [11522, -7777, -10000, 14562, -1100, -5072, -5882, 2022, -10000, 9248, 400, -10000, 8935, -10000, -10000, 19622, -10000, -10000, -4118, -10000, -10000]
logic_risk       avg= -3102.0 n=21 [1155, -9361, -10000, 2696, -2500, -7734, 2990, -8685, -3270, -4963, -3850, 8152, 121, -4350, 5092, 18115, -10000, -10000, -8751, -10000, -10000]
logic_pot_odds   avg= -4623.3 n=21 [-182, 7003, -10000, 11124, -10000, -10000, -10000, -10000, -10000, 31968, -10000, -10000, 12998, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
logic_random     avg=-10000.0 n=24 [-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
```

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

## 阶段 4：补齐 A-J 缺口

对照你给出的 A-J 框架后，确认缺少两个独立 bot：

- B：Range 型逻辑。
- J：迭代调参型逻辑。

因此新增：

| Bot | 路径 | 逻辑 |
|---|---|---|
| `logic_range` | `docs/official-fullhouse-engine/bots/logic_range/bot.py` | 根据 preflop 行动、位置、下注尺度、street、`match_action_log` 推断对手 range 强弱，再调整 call/value/bluff |
| `logic_tuning` | `docs/official-fullhouse-engine/bots/logic_tuning/bot.py` | 把前面实验暴露的亏损点固化为阈值：收紧多人/湿牌/river 大注，保留低频 bluff 和 value/protection |

Validator：

```text
logic_range    PASS
logic_tuning   PASS
```

小规模 heads-up match，400 hands，seeds 1301、1302、1303：

| Bot | Opponent | Chip deltas | 平均 |
|---|---|---:|---:|
| `logic_range` | `template` | `300, 750, 150` | `400.0` |
| `logic_range` | `shark` | `9900, 150, -500` | `3183.3` |
| `logic_range` | `mybot` | `-1940, -2760, -2730` | `-2476.7` |
| `logic_tuning` | `template` | `600, 1150, 600` | `783.3` |
| `logic_tuning` | `shark` | `10000, -50, -690` | `3086.7` |
| `logic_tuning` | `mybot` | `-2004, -1666, -4929` | `-2866.3` |

阶段 4 的信号：

1. `logic_range` 和 `logic_tuning` 都能稳定通过 validator 和 match。
2. 两者对 `template` 小赢，对 `shark` 三 seed 平均为正，但对当前综合 `mybot` 落后。
3. 这说明 B/J 更适合作为主 bot 的模块，而不是直接替换 `mybot`。
4. 下一版主 bot 应该吸收 `logic_range` 的 range pressure 和 `logic_tuning` 的调参阈值，而不是把它们单独作为提交策略。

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

`logic_range`：
补齐 B 类 Range 型逻辑。它不猜对手具体两张牌，而是根据 raise 次数、下注压力、激进者位置、turn/river 大注、以及历史 aggression 估计对手 range 强度。range 越强，跟注所需 margin 越高，thin value 和 bluff 越少。

`logic_value`：
对 `mybot` 的 heads-up 小样本里表现最好，说明 value/protection 模块有实际价值。它的问题是过于诚实，独立运行时容易被会弃牌或会反击的策略压制。应该把它并入强牌下注和湿牌面保护下注。

`logic_position`：
单独强度一般，但位置逻辑仍然必要。它更像一个权重项：BTN/CO 放宽 open，SB/BB 谨慎，前位收紧，后位提高 c-bet 和 steal 频率。

`logic_exploit`：
潜力大，但当前实现太粗。`match_action_log` 可以帮助识别对手是否激进、是否经常 fold、是否喜欢大注，但样本很小时容易误判。下一版应该让 exploit 只做轻微参数修正，不要一票否决 equity 和 pot odds。

`logic_tuning`：
补齐 J 类迭代调参型逻辑。它没有在比赛时写文件或在线学习，而是把前面 match 观察到的亏损模式变成静态阈值：多人、湿牌、river、大注时提高 call margin；强牌保留 value/protection；draw 和 dry board bluff 保持低频。这是轻量 regret tuning 的合规实现。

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
3. `logic_range` 的 range pressure 修正
4. `logic_value` 的 value/protection sizing
5. `logic_texture` 的 board texture 修正
6. `logic_risk` 的 stack-off 和大注风控
7. `logic_tuning` 的静态 regret-tuned 阈值
8. `logic_balanced` 的混合频率
9. `logic_bluff` 的低频 fold-equity 进攻
10. `logic_position` 的位置权重
11. `logic_exploit` 的轻量对手画像
12. `logic_random` 只作为测试基线，不并入主策略

## 对下一版主 bot 的建议

不建议直接把 `mybot` 换成直接同桌测试第一的 `logic_balanced`。更好的路线是保留 `mybot` 的综合架构，然后吸收其他 bot 的强模块：

1. 用 `logic_pot_odds` 强化所有面对下注时的 call/fold 阈值。
2. 用 `logic_range` 根据位置、下注尺度和 street 调整对手 range 强度。
3. 用 `logic_value` 改进 top pair+、two pair+、trips+ 的 value bet 和 protection sizing。
4. 用 `logic_texture` 降低 wet/monotone/connected board 上的空气 bluff。
5. 用 `logic_risk` 限制 turn/river marginal hand 面对大注时的 stack-off。
6. 用 `logic_tuning` 把持续亏损 spot 变成静态阈值调整。
7. 从 `logic_balanced` 和 `logic_bluff` 引入少量有条件进攻，尤其是 dry board、后位、强 draw、有 blocker 的 spot。
8. 让 `logic_exploit` 只做小幅度调参，例如对明显 overfold 的对手增加小注 bluff，对明显 aggressive 的对手降低 marginal call。

一句话结论：`mybot` 是最适合继续开发的底盘；`logic_balanced` 和 `logic_bluff` 暴露了当前主 bot 攻击性不足；`logic_pot_odds`、`logic_range`、`logic_value`、`logic_texture`、`logic_risk`、`logic_tuning` 是下一版最应该合并进去的核心模块；`logic_random` 证明了无策略随机动作在这个比赛环境里几乎没有生存能力，即使禁止 all-in 也一样。
