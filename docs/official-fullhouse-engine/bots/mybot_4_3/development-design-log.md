# MyBot 4.3 开发设计日志

## 从 4.2 到 4.3：五处基础正确性修复

4.2 评测+探针暴露了五个结构性 bug：

| # | 问题 | 影响 |
|---|---|---|
| 1 | OpponentModel 不记录负样本 | 折9次/raise1次→vpip报告34%而非10% |
| 2 | 翻前动作误计为 postflop | match_action_log 无street标记，postflop计数不可靠 |
| 3 | RangeModel 统一乘PFR系数 | 所有权重同比缩放=相对分布不变=无效 |
| 4 | StrategyMixer在抽样之后 | "对nit增加诈唬"无法把check变成bet |
| 5 | RiverPolicy 死路径 | fold_to_3rd_barrel固定0.40永不>0.50；thin_value阈值闭环 |

### 修复 1：OpponentModel 补齐负样本

每手牌对每个bot记一次vpip观测和一次pfr观测：
- 首动作为 call/raise/all_in → vpip正；否则 vpip负
- 首动作为 raise/all_in → pfr正；否则 pfr负

### 修复 2：移除不可靠的 postflop 历史统计

删除 `postflop_bets`/`postflop_calls`/`faced_bet_postflop`/`raised_when_faced`/`bet_size_pcts`。
对应 signals 返回 neutral 默认值。

### 修复 3：RangeModel 真正缩窄

不再统一乘系数。改为双层：
- premium_core 始终保留
- marginal 按画像缩放（nit→0.5x, aggressive→1.3x）

### 修复 4：StrategyMixer 前移

架构变更：Mixer在策略采样**之前**产出频率修正系数，策略层在rng.random()时使用修正后的频率。

```text
旧: street_policy.decide() → mixer.mix(proposal)  # 太晚
新: mods = mixer.compute(signals) → street_policy.decide(mods)  # 影响抽样
```

### 修复 5：RiverPolicy 死路径消除

- river bluff触发：fold_to_3rd_barrel > 0.50 → > 0.35
- thin_value guard：< 0.55 → <= 0.55（与产生阈值脱钩）
