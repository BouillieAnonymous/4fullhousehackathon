# Fullhouse 项目文档

## Research visualization

- `fullhouse-bot-math-zero-base-guide.zh.md`: 0 基础中文学习文档，解释项目数学逻辑和不同 bot 的数学逻辑。
- `research-dashboard.md`: Streamlit dashboard 使用说明。
- `bot-lineage.html`: 离线 Fullhouse bot research knowledge graph。
- `bot-lineage.svg`: 同一张 knowledge graph 的 SVG 版本。
- `bot-technology-map.md`: 按 bot / phase / route / status / 保留或淘汰原因整理的技术路线表。
- `research-flow-dashboard/`: React Flow 版本的离线交互式 knowledge graph。

## Objective Swiss Benchmark

最新大样本客观 Swiss 测试结果保存在：

- `swiss-objective-benchmark/objective-swiss-benchmark.md`
- `swiss-objective-benchmark/objective-swiss-benchmark-aggregate.json`
- `swiss-objective-benchmark/objective-swiss-benchmark-summary.csv`

目标配置为 6-max 50 个 seed、9-max 30 个 seed、每个 seed 8 轮、每场 400 hands。实际成功完成 79 个 Swiss run；9-max seed `4028` 超时，已记录到 `swiss-objective-benchmark/objective-swiss-benchmark-run-errors.jsonl`。

这个目录存放 Fullhouse Hackathon 的调研材料、研究总档案、官方环境副本和测试结果。

- `fullhouse-official-constraints.md`: 官方限制与本项目工程取舍的统一口径，区分沙盒硬限制和当前阶段不采用完整实时 solver 的工程选择。
- `fullhouse-research-archive.md`: 按历史顺序编号合并的完整研究总档案，推荐优先阅读。
- `research-dashboard.md`: 本地 Streamlit dashboard 的安装、启动和页面说明。
- `research-source-docs/`: 总档案对应的原始研究文档，全部按原文件保留。
- `official-fullhouse-engine/`: 从官方 GitHub 仓库复制的比赛本地环境，包含引擎、沙盒、参考 bot、demo 和测试。
- `official-fullhouse-engine-human/`: 官方环境的实验副本，新增 `human_demo.py`。
- `swiss-final-results/`: final Swiss 专项研究的原始 JSON 和聚合表。
- `swiss-endurance-results/`: strong-table endurance 研究的原始 JSON 和聚合表。

## 最新测试体系

除了固定 heads-up、9 人混合桌和 battle royale，现在新增了 Swiss 海选模拟器：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2101
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201
```

第一轮 Swiss 测试共跑了 60 场 match、约 24,000 hands。后续 final Swiss 专项又跑了 260 场 match、约 104,000 hands。强桌耐压窄研究继续跑了 600 场 match、约 240,000 hands。最新结论是：`mybot_v5_candidate` 不应直接作为默认提交候选；`mybot_v_final` 已更新为 draw-discipline 版本，作为当前 Swiss qualifier 提交候选。

## 限制口径

所有开发文档统一按 `fullhouse-official-constraints.md` 区分两类内容：

- 官方硬限制：2 秒行动、无网络、运行时只读、不能外部 API/LLM、不能读取隐藏信息、资源受限、不能绕过沙盒。
- 本项目工程取舍：当前阶段暂不采用运行时完整 GTO/CFR solver 或大型实时 tree search，保持 rule-based / equity-based / risk-controlled。完整 GTO/CFR、blueprint、权重或查表数据不是官方按名称禁止；若未来使用，只能作为合规只读 `data/` 并在 import 阶段加载。
