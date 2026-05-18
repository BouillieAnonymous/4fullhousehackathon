# Fullhouse Poker Bot Research

这个仓库用于研究和测试 Fullhouse Hackathon 的 No-Limit Texas Hold'em Python bot。

项目目标不是声称某个 bot 能稳定赢钱，而是在官方本地引擎里持续做可复现实验：阅读官方接口，建立数学策略版本，跑 validator、match、混合桌、大乱斗和 Swiss-style qualifier simulation，然后用 Git 记录每一轮结果。

## 当前结论

最新 Swiss 海选模拟显示，单看 battle royale 最高收益并不够。按更接近海选的 Swiss-system 赛制测试后，当前推荐：

- 提交候选：`mybot_v_final`
- 来源：先由 `mybot_stable_v4` 收敛而来，随后在 strong-table endurance study 中吸收 `drawdiscipline_v1` 的高压听牌跟注纪律
- 暂不推荐直接提交：`mybot_v5_candidate`
- 下一步建议：加入 hand-history 日志，定位剩余 `-10000` tail risk 的具体街道和动作

Swiss 测试记录见：

- `docs/mybot-swiss-qualifier-simulation.md`
- `docs/mybot-v-final-swiss-research.md`
- `docs/mybot-final-strong-table-endurance.md`

## 项目结构

- `docs/official-fullhouse-engine/`: 官方 Fullhouse 引擎本地副本，包含 `sandbox/validator.py`、`sandbox/match.py` 和所有 bot。
- `docs/official-fullhouse-engine/bots/mybot/`: 原始 baseline bot，也叫 RangeFinder。
- `docs/official-fullhouse-engine/bots/mybot_*`: 后续实验版本。
- `docs/official-fullhouse-engine/bots/logic_*`: 按 A-J 数学逻辑拆分实现的测试 bot。
- `scripts/run_swiss_qualifier.py`: Swiss-style 海选模拟器。
- `docs/`: 中文研究文档、实验报告和路线对比。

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

运行普通 match：

```powershell
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot\bot.py bots\shark\bot.py --hands 400 --seed 42 --json
```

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

## 主要研究文档

- `docs/fullhouse-project-research.md`: 项目背景和官方环境调研。
- `docs/fullhouse-local-setup-windows.md`: Windows 本地部署记录。
- `docs/poker-math-winning-logic.md`: 德州扑克数学原理、论文和赢牌逻辑分类。
- `docs/bot-math-logic.md`: 所有 bot 的数学策略解释。
- `docs/logic-bot-experiments.md`: A-J 逻辑 bot 的实现和测试。
- `docs/bot-algorithm-comparison.md`: 多种逻辑算法横向对比。
- `docs/all-bot-battle-royale.md`: 早期多 bot 大乱斗记录。
- `docs/mybot-v2-route-comparison.md`: v2 五路线实验。
- `docs/mybot-round-1-v3-report.md`: v3 研究轮。
- `docs/mybot-round-2-v4-report.md`: v4 研究轮。
- `docs/mybot-round-3-v5-report.md`: v5 研究轮。
- `docs/mybot-research-final-summary.md`: 3 轮连续研究总结。
- `docs/mybot-swiss-qualifier-simulation.md`: Swiss 海选模拟结果。
- `docs/mybot-v-final-swiss-research.md`: final A/B/C 和最终 `mybot_v_final` 的 Swiss 专项研究。
- `docs/mybot-final-strong-table-endurance.md`: `mybot_v_final` 的强桌耐压窄研究，最终把 final 更新为 draw-discipline 版本。

## 合规约束

bot 策略遵守 Fullhouse 本地比赛约束：

- 每次行动必须快速返回，目标低于 2 秒。
- 比赛时不联网。
- 比赛时不写文件。
- 不调用外部 LLM、API 或服务器。
- 不读取其他 bot 的代码、隐藏牌或进程信息。
- 不使用完整 GTO/CFR solver，第一阶段保持 rule-based、equity-based、risk-controlled。
