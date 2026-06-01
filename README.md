# Fullhouse Poker Bot Research

Fullhouse Hackathon No-Limit Texas Hold'em Python bot 研发仓库。
6-max 100BB Swiss 赛制。

## 当前提交版本

**`mybot_final_drawdiscipline_v1` (drawdisc_v1)** — 632 行，Draw Discipline (fold draws facing bets)。

96 桌 38,400 手合成：均值 +3,295 (58.3% 正, 24.0% 爆冷, mean rank 2.14)。
提交包: `提交/drawdiscipline-v1-confirmed/bot.zip`。
详见 `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md`

**Pav-heavy 回退**: Bot 7.6 (`mybot_7_6_barrel_control_v1`, 767 行) — `提交/7.6-barrel-control-v1/bot.zip`。
**Minimax 备选**: v3 (`mybot_value_risk_v3`, 621 行)。

历史基线: `mybot_anti_balanced_v1` — 29-bot Swiss #3 (+77,955), 101-bot Swiss #2 (+112,718)。

## 技术路线全景

```
v3 系列 (2026-05 初)          v4/v5 系列              5.x 系列                 6.0 系列
规则引擎 + 手牌公式           框架化 + 基线收敛        GTO 图表 + EV 管道       GTO 优先 + 轻量剥削
                                                   
mybot_3_0_atlas_c            mybot_4_0_framework     mybot_5_0 (基线)         mybot_6_0_alpha ← 最优
mybot_3_0_hybrid_a           mybot_4_1               mybot_5_2_1 (+78k)       mybot_6_0_beta
mybot_3_0_guarded_c          mybot_4_2               mybot_5_2_7 (+157k)      mybot_6_0_gamma
mybot_3_0_observer_c         mybot_4_3               mybot_5_3_3 (-30k)       
                              mybot_stable_v4         mybot_5_4_0 (-35k)       
                              mybot_v5_candidate      mybot_5_4_1
                              mybot_v_final / _a/b/c
                              
特点:                        特点:                    特点:                    特点:
- 纯规则 + eval7 MC         - 模块化架构              - GTO 翻前图表             - 删除 EV 管道/范围建模
- 手牌评分公式               - 对手模型雏形            - 贝叶斯对手模型(5→11维)   - 零风险惩罚
- 离散剥削标志               - Swiss 验证方法论        - EV 计算 + 风险评估       - 离散标志内联剥削
- 703 行 (#1 +155k)          - 稳定基线确立            - 参数消融框架             - 0 爆冷
                                                     - 4,364 行                 - 1,795 行
```

