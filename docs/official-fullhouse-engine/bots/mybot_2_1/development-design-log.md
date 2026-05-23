# MyBot 2.1 Development & Design Log

## 背景

MyBot 2.0 完成了 continuous decision engine 的第一版，但 alpha test 和 quick tuning 暴露出变量空间不足：2.0 能描述 hero hand strength、equity、board risk 和 stack risk，却很难稳定表达“对手当前行动线代表的 range strength”“公共牌自己已经很强而 hero 私牌贡献不足”“多人底池湿牌面压力”等关键因素。

MyBot 2.1 的目标是重构内部变量空间和函数结构，而不是马上打败 Pav。它从 2.0 的 `bot.py` 复制起步，但在新目录 `mybot_2_1` 内独立演进。

## ADR-001：创建 MyBot 2.1，而不是覆盖 MyBot 2.0

原因：

- MyBot 2.0 是已提交的 baseline framework。
- 2.1 是变量空间和函数结构重构，风险较高。
- 保留 2.0 方便 CRN A/B 和回滚。

影响：

- 新目录：`docs/official-fullhouse-engine/bots/mybot_2_1/`
- 不修改 `mybot_2_0/`、旧 baseline、engine/sandbox。

## ADR-002：不判断对手具体手牌，只估计对手 range strength

原因：

- 当前引擎没有对手手牌信息。
- 复杂 range-vs-range 会增加实现复杂度和调参成本。
- 第一版只需要更合理的 current-hand pressure proxy。

实现：

- `build_villain_range_context_v21()` 根据 facing bet/raise/3bet/all-in、street、bet size、multiway、profile 估算 range narrowness/value density/bluff density。

## ADR-003：从 raw equity 改为 effective equity

原因：

- raw equity vs random opponents 在强行动线和多人底池中偏乐观。
- call 决策必须同时考虑价格和对手 range pressure。

实现：

```text
effective_equity = raw_equity - pressure_equity_penalty
required_equity = price_required_equity + range_adjusted_required_buffer
equity_margin = effective_equity - required_equity
```

## ADR-004：增加 hard safety gates

原因：

- 2.0 softmax policy 在多人大底池中仍可能过度跟注或过度加注。
- 2.1 的主策略仍是连续评分，但必须兜住极端风险。

新增 gate：

- large call gate
- strong villain range gate
- multiway wet pressure gate
- board-only gate
- low-quality raise gate
- big raise gate

## 数据结构说明

### table_context

```python
{
    "active_players": 6,
    "opponents": 5,
    "is_multiway": True,
    "num_bettors_this_street": 1,
    "num_callers_this_street": 2,
    "num_raisers_this_street": 1,
    "num_aggressors_this_hand": 2,
    "facing_bet": True,
    "facing_raise": True,
    "facing_3bet_or_more": False,
    "street_action_pressure": 0.0,
    "multiway_pressure_risk": 0.0,
}
```

### price_context

```python
{
    "pot_odds": 0.0,
    "required_equity_base": 0.0,
    "required_equity": 0.0,
    "effective_call_risk": 0.0,
    "call_commitment": 0.0,
    "spr_score": 0.0,
    "stack_preservation_pressure": 0.0,
}
```

### hand_features

```python
{
    "raw_equity": 0.0,
    "effective_equity": 0.0,
    "made_strength": 0.0,
    "draw_strength": 0.0,
    "private_contribution_score": 0.0,
    "board_only_strength": 0.0,
    "showdown_value": 0.0,
    "value_confidence": 0.0,
}
```

### board_features

```python
{
    "board_risk": 0.0,
    "board_only_strength": 0.0,
    "board_lock_risk": 0.0,
    "multiway_board_pressure_risk": 0.0,
    "river_completion_risk": 0.0,
}
```

### villain_range

```python
{
    "last_aggressor_strength": 0.0,
    "villain_range_narrowness": 0.0,
    "villain_value_density": 0.0,
    "villain_bluff_density": 0.0,
    "pressure_equity_penalty": 0.0,
    "range_adjusted_required_buffer": 0.0,
}
```

### decision_vector_v21

`build_decision_vector_v21()` 把所有上下文合成一个扁平 vector，供 score / safety / sizing 读取。核心字段：

- `raw_equity`
- `effective_equity`
- `required_equity`
- `equity_margin`
- `effective_call_risk`
- `stack_preservation_pressure`
- `private_contribution_score`
- `board_only_strength`
- `board_lock_risk`
- `multiway_board_pressure_risk`
- `villain_range_narrowness`
- `fold_pressure`
- `call_confidence`
- `raise_confidence`

## 函数结构说明

`decide()` 固定流程：

```text
parse_state
build_table_action_context_v21
build_price_context_v21
build_hand_features_v21
build_board_features_v21
build_opponent_profile
build_villain_range_context_v21
build_decision_vector_v21
score_actions_v21
softmax
sample_action_deterministically
hard_safety_filter_v21
sizing_engine
legalize_action
```

保留的 2.0 helper：

- `parse_state`
- `board_texture`
- `estimate_equity`
- `preflop_strength_score`
- `made_hand_strength`
- `draw_strength_score`
- `softmax`
- `sample_action_deterministically`
- `legalize_action`

修改的兼容函数：

- `sizing_engine()` 现在可以读取 v21 vector，并在 board lock / multiway pressure / stack preservation 高时降低 sizing。

## 后续调参计划

1. 先以 `test-report-alpha.md` 的短测试作为 sanity baseline。
2. 建立 2.1 专用 PARAM_SPACE，优先调：
   - `pot_odds_buffer_*`
   - `villain_range_*`
   - `board_only_penalty`
   - `fold_w_* v21`
   - `call_w_* v21`
   - hard safety gates
3. 跑 CRN pair compare：2.1 vs 2.0、2.1 vs `mybot_v_final`、2.1 vs `mybot_value_risk_v3`。
4. 再进入 small random sweep。

## Pav 对照说明

2.1 借鉴 Pav 的工程方向：range pressure、stack preservation、price discipline、pot odds buffer 和 validation mindset。但 2.1 不照抄 Pav 策略，不复制 Pav 代码，也不把 Pav 放入本阶段测试池。当前目标是建立更好的变量空间，后续再用客观测试比较。
