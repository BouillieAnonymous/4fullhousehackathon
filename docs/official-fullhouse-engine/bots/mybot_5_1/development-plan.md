# MyBot 5.0 重构开发规划

## 1. 文档目标

本规划定义下一代 bot 的主架构、开发顺序和验收标准。

本次重构不沿用“继续给 4.x 打补丁”的开发方式，也不以 Stage 4 方案为依赖。4.x 仅作为问题样本和可复用代码来源：

- 可以复用：已验证的翻前范围表、合法动作构造、Monte Carlo 权益计算基础代码。
- 不直接继承：街道规则堆叠、固定默认值驱动的 exploit、无法由日志验证的画像字段。
- 新主干目标：`Range -> Equity -> Action EV -> RiskAdjustedEV -> Final Action`。

一句话目标：

```text
以对手范围为认知核心，以风险调整后的预期收益为动作选择核心，
通过态势感知和可验证的历史信息控制高风险投入。
```

## 2. 核心判断原则

### 2.1 牌力判断不是最终决策

手牌和公共牌首先用于分析：

- 当前成牌等级。
- 听牌与改善概率。
- blocker 和 unblocker。
- 牌面纹理，例如干燥、湿润、成对、同花或顺子压力。

强牌通常支持价值行动，弱牌通常降低继续投入意愿，但动作最终仍由对手范围、底池、筹码和 EV 决定。

### 2.2 推断对手 Range，而不是猜具体手牌

引擎不应试图判断“对手就是 `AK`”。

正确对象是带权重的范围：

```text
OpponentRange = {
    "AA":  weight,
    "KK":  weight,
    "AQs": weight,
    "flush_draws": weight,
    "bluffs": weight,
    ...
}
```

范围证据优先级：

```text
当前手行动与牌面证据 > 翻前位置和动作基础范围 > 可靠历史画像 > 风格标签
```

### 2.3 EV 决定值得做什么，风险层决定能否承受

```text
ActionEVEngine:
    这个动作从筹码期望上是否盈利？

RiskAssessor:
    在当前比赛态势、出局代价和模型不确定性下，
    是否值得承担这个盈利机会对应的风险？
```

风险层可以降低或拦截高风险候选，但不能自行发起一种没有经过 EV 评估的新策略。

### 2.4 短码不是简单保守

```text
短码弱牌 -> 减少边缘跟注和低质量大池投入
短码强牌 -> 使用明确的 shove/fold 或 rejam 逻辑，允许果断投入
```

风险管理的目标不是降低一切波动，而是避免无依据的高波动。

## 3. 总体架构

```mermaid
flowchart TD
    A["Game State"] --> B["StateParser / DecisionContext"]
    B --> C["MatchSituationModel<br/>筹码态势 / SPR / 领先落后 / 风险模式"]
    B --> D["OpponentModel<br/>长期历史画像 + 置信度"]
    B --> E["HeroHandAnalyzer<br/>牌力 / 听牌 / Blocker / 牌面"]
    B --> F["CurrentHandRangeUpdater<br/>本手行动推断 Range"]
    D --> F

    E --> G["EquityModel<br/>Hero vs Range 权益"]
    F --> G
    B --> H["CandidateActionGenerator<br/>合法动作与尺度"]
    C --> H

    G --> I["ActionEVEngine<br/>逐动作 ChipEV"]
    H --> I
    D --> J["StrategyAdapter<br/>Exploit / Mixed 修正"]
    I --> J

    C --> K["RiskAssessor<br/>风险预算 / 惩罚 / 硬拦截"]
    D --> K
    F --> K
    J --> K
    K --> L["ActionSelector<br/>RiskAdjustedEV 最大动作"]
    L --> M["LegalActionBuilder"]
    M --> N["Final Action"]
```

## 4. 单步决策流程

bot 每一次被调用时执行以下流程：

