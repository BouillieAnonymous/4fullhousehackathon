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

## Patch 1 - Range Penalty and Probability Caps

Patch 1 不按 behavior audit 自动生成的 verdict 直接行动，而是按关键数值修复：

- `B2_large_call_nut_flush_turn` 的真实问题不是 large call gate。`safe_intent_for_call` 本身允许 call，但 `raw_intent` 和最终动作变成 fold，原因是 range pressure 把 nut flush 的 `effective_equity` 从 `0.913` 压到约 `0.509`，fold probability 过高。
- `C1/C2/C3` 说明普通 half-pot bet 被解释得过强，flop/turn/river 的 `villain_range_narrowness` 分别达到 `0.819/0.9234/1.0`。这需要区分 normal bet、raise、3bet 和 all-in。
- `D4_board_only_straight_river` 的 board-only 识别是正确的：`board_only_strength=0.92`、`private_contribution_score=0.0`、`raise_confidence=0.0`。问题在概率层没有动态 cap，导致 `raise_prob_sum=0.34`。

修复内容：

1. 降低普通 bet 的 range base：新增 `v21_bet_base_flop/turn/river`、`v21_raise_base`、`v21_threebet_base`、`v21_allin_base`，让 normal bet < raise < 3bet < all-in。
2. 限制普通 half-pot bet 的 narrowness：新增 flop/turn/river half-pot cap，all-in 不受该 cap 影响。
3. 加入 strong hand protection：在 `build_decision_vector_v21()` 中根据 `value_confidence`、`private_contribution_score`、`nut_potential`、`showdown_value` 计算 `strong_hand_protection`。
4. 使用 adjusted pressure penalty：`effective_equity` 不再直接用 raw range penalty 扣减，而是用 strong-hand-protection 折扣后的 `adjusted_pressure_equity_penalty`。
5. 使用 protected equity margin：`score_actions_v21()` 中 fold/call score 使用 `protected_equity_margin`，避免强 made hand 被负 equity margin 完全压死。
6. 增加动态概率 cap：`apply_v21_probability_caps()` 在 softmax 后根据低 raise confidence、board-only lock、board lock、strong value 控制 raise/fold 概率。
7. 增加强牌防误弃 gate：`hard_safety_filter_v21()` 对高 `strong_hand_protection`、高 showdown value、高 private contribution、非超高 stack risk 的强牌，把 fold 修正为 call。

Patch 1 behavior audit 结果：

- B2 final action: fold -> call。
- B2 effective equity: 约 `0.509` -> `0.7444`。
- D4 raise_prob_sum: `0.34` -> `0.0300`。
- C1/C2/C3 half-pot narrowness: `0.6500/0.7800/0.8800`。
- C4 river all-in narrowness 保持 `1.0000`。

Patch 1 后 validator 通过，HU smoke 通过，6-max smoke 无错误；短 Swiss seed `3201` 仍表现差，`mybot_2_1` 为 `-12257`、排名 `8/8`、一次 bust。结论是 Patch 1 修复了明确行为错误，但还不是进入正式提交或大规模 tuning 的充分证据。
## Patch 2 - Raise Commitment Control

- Patch 2 adds `build_raise_commitment_context_v21()` and stores raise commitment fields in the v21 decision vector.
- Patch 2 adds score penalties for high-commitment raise and re-raise paths in `score_actions_v21()`.
- Patch 2 adds probability caps for high-commitment raise paths in `apply_v21_probability_caps()`.
- Patch 2 adds hard safety gates for disallowed raise paths in `hard_safety_filter_v21()`.
- Patch 2 updates `sizing_engine()` to read raise commitment fields before emitting raise actions.
- Patch 2 adds targeted audit fields for real-hand inspired spots in `behavior-audit-v21-patch2.json` and `behavior-audit-v21-patch2.md`.

## Campaign Stop and MyBot 2.2 Path

- MyBot 2.1 autotune campaign 的重建 `cycle_2` 记录为 `valid_parent_count = 0`，下一动作状态为 `structural_patch_needed_or_expand_param_space`。
- MyBot 2.2 作为结构性安全 patch 路径独立创建，用于新增灾难亏损、raise-fold、共享公共牌、river / all-in 等风险变量。
- MyBot 2.1 的 `bot.py` 与既有 tuning 数据继续保留，不由 MyBot 2.2 覆盖。
