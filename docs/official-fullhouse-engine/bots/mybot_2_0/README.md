# MyBot 2.0: Continuous Decision Engine

## 1. 为什么重写 2.0

MyBot 2.0 是新的正式开发路线，不是继续修 `mybot_v_final`，也不是复制 Pav。旧 bot 在大量实战测试中积累了有效经验，但主体仍然是 if/else、硬阈值和离散判断；这让策略能快速迭代，却很难解释某个动作到底来自哪个连续因素，也很难做参数 sweep 和 A/B 归因。

2.0 的目标是建立一个可调、可测、可解释、可 sweep 的 continuous decision engine。第一版先把策略主干从“阈值触发动作”改成“连续特征 -> 连续评分 -> softmax 概率策略 -> 少量灾难兜底”，后续再接 validator、CRN、sweep 和 Swiss validation。

## 2. 总架构

```text
state
↓
parse_state
↓
extract_features
↓
build_decision_vector
↓
build_opponent_profile
↓
score_actions
↓
softmax probability policy
↓
sample_action_deterministically
↓
hard_safety_filter
↓
sizing_engine
↓
legalize_action
↓
action
```

`decide()` 只做流程控制。策略信息先进入 `features` 和 `decision_vector`，动作由 `score_actions()` 和 `softmax()` 产生，极端风险由 `hard_safety_filter()` 兜底，下注大小由 `sizing_engine()` 统一处理。

## 3. 与旧 bot 的区别

旧 bot：

```text
大量 if/else
硬阈值
离散判断
难以调参
难以做 A/B 归因
```

2.0：

```text
连续特征
连续评分
softmax 概率策略
少量 hard safety
CONFIG 权重化
方便 sweep
```

旧的 `mybot_v_final` / `mybot_value_risk_v3` 仍然保留为 baseline。2.0 在完成 validator、smoke test、CRN A/B 和 Swiss validation 前，不替代旧 baseline 的提交地位。

## 4. 与 Pav 的关系

2.0 不复制 Pav 代码。它学习的是 Pav 的工程方法：Config / CRN / sweep / validation。第一版也不直接做 90 参数大 Config，而是先用连续评分概率策略建立一个小而清楚的可调框架。

后续要做的是把 2.0 放进同一套客观验证流程里，与旧 bot、Pav threat pool 和 heldout pool 做对比，而不是把某个强 bot 的策略形状搬过来。

## 5. 核心数据结构概览

- `parsed_state`: 从官方 state 中提取的基础字段、座位、筹码、公共牌、行动日志和合法性信息。
- `features`: 原始与半加工特征，包括 pot odds、pressure、equity、made hand、draw、board risk、river risk 等。
- `decision_vector`: action scoring 的主要输入，字段尽量归一到 0-1。
- `opponent_profile`: 从 `match_action_log` 估计的连续对手倾向。
- `action_scores`: `fold` / `call` / `raise_small` / `raise_big` 的连续分数。
- `action_probs`: softmax 后的动作概率。
- `raw_intent`: deterministic RNG 从概率分布里抽到的原始意图。
- `safe_intent`: hard safety 修正后的意图。
- `sized_action`: 加入下注大小后的动作字典。

## 6. decision_vector 字段说明

| 字段 | 范围 | 含义 | 用途 |
|---|---:|---|---|
| `pot_odds` | 0-1 | 跟注所需 equity 门槛 | call/fold 评分 |
| `pressure` | 0-1 | 当前下注压力，结合 pot odds 和 stack risk | fold/call 风险 |
| `stack_risk` | 0-1 | 本次投入占可用筹码比例 | fold/call/raise 风险 |
| `spr_score` | 0-1 | 低 SPR 越接近 1 | commitment 风险 |
| `equity` | 0-1 | vs random opponents 的近似胜率 | call/value 核心 |
| `hand_strength` | 0-1 | 成牌强度或 preflop strength | value 与 safety |
| `draw_strength` | 0-1 | 听牌与半诈唬潜力 | call/raise 辅助 |
| `showdown_value` | 0-1 | 摊牌价值 | call 与 missed draw safety |
| `hand_fragility` | 0-1 | 手牌脆弱度 | fold 风险 |
| `nut_potential` | 0-1 | 接近 nuts 或可发展成 nuts 的潜力 | raise_big/value |
| `value_confidence` | 0-1 | 价值下注置信度 | raise 和 sizing |
| `board_risk` | 0-1 | 综合牌面湿度与危险度 | bluff 降权、保护下注 |
| `flush_risk` | 0-1 | 同花风险 | board risk 子项 |
| `straight_risk` | 0-1 | 顺子风险 | board risk 子项 |
| `paired_risk` | 0-1 | paired board / full house 风险 | board risk 子项 |
| `high_card_score` | 0-1 | 公共牌高张程度 | texture 与 nut potential |
| `street_risk` | 0-1 | street 越后、牌面越湿风险越高 | fold/raise 调整 |
| `river_risk` | 0-1 | river 面对压力与危险牌面的风险 | safety |
| `missed_draw_risk` | 0-1 | river 错过听牌且摊牌价值低的风险 | river safety |
| `multiway_risk` | 0-1 | 多人底池风险 | fold/raise 调整 |
| `position_score` | 0-1 | 简化位置分数 | call/raise 调整 |
| `villain_aggression` | 0-1 | 对手加注/all-in 倾向 | call bluff-catch 调整 |
| `villain_station` | 0-1 | 对手跟注倾向 | bluff 降权、value sizing |
| `villain_tightness` | 0-1 | 对手弃牌倾向 | fold equity proxy |