```mermaid
flowchart TD
    A["解析当前状态"] --> B["计算局面态势和风险模式"]
    B --> C["确定主要对手或多对手集合"]
    C --> D["读取可靠历史画像和置信度"]
    D --> E["建立位置与翻前动作基础 Range"]
    E --> F["按本手逐街行动和牌面更新 Range"]
    F --> G["分析我方牌力并计算 Equity"]
    G --> H["生成合法动作与若干下注尺度"]
    H --> I["计算每个动作 ChipEV"]
    I --> J["依据可信画像做有限策略修正"]
    J --> K["依据态势和风险预算计算 RiskAdjustedEV"]
    K --> L["高风险候选进行额外审计"]
    L --> M["输出合法最优动作"]
```

## 5. 职责分层

| 模块 | 主要输入 | 输出 | 明确不负责的事项 |
|---|---|---|---|
| `StateParser` | 引擎原始状态 | `DecisionContext` | 不做价值判断 |
| `MatchSituationModel` | 底池、筹码、人数、进度 | `MatchSituation` | 不判断对手手牌 |
| `OpponentModel` | 可观察历史日志 | `OpponentProfile` + `confidence` | 不编造 postflop 历史统计 |
| `TargetOpponentResolver` | 当前参与者和本手行动 | 主要对手或对手集合 | 不计算权益 |
| `RangePreflopModel` | 位置和翻前动作 | 基础 Range | 不使用河牌规则 |
| `CurrentHandRangeUpdater` | 当前手行动和牌面 | 更新后的 Range | 不直接选动作 |
| `HeroHandAnalyzer` | 手牌、公共牌 | 牌力特征 | 不代替范围权益 |
| `EquityModel` | 手牌、牌面、Range | `equity` | 不应用风险拦截 |
| `CandidateActionGenerator` | 合法动作、底池、筹码 | 候选动作集合 | 不决定胜负 |
| `ActionEVEngine` | 候选、equity、fold equity | `chip_ev` | 不按领先状态拦截 |
| `StrategyAdapter` | 可信画像、候选 EV | 尺度或频率修正 | 不绕过 EV 新建激进行动 |
| `RiskAssessor` | 候选 EV、态势、范围与置信度 | 风险修正评分/禁止原因 | 不独立发起 bluff/value |
| `ActionSelector` | 已评分候选 | 最终候选 | 不读取原始日志 |
| `LegalActionBuilder` | 最终候选和合法边界 | 引擎动作 | 不改变战略意图 |

## 6. 标准数据模型

### 6.1 DecisionContext

```text
DecisionContext
├── hand_id
├── street
├── hero_id / hero_seat / position
├── hero_cards / board
├── pot
├── amount_owed / current_bet / min_raise_to
├── hero_stack / bet_this_street
├── legal_actions / can_check
├── players / active_opponents
├── action_log              # 本手动作，逐街 Range 的核心证据
├── match_action_log        # 跨手历史，仅用于可验证画像
└── derived
    ├── effective_stack
    ├── spr
    ├── hero_was_preflop_aggressor
    └── board_texture
```

### 6.2 OpponentProfile

```text
OpponentProfile
├── hands_observed
├── vpip: Estimate(value, opportunities, confidence)
├── pfr: Estimate(value, opportunities, confidence)
├── threebet: Estimate(value, opportunities, confidence)       # 仅在机会可识别时启用
├── fold_to_open_or_3bet: Estimate(...)                         # 必须按机会类型拆分
├── style_hint: unknown / nit / tag / lag / station / maniac
└── confidence: low / medium / high
```

画像规则：

- 每一个概率字段必须同时记录正样本和负样本。
- 每一个动作比例必须定义“机会事件”，例如面对 open 才有 3bet 机会。
- 没有可靠数据来源的字段，不进入画像，不以常量伪装为学习结果。
- 样本量不足时输出低置信度，策略层和风险层应回退到基础策略。

### 6.3 MatchSituation

```text
MatchSituation
├── stack_bb
├── effective_stack_bb
├── pot_bb
├── spr
├── active_opponents
├── players_remaining
├── hero_chip_position
├── leader_gap_bb
├── deficit_to_average_bb
├── drawdown_from_peak_bb
├── hands_remaining_or_stage        # 引擎可提供时使用
├── elimination_pressure
└── risk_mode
    ├── normal
    ├── short_stack
    ├── protect_lead
    ├── critical_survival
    └── recovery
```

