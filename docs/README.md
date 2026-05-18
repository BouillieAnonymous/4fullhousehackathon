# Fullhouse 项目文档

这个目录存放 Fullhouse Hackathon 的调研材料和官方环境副本。

- `fullhouse-project-research.md`: 中文调研说明，概括项目目标、赛制、技术环境和注意事项。
- `fullhouse-local-setup-windows.md`: Windows 本地测试环境部署记录和常用命令。
- `fullhouse-human-player-experiment.md`: 在官方引擎副本中加入网页真人玩家的实验记录。
- `poker-math-winning-logic.md`: 德州扑克数学原理、论文地图和赢牌逻辑分类。
- `logic-bot-experiments.md`: 按 A-J 不同赢牌逻辑实现多个 bot 后的 validator 与 match 测试结果。
- `bot-algorithm-comparison.md`: A-J 逻辑算法与前面综合 bot 的横向对比，按顺序记录无随机、随机 all-in、no-all-in 随机和补齐 A-J 四阶段结果。
- `bot-math-logic.md`: 当前所有 bot 的数学逻辑、公式、决策变量、A-J 对应关系和优缺点说明。
- `all-bot-battle-royale.md`: 当前 17 个 bot 的 17 场轮换大乱斗完整 summary 数据和总表。
- `mybot-v2-route-comparison.md`: 基于原始 `mybot` 拆出的 value、range、balanced、risk、exploit 五条 v2 技术路线对比。
- `mybot-round-1-v3-report.md`: 第一轮连续研究，创建 v3 core、anti-balanced、value-risk、balanced-exploit、range-light 等版本。
- `mybot-round-2-v4-report.md`: 第二轮连续研究，围绕高 EV、anti-balanced 和 stable 路线继续收敛。
- `mybot-round-3-v5-report.md`: 第三轮连续研究，创建 v5 candidate、low-variance 和 anti-balanced 版本。
- `mybot-research-final-summary.md`: 三轮连续实验总总结，记录 commit、push、最佳路线和下一步合并建议。
- `mybot-swiss-qualifier-simulation.md`: 新增 Swiss-style qualifier simulation 报告，按更接近海选的累计 chip delta 赛制比较各 bot。
- `mybot-v-final-swiss-research.md`: 围绕 Swiss qualifier 创建 final A/B/C，最终确认 `mybot_v_final` 采用 `mybot_stable_v4` 的干净复制版。
- `mybot-final-strong-table-endurance.md`: 围绕 `mybot_v_final` 的强桌耐压研究，最终采用 `drawdiscipline_v1` 逻辑更新 final。
- `official-fullhouse-engine/`: 从官方 GitHub 仓库复制的比赛本地环境，包含引擎、沙盒、参考 bot、demo 和测试。
- `official-fullhouse-engine-human/`: 官方环境的实验副本，新增 `human_demo.py`。

## 最新测试体系

除了固定 heads-up、9 人混合桌和 battle royale，现在新增了 Swiss 海选模拟器：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2101
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201
```

第一轮 Swiss 测试共跑了 60 场 match、约 24,000 hands。后续 final Swiss 专项又跑了 260 场 match、约 104,000 hands。强桌耐压窄研究继续跑了 600 场 match、约 240,000 hands。最新结论是：`mybot_v5_candidate` 不应直接作为默认提交候选；`mybot_v_final` 已更新为 draw-discipline 版本，作为当前 Swiss qualifier 提交候选。