## 7. action scoring

`score_actions()` 输出：

```python
{
    "fold": float,
    "call": float,
    "raise_small": float,
    "raise_big": float,
}
```

简化结构：

```text
risk_score =
  pressure + stack_risk + board_risk + hand_fragility
  + multiway_risk + street_risk + missed_draw_risk
  - equity - hand_strength

pot_odds_value = max(0, equity - pot_odds)

fold_equity_proxy =
  villain_tightness + position_score + board_risk + street_risk
  - villain_station - multiway_risk
```

`fold_score` 随风险、压力、stack_risk、board_risk、hand_fragility、missed_draw_risk 和 multiway_risk 增加而增加，随 equity、hand_strength、position_score 增加而降低。

`call_score` 随 equity、pot_odds_value、showdown_value、draw_strength 增加而增加，随 risk_score、pressure、stack_risk 增加而降低。

`raise_small_score` 和 `raise_big_score` 共享 `raise_base`。`raise_big` 额外要求更高的 `value_confidence` 和 `nut_potential`，并被 board risk、multiway risk、stack risk 更强地压制。

## 8. softmax / temperature

`softmax(scores, temperature)` 把连续分数转成概率分布。temperature 越低，策略越接近 deterministic；temperature 越高，动作越随机。

2.0 使用 deterministic RNG，而不是全局完全随机。seed 来自 `hand_id`、座位、street、action log 长度、手牌、公共牌和固定 salt。同一个局面尽量复现，方便 CRN A/B、sweep 和回归定位。

概率层会应用 `min_action_prob` 和 `max_raise_prob`。`max_bluff_prob` 主要通过 raise score 降权与 hard safety 限制低价值 bluff raise，避免第一版过度诈唬。

## 9. hard_safety_filter

连续策略是主策略，`hard_safety_filter()` 只处理灾难场景，不承担主要策略判断。

兜底包括：

- 非法动作修正：`can_check=True` 时 fold 改成 check/call family；不能 raise 时退回 call/check/fold。
- all-in facing：equity 不足 `pot_odds + safety_allin_buffer` 时强制 fold/check fallback。
- river missed draw：river 错过听牌、showdown value 很低且压力高时不允许 call/raise。
- 高 stack risk：air / marginal hand 面对过高 stack risk 时不允许继续投入。
- raise safety：hand_strength 太低且 draw_strength 不够时禁止 raise；multiway + high board risk 时降低 bluff raise。

## 10. sizing_engine

`sizing_engine()` 把 `fold` / `call` / `raise_small` / `raise_big` 转成合法动作字典。

规则：

- raise amount 是 total bet，不是 raise-by。
- `raise_small` 在 `size_small` 和 `size_medium` 之间插值。
- `raise_big` 使用 `size_large`。
- value confidence 高时使用 `size_value_multiplier`。
- bluff line 使用 `size_bluff_multiplier` 控制投入。
- wet board value/protection 使用 `size_wet_board_protection` 增加 sizing。
- station opponent 下 value line 使用 `size_station_value_boost` 增加 sizing。
- 不低于 `min_raise_to`，不超过 `stack + bet_this_street`；接近全压时返回 `all_in`。

## 11. 第一版不做什么

```text
不做实时 GTO/CFR
不做神经网络主策略
不做完整 169 preflop chart
不做复杂 range-vs-range
不引入 PyTorch/TensorFlow
不改 engine/sandbox
```

## 12. 后续调参路线

```text
Phase 1: validator + smoke test
Phase 2: vs old best bots
Phase 3: CRN pair compare
Phase 4: small random sweep
Phase 5: Pav threat pool
Phase 6: objective Swiss validation
```

后续需要补：

```text
scripts/run_crn_pair_compare.py
scripts/sweep_rebuild_params.py
```

第一轮 sweep 优先调：

```text
temperature
fold_w_risk
fold_w_pressure
call_w_equity
call_w_risk
raise_w_value_confidence
raise_w_board_risk
max_bluff_prob
max_raise_prob
safety_allin_buffer
size_small
size_medium
size_large
```
