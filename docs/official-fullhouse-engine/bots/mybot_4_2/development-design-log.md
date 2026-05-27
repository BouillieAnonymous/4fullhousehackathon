# MyBot 4.2 开发设计日志

## 从 4.1 到 4.2：三处核心修复

4.1 screening 暴露了架构图中虚线部分的问题：

| 问题 | 4.1 表现 | 根因 |
|---|---|---|
| rf_big_loss +80% | 15→27 | RiskPolicy guard 条件不匹配真实失败模式 |
| Pav latest -33.9k | -21.8k→-55.8k | StrategyMixer 只标注不重抽样，无频率混淆 |
| Opponent signals 不可靠 | fold_to 系列永远靠 prior | match_action_log 消费逻辑有 bug |

### 修复 1：StrategyMixer 真正重抽样

**4.1 问题**：`mix()` 只设置 `adjusted_frequency`，从不调用 `rng.random()` 改变动作。

**4.2 修复**：
- nit: 重新抽样 bluff，`adj_freq` 提高后真的多偷
- aggressive: 重新抽样，降级 raise→call/check
- station: 价值下注尺度放大真正生效

### 修复 2：OpponentModel 统计修复

**4.1 问题**：
- `postflop_bets` 被计入两次（无 faced_raise 时一次，faced_raise 时又一次）
- `fold_to_cbet_dry/wet`、`fold_to_2nd/3rd_barrel`、`donk`、`check_raise` 从不 observe
- match_action_log 无 street/board，这些字段不可能可靠统计

**4.2 修复**：
- 移除不可靠的 PRIORS 字段（保留接口但返回 population prior）
- 修复 double-counting
- 仅可靠统计：vpip, pfr, threebet, fold_to_3bet, postflop_bets, postflop_calls, faced_bet_postflop, raised_when_faced

### 修复 3：RiskPolicy 重校

**4.1 问题**：
- Rule 1（preflop all-in call）：`proposal.equity < 0.65` 在翻前总是 0.0，条件永远为 true → 过度拦截
- Rule 3（short stack jam）：空函数体，无效果
- Rule 7（river thin value）：对所有 thin value 一刀切，误杀真价值
- Rule 8（bust avoidance）：用 STARTING_STACK 计算错误

**4.2 修复**：
- Rule 1：翻前用 hand_key 判断（TIGHT_MONSTERS），翻后用 equity
- Rule 3：移除
- Rule 7：仅当 equity < 0.55 且多人在池时才 guard
- Rule 8：移除（累积损失跟踪不可靠）
- 新增：翻前 equity 估算函数，让所有 guard 有可用的 equity 输入

### 附带改进

- `PreflopPolicy` 的 proposal 携带翻前牌力估算（通过 `_preflop_hand_strength`）
- `StreetRouter` 对翻前 proposal 传递牌力给 RiskPolicy
