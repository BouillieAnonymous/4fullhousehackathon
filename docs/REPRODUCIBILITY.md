# Reproducibility / 复现说明

> 中文：本项目保留了大量本地实验材料，但公开复现时需要区分“核心可复现路径”和“历史原始数据”。  
> English: This repository keeps many local experiment artifacts, but public reproduction should distinguish the core reproducible path from raw historical data.

## Environment / 环境

中文：
- 推荐 Python 3.10。
- 主要环境路径为 `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`。
- 核心依赖来自官方引擎和 `eval7`。
- Windows PowerShell 命令在本仓库中最常用；Linux/macOS 需要调整路径分隔符。

English:
- Python 3.10 is recommended.
- The main environment path is `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`.
- Core dependencies come from the official engine and `eval7`.
- Windows PowerShell commands are the most common in this repository; Linux/macOS users need path adjustments.

## Minimal Checks / 最小检查

```powershell
# 1. Compile the final candidate / 编译最终候选
docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py

# 2. Validate sandbox compliance / 验证沙盒合规
docs/official-fullhouse-engine/.venv310/Scripts/python.exe `
  docs/official-fullhouse-engine/sandbox/validator.py `
  docs/official-fullhouse-engine/bots/mybot_13_25_fold_to_raise_v1/bot.py --json
```

## Experiment Reproduction / 实验复现

中文：
- `scripts/compare_versions.py` 用于跨版本对比。
- `scripts/swiss_massive_v2.py` 用于大规模 Swiss 风格测试。
- `scripts/swiss_full_rankings.py` 用于完整排名输出。
- 部分脚本依赖特定历史数据、相对路径或已存在的 Bot 目录；运行前先阅读脚本顶部说明。

English:
- `scripts/compare_versions.py` compares versions.
- `scripts/swiss_massive_v2.py` runs larger Swiss-style tests.
- `scripts/swiss_full_rankings.py` outputs full rankings.
- Some scripts depend on historical data, relative paths, or existing bot directories; read the script header before running.

## Known Reproducibility Limits / 已知复现限制

中文：
- `round1data/` 包含比赛快照和下载日志，公开前可能需要脱敏或移除。
- `solver_external/` 包含第三方求解器二进制和大量结果文件，不是核心运行时依赖。
- 历史实验使用了固定种子，但不同机器、依赖版本和并发方式可能造成轻微差异。
- `.venv*` 不应作为公开仓库的一部分，理想公开版应提供依赖文件而不是提交虚拟环境。

English:
- `round1data/` contains competition snapshots and downloaded logs; it may need sanitization or removal before public release.
- `solver_external/` contains third-party solver binaries and large result files; it is not a core runtime dependency.
- Historical experiments used fixed seeds, but machine, dependency, and concurrency differences may still cause small variation.
- `.venv*` should not be part of a public repository; a clean public release should provide dependency files instead of committing virtual environments.

## Clean Public Reproduction Target / 干净公开复现目标

中文：公开版最理想的复现路径是：官方引擎 + 核心 Bot + 轻量评估脚本 + 少量脱敏样例数据。历史完整日志、portal 快照和大体积求解器资产应作为可选 artifact，而不是默认仓库内容。

English: The ideal public reproduction path is: official engine, core bots, lightweight evaluation scripts, and a small sanitized sample dataset. Full historical logs, portal snapshots, and large solver assets should be optional artifacts rather than default repository content.