### 6.4 SelfRiskHistory

```text
SelfRiskHistory
├── initial_stack
├── current_stack
├── peak_stack
├── lowest_stack
├── drawdown_from_peak
├── high_risk_action_count
├── all_in_exposure_count
├── large_pot_exposure_count
└── risk_budget_consumed
```

自身历史只描述风险暴露和筹码态势，不描述“情绪”：

- 不使用“最近连续输牌所以我要追回”。
- 不使用“刚赢过大池所以可以随便进攻”。
- 可以使用“已经从峰值回撤过多，因此边缘深码投入的风险预算下降”。

### 6.5 OpponentRange

```text
OpponentRange
├── primary_opponent_id
├── base_range
├── weighted_combos
├── update_events
│   ├── preflop_open / call / threebet / fourbet
│   ├── flop_check / bet / call / raise
│   ├── turn_barrel / raise / all_in
│   └── river_bet / raise / all_in
├── range_strength_summary
└── confidence
```

### 6.6 ActionEvaluation

```text
ActionEvaluation
├── action_type
├── amount
├── equity
├── fold_probability
├── chip_ev
├── strategy_adjustment
├── variance_penalty
├── bust_penalty
├── uncertainty_penalty
├── multiway_penalty
├── situation_adjustment
├── risk_adjusted_ev
├── blocked: bool
└── reasons
```

## 7. 数据来源与可靠性约束

当前官方本地引擎的 `match_action_log` 只提供跨手动作的有限信息，没有可依赖的 `street`、牌面和下注时底池字段。因此：

| 数据 | 来源 | 是否可用于决策 |
|---|---|---|
| 当前手牌、公共牌、街道、底池、自己筹码 | 当前 `state` | 可以 |
| 当前手行动轨迹 | `action_log` | 可以，必须用于动态 Range |
| 历史首个自愿行动形成的 VPIP/PFR | `match_action_log` | 可以，需正确统计机会与负样本 |
| 历史逐街 c-bet、fold-to-cbet、river bluff | 当前日志不支持 | 不可以 |
| 历史下注尺度与 pot ratio | 当前日志不支持 | 不可以 |

设计约束：

```text
如果竞赛运行环境不保证提供某项字段，该字段不得成为提交 bot 的关键依赖。
```

## 8. 主要对手识别

4.3 的结构只在对手是翻前进攻者时读取画像，无法处理“英雄 open，对手 call，英雄翻后继续行动”的常见底池。新结构需要单独的 `TargetOpponentResolver`。

识别优先级：

| 局面 | 主要对手 |
|---|---|
| 对手 open，我方跟注或防守 | 翻前加注者 |
| 我方 open，对手单人 call | 跟注者 |
| 我方 3bet，对手 call | 跟注 3bet 的对手 |
| 对手翻后 raise | 当前 raise 者优先 |
| 多人池无人主动进攻 | 维护多对手 Range，不强行选择单一画像 |

要求：

- 每条 Range 都必须标记对应的对手。
- 英雄主动进攻时同样能够使用主要跟注者的历史画像。
- 多人池权益计算和风险惩罚不能退化为单挑假设。

## 9. Range 建模逻辑

### 9.1 翻前基础范围

基础范围由位置和可观察动作决定：

```text
位置 RFI -> open range
面对 open 的 call -> call-vs-open range
面对 open 的 raise -> threebet range
面对 3bet 的 raise/all-in -> fourbet 或 jam range
```

历史画像只改变边缘组合权重：

```text
紧手对手 open -> 减少边缘 open combos 权重
松凶对手 open -> 保留较宽 range
低置信度画像 -> 减少修正幅度
```

### 9.2 当前手逐街更新

这是 5.0 与 4.3 最重要的结构区别。

```mermaid
flowchart LR
    A["Position + Preflop Action<br/>Base Range"] --> B["Flop Action Update"]
    B --> C["Turn Action Update"]
    C --> D["River Action Update"]
    E["Board Texture"] --> B
    E --> C
    E --> D
    F["Opponent Profile Confidence"] --> B
    F --> C
    F --> D
```

