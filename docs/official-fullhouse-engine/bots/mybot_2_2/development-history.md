# MyBot Development History: 2.0 → 2.1 → 2.2

## 1. MyBot 2.0：连续打分系统

- 从 if/else 规则转成 feature vector 与 action scoring。
- 用 fold / call / raise 分数决定动作。
- 引入 equity、pot odds、board risk、stack risk、position、draw strength。
- 优点：可调参、可扩展。
- 问题：主要仍观察 hero 自己的牌力，对对手下注线和尾部风险的表达不足。

## 2. MyBot 2.1：加入对手范围与 commitment 风险

- 引入 `table_action_context`。
- 引入 `price_context`。
- 引入 `private_contribution_score` / `board_only_strength`。
- 引入 `villain_range_narrowness`。
- 引入 `raise_commitment_context`。
- 引入 `hard_safety_filter_v21`。
- 优点：开始表达对手下注、多人池、公共牌共享、raise commitment。
- 2.1 autotune campaign 的重建 `cycle_2` 记录为 `valid_parent_count = 0`，相关筛选指标包含大亏手、bust、`count_loss_2000` 与 raise-fold 大亏。
- 状态：继续仅调整现有参数不足以产生风险门通过的 parent，需要新增结构性风险变量。

## 3. MyBot 2.2：灾难风险建模

- 2.2 不是重写，而是 2.1 的安全升级。
- 新增 `catastrophic_loss_risk`。
- 新增 `raise_fold_disaster_risk`。
- 新增 `shared_board_trap_risk`。
- 新增 `line_escalation_score`。
- 新增 `river_polarization_risk`。
- 新增 `all_in_call_risk`。
- 新增 `thin_value_overplay_risk`。
- 目标：减少单手大亏，先重新产生 valid parent，再恢复收益评估。

## 4. 调参目标变化

2.1 后期目标：

- 调 raise/call 权重。
- 调 commitment penalty。
- 调 `max_raise_prob`。

2.2 初期目标：

- `bust_count = 0`
- `count_loss_2000` 下降
- `worst_min_hand_delta` 改善
- `raise_fold_big_loss_count` 降低
- `valid_parent_count > 0`

2.2 后期目标：

- 在风险指标稳定后，测试 value raise 与 `strong_reference_pool` 竞争力。

## 5. 训练框架关系

- `mybot_2_1` 的 autotune campaign 暂停在 `structural_patch_needed_or_expand_param_space`。
- `mybot_2_2` 是对该 next action 的结构性 patch 路径。
- 后续为 `mybot_2_2` 单独建立 tuning campaign，不覆盖 `mybot_2_1` 结果。
- Pav 只是 `strong_reference_pool` 的一个成员，不是唯一目标。
