# Public Repository Review / 公开仓库审查

> 中文：这是针对公开 GitHub 仓库的隐私、体积、许可证和展示质量审查。  
> English: This is a privacy, size, license, and presentation review for publishing the repository on GitHub.

## Current Scan Summary / 当前扫描摘要

中文：本次扫描没有发现明显真实 API key、GitHub token、OpenAI key、邮箱或密码。参赛 Bot 名称如 `Yunfei_8` 可以作为项目标识保留；需要处理的是可能映射真实姓名的显示名、后台快照、本机路径和本地工具配置。

English: The scan did not find obvious real API keys, GitHub tokens, OpenAI keys, emails, or passwords. Competition bot names such as `Yunfei_8` can remain as project identifiers; the material to handle is real-name-like display names, portal snapshots, local paths, and local tool configuration.

## High-Risk Items / 高风险项

| Risk / 风险 | Files / 文件 | Recommendation / 建议 |
|---|---|---|
| Competition portal identity / 比赛后台身份标识 | `round1data/*.mhtml` | Remove from the public branch or sanitize real display names before public release. 公开分支移除，或先脱敏真实显示名。 |
| Real-name-like display names / 类真实姓名显示名 | `round1data/`, portal snapshots | Replace with the public bot name, e.g. `Yunfei_8`. 替换为参赛 Bot 名。 |
| Bot names / Bot 名称 | `Yunfei_8` and related bot labels | Acceptable to keep under the current privacy policy. 按当前口径可保留。 |
| Local absolute paths / 本机绝对路径 | `_mix/*.json`, `docs/CLAUDE_HANDOFF_FULLHOUSE_MYBOT_5_0_2026-05-27.md`, `docs/fullhouse-research-archive.md` | Replace with relative paths or archive privately. 替换为相对路径或私有归档。 |
| Local Claude configuration / 本地 Claude 配置 | `.claude/settings.json`, `.claude/settings.local.json` | Do not publish. 不建议公开。 |
| Third-party source snapshots / 第三方源码快照 | `docs/external-sources/`, external bot folders | Verify licenses and attribution. 确认许可证和署名。 |
| Solver binaries / 求解器二进制 | `solver_external/TexasSolver-v0.2.0-Windows/` | Verify redistribution rights; consider removing from public repo. 确认再分发权限，建议移出公开仓库。 |

## Current Cleanup Status / 当前清理状态

中文：
- 未发现邮箱格式匹配。
- 未发现明显真实 API key、GitHub token、OpenAI key 或密码。
- `round1data/other players/bot-Yunfei_8-stats.json` 中的真实显示名已替换为 `Yunfei_8`。
- `docs/research-runs/2026-06-02-round-1-official-field-analysis.md` 中的真实显示名已替换为 `Yunfei_8`。
- `.claude/`、`_mix/` 和 `round1data/*.mhtml` 已从 Git 跟踪中移除，并加入 `.gitignore`；文件仍可保留在本地私有工作区。
- 多个历史日志仍包含本机绝对路径，应在公开分支中批量替换为 `<REPO_ROOT>` 或移出。
- `round1data/*.json` 暂时保留：当前未发现邮箱或真实显示名命中，并且这些文件有研究复现价值。若公开分支需要更简洁，可以只保留少量脱敏样例。

English:
- No email-format matches were found.
- No obvious real API keys, GitHub tokens, OpenAI keys, or passwords were found.
- The real display name in `round1data/other players/bot-Yunfei_8-stats.json` has been replaced with `Yunfei_8`.
- The real display name in `docs/research-runs/2026-06-02-round-1-official-field-analysis.md` has been replaced with `Yunfei_8`.
- `.claude/`, `_mix/`, and `round1data/*.mhtml` have been removed from Git tracking and added to `.gitignore`; the files can still remain in the local private workspace.
- Several historical logs still contain local absolute paths; replace them with `<REPO_ROOT>` in the public branch or move them out.
- `round1data/*.json` is currently kept: the current scan did not find emails or real display names there, and the files support research reproducibility. A cleaner public branch may keep only a small sanitized sample.

## Medium-Risk Items / 中风险项