初期实现可用规则化权重更新，而不是立刻做复杂机器学习：

| 当前手事件 | Range 更新方向 |
|---|---|
| `flop check` | 保留整体范围，小幅减少强主动价值权重 |
| `flop bet` | 增加成牌、强听牌、合理 c-bet 空气权重 |
| `flop raise` | 明显增加强牌与强听牌，减少纯空气 |
| `turn barrel` | 删除部分无改善空气 |
| `turn raise` | 明显收窄范围 |
| `turn all-in` | 强价值和高权益听牌为主 |
| `river small bet` | 价值与阻断下注混合 |
| `river large bet/raise` | 强价值和受控 bluff 组合 |
| `river all-in` | 极强价值主导，bluff 权重受画像与 blocker 限制 |

### 9.3 Range 置信度

Range 不仅要有内容，还要有不确定性：

```text
confidence = f(
    historical_profile_sample_size,
    current_hand_action_strength,
    number_of_opponents,
    street_reached
)
```

当前手出现强信号，例如 turn all-in，即使历史画像不足，Range 强度置信度也可以提高；多人池和无主动行动局面则应降低置信度。

## 10. HeroHandAnalyzer 与 EquityModel

`HeroHandAnalyzer` 输出：

```text
HeroHandFeatures
├── made_hand_rank
├── draw_type
├── nut_potential
├── blocker_features
├── board_interaction
└── showdown_strength_hint
```

`EquityModel` 负责：

- 使用我方手牌、公共牌和对手加权 Range 计算胜率。
- 多人池时支持多个 Range 或合理近似。
- 提供缓存，避免同一状态重复 Monte Carlo。
- 按街道控制模拟次数，河牌优先保证精度。

它不负责：

- 选择下注尺寸。
- 判断领先保护。
- 通过固定风格标签直接改变动作。

## 11. 动作候选与 EV 引擎

### 11.1 候选动作生成

每次只生成合法且有意义的候选：

```text
fold
check
call
bet_small / bet_medium / bet_large
raise_small / raise_medium / raise_large
all_in
```

候选尺度不应无限扩张。第一版建议：

| 场景 | 初始候选尺度 |
|---|---|
| 翻牌主动下注 | 33% pot, 60% pot |
| 转牌主动下注 | 50% pot, 75% pot |
| 河牌价值或诈唬 | 50% pot, 80% pot, all-in 在合理 SPR 下 |
| 面对下注 raise | 最小合法 raise, 2.5x, all-in 在强候选下 |

### 11.2 ChipEV

以当前决策点作为基准：

```text
EV(fold) = 0

EV(check) = showdown_or_future_street_value

EV(call) =
    equity * current_pot
    - (1 - equity) * call_cost

EV(bet_or_raise) =
    fold_probability * current_pot
    + call_probability * EV_when_called
    + reraise_probability * EV_when_reraised
```

第一版不能可靠估计所有分支时，应保持模型保守：

- `fold_probability` 仅在有可靠当前手证据或可信画像时修正。
- 对手会加注的风险在大额 bluff 中必须被保留。
- 不因缺失历史 postflop 数据而夸大 fold equity。

### 11.3 StrategyAdapter

`StrategyAdapter` 在 EV 层之后、风险层之前运作。

它允许：

- 对 `Calling Station` 提高明确价值下注尺度。
- 对高置信度 `Nit` 增加小尺度偷取候选的权重。
- 对高置信度 `Maniac` 放宽强 bluff-catch 的频率。
- 在 EV 接近的候选间执行 mixed frequency。

它不允许：

- 直接跳过 EV 生成大额 bluff。
- 以低置信度画像改变 all-in 决策。
- 将默认常量当成对手历史行为证据。

## 12. 态势感知模型

### 12.1 为什么必须单独建模

同样的 `ChipEV > 0` 动作，在不同筹码态势下不具有相同价值：

- 已大幅领先时，边缘高波动收益可能不值得承担翻车代价。
- 已落后但仍有操作空间时，不能无依据地增大波动。
- 已接近被盲注耗尽时，合理的强牌 shove 比继续等待更安全。
- 多人池深码河牌的大额投入，需要比单挑短码翻前更严格的审计。

