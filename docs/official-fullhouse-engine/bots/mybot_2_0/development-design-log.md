# MyBot 2.0 Development & Design Log

## 1. 当前版本状态

```text
Version: 2.0-alpha
Bot path: docs/official-fullhouse-engine/bots/mybot_2_0/bot.py
Status: initial implementation
Main idea: continuous decision vector + softmax action policy + hard safety filter
```

2.0-alpha 的目标是建立新的 continuous decision engine 主干。它不是 `mybot_v_final` 的补丁，也不是 Pav 代码复制，而是为后续 validator、CRN、sweep 和 Swiss validation 准备一个可解释、可调参的程序结构。

## 2. 文件结构

```text
docs/official-fullhouse-engine/bots/mybot_2_0/bot.py
docs/official-fullhouse-engine/bots/mybot_2_0/README.md
docs/official-fullhouse-engine/bots/mybot_2_0/development-design-log.md
README.md
docs/bot-technology-map.md
```

## 3. 程序模块设计

### decide()

输入：官方 `game_state: dict`。

输出：合法 action dict。

核心职责：执行固定 pipeline：parse -> feature -> profile -> vector -> score -> softmax -> deterministic sample -> safety -> sizing -> legalize。

不应该做什么：不塞大量策略 if/else，不直接写主策略阈值，不做 I/O，不 print，不调用外部进程。

### parse_state()

输入：官方 state。

输出：`parsed_state`。

核心职责：提取 street、座位、筹码、pot、owed、hole cards、board、players、action logs、can_raise 等基础字段。

不应该做什么：不评估牌力，不决定动作。

### extract_features()

输入：原始 state、`parsed_state`、`CONFIG`。

输出：`features`。

核心职责：计算基础和半加工特征，包括 pressure、pot odds、stack risk、equity、made strength、draw strength、board texture、street risk、missed draw risk。

不应该做什么：不直接选择 fold/call/raise。

### build_decision_vector()

输入：`features`、`opponent_profile`、`CONFIG`。

输出：扁平 `decision_vector`。

核心职责：把 action scoring 需要的连续字段归一化到 0-1，并计算 `risk_score`、`pot_odds_value`、`fold_equity_proxy`。

不应该做什么：不生成 action，不做 sizing。

### build_opponent_profile()

输入：state、`parsed_state`、`CONFIG`。

输出：`opponent_profile`。

核心职责：从 `match_action_log` 按当前对手 bot_id / seat 统计 raise/call/fold/all_in 倾向。

不应该做什么：不让 profile 主导策略；样本少时返回保守默认值。

### score_actions()

输入：`decision_vector`、`features`、`opponent_profile`、`CONFIG`。

输出：`action_scores`。

核心职责：用连续权重计算 `fold`、`call`、`raise_small`、`raise_big` 分数。

不应该做什么：不直接返回 engine action，不做最终合法性处理。

### softmax()

输入：`action_scores`、temperature。

输出：`action_probs`。

核心职责：用 overflow-safe softmax 生成概率，并应用最小动作概率与最大加注概率限制。

不应该做什么：不使用全局随机，不读取 state。

### sample_action_deterministically()

输入：`action_probs`、state、`CONFIG`。

输出：`raw_intent`。

核心职责：用 deterministic seed 采样，使同一局面尽量可复现。

不应该做什么：不依赖全局 `random` 状态。

### hard_safety_filter()

输入：`raw_intent`、`decision_vector`、`features`、`opponent_profile`、`CONFIG`。

输出：`safe_intent`。

核心职责：只处理灾难场景：非法 raise、all-in facing、river missed draw、高 stack risk、低质量 raise。

不应该做什么：不替代主策略，不重新写成大量硬阈值主 bot。

### sizing_engine()

输入：`safe_intent`、`decision_vector`、`features`、state、`CONFIG`。

输出：`sized_action`。

核心职责：把 raise intent 转换成 total bet amount，处理 value sizing、bluff sizing、wet board protection、station value boost。

不应该做什么：不绕过 `legalize_action()`。

### legalize_action()

输入：`sized_action`、state。

输出：最终合法 action dict。

核心职责：保证动作在 `fold` / `check` / `call` / `raise` / `all_in` 中，raise amount 是 total bet，且符合 min/max 约束。

不应该做什么：不改变策略分数。

### estimate_equity()

输入：state、`parsed_state`、`CONFIG`、preflop strength、made strength。

