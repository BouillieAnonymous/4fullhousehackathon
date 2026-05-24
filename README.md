# Fullhouse Poker Bot Research

## Objective Swiss Benchmark

最新大样本客观 Swiss 测试结果见：

- `docs/swiss-objective-benchmark/objective-swiss-benchmark.md`
- `docs/swiss-objective-benchmark/objective-swiss-benchmark-aggregate.json`
- `docs/swiss-objective-benchmark/objective-swiss-benchmark-summary.csv`

本轮目标配置为 6-max 50 个 seed、9-max 30 个 seed、每个 seed 8 轮、每场 400 hands。实际成功完成 79 个 Swiss run；9-max seed `4028` 在本机测试中超时，已记录到 `objective-swiss-benchmark-run-errors.jsonl`。

这个仓库用于研究和测试 Fullhouse Hackathon 的 No-Limit Texas Hold'em Python bot。

项目目标不是声称某个 bot 能稳定赢钱，而是在官方本地引擎里持续做可复现实验：阅读官方接口，建立数学策略版本，跑 validator、match、混合桌、大乱斗和 Swiss-style qualifier simulation，然后用 Git 记录每一轮结果。

## Bot 2.0: Continuous Decision Engine

Bot 2.0 是当前新的主开发路线。旧的 `mybot_v_final` / `mybot_value_risk_v3` 系列仍然保留作为稳定 baseline，但 2.0 不是旧 bot 小修，也不是复制 Pav。

Bot 2.0 的目标是建立 `continuous decision vector + softmax probability policy + hard safety filter` 的可调框架，让策略可以后续做 validator、smoke test、CRN A/B、parameter sweep、strong reference pool 和 objective Swiss validation。

核心路径：

- 新 bot：`docs/official-fullhouse-engine/bots/mybot_2_0/bot.py`
- 2.0 总设计文档：`docs/official-fullhouse-engine/bots/mybot_2_0/README.md`
- 2.0 开发设计记录：`docs/official-fullhouse-engine/bots/mybot_2_0/development-design-log.md`

## MyBot 2.1: Vector Space v2

MyBot 2.1 是当前新的实验方向。它保留 MyBot 2.0 作为 baseline，不覆盖旧 bot，也不把自己标记为正式主提交 bot。

2.1 的目标是把内部判断从 `hero hand + 粗风险` 升级为：

```text
hero hand strength
+ table action context
+ villain current-hand range strength
+ price / stack risk
+ board ownership
+ multiway pressure
= effective_equity / fold_pressure / call_confidence / raise_confidence
```

核心路径：

- 新 bot：`docs/official-fullhouse-engine/bots/mybot_2_1/bot.py`
- 2.1 设计文档：`docs/official-fullhouse-engine/bots/mybot_2_1/README.md`
- 2.1 开发记录：`docs/official-fullhouse-engine/bots/mybot_2_1/development-design-log.md`
- 2.1 alpha 测试报告：`docs/official-fullhouse-engine/bots/mybot_2_1/test-report-alpha.md`

## MyBot 2.2: Disaster-Risk Safety Framework

MyBot 2.2 是 MyBot 2.1 的结构性安全升级版本，并以独立目录保留版本边界。它保留 v21 的 range、price、board ownership 与 raise commitment 架构，新增灾难亏损、raise-fold、公共牌共享陷阱、下注线升级、river 极化、all-in 跟注与薄价值打过头风险变量。

核心路径：

- 新 bot：`docs/official-fullhouse-engine/bots/mybot_2_2/bot.py`
- 开发历史：`docs/official-fullhouse-engine/bots/mybot_2_2/development-history.md`
- 设计记录：`docs/official-fullhouse-engine/bots/mybot_2_2/development-design-log.md`
- synthetic safety audit：`scripts/audit_mybot_2_2_behavior.py`
- safety-first tuner：`scripts/tune_mybot_2_2_params.py`

Safety-first tuning 状态：

- `autotune_campaign_2201` 已完成两个短 search cycles，共评估 `48` 个 trials。
- 本轮产生 `15` 个 valid parents；最好候选为 `c0_0024`，仅作为 holdout candidate。
- 下一验证阶段为 medium holdout。
- 当前没有将任何 `best_config` 应用到正式 `mybot_2_2/bot.py`。

## 当前结论

最新 Swiss 海选模拟显示，单看 battle royale 最高收益并不够。按更接近海选的 Swiss-system 赛制测试后，当前稳定 baseline 仍是 `mybot_v_final` / `mybot_value_risk_v3` 系列；`mybot_2_1` 保留为 vector-space-v2 实验基线，新的结构性安全升级方向为 `mybot_2_2`。

- 稳定 baseline：`mybot_v_final` / `mybot_value_risk_v3`
- 保留 baseline framework：`mybot_2_0`
- vector-space-v2 实验基线：`mybot_2_1`
- 结构性安全升级实验方向：`mybot_2_2`
- baseline 来源：先由 `mybot_stable_v4` 收敛而来，随后在 strong-table endurance study 中吸收 `drawdiscipline_v1` 的高压听牌跟注纪律
- 暂不推荐直接提交：`mybot_v5_candidate`
- 在新实验版本完成客观验证前，旧 bot 仍作为提交 baseline。

Swiss 测试记录见：

- `docs/fullhouse-research-archive.md`
- `docs/research-source-docs/mybot-swiss-qualifier-simulation.md`
- `docs/research-source-docs/mybot-v-final-swiss-research.md`
- `docs/research-source-docs/mybot-final-strong-table-endurance.md`