因此，态势感知不是附属规则，而是风险调整评分的输入模型。

### 12.2 风险模式

| `risk_mode` | 识别依据示例 | 决策倾向 |
|---|---|---|
| `normal` | 筹码中等、无极端压力 | 主要按 EV 选择 |
| `protect_lead` | 明显领先，回撤代价高 | 降低边缘高波动投入 |
| `recovery` | 落后但仍有可操作筹码 | 允许正 EV 的适度进攻 |
| `short_stack` | 有效筹码较短 | 使用专门 shove/fold 模型 |
| `critical_survival` | 接近出局或失去操作空间 | 严控边缘 call/bluff，强牌可果断投入 |

风险模式不是绝对开关，而是评分和门槛的上下文。

### 12.3 自身历史如何进入态势感知

| 情况 | 正确的风险层调整 | 不允许的解释 |
|---|---|---|
| 已大幅领先 | 降低边缘 all-in、超大 bluff、薄价值大池 | “领先所以永远不打大池” |
| 已严重落后 | 允许正 EV 且有足够权益的高波动动作 | “落后所以随便推” |
| 接近出局阈值 | 严格控制边缘 call 与无依据大额 bluff | “快输了所以只 fold” |
| 短码 | 切换到清晰的 shove/fold 审计 | “筹码少就总保守” |
| 从峰值明显回撤 | 检查风险预算和边缘大池投入 | “刚输了所以要收手或追损” |
| 连续大额暴露 | 审计策略是否持续过高波动 | “连输代表下一手一定会输” |

核心边界：

```text
历史数据决定当前可以承受多少风险，不直接决定这一手应该打什么牌。
```

### 12.4 对手信息如何进入态势感知

对手信息已经进入 Range 和 EV 层，风险层只处理剩余的不确定性和极端风险：

| 信息 | EV/Range 层用途 | Risk 层用途 |
|---|---|---|
| 对手 tight/aggressive 行为 | 调整组合权重和 fold/call 假设 | 面对极强行动时设置额外安全边际 |
| 对手画像样本量 | 决定修正幅度 | 低置信度时惩罚大额 exploit |
| 对手当前手 raise/all-in | 立即收窄 Range | 检查深码或出局风险投入 |
| 多人对手范围 | 计算多方权益 | 提高边缘大额动作门槛 |

防止双重惩罚：

```text
如果紧手对手的强行动已经通过 Range 收窄降低了 equity，
RiskAssessor 只应对高不确定性或出局代价额外计价，
不能再次无限放大“他很紧”的惩罚。
```

## 13. RiskAssessor 设计

### 13.1 风险调整评分

```text
RiskAdjustedEV(action)
    = ChipEV(action)
    - VariancePenalty(action, situation)
    - BustPenalty(action, effective_stack, elimination_pressure)
    - UncertaintyPenalty(action, range_confidence, profile_confidence)
    - MultiwayPenalty(action, active_opponents)
    - LeadProtectionPenalty(action, risk_mode)
    + RecoveryBonus(action, risk_mode)
```

各项含义：

| 项 | 用途 |
|---|---|
| `VariancePenalty` | 对大底池、深码、低把握投入计价 |
| `BustPenalty` | 对可能出局或丧失操作空间的投入计价 |
| `UncertaintyPenalty` | 对画像和 Range 置信度低时的大动作计价 |
| `MultiwayPenalty` | 多人池中提高边缘投入要求 |
| `LeadProtectionPenalty` | 领先时减少边缘高波动动作 |
| `RecoveryBonus` | 落后时允许明确正 EV 的合理波动 |

### 13.2 高风险动作二次审计

以下候选必须进入额外审核：

```text
all-in
投入超过有效筹码设定比例的 call
投入超过底池或有效筹码设定比例的 bet/raise
多人池中的 raise
转牌或河牌大额 bluff
低置信度画像驱动的 exploit
```

