# Research Methodology / 研究方法

> 中文：这个项目的核心经验是用工程化证据管理策略迭代，而不是凭直觉不断加复杂度。  
> English: The core lesson of this project is to manage strategy iteration with engineering evidence rather than continuously adding complexity by intuition.

## Hypothesis-First Iteration / 假设优先迭代

中文：每个版本应回答一个具体问题，例如“河牌二次加注是否需要刹车”或“对手 fold-to-raise 是否能作为偷盲信号”。如果一个版本同时改太多机制，即使结果变好也难以归因。

English: Each version should answer one concrete question, such as whether river re-raises need a brake or whether opponent fold-to-raise can support steal decisions. If a version changes too many mechanisms at once, even a better result is hard to attribute.

## Test Types / 测试类型

| Test / 测试 | Chinese / 中文 | English |
|---|---|---|
| Compile / 编译 | 先排除语法和导入问题 | Eliminate syntax and import failures first |
| Validator / 沙盒验证 | 确认动作合法、接口合规、无禁用行为 | Confirm legal actions, valid interface, and sandbox compliance |
| Smoke / 冒烟测试 | 小样本快速发现明显崩溃 | Small sample to catch obvious regressions |
| Swiss / Swiss 测试 | 模拟比赛排名压力和多对手环境 | Simulate ranking pressure and multi-opponent fields |
| A/B Pairing / 配对对比 | 固定种子对照上一稳定版 | Fixed-seed comparison against the previous stable version |
| Ablation / 消融 | 单独开关某机制确认因果 | Toggle one mechanism to verify causality |
| Failure review / 失败复盘 | 逐手检查大额损失和爆冷路径 | Inspect large losses and bust paths hand by hand |

## Promote / Reject Criteria / 晋级与拒绝标准

中文：
- PROMOTE：通过 validator，并在相关场型中稳定优于基线，且风险指标没有明显恶化。
- WEAK PROMOTE：结果有收益但依赖场型或样本较小，需要门控或后续验证。
- REJECT：收益不足、爆冷率恶化、场依赖过强，或无法证明该机制产生有效激活。
- INCONCLUSIVE：代码可运行，但样本、激活窗口或场景覆盖不足以判断。

English:
- PROMOTE: passes validation, consistently beats the baseline in the relevant field, and does not worsen risk metrics materially.
- WEAK PROMOTE: shows benefit but depends on field composition or limited samples; needs gates or follow-up validation.
- REJECT: insufficient benefit, worse bust rate, excessive field dependency, or no evidence that the mechanism activates meaningfully.
- INCONCLUSIVE: code runs, but samples, activation windows, or scenario coverage are insufficient for a decision.

## Metrics / 指标

中文：常用指标包括平均筹码收益、Swiss 排名、正收益率、爆冷率、scoop 率、对照版本差值、关键行为频率和激活次数。

English: Common metrics include mean chip delta, Swiss rank, positive-rate, bust-rate, scoop-rate, paired delta against a baseline, key action frequencies, and activation counts.

## Evidence-Gated Stopping / 证据门控停止

中文：本项目多次主动停止看似高级的路线，例如过宽的 GTO/EV 管道、过窄导致零激活的 Kelly 风控、以及缺乏可测量触发窗口的剥削覆盖。这些停止记录是项目质量的一部分。

English: Several attractive directions were intentionally stopped, including overly broad GTO/EV pipelines, Kelly-style risk controls with near-zero activation, and exploit overrides without measurable trigger windows. These stop decisions are part of the project quality.
