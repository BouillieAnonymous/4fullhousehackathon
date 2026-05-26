# MyBot 4.1 开发设计日志

## 从 4.0 到 4.1

4.0 screening 结果（4 pools × 3 seeds, 2400 hands）：

| metric | value |
|---|---:|
| total_delta | -16,146 |
| loss_2000 | 23 |
| rf_big_loss | 14 |
| all_in_loss | 6 |
| bust | 6 |
| collapse | 9 |
| error/timeout | 0 |

**诊断**：架构骨架正确（零 runtime error），但策略血肉薄——loss_2000 频率 1%，raise_fold_big_loss 14 次，破产 6 次。对手模型只有 5 个信号，翻前范围表浅，风险层仅 2 条规则。

### 4.1 改动清单

| 模块 | 4.0 状态 | 4.1 改动 |
|---|---|---|
| Config | 25 params | 50+ params，分组标注 |
| DecisionContext | 完整 | 加 `spr`, `stack_regime`, `is_preflop_aggressor`, `board_texture` |
| OpponentProfile | 5 signals, naive prior | Bayesian Beta-Binomial, 12 signals, fold_to series, sizing tracking |
| RangeModel | 静态 4 位置表 | Pav-like: 6 位置 × full scenario + HU, villain range inference |
| EquityModel | vs random only | + vs_range, fold equity estimation |
| PreflopPolicy | BasePolicy._preflop | 独立模块，open/3bet/4bet/call/HU 分支 |
| FlopPolicy | BasePolicy._postflop | 独立模块，cbet/value/draw/multiway |
| TurnPolicy | 同上 | 独立模块，second barrel/pot control/commitment |
| RiverPolicy | 同上 | 独立模块，value/thin/bluff catch/bluff |
| StrategyMixer | 无 | Baseline + exploit signal mixer |
| RiskPolicy | 2 rules (turn/river multiway) | 8 rules covering preflop/river/flop commitment |
| TournamentObjective | 无 | Stack-regime adjustment (protect_lead/recover_deficit) |

### 模块交互

```
decide(state)
  → DecisionContext
  → OpponentModel.refresh(match_action_log)
  → EquityModel.estimate(ctx, villain_range)
  → RangeModel.estimate_villain_range(ctx, signals)
  → Street Router:
      PreflopPolicy | FlopPolicy | TurnPolicy | RiverPolicy
  → StrategyMixer (baseline + exploit shift)
  → RiskPolicy (8 rule veto)
  → TournamentObjective (stack adjustment)
  → Action
```

### 验证目标

4.1 vs 4.0 对比（同 seeds/pools）：
- loss_2000 减半（23 → ≤12）
- rf_big_loss 减半（14 → ≤7）
- bust 减半（6 → ≤3）
- total_delta 不退化（≥ -16k）