```mermaid
flowchart TD
    A["ChipEV 较优候选"] --> B{"高风险动作?"}
    B -- "否" --> G["保留候选"]
    B -- "是" --> C["重新核查 Equity 与 Range 强度"]
    C --> D["核查 Range/Profile 置信度"]
    D --> E["核查 SPR / 有效筹码 / 多人池 / risk_mode"]
    E --> F{"安全边际充足?"}
    F -- "是" --> G
    F -- "否" --> H["阻止或降级候选"]
```

### 13.3 硬拦截的边界

首版允许的硬拦截：

- 深码河牌低权益大额 raise 或 all-in bluff，且没有可靠 blocker/弃牌依据。
- 多人池中低于明确权益门槛的大额 raise。
- 低置信度画像单独驱动的超大 exploit。
- 明显领先态势下的边缘出局风险动作。

首版不得硬拦截：

- 短码下明确正 EV 的强牌 shove。
- 已由可靠 Range 和 Equity 支持的价值 all-in。
- 单纯因为最近发生过亏损而禁止动作。

## 14. 推荐目录结构

```text
bots/mybot_5_0/
├── bot.py
├── config.py
├── core/
│   ├── context.py
│   ├── actions.py
│   ├── situation.py
│   └── history.py
├── models/
│   ├── opponent.py
│   ├── target_opponent.py
│   ├── range_preflop.py
│   ├── range_current_hand.py
│   ├── hero_hand.py
│   └── equity.py
├── decision/
│   ├── candidates.py
│   ├── ev_engine.py
│   ├── strategy_adapter.py
│   ├── risk_assessor.py
│   └── selector.py
├── diagnostics/
│   ├── trace.py
│   └── metrics.py
└── tests/
    ├── test_context.py
    ├── test_situation.py
    ├── test_opponent_model.py
    ├── test_target_opponent.py
    ├── test_range_updates.py
    ├── test_equity.py
    ├── test_ev_engine.py
    ├── test_strategy_adapter.py
    ├── test_risk_assessor.py
    └── test_end_to_end_decisions.py
```

`bot.py` 只负责组装和调用链：

```text
parse -> situation -> profiles -> target/range -> equity
      -> candidates -> chip EV -> strategy adjustment
      -> risk assessment -> selection -> legal action
```

## 15. 开发阶段与交付标准

### 阶段 0：冻结旧路线与建立诊断基线

目标：

- 保留 4.0 至 4.3 为对照版本。
- 固定一套复现实验池与 seeds。
- 不再把新逻辑直接堆入 4.3。

交付：

- 统一评测脚本。
- 版本对照结果表。
- 失败手牌 trace 格式。

### 阶段 1：上下文与态势感知

实现：

- `DecisionContext`
- `MatchSituationModel`
- `SelfRiskHistory`
- `risk_mode` 分类

验收：

- SPR、有效筹码、多人池、短码、领先/落后模式单测通过。
- 不依赖日志不存在的字段。

### 阶段 2：可靠画像与目标对手

实现：

- `OpponentModel`
- 机会事件和正/负样本统计
- `TargetOpponentResolver`
- 置信度输出

验收：

- 9 fold + 1 raise 的玩家不会被判为激进玩家。
- 英雄 open、对手 call 后，翻后可选中跟注者。
- `fold_to_open` 与 `fold_to_3bet` 不混用。

### 阶段 3：翻前和逐街 Range

实现：

- 基础翻前 Range
- `CurrentHandRangeUpdater`
- 权重变化 trace

验收：

- turn raise/all-in 后范围强度明显提升。
- 河牌大额动作不会仍使用原始宽 open range。
- 历史画像置信度低时，Range 修正幅度受限。

### 阶段 4：权益与统一 EV

实现：

- `HeroHandAnalyzer`
- `EquityModel`
- `CandidateActionGenerator`
- `ActionEVEngine`

验收：

- 相同牌面面对更强 Range 时 equity 单调下降。
- value、call、bluff 的方向性测试通过。
- 每个候选可输出可追踪的 EV 分解。

### 阶段 5：策略修正与混合频率

实现：

- `StrategyAdapter`
- 有条件的频率抽样和尺度调整

验收：

- station 不会提高 bluff 频率。
- nit exploit 只在画像可信且 EV 支持时发生。
- 频率调整在采样前生效。