| Risk / 风险 | Files / 文件 | Recommendation / 建议 |
|---|---|---|
| Large generated artifacts / 大体积生成物 | `solver_external/`, large JSON/CSV/JSONL logs | Move to releases, cloud storage, or a private archive. 移到 Release、网盘或私有归档。 |
| Submission zip files / 提交压缩包 | `提交/**/*.zip` | Keep only if needed for portfolio proof; otherwise source `bot.py` is enough. 展示可保留，通常源码已足够。 |
| Historical handoff notes / 历史交接文档 | `docs/CLAUDE_HANDOFF_*`, `CLAUDE.md` | Sanitize or move to private archive. 脱敏或私有归档。 |
| Raw match logs / 原始比赛日志 | `round1data/match-*.json` | Check whether competition terms allow redistribution. 确认比赛条款是否允许再分发。 |

## Recommended Public Layout / 推荐公开结构

中文：如果目标是“展示开发经历”，推荐公开仓库保留：
- 根 `README.md` 和 `docs/` 中的双语文档。
- 核心 Bot 版本，例如 `mybot_final_drawdiscipline_v1`、`mybot_13_17_board_filter_v1`、`mybot_13_24_gated_lucas_v1`、`mybot_13_25_fold_to_raise_v1`。
- 官方引擎中必要的运行器和 validator，前提是许可证允许。
- 精简后的 `scripts/`，保留能复现核心结果的脚本。
- 少量脱敏样例数据。

English: If the goal is to showcase development experience, the public repository should keep:
- The root `README.md` and bilingual documents under `docs/`.
- Core bot versions such as `mybot_final_drawdiscipline_v1`, `mybot_13_17_board_filter_v1`, `mybot_13_24_gated_lucas_v1`, and `mybot_13_25_fold_to_raise_v1`.
- The required runner and validator from the official engine, if the license permits it.
- A reduced `scripts/` directory with scripts needed to reproduce core results.
- A small sanitized sample dataset.

## Recommended Private Archive / 推荐私有归档

中文：建议从公开仓库移出或私有保存：
- `round1data/*.mhtml`
- 未脱敏的完整比赛日志和后台快照
- `.claude/`
- `_mix/`
- `solver_external/TexasSolver-v0.2.0-Windows/` 二进制和大结果
- 大规模自动调参日志、JSONL、CSV
- 未确认许可证的外部源码快照

English: Recommended private/archive-only material:
- `round1data/*.mhtml`
- Unsanitized full match logs and portal snapshots
- `.claude/`
- `_mix/`
- `solver_external/TexasSolver-v0.2.0-Windows/` binaries and large results
- Large autotuning logs, JSONL, and CSV outputs
- External source snapshots with unclear licensing

## Git History Note / Git 历史提示

中文：如果敏感文件已经被 Git 跟踪，删除工作区文件或加入 `.gitignore` 只能阻止未来新增，不能从历史提交中清除。真正公开前应考虑：
- 用 `git rm --cached` 从索引移除不应公开的文件；
- 如文件已经进入历史，使用 `git filter-repo` 或 BFG 清理历史；
- 清理后重新检查远端仓库和 release artifact。

English: If sensitive files are already tracked by Git, deleting working-tree files or adding `.gitignore` only prevents future additions; it does not remove them from commit history. Before publication, consider:
- `git rm --cached` for files that should no longer be tracked;
- `git filter-repo` or BFG if sensitive files are already in history;
- rechecking the remote repository and release artifacts after cleanup.

## Release Checklist / 发布清单

中文：
- [ ] 确认没有真实密钥、令牌、密码或 cookie。
- [ ] 删除或脱敏 portal 快照、账号名、bot id 和个人路径。
- [ ] 确认官方引擎、外部 bot、求解器的许可证。
- [ ] 移除虚拟环境、缓存、二进制和大体积生成物。
- [ ] 保留可复现的最小数据集和清晰文档。
- [ ] 新 clone 后运行最小 validator 检查。

English:
- [ ] Confirm there are no real keys, tokens, passwords, or cookies.
- [ ] Remove or sanitize portal snapshots, account names, bot IDs, and personal paths.
- [ ] Verify licenses for the official engine, external bots, and solver assets.
- [ ] Remove virtual environments, caches, binaries, and large generated artifacts.
- [ ] Keep a minimal reproducible dataset and clear documentation.
- [ ] Run the minimal validator check from a fresh clone.