### v3 系列 (规则引擎 + 手牌公式)
最早的验证过的架构。纯规则驱动，手牌评分公式 + eval7 MC 权益 + 位置/压力/牌面纹理。
代表: `mybot_anti_balanced_v1` (703 行, #1 +155k), `mybot_stable_v4` (633 行), `mybot_range_v2` (627 行, #2 +132k)。
核心洞察: 简单公式 + 离散标志 > 复杂建模。

### v4/v5 系列 (框架化 + 基线收敛)
模块化架构确立。Context → Situation → Opponent → Range → Equity → EV → Risk → Action 管道。
代表: `mybot_4_3` (GTO 图表首次引入), `mybot_v_final` (Swiss 提交基线)。
建立了 Swiss 验证方法论和跨版本对比框架。

### 5.x 系列 (GTO 图表 + EV 管道)
最复杂的架构。贝叶斯对手模型、完整 EV 计算、多维度风险惩罚、策略适配器。
峰值: `mybot_5_2_7` (+157k aggregate)，核心特性为 PFR 自适应跟注 (+30k) + GTO 混合频率。
衰落: `mybot_5_3.x` 因端口 Pav 7.9 特性、11 维贝叶斯噪声、默认启动剥削导致 -30k。
手术: `mybot_5_4.0` 删除 18% 代码 (-979 行)，但手术过度。
教训: 复杂 ≠ 好。每增加一个"智能层"就是增加一个犯错的机会。

### 6.0 系列 (GTO 优先 + 选择性剥削)

| 版本 | 行数 | 29-bot | 特点 |
|------|------|--------|------|
| 6.0 Alpha | 1,926 | #18 (-24k) | GTO 图表翻前 + 公式翻后，0 爆冷 |
| 6.0 Beta | 1,950 | #25 (-39k) | + 内联剥削 + 全街统计 |
| 6.0 Gamma | 1,795 | #21 (-27k) | + 扫描统计 + 动态强度 |

核心教训: GTO 图表 + anti_balanced_v1 翻后 = 结构性不匹配。
简单 > 复杂，再次被验证。

### 5.x 系列 (GTO 图表 + EV 管道)

| 版本 | 行数 | 特点 |
|------|------|------|
| 5.2.7 | 4,364 | 5.x 巅峰，PFR 自适应跟注 (+30k)，GTO 图表 |
| 5.3.3 | 5,352 | Pav 7.9 端口 + 全量剥削 → 噪声爆炸 |
| 5.4.0 | 4,373 | 架构手术（删 18% 代码），保守过度 |

详见 `docs/research-source-docs/bot5series_research/5.4_iteration_roadmap.md`

## 大规模测试基础设施

### 测试脚本

| 脚本 | 用途 |
|------|------|
| `scripts/swiss_full_rankings.py` | 全 bot Swiss，保存完整排名 |
| `scripts/swiss_massive_v2.py` | 101-bot 大规模 Swiss |
| `scripts/compare_versions.py` | 跨版本 H2H + Swiss 对比 |
| `scripts/ablation_5_3_4.py` | 参数消融测试框架 |
| `scripts/validate_*.py` | 各版本专项验证 |

### 求解器

TexasSolver v0.2.0 console 版 (`solver_external/`)。
13 场景翻后参数校准脚本: `solver_external/calibrate_postflop.py`。
结论: GTO 平衡频率 ≠ 混合池最优参数。需谨慎使用。

## 关键研究文档

| 文档 | 内容 |
|------|------|
| `docs/research-source-docs/final_swiss_report.md` | **最新** 29-bot Swiss 结果与提交建议 |
| `docs/research-source-docs/swiss_strong_v3/report.md` | 18-bot 强场 + Pav 全系对比 |
| `docs/research-source-docs/bot5series_research/5.4_iteration_roadmap.md` | 5.4 迭代路线图 |
| `docs/research-source-docs/bot5series_research/cross_version_comparison/cross_version_comparison_report.md` | 5.2.7 vs 5.3.x vs 5.4.0 vs 6.0 完整对比 |
| `docs/official-fullhouse-engine/bots/mybot_6_0_alpha/DEVELOPMENT_LOG.md` | 6.0 Alpha 完整开发记录 |
| `docs/official-fullhouse-engine/bots/mybot_6_0_gamma/DEVELOPMENT_LOG.md` | 6.0 Gamma 7 步演化总结 |

## 项目结构

```
├── README.md
├── docs/
│   ├── official-fullhouse-engine/     # 官方引擎本地副本
│   │   ├── sandbox/                   # validator.py, match.py, runner.py
│   │   ├── engine/                    # 游戏引擎
│   │   └── bots/                      # 100+ 个 bot (mybot 系列 + Pav 系列 + Logic 系列 + Toby 系列)
│   └── research-source-docs/          # 研究报告
├── scripts/                           # 测试和分析脚本
├── solver_external/                   # TexasSolver + 校准脚本
└── tools/                             # research_dashboard.py 等
```

## 本地环境

```powershell
# 虚拟环境
docs\official-fullhouse-engine\.venv310\

# 进入目录
cd docs\official-fullhouse-engine

# 运行 validator
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_anti_balanced_v1\bot.py --json

# 运行 2-bot match
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_anti_balanced_v1\bot.py bots\shark\bot.py --hands 400 --seed 42 --json

# 运行大规模 Swiss
.\.venv310\Scripts\python.exe scripts\swiss_massive_v2.py
```

## 官方限制

- 每次行动 2 秒超时
- 不联网，不调用外部 API
- 运行时不写文件
- 可用只读 `data/` 目录（CFR blueprint / 权重 / equity table）
- 每 bot ~768 MB RAM, ~0.5 CPU core

## 研究运行索引 (Research Runs)

| 日期 | 报告 | 内容 |
|------|------|------|
| 2026-06-01 | [Prior-Weight Audit & drawdisc Package](docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md) | **决策纠正**: 未知场先验下 drawdisc_v1 为 primary；Bot 7.6 仅在 Pav 权重大于 64.5% 时反超；Bot 7.6 为 Pav-heavy 回退；v3 为 minimax 备选；drawdisc_v1 提交包确认 |
| 2026-06-01 | [Submission Decision Synthesis](docs/research-runs/2026-06-01-submission-decision-synthesis.md) | 96桌38,400手完整合成；Bot 7.6 保持提交推荐 (Pav-heavy保险)；drawdisc_v1 综合最优 (Pav-light备选)；v3 混合场最优 |
| 2026-05-31 | [Kelly-Style Risk Control Feasibility](docs/research-runs/2026-05-31-kelly-style-risk-control-feasibility.md) | Kelly 风格 EV 风控可行性研究；推荐实验 B (continue gate)，Bot 9.x 线，在 8.0 之后 |
| 2026-05-31 | [Bot 8.0 Composition Direction](docs/research-runs/2026-05-31-bot-8-0-composition-direction.md) | drawdisc_v1 机制分解；选择 A (draw discipline facing-bet)；Bot 8.0 实施规范 |
| 2026-05-31 | [Bot 7.8 Facing Bet Direction](docs/research-runs/2026-05-31-bot-7-8-facing-bet-decision.md) | 800手行动日志分析；零次 turn/river 面对下注行动；建议 draw discipline 组合 |
| 2026-05-31 | [Bot 7.6 Mixed/Reference Confirmation](docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md) | 30种子混合/参考场确认；总证据 62种子/24,800手；7.6替换7.0提交 |
| 2026-05-31 | [Bot 7.6 Strong-Field Confirmation](docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md) | 20种子强场确认；爆冷率从80%降至50%；-30pp优势 |
| 2026-05-31 | [Qualifier Format Confirmation Matrix](docs/research-runs/2026-05-31-qualifier-format-confirmation-matrix.md) | 30桌400手资格赛距离矩阵；Bot 7.0 v4 跨场均值+2,475 #1 |
| 2026-05-31 | [Bot 7.7 Barrel Control V2 Build & Smoke](docs/research-runs/2026-05-31-bot-7-7-barrel-control-v2-build-and-smoke.md) | 10种子消融；门控失败 (爆冷30% vs 30%) |
| 2026-05-31 | [Bot 7.7 Direction](docs/research-runs/2026-05-31-bot-7-7-direction.md) | 800手完整行动日志；96% 河牌损失在配对面；建议两对桶控扩展 |
| 2026-06-01 | [drawdisc v1 Submission-Candidate Confirmation](docs/research-runs/2026-06-01-drawdisc-v1-submission-candidate-confirmation.md) | 36桌400手资格赛确认；门控失败 (drawdisc均值+3,590 vs 7.6 +2,601, 差距+989>500, 爆冷19.4%<41.7% but 仅赢1/3场)；7.6保持提交推荐 |
| 2026-06-01 | [v3 Submission-Candidate Confirmation](docs/research-runs/2026-06-01-v3-submission-candidate-confirmation.md) | 36桌400手资格赛确认；门控失败 (v3均值+1,120 vs 7.6 +1,073, 差距+48<500)；drawdisc_v1 +4,223最优；7.6保持提交推荐 |
| 2026-06-01 | [Submission-Candidate Robustness Matrix](docs/research-runs/2026-06-01-submission-candidate-robustness-matrix.md) | 24桌三场资格赛矩阵；v3均值+4,633 #1 爆冷20.8%；选择B (v3需单独确认)；7.6保持当前提交 |
| 2026-05-31 | [Bot 7.6 Barrel Control Build & Smoke](docs/research-runs/2026-05-31-bot-7-6-barrel-control-build-and-smoke.md) | 12种子消融；-8.3pp爆冷；门控通过 |
