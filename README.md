# Fullhouse Poker Bot Research / Fullhouse 扑克 Bot 研究库

> 中文：这是一个围绕 Fullhouse Hackathon No-Limit Texas Hold'em 赛制构建的扑克 Bot 研究与工程仓库，重点展示从规则策略、权益估计、对手画像、消融实验到提交包验证的完整开发过程。
> English: This repository documents an end-to-end poker bot research project for the Fullhouse Hackathon No-Limit Texas Hold'em format, covering rule-based strategy design, equity estimation, opponent modelling, ablation testing, and submission validation.

## Project Snapshot / 项目概览

| Item / 项目 | 中文 | English |
|---|---|---|
| Domain / 领域 | 6-max 100BB No-Limit Texas Hold'em Swiss 赛制 Bot | 6-max 100BB No-Limit Texas Hold'em Swiss-format bot |
| Language / 语言 | Python 3.10 为主，少量 JavaScript 分析脚本 | Primarily Python 3.10, with a few JavaScript analysis scripts |
| Core interface / 核心接口 | `decide(game_state: dict) -> dict` | `decide(game_state: dict) -> dict` |
| Main engine / 主要引擎 | `docs/official-fullhouse-engine/` | `docs/official-fullhouse-engine/` |
| Bot archive / Bot 归档 | `docs/official-fullhouse-engine/bots/` | `docs/official-fullhouse-engine/bots/` |
| Submission packages / 提交包 | `提交/` | `提交/` |
| Research records / 研究记录 | `docs/research-runs/`, `docs/dev-history/` | `docs/research-runs/`, `docs/dev-history/` |

## Current Research Result / 当前研究结果

中文：最后阶段的主线是 13.x 系列，基于 Qualification 1 的真实比赛数据进行窄带修复和跨场验证。最终可展示的代表版本包括：

English: The final research line is the 13.x series, which used Qualification 1 match data to drive narrow fixes and cross-field validation. Representative versions for portfolio review are:

| Version / 版本 | Role / 角色 | Summary / 摘要 |
|---|---|---|
| `mybot_13_25_fold_to_raise_v1` | Final finalist candidate / 最终候选 | Added opponent fold-to-raise tracking and gated bluff/steal adjustments. 新增对手 fold-to-raise 画像，用于偷盲和诈唬频率门控。 |
| `mybot_13_24_gated_lucas_v1` | Stable gated composite / 稳定门控组合 | Combined three Lucas-inspired improvements behind field-dependent gates. 将三项外部启发策略放入场型门控。 |
| `mybot_13_17_board_filter_v1` | Board-filter milestone / 牌面过滤里程碑 | Added pure mathematical postflop range filtering. 引入纯数学牌面连接过滤。 |
| `mybot_13_6_field_adapt_v1` | Mixed-field baseline / 混合场基线 | Dynamic table-level VPIP/PFR field adaptation. 基于桌面 VPIP/PFR 的动态场适应。 |
| `mybot_final_drawdiscipline_v1` | Q1 primary baseline / Q1 主基线 | Independent Draw Discipline bot used as the stable reference. 独立 Draw Discipline 稳定参考版本。 |

## What This Repository Demonstrates / 这个仓库展示了什么

中文：
- 从 0 到多版本策略系统的完整迭代：规则引擎、权益估计、范围模型、对手画像、风险门控。
- 工程化实验方法：固定种子、Swiss 排名、A/B 对比、消融实验、失败样本复盘。
- 审慎的研究判断：不是所有复杂模型都会保留，多个方向在证据不足时被主动停止。
- 公开展示层已重新整理：根 README 和 `docs/` 新增文档均采用中英双语。

English:
- Full iteration from a baseline rule engine to multi-version strategy systems: rule logic, equity estimation, range modelling, opponent profiling, and risk gating.
- Engineering-oriented experiment design: fixed seeds, Swiss rankings, A/B comparisons, ablations, and failure review.
- Evidence-gated research decisions: several complex approaches were rejected or stopped when validation was weak.
- The public-facing documentation layer has been reorganized with bilingual Chinese/English documents.

