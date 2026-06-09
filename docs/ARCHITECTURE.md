# Architecture / 架构说明

> 中文：本项目的核心是一个在受限沙盒中运行的 Python poker bot。架构重点不是实时求解完整博弈树，而是在 2 秒动作限制下稳定地做权益估计、风险控制和可解释策略选择。  
> English: The core system is a Python poker bot running inside a restricted sandbox. The architecture does not try to solve a full game tree at runtime; it prioritizes stable equity estimation, risk control, and explainable action selection under a 2-second action limit.

## Runtime Contract / 运行时契约

中文：
- Bot 入口是 `decide(game_state: dict) -> dict`。
- 输入是引擎提供的牌局状态，输出是合法动作。
- 比赛环境限制包括无网络、只读运行时、动作超时、内存和 CPU 限制。
- 因此主线策略采用规则、权益估计和窄带统计，而不是运行时 LLM、外部 API 或完整 solver。

English:
- The bot entry point is `decide(game_state: dict) -> dict`.
- The input is the engine-provided game state; the output is a legal action.
- The competition environment restricts networking, filesystem writes, action time, memory, and CPU.
- The main strategy therefore uses rules, equity estimation, and narrow statistics instead of runtime LLMs, external APIs, or full solvers.

## Main Components / 主要组件

| Component / 组件 | Path / 路径 | Role / 作用 |
|---|---|---|
| Engine / 引擎 | `docs/official-fullhouse-engine/` | Local match runner, sandbox validator, and reference bots. 本地比赛、沙盒验证和参考 Bot。 |
| Bot versions / Bot 版本 | `docs/official-fullhouse-engine/bots/` | Iterative strategy implementations. 多版本策略实现。 |
| Evaluation scripts / 评估脚本 | `scripts/` | Swiss ranking, A/B comparison, ablation, and official-data analysis. Swiss 排名、A/B、消融和官方数据分析。 |
| Research docs / 研究文档 | `docs/research-runs/` | Experiment reports and decision records. 实验报告和决策记录。 |
| Submission packages / 提交包 | `提交/` | Packaged `bot.py` and zipped payloads. 打包后的 `bot.py` 和 zip。 |
| Solver assets / 求解器资产 | `solver_external/` | Optional GTO calibration references, not runtime dependencies. 可选 GTO 校准参考，不是运行时依赖。 |

## Strategy Pipeline / 策略管道

中文：不同版本的内部实现不完全相同，但高层逻辑通常沿着以下路径：

English: Individual versions differ internally, but the high-level decision flow usually follows this shape:

```text
game_state
  -> state normalization / 状态规整
  -> hand strength and board texture / 手牌强度与牌面纹理
  -> equity estimation / 权益估计
  -> opponent and table profile / 对手与桌面画像
  -> risk gates and street-specific rules / 风险门控与街道规则
  -> legal-action sizing / 合法动作与下注尺寸
  -> action dict / 动作输出
```

## Version-Line Evolution / 版本路线演化

中文：
- 早期版本验证了“简单规则 + eval7 MC + 离散风险标志”的有效性。
- 5.x 引入更复杂的 GTO 图表、EV 管道和贝叶斯对手模型，但复杂度带来噪声和过拟合风险。
- 7.x 到 13.x 更强调单机制消融、窄带修复和场型门控。
- 最终展示重点是：能证明哪些想法有效，也能证明哪些想法应该停止。

English:
- Early versions validated the value of simple rules, eval7 Monte Carlo equity, and discrete risk flags.
- The 5.x line introduced more complex GTO charts, EV pipelines, and Bayesian opponent models, but the complexity added noise and overfitting risk.
- The 7.x to 13.x lines emphasize single-mechanism ablations, narrow fixes, and field-dependent gates.
- The main portfolio value is not only what worked, but also the evidence for stopping weak directions.

## Design Tradeoffs / 设计取舍

| Decision / 决策 | Why / 原因 |
|---|---|
| Rule/equity first / 规则和权益优先 | Faster, auditable, and robust under sandbox limits. 更快、可审计、适合沙盒限制。 |
| Narrow gates over broad rewrites / 窄门控优先于大重写 | Reduces blast radius and makes A/B attribution possible. 降低影响面，便于归因。 |
| Fixed-seed validation / 固定种子验证 | Enables fair cross-version comparison. 保证跨版本对比公平。 |
| Rejected directions are documented / 记录失败方向 | Prevents repeating attractive but unsupported changes. 避免重复无证据的诱人改动。 |