### 阶段 6：RiskAssessor 与态势门槛

实现：

- 风险调整公式
- 高风险动作审计
- 风险模式参数

验收：

- 大幅领先时边缘河牌全下可被降级。
- 短码强牌 shove 不被错误阻拦。
- 低置信度大额 exploit 被增加惩罚。
- 多人池边缘大额 raise 门槛提高。

### 阶段 7：端到端评测与参数调优

实现：

- validator 接入。
- 测试池、Pav 对照和回归分析。
- 关键失败手牌 trace 输出。

验收：

- 收益不是唯一指标。
- 不接受以显著增加 bust 或大额损失换取偶然总收益的版本。

## 16. 必须覆盖的测试场景

| 类别 | 场景 | 期望 |
|---|---|---|
| 画像 | 9 fold + 1 raise | 输出紧倾向且置信度有限 |
| 画像 | 面对 open fold 与面对 3bet fold | 分别记入正确机会类型 |
| 目标对手 | 英雄 open、对手 call | 翻后目标是跟注者 |
| Range | 对手 flop raise | 强牌和强听牌权重上升 |
| Range | 对手 turn all-in | Range 显著收窄 |
| Equity | 同手牌面对宽/窄强范围 | 面对强范围 equity 降低 |
| EV | 对 station 的空气牌河牌 | 大 bluff 不应由风格常量自动产生 |
| EV | value hand 面对 station | 允许更大价值尺度 |
| 态势 | 已大幅领先，边缘正 EV all-in | 风险修正后可降级 |
| 态势 | 严重落后但强正 EV 机会 | 不应过度保守 |
| 态势 | 短码强牌 | 支持 shove |
| 风险 | 低置信度画像驱动大 bluff | 施加不确定性惩罚或禁止 |
| 风险 | 深码多人池边缘 raise | 提高权益门槛 |
| 回归 | 所有输出动作 | 始终合法且不超筹码 |

## 17. 评测指标与发布门槛

每次评测应至少记录：

```text
total_delta
median_delta
positive_rate
bust_count
collapse_count
loss_2000_count
raise_fold_big_loss_count
all_in_loss_count
opponent_pool breakdown
error_count / timeout_count
```

版本晋级建议门槛：

| 门槛 | 要求 |
|---|---|
| 正确性 | validator 通过，行为单测与回归测试通过 |
| 合法性 | 无非法动作和异常回退增加 |
| 稳定性 | bust、大额损失不得因总收益偶然增加而明显恶化 |
| 对照性 | 对基础池、强池、Pav 池分别报告，不只看聚合总分 |
| 可解释性 | 高额损失手牌能够输出 Range、EV、Risk 选择原因 |

## 18. 与 Pav 的学习边界

应学习的能力：

- 当前手逐街行动驱动的动态 Range。
- 牌面相关的范围收窄。
- 河牌对价值/诈唬结构和 blocker 的处理。
- 高精度后街 equity 验证。

不直接复制的部分：

- 依赖本引擎并不可靠提供的历史事件字段。
- 与新模块边界冲突的集中式规则堆叠。
- 无法由测试和 trace 说明原因的参数组合。

我们的目标不是复刻 Pav 的文件结构，而是将其有效的牌理能力纳入清晰、可测试的模块架构。

## 19. 最终开发主线

```mermaid
flowchart LR
    A["可靠 Context"] --> B["态势感知与风险预算"]
    B --> C["可靠历史画像与目标对手"]
    C --> D["当前手动态 Range"]
    D --> E["Equity"]
    E --> F["统一 Action EV"]
    F --> G["有限 Exploit / Mixed"]
    G --> H["RiskAdjustedEV 审计"]
    H --> I["行为测试与对局评测"]
```

5.0 的第一个实现里程碑不是赢过所有对手，而是做到：

```text
每个大额动作都能回答：
我认为对手可能有什么牌？
这个动作的 ChipEV 来自哪里？
当前态势为什么允许承担这份风险？
如果被拦截，具体是哪一项风险超过预算？
```

只有这条链路可靠后，调参和对抗优化才有稳定价值。