## 项目结构

- `docs/official-fullhouse-engine/`: 官方 Fullhouse 引擎本地副本，包含 `sandbox/validator.py`、`sandbox/match.py` 和所有 bot。
- `docs/official-fullhouse-engine/bots/mybot/`: 原始 baseline bot，也叫 RangeFinder。
- `docs/official-fullhouse-engine/bots/mybot_*`: 后续实验版本。
- `docs/official-fullhouse-engine/bots/mybot_2_0/`: Bot 2.0 continuous decision engine，新主开发路线，包含 `bot.py`、`README.md` 和 `development-design-log.md`。
- `docs/official-fullhouse-engine/bots/mybot_2_1/`: Bot 2.1 vector-space-v2 / range-aware / safety-gated 实验方向，包含 `bot.py`、设计文档、开发记录和 alpha 测试报告。
- `docs/official-fullhouse-engine/bots/mybot_2_2/`: Bot 2.2 disaster-risk / tail-risk-gated 结构性安全升级实验方向，包含独立 bot、版本历史、设计记录和 tuning 说明。
- `docs/official-fullhouse-engine/bots/logic_*`: 按 A-J 数学逻辑拆分实现的测试 bot。
- `scripts/run_swiss_qualifier.py`: Swiss-style 海选模拟器。
- `tools/research_dashboard.py`: 本地 Streamlit 研究 dashboard，用来可视化版本谱系、Swiss 排名变化、累计 delta 和 collapse。
- `docs/fullhouse-research-archive.md`: 按历史顺序合并的研究总档案。
- `docs/research-dashboard.md`: dashboard 安装、启动和页面说明。
- `docs/research-source-docs/`: 总档案对应的原始研究文档，按原文件保留。
- `docs/`: 文档入口、官方环境副本、测试结果和研究材料。

## 本地环境

Windows 推荐使用 Python 3.10。当前官方环境虚拟环境位置大致为：

```powershell
docs\official-fullhouse-engine\.venv310\
```

进入官方引擎目录：

```powershell
cd "REPO_ROOT\docs\official-fullhouse-engine"
$env:PYTHONUTF8 = "1"
```

运行 validator：

```powershell
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot\bot.py --json
```

运行 Bot 2.0 validator（Windows PowerShell）：

```powershell
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_0\bot.py --json
```

运行 Bot 2.0 validator（Linux/macOS）：

```bash
python sandbox/validator.py bots/mybot_2_0/bot.py --json
```

运行 Bot 2.1 validator（Windows PowerShell）：

```powershell
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_1\bot.py --json
```

运行 Bot 2.2 validator（Windows PowerShell）：

```powershell
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_2\bot.py --json
```

运行普通 match：

```powershell
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot\bot.py bots\shark\bot.py --hands 400 --seed 42 --json
```

Bot 2.0 开发流程：

1. validator
2. smoke test
3. vs old baseline
4. CRN A/B
5. small parameter sweep
6. strong reference pool
7. objective Swiss validation

详细技术说明放在 `docs/official-fullhouse-engine/bots/mybot_2_0/README.md`；详细程序设计和开发记录放在 `docs/official-fullhouse-engine/bots/mybot_2_0/development-design-log.md`。

## Swiss 海选模拟

从仓库根目录运行：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2101
```

9-max：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201
```

脚本会按累计 chip delta 排序，把分数接近的 bot 分到同桌，调用官方 `sandbox/match.py`，并输出 cumulative delta、median、positive rate、bust count、worst-3 average 等指标。

## 研究 Dashboard

安装依赖：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m pip install streamlit plotly pandas networkx pyvis
```

启动：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m streamlit run tools\research_dashboard.py
```

说明文档见：

- `docs/research-dashboard.md`

## 主要研究文档

推荐先看总档案：

- `docs/fullhouse-research-archive.md`: 01 到 16 按历史顺序合并的完整研究记录。
- `docs/fullhouse-official-constraints.md`: 官方限制与本项目工程取舍的统一口径。

原始分散文档仍然保留，统一放在：

- `docs/research-source-docs/`

## 官方限制与工程取舍

bot 策略遵守 Fullhouse 本地比赛约束。统一口径见 `docs/fullhouse-official-constraints.md`。

官方限制：

- 每次行动必须在 2 秒内返回合法动作；超时、异常或非法动作会导致本手牌自动 fold。
- 比赛运行时不联网，不调用外部 LLM、API、webhook、DNS、socket 或服务器。
- 运行时不写文件；沙盒文件系统只读。
- 可以在模块 import 阶段读取提交包里的只读 `data/`，但行动阶段不能做文件 I/O。
- 不能读取其他 bot 的代码、隐藏牌、进程信息或内存状态。
- 资源限制约为 768 MB RAM 和 0.5 CPU core。
- 不能用线程、异步任务、后台进程、`subprocess`、`os.system` 或反射逃逸绕过沙盒和 2 秒限制。

本项目当前阶段的工程取舍：

- 完整 GTO/CFR solver 不是官方按名称禁止；官方允许用只读 `data/` 携带 CFR blueprint、神经网络权重或 equity table。
- 当前提交候选没有采用运行时完整 GTO/CFR solver 或大型 tree search。
- 当前主线保持 rule-based、equity-based、risk-controlled，以优先满足速度、稳定性和可验证性。
