# Development Workflow / 开发流程

> 中文：本项目采用“版本化 Bot + 可复现实验 + 明确晋级/拒绝”的开发方式。  
> English: The project uses a workflow built around versioned bots, reproducible experiments, and explicit promote/reject decisions.

## Version Naming / 版本命名

中文：Bot 版本通常放在 `docs/official-fullhouse-engine/bots/`，命名格式为：

English: Bot versions usually live under `docs/official-fullhouse-engine/bots/`, using this naming pattern:

```text
mybot_<major>_<minor>[_<patch>][_<description>]
```

Examples / 示例：

```text
mybot_13_17_board_filter_v1
mybot_13_24_gated_lucas_v1
mybot_13_25_fold_to_raise_v1
```

## Development Loop / 开发循环

中文：
1. 定义一个小而可验证的假设。
2. 从已有稳定版本复制或派生新版本。
3. 只修改与该假设相关的逻辑。
4. 运行编译检查和沙盒 validator。
5. 运行固定种子的 smoke / Swiss / A/B 测试。
6. 写实验报告，明确 PROMOTE、REJECT 或 INCONCLUSIVE。
7. 若晋级，再创建提交包并更新文档。

English:
1. Define a narrow, testable hypothesis.
2. Fork from an existing stable version.
3. Change only the logic relevant to that hypothesis.
4. Run compile checks and the sandbox validator.
5. Run fixed-seed smoke, Swiss, or A/B tests.
6. Write an experiment report with PROMOTE, REJECT, or INCONCLUSIVE.
7. If promoted, create the submission package and update documentation.

## Validation Commands / 验证命令

```powershell
# Compile check / 编译检查
docs/official-fullhouse-engine/.venv310/Scripts/python.exe -m py_compile `
  docs/official-fullhouse-engine/bots/<bot_name>/bot.py

# Sandbox validation / 沙盒验证
docs/official-fullhouse-engine/.venv310/Scripts/python.exe `
  docs/official-fullhouse-engine/sandbox/validator.py `
  docs/official-fullhouse-engine/bots/<bot_name>/bot.py --json

# Cross-version comparison / 跨版本对比
docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/compare_versions.py

# Swiss benchmark / Swiss 基准
docs/official-fullhouse-engine/.venv310/Scripts/python.exe scripts/swiss_massive_v2.py
```

## Documentation Requirements / 文档要求

中文：
- 新增公开文档使用中英双语。
- 新增版本必须在开发历史中说明动机、实现、验证和结论。
- 实验报告应包含原始指标，不只写主观判断。
- 如果某方向失败，也要记录失败原因，避免后续重复。

English:
- New public-facing documents should be bilingual.
- New versions should document motivation, implementation, validation, and conclusion.
- Experiment reports should include raw metrics, not only subjective judgement.
- Failed directions should still be documented to prevent repeated work.

## Packaging Convention / 打包规范

中文：
- 提交包位于 `提交/<version-name>/`。
- 通常包含源文件 `bot.py` 和压缩包 `bot.zip`。
- `bot.zip` 应只包含比赛要求的根级 `bot.py`，避免打入本地日志、缓存或配置。

English:
- Submission packages live under `提交/<version-name>/`.
- They usually include `bot.py` and `bot.zip`.
- `bot.zip` should contain only the required root-level `bot.py`, without local logs, caches, or configuration.

## Public Repository Hygiene / 公开库卫生

中文：
- 不提交 `.venv/`、`.pytest_cache/`、本地 IDE 配置和本地 Claude/Codex 配置。
- 不提交含登录名、后台快照、令牌或绝对路径的原始文件，除非已经脱敏。
- 已经被 Git 跟踪的敏感候选需要从历史和索引层面处理，单纯加入 `.gitignore` 不够。

English:
- Do not commit `.venv/`, `.pytest_cache/`, local IDE configuration, or local Claude/Codex configuration.
- Do not commit raw files containing login names, portal snapshots, tokens, or absolute paths unless sanitized.
- Sensitive files already tracked by Git must be handled at the index/history level; adding `.gitignore` is not enough.