输出：0-1 equity。

核心职责：preflop 用 strength proxy；postflop 用 eval7 Monte Carlo 近似 vs random opponents，并按 multiway 降低样本数保证速度。

不应该做什么：不做复杂 range-vs-range，不做外部数据读取。

### board texture helpers

输入：board。

输出：flush risk、straight risk、paired risk、monotone risk、high card score、low connected score、board risk。

核心职责：把牌面危险度连续化。

不应该做什么：不直接决定动作。

### hand strength helpers

输入：hole cards、board。

输出：made strength、showdown value、nut potential 等上游组件。

核心职责：用 eval7 和轻量 rank/kicker 逻辑得到连续牌力。

不应该做什么：不做完整 solver。

### deterministic rng helpers

输入：state、salt、label。

输出：稳定 seed。

核心职责：为 equity MC 和 action sampling 提供可复现随机性。

不应该做什么：不使用进程级全局随机状态作为策略源。

## 4. 数据结构设计

### parsed_state

```python
{
    "street": "flop",
    "street_index": 1,
    "seat": 0,
    "hero": {...},
    "players": [...],
    "active_players": [...],
    "opponents": [...],
    "hole_cards": ["As", "Kh"],
    "board": ["7s", "Td", "2h"],
    "pot": 300,
    "owed": 0,
    "stack": 9850,
    "current_bet": 0,
    "min_raise_to": 100,
    "can_check": True,
    "bet_this_street": 0,
    "can_raise": True,
}
```

### features

```python
{
    "equity": 0.0,
    "made_strength": 0.0,
    "draw_strength": 0.0,
    "pressure": 0.0,
    "pot_odds": 0.0,
    "stack_risk": 0.0,
    "board_risk": 0.0,
    "missed_draw_risk": 0.0,
}
```

### decision_vector

```python
{
    "risk_score": 0.0,
    "hand_strength": 0.0,
    "board_risk": 0.0,
    "pot_odds_value": 0.0,
    "fold_equity_proxy": 0.0,
}
```

### opponent_profile

```python
{
    "action_count": 0,
    "villain_aggression": 0.0,
    "villain_station": 0.0,
    "villain_tightness": 0.0,
}
```

### action_scores

```python
{
    "fold": 0.0,
    "call": 0.0,
    "raise_small": 0.0,
    "raise_big": 0.0,
}
```

### action_probs

```python
{
    "fold": 0.0,
    "call": 0.0,
    "raise_small": 0.0,
    "raise_big": 0.0,
}
```

## 5. 算法结构

`preflop_strength`：由 pair strength、high card strength、suited、connectedness、gap penalty、position_score、pressure penalty、stack_risk penalty 组成，不使用完整 169 hand chart。

`board_risk`：由 flush_risk、straight_risk、paired_risk、monotone_risk、low_connected_score 加权得到。

`hand_strength`：postflop 用 eval7 handtype 映射到 0-1，并加入轻量 kicker 调整；preflop 用 `preflop_strength`。

`draw_strength`：由 flush draw、straight draw、overcards 连续组合；river 归零。

`showdown_value`：由 equity、made_strength、overcards_score 组合，表示可摊牌价值。

`hand_fragility`：由低 made strength、board_risk、multiway_risk、street_risk 叠加，并被 nut_potential 抵消。

`value_confidence`：由 made_strength、equity、nut_potential 提升，被 board_risk 和 multiway_risk 压低。

`risk_score`：由 pressure、stack_risk、board_risk、hand_fragility、multiway_risk、street_risk、missed_draw_risk、river_risk 提升，被 equity 和 hand_strength 抵消。

`fold_equity_proxy`：由 villain_tightness、position_score、board_risk、street_risk 提升，被 villain_station 和 multiway_risk 压低。

`action_scores`：fold/call/raise 分别由 CONFIG 权重线性组合，不用主策略硬阈值。

`softmax`：对 action_scores 做 temperature softmax，再限制最小动作概率和总体 raise 概率。

`hard safety`：只在 all-in facing、river missed draw、高 stack risk、非法 raise、低质量 raise 等场景兜底。

## 6. 连续化设计原则

旧逻辑：

```text
made_rank >= 3
pressure > 0.55
wetness >= 2
draw_score >= 2
```

新逻辑：

```text
made_strength 0-1
pressure continuous
board_risk 0-1
draw_strength 0-1
fold/call/raise 概率渐变
```