## Repository Map / 仓库结构

```text
.
├── README.md                         # Bilingual public entry point / 双语公开入口
├── docs/
│   ├── README.md                     # Documentation hub / 文档入口
│   ├── ARCHITECTURE.md               # System design / 系统架构
│   ├── DEVELOPMENT.md                # Development workflow / 开发流程
│   ├── RESEARCH_METHODOLOGY.md       # Experiment method / 研究方法
│   ├── REPRODUCIBILITY.md            # How to reproduce checks / 复现说明
│   ├── PUBLICATION_REVIEW.md         # Public-release risk review / 公开发布审查
│   ├── dev-history/                  # Version history / 版本历史
│   ├── research-runs/                # Experiment reports / 实验报告
│   └── official-fullhouse-engine/    # Engine and bots / 引擎与 Bot
├── scripts/                          # Evaluation and analysis scripts / 评估与分析脚本
├── tools/                            # Research tools and dashboards / 研究工具
├── solver_external/                  # Optional solver assets / 可选求解器资产
├── round1data/                       # Competition data snapshot / 比赛数据快照
└── 提交/                             # Submission packages / 提交包
```

## Quick Start / 快速开始

中文：本仓库的主要代码路径依赖项目内 Python 3.10 环境。若本地没有完整虚拟环境，需要先按官方引擎依赖创建环境。

English: The main bot workflow expects a Python 3.10 environment. If the bundled virtual environment is not available, recreate it from the official engine requirements first.

```powershell
# Validate a bot / 验证 Bot
docs/official-fullhouse-engine/.venv310/Scripts/python.exe `
  docs/official-fullhouse-engine/sandbox/validator.py `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py --json

# Compile-check a bot / 编译检查 Bot
docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py

# Run a Swiss-style benchmark / 运行 Swiss 风格基准
docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/swiss_massive_v2.py
```

## Documentation / 文档

| Document / 文档 | Purpose / 用途 |
|---|---|
| [docs/README.md](docs/README.md) | Documentation hub and reading order. 文档入口和阅读顺序。 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Bot architecture, data flow, and design tradeoffs. Bot 架构、数据流和取舍。 |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Development workflow, naming, validation, and contribution rules. 开发流程、命名、验证和协作规范。 |
| [docs/RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) | Experiment design and decision criteria. 实验设计与决策标准。 |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | Reproduction notes and environment assumptions. 复现说明与环境假设。 |
| [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) | Public repository privacy and release checklist. 公开库隐私与发布清单。 |
| [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md) | Current-repo cleanup plan plus clean-repo fallback. 当前库清理方案与新库备选。 |
| [docs/dev-history/version-13.md](docs/dev-history/version-13.md) | Detailed 13.x development history. 13.x 详细开发史。 |

## Public-Release Notice / 公开发布提示

中文：本仓库包含比赛数据快照、历史交接文档、外部 bot 代码、求解器二进制和提交包。公开前请先阅读 [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) 和 [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md)。当前扫描未发现真实 API key 或邮箱，但发现若干不适合直接公开的真实显示名、本机路径和本地工具配置候选。参赛 Bot 名称可以作为项目品牌保留。

English: This repository contains competition data snapshots, historical handoff notes, external bot code, solver binaries, and submission packages. Read [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) and [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md) before making anything public. The current scan did not find real API keys or emails, but it did identify public-release risks such as real display names, local absolute paths, and local tool configuration. Competition bot names can remain as project branding.

## License / 许可证

中文：仓库中包含官方引擎、外部参考 bot、求解器和个人研究代码。公开前需要分别确认每个来源的许可证和再分发权限；在确认之前，不建议把整个仓库直接声明为单一开源许可证。

English: The repository includes the official engine, external reference bots, solver assets, and original research code. Before public release, verify the license and redistribution terms for each source. Until then, avoid presenting the entire repository under a single blanket open-source license.
