# CLAUDE.md — Fullhouse Poker Bot Research

## 核心规则

### 1. 每次改动后必须 Git 提交并推送

- **做完任何代码改动后，立即 commit 并 push**，不允许有未提交的修改留在工作区
- 每次改完检查 `git status`，确认没有遗漏的 untracked 或 modified 文件
- Commit message 使用英文，简洁描述改动内容
- 如果有多个逻辑独立的改动，分多次 commit

### 2. 所有 Bot 测试使用项目自带的 Python 环境

- 项目有三个 venv，根据不同场景使用：

| 场景 | Python 路径 |
|------|------------|
| **Bot 开发/测试/沙盒验证（主）** | `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`（Python 3.10） |
| **Bot 10 系列** | `.venv-bot10/Scripts/python.exe`（Python 3.10） |
| **资格赛数据分析** | `.venv-qualifier/Scripts/python.exe`（Python 3.12） |

- **禁止**使用系统 Python（`python`、`python3`、`py`）运行 bot 相关脚本
- py_compile 检查也用引擎 venv：`docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile <file>`

### 3. 新 Bot 版本按编号顺序递增，并同步更新 README.md

**版本编号规则：**

- 命名格式：`mybot_<major>_<minor>[_<patch>][_<描述性后缀>]`
  - `major`：大版本号，重大架构/策略变更时递增
  - `minor`：小版本号，功能迭代时递增
  - `patch`：补丁号，小幅修复时递增（可选）
  - `描述性后缀`：可选，简要描述如 `barrel_control_v1`、`deep_stack_variance_penalty_v1`
- **禁止手动指定版本号**，必须先扫描 `docs/official-fullhouse-engine/bots/` 下所有 `mybot_*` 目录，找到已有最高版本，然后按序递增
- 当前版本线：12.x（最高 major=12，`mybot_12_0_confidence_exploit_override_v1`），下一新 major 为 `mybot_13_0`
- 同一 major 下新增 minor：如已有 `mybot_7_6`，下一个为 `mybot_7_7`
- 同一 minor 下新增 patch：如已有 `mybot_5_2_8`，下一个为 `mybot_5_2_9`

**README 同步要求：**

- 每次创建新 bot 版本时，必须在 README.md 中同步更新版本信息，包括：
  - **版本号与命名**：新 bot 的目录名和定位
  - **技术路线**：本次迭代采用的核心策略/算法思路
  - **相比上一版的关键改动**：改了什么、为什么改
  - **预期收益与风险**：期望改进的方向和已知的取舍
- 保持 README.md 可以作为完整的版本演进索引，随时查阅每个版本的来龙去脉

### 4. 每次研究完成后生成中文 Markdown 报告

- 每次完成一项研究分析（基准测试、消融实验、对手对比、数据分析等），在对应模块目录下生成一份**中文** Markdown 格式的详细报告
- 报告命名格式：`<日期>-<研究主题>.md`，例如 `2026-06-02-5_2_8消融实验结果.md`
- 报告应包含：研究目的、实验方法、原始数据、关键发现、结论与建议
- 图表和关键数字必须保留在报告中
- 报告存放位置：`docs/research-runs/<对应实验目录>/`

### 5. 每次所有任务完成结束发一个”完毕”

### 6. 每个大版本维护详细开发日志文档

- 在 `docs/dev-history/` 下维护开发历史文档，每个大版本一个 Markdown 文件
- 文件命名：`docs/dev-history/version-<major>.md`，如 `version-5.md`、`version-12.md`
- 每个大版本日志必须包含以下三个章节：

#### 一、大版本概述
- 该 major 版本的整体目标、核心理念和技术方向
- 启动背景：基于什么问题或观察开启这个版本线
- 架构层面的关键决策和取舍

#### 二、各子版本详细迭代记录

每创建一个子版本（major.minor.patch），在日志中追加一条详细记录，包含：

**基础信息：**
- 完整目录名、创建日期、基于哪个版本修改

**迭代逻辑与动机（为什么改）：**
- 上一版存在什么问题或发现了什么改进空间
- 本次迭代想解决什么、想验证什么假设
- 改动思路的理论依据（数学推导、博弈论原理、经验启发式等）

**详细实现逻辑（怎么改的）：**
- 完整的算法/策略改动描述，不是一句话，而是把核心逻辑讲清楚
- 关键参数及其含义、取值范围、默认值
- 涉及的条件分支、阈值、计算公式
- 如果改动涉及多个模块（翻前/翻后/河牌/多人底池等），逐一说明
- 数据文件的变更（新增/修改了哪些训练数据、查找表、范围文件等）

**验证方式与结果（怎么测的）：**
- 沙盒验证是否通过、编译检查是否通过
- 运行了哪些测试脚本（Swiss 基准、消融实验、对手对战等）
- 测试参数：手数、对手阵容、stack 配置
- 测试结果：胜率、EV、排名、关键指标对比上一版的变化
- 如果做了消融实验：消融了哪个组件、对照组设置、各实验组结果
- 验证结论：改动是否有效、假设是否成立

#### 三、版本总结
- 该大版本的最终成果、最强子版本及成绩
- 版本线的核心发现和经验教训
- 已知未解决的问题
- 下一步迭代方向

- **每创建一个新 bot，必须同步更新对应大版本的开发日志**
- 如果是全新 major 版本，先创建新的 `version-<major>.md`，写入概述，再追加第一条子版本记录

## 项目概览

Fullhouse Hackathon No-Limit Texas Hold'em 扑克 Bot 研究与开发项目（6-max, 100BB, Swiss 赛制）。

- **语言**：Python 3.10
- **核心依赖**：`eval7`（蒙特卡洛手牌评估）
- **Bot 接口**：`def decide(game_state: dict) -> dict`，接收游戏状态，返回动作
- **运行时约束**：2 秒动作超时、无网络、只读、~768MB 内存、0.5 CPU 核

## 关键目录

| 目录 | 用途 |
|------|------|
| `docs/official-fullhouse-engine/bots/` | **所有 bot 代码**（~148 个），含自己的 bot 和参考 bot，新建 bot 也放这里 |
| `docs/official-fullhouse-engine/sandbox/` | 沙盒验证器 `validator.py` |
| `docs/official-fullhouse-engine/.venv310/` | 引擎专用 Python 3.10 venv |
| `scripts/` | ~70 个测试/评估/分析脚本 |
| `docs/dev-history/` | **开发历史日志**，每个大版本一个 `.md`，记录该版本下所有 bot 迭代过程 |
| `docs/research-runs/` | 研究报告归档 |
| `提交/` | 已提交的 bot 包（源码 + .zip） |
| `round1data/` | 资格赛第 1 轮比赛数据 |
| `solver_external/` | TexasSolver GTO 求解器（v0.2.0） |
| `tools/` | 工具脚本、GTO 图表转换器 |

## 常用命令

```bash
# 验证 bot 是否通过沙盒检查
docs/official-fullhouse-engine/.venv310/Scripts/python.exe docs/official-fullhouse-engine/sandbox/validator.py docs/official-fullhouse-engine/bots/<bot_name>/bot.py --json

# 新加坡 bot：在 bots/ 下新建目录，放入 bot.py，然后验证
# mkdir -p docs/official-fullhouse-engine/bots/mybot_<version>/

# 编译检查
docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile docs/official-fullhouse-engine/bots/<bot_name>/bot.py

# Swiss 锦标赛基准测试
docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/swiss_massive_v2.py

# 查看 git 状态
git status
```