2.0 不追求完全取消规则，而是让主要策略连续化，只保留少量灾难兜底。主策略应该能被参数 sweep 调整；hard safety 只保护极端风险。

## 7. CONFIG 参数设计

### General

控制 temperature、最小动作概率、最大 bluff/raise 概率和 deterministic seed salt。

### Fold score weights

控制 risk、pressure、stack risk、board risk、hand fragility、missed draw、multiway、equity、hand strength、position 对 fold_score 的影响。

### Call score weights

控制 equity、pot_odds_value、showdown_value、draw_strength、risk、pressure、stack_risk、position、villain_aggression 对 call_score 的影响。

### Raise score weights

控制 value_confidence、nut_potential、hand_strength、fold_equity、draw_strength、board_risk、multiway、stack_risk、position、villain_tightness、villain_station 对 raise_score 的影响。

### Preflop score weights

控制 pair、high card、suited、connected、gap penalty、position、pressure penalty、stack risk penalty 对 preflop strength 的影响。

### Safety

控制 all-in buffer、高 stack risk air/marginal 限制、river missed draw pressure、call all-in equity floor、raise hand/draw floor、高压阈值。

### Sizing

控制 small/medium/large sizing、value multiplier、bluff multiplier、wet board protection、station value boost。

### Equity runtime

控制 flop/turn/river Monte Carlo 样本数和 multiway 样本折扣。

### Opponent profile

控制最小样本数，以及 aggression/station/tightness 的统计权重。

## 8. 设计决策记录

### Decision 001: 从旧 if/else bot 改为 continuous decision engine

原因：旧 bot 难以做参数归因和稳定 sweep。

影响：主策略变成连续特征和连续 action scoring。

风险：初始权重可能不稳定，需要大量验证。

后续：用 CRN A/B 和 small sweep 校准。

### Decision 002: 使用 softmax probability policy

原因：避免硬阈值边界导致动作突变，并为 mixed frequency 留出空间。

影响：同一类局面可能产生不同动作，但由 deterministic RNG 保持可复现。

风险：概率策略可能偶尔做差动作。

后续：调 temperature、max_raise_prob、max_bluff_prob。

### Decision 003: 保留 hard safety filter

原因：纯概率策略面对 all-in、river missed draw、高 stack risk 时可能出现灾难动作。

影响：灾难场景会被强制降级。

风险：safety 过强会损失 EV。

后续：用 hand history 定位 safety 误伤。

### Decision 004: 第一版不用 169 preflop chart

原因：2.0 目标是 continuous framework，而不是先手牌表优化。

影响：preflop 用 pair/high/suited/connected/gap/position/pressure 连续评分。

风险：部分边缘 preflop spot 可能不如 chart。

后续：如果 validator 和 baseline 对战稳定，再考虑 table 或 generated chart 作为 feature。

### Decision 005: 第一版 equity 只用 random-opponent MC

原因：速度稳定，实现简单，适合第一版框架。

影响：不做 range-vs-range，equity 只是近似。

风险：多人和强对手场景估计偏乐观。

后续：加入 profile-adjusted range proxy 或离线 equity table。

### Decision 006: opponent profile 只作为连续 modifier

原因：match_action_log 样本少，过度 exploit 容易误判。

影响：profile 只轻微影响 call/raise/fold equity proxy。

风险：对极端对手利用不足。

后续：在样本足够时提升 profile 权重，或分场景 profile。

## 9. 已知风险

```text
概率策略可能偶尔做灾难动作
权重初始值可能不稳定
softmax temperature 需要调
equity MC 可能有噪声
opponent profile 样本少时不可靠
需要 CRN A/B 验证
```

## 10. 测试计划

```text
validator
warmup test
preflop smoke
flop smoke
turn smoke
river smoke
all-in facing test
no stdout test
no runtime file write test
quick Swiss
CRN pair compare
Pav threat pool
```

## 11. 后续开发 TODO

```text
scripts/run_crn_pair_compare.py
scripts/sweep_rebuild_params.py
best_config.json 支持
config injection
heldout validation pool
Pav-specific threat benchmark
action probability logging simulator side only，注意 bot.py 不 print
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

## 12. Changelog

## 2.0-alpha

- Added mybot_2_0
- Added continuous decision vector
- Added softmax action policy
- Added hard safety filter
- Added initial 2.0 docs
