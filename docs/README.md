# Documentation Hub / 文档入口

> 中文：本目录把原始研究材料整理成可阅读、可复现、可公开审查的开发文档体系。
> English: This directory turns the raw research archive into a readable, reproducible, and public-reviewable documentation set.

## Recommended Reading Order / 推荐阅读顺序

| Order / 顺序 | Document / 文档 | Why / 用途 |
|---|---|---|
| 1 | [../README.md](../README.md) | Public project overview. 公开项目总览。 |
| 2 | [ARCHITECTURE.md](ARCHITECTURE.md) | How the bot and engine are structured. 理解 Bot 和引擎结构。 |
| 3 | [DEVELOPMENT.md](DEVELOPMENT.md) | How versions are created, tested, and packaged. 理解版本开发、验证和打包流程。 |
| 4 | [RESEARCH_METHODOLOGY.md](RESEARCH_METHODOLOGY.md) | How experiments were designed and accepted/rejected. 理解实验方法和决策标准。 |
| 5 | [REPRODUCIBILITY.md](REPRODUCIBILITY.md) | How to rerun core checks. 复现核心检查。 |
| 6 | [PUBLICATION_REVIEW.md](PUBLICATION_REVIEW.md) | What to review before publishing. 公开前审查风险。 |
| 7 | [PUBLIC_REPO_PLAN.md](PUBLIC_REPO_PLAN.md) | How to clean the current repository for public release. 如何清理当前库用于公开发布。 |

## Core Research Archive / 核心研究归档

中文：以下文件保留了原始研究过程，信息密度高，适合深入追溯，不适合作为第一入口。

English: The files below preserve the raw research process. They are useful for deep audit, but they are not the best first entry point.

| Path / 路径 | Description / 说明 |
|---|---|
| `dev-history/version-13.md` | Detailed 13.x iteration log. 13.x 详细迭代日志。 |
| `research-runs/` | Experiment reports and validation notes. 实验报告与验证记录。 |
| `fullhouse-research-archive.md` | Historical long-form archive. 历史长档案。 |
| `bot-technology-map.md` | Bot/phase/route technical map. Bot、阶段和路线技术图谱。 |
| `fullhouse-bot-math-zero-base-guide.zh.md` | Chinese zero-base technical guide. 中文零基础技术说明。 |

## Documentation Policy / 文档规范

中文：
- 新增公开文档应采用中英双语，至少每个小节同时包含中文说明和英文说明。
- 实验报告应保留日期、假设、方法、结果、结论和是否晋级/拒绝。
- 历史实验记录可以保留原始语言；公开入口文档必须给出双语摘要。
- 涉及个人账号、真实比赛后台、绝对路径、令牌、私有配置的内容必须先经过 [PUBLICATION_REVIEW.md](PUBLICATION_REVIEW.md) 检查。

English:
- New public-facing documents should be bilingual, with Chinese and English coverage for each major section.
- Experiment reports should preserve date, hypothesis, method, result, conclusion, and promote/reject status.
- Historical experiment notes may remain in their original language, but public entry documents must provide bilingual summaries.
- Content involving personal accounts, competition portals, absolute paths, tokens, or private configuration must be reviewed against [PUBLICATION_REVIEW.md](PUBLICATION_REVIEW.md).
