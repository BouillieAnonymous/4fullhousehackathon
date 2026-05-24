# MyBot 2.2 Development Design Log

## ADR-001：创建独立版本

`mybot_2_2/bot.py` 从 MyBot 2.1 起步，但作为独立 bot 提交。MyBot 2.1 的策略文件与 tuning artifacts 保持不变，便于复现实验边界。

## ADR-002：保留 v21 基础变量空间

2.2 继续使用 v21 的 table action、price、hand、board ownership、villain range 与 raise commitment context。新增逻辑只发生在独立 v22 主链路中：

```text
build_line_escalation_context_v22
build_disaster_risk_context_v22
build_decision_vector_v22
score_actions_v22
apply_v22_probability_caps
hard_safety_filter_v22
```

## ADR-003：灾难风险向量

`build_disaster_risk_context_v22()` 输出：

- `catastrophic_loss_risk`
- `raise_fold_disaster_risk`
- `shared_board_trap_risk`
- `river_polarization_risk`
- `all_in_call_risk`
- `thin_value_overplay_risk`

`build_line_escalation_context_v22()` 输出 `line_escalation_score` 与 delayed aggression、multiway raise、river large-bet 等结构标记。

## ADR-004：评分与概率约束

- `score_actions_v22()` 从 v21 分数开始，向 fold 注入尾部风险，向 call/raise 注入风险惩罚。
- `apply_v22_probability_caps()` 对高灾难风险、高 raise-fold 风险、shared-board trap 与 thin-value overplay 限制加注概率。
- 真实高 private contribution 与 nut potential 可以保留价值下注空间，但不会绕过 shared-board 与 all-in 的硬门。

## ADR-005：硬安全门

`hard_safety_filter_v22()` 增加：

- 高 `catastrophic_loss_risk` 且保护不足时的 fold gate。
- all-in 专属 margin 与 made-hand gate。
- river 大注且私有贡献不足时的 polarization gate。
- `raise_fold_disaster_risk` 的 raise-big / all-raise gate。
- `shared_board_trap_risk` 与 `thin_value_overplay_risk` 的降级 gate。

## Audit

`scripts/audit_mybot_2_2_behavior.py` 覆盖六个 synthetic spot：

1. high commitment weak margin
2. river shared-board large bet
3. all-in call risk
4. raise-fold disaster
5. shared-board trap
6. strong private value

该 audit 仅检查 v22 字段与安全门是否可观察，不替代 match 或 tuning。

## Tuning Boundary

`scripts/tune_mybot_2_2_params.py` 只生成临时 bot 并调节 CONFIG。第一阶段搜索 profile 以 tail-risk metrics 为筛选目标，不会修改正式 `mybot_2_2/bot.py`。
