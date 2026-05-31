# Fullhouse Poker Bot Research

Fullhouse Hackathon No-Limit Texas Hold'em Python bot 研发仓库。
6-max 100BB Swiss 赛制。

## 当前提交版本

**`mybot_anti_balanced_v1`** — 703 行，公式翻前 + 公式翻后 + 4 离散剥削标志。

29-bot Swiss 排名 #3 (+77,955)，101-bot Swiss 排名 #2 (+112,718)。
详见 `docs/research-source-docs/final_swiss_report.md`

## 研发路线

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
