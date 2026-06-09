# Fullhouse 扑克 Bot 研究库

[English README](README.md)

这是一个围绕 Fullhouse Hackathon No-Limit Texas Hold'em 赛制构建的扑克 Bot 研究与工程仓库。它展示了从规则策略、权益估计、对手画像、场型适应、消融实验、验证到提交包整理的完整开发过程。

## 项目概览

| 项目 | 内容 |
|---|---|
| 领域 | 6-max 100BB No-Limit Texas Hold'em Swiss 赛制 Bot |
| 语言 | Python 3.10 为主，少量 JavaScript 分析脚本 |
| 核心接口 | `decide(game_state: dict) -> dict` |
| 主要引擎 | `docs/official-fullhouse-engine/` |
| Bot 归档 | `docs/official-fullhouse-engine/bots/` |
| 提交包 | `提交/` |
| 研究记录 | `docs/research-runs/`, `docs/dev-history/` |

## 当前研究结果

最后阶段的主线是 13.x 系列，基于 Qualification 1 的真实比赛数据进行窄带修复和跨场验证。适合作为公开展示的代表版本包括：

| 版本 | 角色 | 摘要 |
|---|---|---|
| `mybot_13_25_fold_to_raise_v1` | 最终候选 | 新增对手 fold-to-raise 画像，用于偷盲和诈唬频率门控。 |
| `mybot_13_24_gated_lucas_v1` | 稳定门控组合 | 将三项 Lucas 启发策略放入场型门控。 |
| `mybot_13_17_board_filter_v1` | 牌面过滤里程碑 | 引入数学化的翻后牌面与范围过滤。 |
| `mybot_13_6_field_adapt_v1` | 混合场基线 | 基于桌面 VPIP/PFR 的动态场型适应。 |
| `mybot_final_drawdiscipline_v1` | Qualification 1 主基线 | 独立 Draw Discipline 稳定参考版本。 |

## 这个仓库展示了什么

- 从基线规则引擎到多版本策略系统的完整迭代。
- 实用扑克 Bot 工程：权益估计、范围建模、对手画像、风险门控。
- 工程化实验方法：固定种子、Swiss 排名、A/B 对比、消融实验、失败样本复盘。
- 基于证据的研究判断：不是所有复杂模型都会保留，多个方向在验证不足时被主动停止。
- 将比赛工作区整理成公开作品集仓库所需的文档化和隐私审查过程。

## 仓库结构

```text
.
├── README.md                         # 英文公开入口
├── README.zh-CN.md                   # 中文公开入口
├── docs/
│   ├── README.md                     # 文档入口
│   ├── ARCHITECTURE.md               # 系统架构
│   ├── DEVELOPMENT.md                # 开发流程
│   ├── RESEARCH_METHODOLOGY.md       # 研究方法
│   ├── REPRODUCIBILITY.md            # 复现说明
│   ├── PUBLICATION_REVIEW.md         # 公开发布隐私审查
│   ├── dev-history/                  # 版本历史
│   ├── research-runs/                # 实验报告
│   └── official-fullhouse-engine/    # 引擎与 Bot 实现
├── scripts/                          # 评估与分析脚本
├── tools/                            # 研究工具和仪表盘
├── solver_external/                  # 可选求解器资源
├── round1data/                       # 比赛数据快照
└── 提交/                             # 提交包
```

## 快速开始

主要 Bot 工作流依赖 Python 3.10 环境。如果本地没有完整虚拟环境，需要先按官方引擎依赖重建环境。

```powershell
# 验证 Bot
docs/official-fullhouse-engine/.venv310/Scripts/python.exe `
  docs/official-fullhouse-engine/sandbox/validator.py `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py --json

# 编译检查 Bot
docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py

# 运行 Swiss 风格基准
docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/swiss_massive_v2.py
```

## 文档

| 文档 | 用途 |
|---|---|
| [docs/README.md](docs/README.md) | 文档入口和推荐阅读顺序。 |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Bot 架构、数据流和设计取舍。 |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | 版本管理、验证、打包和本地工作流。 |
| [docs/RESEARCH_METHODOLOGY.md](docs/RESEARCH_METHODOLOGY.md) | 实验设计和晋级/拒绝标准。 |
| [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) | 如何重新运行核心检查。 |
| [docs/PUBLICATION_REVIEW.md](docs/PUBLICATION_REVIEW.md) | 公开发布前的隐私与安全审查。 |
| [docs/PUBLIC_REPO_PLAN.md](docs/PUBLIC_REPO_PLAN.md) | 公开仓库发布清理计划。 |

## 公开发布说明

这个仓库是从更大的比赛工作区清理出来的公开作品集版本。私有助手状态、本地临时数据、门户网页快照、含本地路径的原始日志和其他不适合公开的产物已经从公开历史中移除。保留下来的历史用于展示有意义的开发过程，同时避免真实邮箱、实名和本机路径泄漏。
