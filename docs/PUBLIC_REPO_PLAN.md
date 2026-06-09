# Public Release Cleanup Plan / 公开发布清理方案

> 中文：默认方案是在当前仓库上清理出可公开分支；新建干净展示库只是备选方案。  
> English: The default plan is to clean this repository into a publishable public branch; creating a separate clean showcase repository is only a fallback option.

## Current-Repo First / 优先清理当前库

中文：按当前目标，先保留这个仓库作为主仓库，只在公开前做清理分支：
- 保留参赛 Bot 名称，例如 `Yunfei_8`。
- 删除或脱敏真实姓名/显示名、邮箱、本机路径、本地配置、后台页面快照。
- 将完整原始数据和大体积二进制留在私有分支或 release 外部存储。
- 新库只作为历史清理成本过高时的备选。

English: Under the current goal, keep this repository as the main repository and prepare a public branch before publication:
- Keep competition bot names such as `Yunfei_8`.
- Remove or sanitize real names/display names, emails, local paths, local configuration, and portal snapshots.
- Keep full raw data and large binaries on a private branch or external artifact storage.
- Use a new repository only as a fallback if history cleanup becomes too expensive.

## Fallback New Repo / 新库备选

中文：如果未来发现历史里有无法接受的隐私材料，或者清理历史成本太高，再考虑新建 public repo。新库的好处是不会带 `.git` 历史包袱。

English: If future scanning finds unacceptable private material in history, or history cleanup becomes too expensive, then create a new public repository. The benefit is that it avoids carrying the existing `.git` history.

## Suggested Public Repo Name / 推荐公开库名

中文：可选名称：
- `fullhouse-poker-bot-research`
- `poker-bot-research-portfolio`
- `fullhouse-nlhe-bot`

English: Possible names:
- `fullhouse-poker-bot-research`
- `poker-bot-research-portfolio`
- `fullhouse-nlhe-bot`

## What To Keep Public / 公开保留内容

中文：当前库公开分支建议保留：
- `README.md`
- `docs/README.md`
- `docs/ARCHITECTURE.md`
- `docs/DEVELOPMENT.md`
- `docs/RESEARCH_METHODOLOGY.md`
- `docs/REPRODUCIBILITY.md`
- `docs/PUBLICATION_REVIEW.md`
- 核心 Bot 源码：`mybot_final_drawdiscipline_v1`、`mybot_13_17_board_filter_v1`、`mybot_13_24_gated_lucas_v1`、`mybot_13_25_fold_to_raise_v1`
- 最小 validator/runner，前提是许可证允许
- 精简脚本：只保留能演示编译、validator、简单对比的脚本
- 少量脱敏样例数据

English: The public branch of this repository should keep:
- `README.md`
- `docs/README.md`
- `docs/ARCHITECTURE.md`
- `docs/DEVELOPMENT.md`
- `docs/RESEARCH_METHODOLOGY.md`
- `docs/REPRODUCIBILITY.md`
- `docs/PUBLICATION_REVIEW.md`
- Core bot source: `mybot_final_drawdiscipline_v1`, `mybot_13_17_board_filter_v1`, `mybot_13_24_gated_lucas_v1`, `mybot_13_25_fold_to_raise_v1`
- Minimal validator/runner, if the license permits redistribution
- Reduced scripts: only keep compile, validator, and simple comparison demos
- A small sanitized sample dataset

## What To Remove Or Keep Private / 删除或保留私有的内容

中文：
- `.claude/`, `.codex/`, `.agents/`
- `_mix/`
- `round1data/*.mhtml`
- 未脱敏 `round1data/match-*.json`
- `solver_external/TexasSolver-v0.2.0-Windows/` 二进制和大结果
- `docs/external-sources/` 未确认许可证的外部源码快照
- 大规模 JSONL/CSV 自动调参日志
- 任何带真实本机路径、账号名、bot id、后台页面内容的文件

English:
- `.claude/`, `.codex/`, `.agents/`
- `_mix/`
- `round1data/*.mhtml`
- Unsanitized `round1data/match-*.json`
- `solver_external/TexasSolver-v0.2.0-Windows/` binaries and large results
- `docs/external-sources/` external source snapshots without license review
- Large JSONL/CSV autotuning logs
- Any file containing real local paths, account names, bot IDs, or portal page content

## Target Public Structure / 目标公开结构

```text
fullhouse/
├── README.md
├── docs/
│   ├── README.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT.md
│   ├── RESEARCH_METHODOLOGY.md
│   ├── REPRODUCIBILITY.md
│   └── RESULTS_SUMMARY.md
├── bots/
│   ├── mybot_final_drawdiscipline_v1/bot.py
│   ├── mybot_13_17_board_filter_v1/bot.py
│   ├── mybot_13_24_gated_lucas_v1/bot.py
│   └── mybot_13_25_fold_to_raise_v1/bot.py
├── engine/
│   └── minimal validator/runner if redistributable
├── scripts/
│   └── minimal reproducibility scripts
├── examples/
│   └── sanitized sample game states
└── LICENSE
```

## Cleanup Steps / 清理步骤

中文：
1. 保持当前仓库私有直到清理完成。
2. 创建清理分支，例如 `public-cleanup`。
3. 保留 `Yunfei_8` 这类 Bot 名；脱敏真实显示名、邮箱、本机路径和后台快照。
4. 全局搜索真实账号、UUID、本地 Windows 路径、`token`、`secret`、`password`。
5. 移除 `.claude/`、`_mix/`、portal mhtml、未脱敏原始数据和大二进制。
6. 新 clone 一次清理分支，运行最小 validator。
7. 只在检查通过后切换仓库可见性或推公开分支。

English:
1. Keep this repository private until cleanup is complete.
2. Create a cleanup branch, for example `public-cleanup`.
3. Keep bot names such as `Yunfei_8`; sanitize real display names, emails, local paths, and portal snapshots.
4. Search globally for real account names, UUIDs, local Windows paths, `token`, `secret`, and `password`.
5. Remove `.claude/`, `_mix/`, portal mhtml, unsanitized raw data, and large binaries.
6. Fresh-clone the cleaned branch and run the minimal validator.
7. Only then switch repository visibility or push the public branch.

## If You Still Want To Clean This Repo / 如果仍要清理当前库

中文：可行，但成本更高：
- 先 `git rm --cached` 移除不应跟踪的文件；
- 再用 `git filter-repo` 或 BFG 清历史；
- 强推远端；
- 确认 GitHub cache、release、fork、Actions artifact 都没有残留。

English: It is possible, but more expensive:
- First remove files from tracking with `git rm --cached`;
- Then rewrite history with `git filter-repo` or BFG;
- Force-push the remote;
- Check GitHub caches, releases, forks, and Actions artifacts for leftovers.
