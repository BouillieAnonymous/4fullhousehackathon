# Fullhouse 项目文档

## 当前提交版本

**`mybot_final_drawdiscipline_v1` (drawdisc_v1)** — 632 行，Draw Discipline (fold draws facing bets)。
96 桌 38,400 手合成：均值 +3,295 (58.3% 正, 24.0% 爆冷, mean rank 2.14)。
提交包: `../提交/drawdiscipline-v1-confirmed/bot.zip`。

**Pav-heavy 回退**: Bot 7.6 (`mybot_7_6_barrel_control_v1`, 767 行) — `../提交/7.6-barrel-control-v1/bot.zip`。
**Minimax 备选**: v3 (`mybot_value_risk_v3`, 621 行)。

历史基线: `mybot_anti_balanced_v1` — 29-bot Swiss #3 (+77,955), 101-bot Swiss #2 (+112,718)。

详见 `../README.md` 技术路线全景和 `research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md`

## 关键研究文档

| 文档 | 内容 |
|------|------|
| `research-runs/2026-06-02-round-1-failure-analysis.md` | Qualification 1 失败记录口径纠正：5 条 `status=failed` 中 3 条无计分占位、2 条部分结果；失败记录不混入策略收益。纠正后 `Yunfei_8` 本地 12 场 complete 合计 +122,516，与 portal 官方行完全一致；下一步只读 unopened-pot / steal 剖析 |
| `research-runs/2026-06-02-round-1-official-field-analysis.md` | Qualification 1 官方 portal 快照分析: `Yunfei_8` #31，平均 +10,210/场，对可见 Top 64 cutoff 领先 +4,326/场；本地下载 match 子集去重、5,276 手行为画像、failed 记录分离与 Qualification 2 静态 cutoff 情景 |
| `research-runs/2026-06-01-bot-12-1-small-multiway-exploit-direction.md` | Bot 12.1 小多路剥削方向: instrumented drawdisc_v1 两对手剖析，6 桌 35 候选全部被单次加注门挡住，0 合格；决策 B REJECT；12.x 两个独立研究累计 404 个 call-site reaches，0 激活 |
| `research-runs/2026-06-01-bot-12-0-confidence-exploit-override-build-and-smoke.md` | Bot 12.0 高置信度剥削 override: 已实现，validator PASS；12 桌中 369 个候选全部被 heads-up 条件挡住，0 次激活；结构性 blocker，提交包不变 |
| `research-runs/2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md` | Bot 11.0 深栈方差惩罚消融: 已实现 → 门控 REJECT, Pav-heavy +5,900 但 Reference -14,570, drawdisc_v1 提交包不变 |
| `research-runs/2026-06-01-bot-11-1-pfr-adaptive-call-widen-direction.md` | Bot 11.1 PFR 自适应方向研究: instrumented profile, 激活窗口 0.5 would-differ/桌, 实现前 REJECT |
| `research-runs/2026-06-01-bot-11-2-cbet-frequency-gate-direction.md` | Bot 11.2 Cbet 频率方向研究: instrumented profile, PFA 窗口仅 14 决策, 实现前 REJECT, Bot5→drawdisc 桥梁关闭 |
| `research-runs/2026-06-01-bot-5-series-lineage-direction.md` | Bot5 系列方向审计: Decision A — Bot 11.0 候选 = 窄带深栈方差惩罚 (源自 `variance_penalty_factor`), 与 drawdisc 正交 |
| `research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md` | **当前** 提交决策: 先验权重审计，drawdisc_v1 primary, 7.6 Pav-heavy 回退, v3 minimax |
| `research-source-docs/final_swiss_report.md` | 29-bot Swiss 结果与提交建议 |
| `research-source-docs/swiss_strong_v3/report.md` | 18-bot 强场 + Pav 全系对比 |
| `research-source-docs/bot5series_research/5.4_iteration_roadmap.md` | 5.4 迭代路线图 |
| `research-source-docs/bot5series_research/cross_version_comparison/cross_version_comparison_report.md` | 5.2.7 vs 5.3.x vs 5.4.0 vs 6.0 完整对比 |
| `official-fullhouse-engine/bots/mybot_6_0_alpha/DEVELOPMENT_LOG.md` | 6.0 Alpha 开发记录 |
| `official-fullhouse-engine/bots/mybot_6_0_gamma/DEVELOPMENT_LOG.md` | 6.0 Gamma 7 步演化总结 |
| `research-runs/2026-05-31-bot-7-6-barrel-control-build-and-smoke.md` | 7.6 Barrel 控制消融 + 晋级门控 |
| `research-runs/2026-05-31-bot-8-0-draw-discipline-build-and-smoke.md` | 8.0 Draw Discipline 消融 (失败) |
| `research-runs/2026-05-31-bot-10-0-residual-loss-direction.md` | Bot 10.0 残差损失方向: 98% 多路/翻前对抗集中，无法分离单条代码级缺陷 |
| `research-runs/2026-05-31-bot-10-1-preflop-bust-trace-direction.md` | Bot 10.1 翻前决策追踪: 侵略率接近，3 次可疑跟注/爆冷种子，证据不足停止 |
| `fullhouse-research-archive.md` | 按历史顺序的完整研究总档案 |
| `bot-technology-map.md` | 按 bot / phase / route 的技术路线表 |
| `fullhouse-bot-math-zero-base-guide.zh.md` | 0 基础中文学习文档 |

## 6.0 系列演化

| 版本 | 行数 | 29-bot | 特点 |
|------|------|--------|------|
| 6.0 Alpha | 1,926 | #18 (-24k) | GTO 图表翻前 + 公式翻后，0 爆冷 |
| 6.0 Beta | 1,950 | #25 (-39k) | + 内联剥削 + 全街统计 |
| 6.0 Gamma | 1,795 | #21 (-27k) | + 扫描统计 + 动态强度，7 步演化 |

核心教训: GTO 图表 + anti_balanced_v1 翻后 = 结构性不匹配。简单 > 复杂。

## 求解器

TexasSolver v0.2.0 (`solver_external/`)。
13 场景参数校准脚本: `../solver_external/calibrate_postflop.py`。
结论: GTO 平衡频率 ≠ 混合池最优。需谨慎使用。

## 大规模测试

```powershell
# 完整 Swiss
.\.venv310\Scripts\python.exe ../scripts/swiss_massive_v2.py

# 跨版本对比
.\.venv310\Scripts\python.exe ../scripts/compare_versions.py

# 参数消融
.\.venv310\Scripts\python.exe ../scripts/ablation_5_3_4.py
```

## 目录结构

- `official-fullhouse-engine/` — 官方引擎 + 100+ bot
- `research-source-docs/` — 研究报告
- `swiss-final-results/` — Swiss 专项原始数据
- `swiss-endurance-results/` — 耐压研究原始数据

## 限制口径

- 2 秒行动超时，不联网，运行时只读
- 可用只读 `data/` 目录
- 每 bot ~768 MB RAM, ~0.5 CPU core
- 当前阶段不采用运行时完整 GTO/CFR solver，保持 rule-based / equity-based
