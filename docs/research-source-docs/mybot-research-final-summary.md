# MyBot Research Final Summary

日期：2026-05-18

本次研究完成 3 轮连续迭代。每轮都遵循：

提出假设 -> 创建新 bot 版本 -> validator -> heads-up/mixed/battle 测试 -> 写报告 -> commit -> push。

没有覆盖原始 `bots/mybot/bot.py`，没有覆盖 v2 版本，没有加入联网、运行时文件读写、运行时 solver 或大型搜索。这里指的是本轮没有采用运行时 solver；官方并不是按算法名称禁止 GTO/CFR，合规只读 `data/` 可以在 import 阶段加载。

## 每轮概览

| Round | 新建 bot | 本轮重点 | 最佳结果 | Commit | Push |
|---|---|---|---|---|---|
| Round 1 | `mybot_v3_core`, `mybot_anti_balanced_v1`, `mybot_value_risk_v3`, `mybot_balanced_exploit_v3`, `mybot_range_light_v3` | 大范围 v3 路线探索 | battle 最佳：`mybot_balanced_exploit_v3`; mixed 最佳：`mybot_value_risk_v3`; anti-balanced 最佳：`mybot_anti_balanced_v1` | `26a9829` | success |
| Round 2 | `mybot_v4_high_ev_guarded`, `mybot_anti_balanced_v2`, `mybot_stable_v4` | 收敛到高 EV、anti-balanced、稳定三条路线 | mixed 和 battle 最佳：`mybot_stable_v4` | `3845cf6` | success |
| Round 3 | `mybot_v5_candidate`, `mybot_v5_low_variance`, `mybot_v5_anti_balanced` | 以 `stable_v4` 为底盘做 v5 微调 | battle 最佳新版本：`mybot_v5_candidate`; mixed 最稳：`mybot_v5_low_variance`; anti-balanced 最强：`mybot_v5_candidate`/`mybot_v5_anti_balanced` | `3819f15` | success |

## 每轮最佳 bot

| Round | Best anti-balanced | Best mixed table | Best battle royale | Stability note |
|---|---|---|---|---|
| Round 1 | `mybot_anti_balanced_v1`: avg `2715.10`, positive `80%`, busts `2` | `mybot_value_risk_v3`: avg `12627.22`, median `1881`, busts `1` | `mybot_balanced_exploit_v3`: avg `12582.78`, median `11390`, busts `2` | `balanced_exploit_v3` was strongest broad-pool candidate, but `value_risk_v3` was the mixed-table stability signal. |
| Round 2 | `mybot_v4_high_ev_guarded`: anti avg `-721`, busts `0`; `stable_v4` had smaller basic-HU loss vs `logic_balanced` | `mybot_stable_v4`: avg `5878`, median `7051`, busts `2` | `mybot_stable_v4`: avg `9835`, median `14764`, busts `2` | `stable_v4` was the clearest all-around winner. |
| Round 3 | `mybot_v5_candidate`: anti avg `2313`, busts `0`; `mybot_v5_anti_balanced` basic HU vs `logic_balanced` avg `392` | `mybot_v5_low_variance`: avg `6484.78`, median `7369`, busts `1` | `mybot_v5_candidate`: avg `8466.11`, median `3956`, busts `2` | v5 split into high-EV candidate and low-variance tournament candidate. |

## 淘汰或冻结路线

| Route | Reason |
|---|---|
| `mybot_range_light_v3` | Range 权重已大幅降低但仍 high bust；range route 暂时冻结。 |
| `mybot_anti_balanced_v2` | anti-balanced v2 没有稳定改善，mixed/battle bust 很高。 |
| `mybot_v3_core` | 模块叠加太多，battle avg 可正但 median/bust 不好。 |
| `mybot_v4_high_ev_guarded` | 加 guard 后仍未超过 `stable_v4` 或 v5；保留为对照，不作主线。 |

## 综合版本排名

由于每轮 seed pool 和参赛池不同，不能把所有结果当作严格同分布比赛。下面按“跨轮证据强度”排序，而不是只看某一轮 avg。

| Rank | Bot | Evidence |
|---:|---|---|
| 1 | `mybot_v5_candidate` | Round 3 anti-balanced avg `2313`, 0 bust；basic HU avg `1582.92`, 0 bust；battle avg `8466.11`, busts `2`。 |
| 2 | `mybot_v5_low_variance` | Round 3 mixed avg `6484.78`, median `7369`, busts `1`; battle avg `6826.89`, but anti-balanced avg slightly negative。 |
| 3 | `mybot_stable_v4` | Round 2 mixed and battle both rank 1；Round 3 still positive but weaker than v5。 |
| 4 | `mybot_v5_anti_balanced` | Basic HU strongest，vs `logic_balanced` positive；battle avg high but median negative and busts `4`。 |
| 5 | `mybot_balanced_exploit_v3` | Round 1 battle rank 1；later pools showed more volatility。 |
| 6 | `mybot_value_risk_v3` | Round 1 mixed rank 1，Round 2 battle strong，but results vary heavily by pool。 |
| 7 | `mybot_anti_balanced_v1` | Anti-balanced Round 1 strong；later broad-pool volatility too high。 |

## 最强大乱斗版本

Best broad-pool candidate from new research: `mybot_v5_candidate`.

Key Round 3 battle metrics:

- Total delta: `76195`
- Avg delta: `8466.11`
- Median delta: `3956`
- Positive rate: `55.6%`
- Bust count: `2`
- Worst-3 avg: `-7631.00`
- Best-3 avg: `24651.33`

Note: `mybot_value_v2` topped the Round 3 battle table, but its historical results had many poor median/bust outcomes. I would not treat that one run as stronger evidence than the more consistent v5 trajectory.

## 最稳定版本

Best stability candidate: `mybot_v5_low_variance`.

Key Round 3 mixed-table metrics:

- Total delta: `58363`
- Avg delta: `6484.78`
- Median delta: `7369`
- Positive rate: `77.8%`
- Bust count: `1`
- Worst-3 avg: `-4350.67`
- Best-3 avg: `16208.00`

This is the best low-variance tournament-style branch from the final round.

## 最强 Anti-Balanced 版本

Two useful answers:

- Anti-balanced专项 10 seeds: `mybot_v5_candidate`, avg `2313`, median `642`, positive `70%`, 0 bust.
- Basic HU vs `logic_balanced` seeds `2011..2013`: `mybot_v5_anti_balanced`, avg `392`, positive `100%`, 0 bust.

Recommendation: use `mybot_v5_candidate` as the safer anti-balanced evidence, because it performed well in both专项 and battle. Keep `mybot_v5_anti_balanced` as a specialized branch, not the final broad-table submission.

## 最推荐提交候选

Recommended current submit candidate: `mybot_v5_candidate`.

Reason:

- Strongest Round 3 battle result among new versions.
- Best anti-balanced专项 result in Round 3.
- Basic HU almost neutral vs `logic_balanced` and strong vs the other three refs.
- Better broad-pool upside than `mybot_v5_low_variance`.

If the contest format emphasizes survival and low bust more than chip-maximizing, use `mybot_v5_low_variance` instead.

## 是否建议合并成 `mybot_v_final`

Yes, but do not blindly copy any one bot.

Recommended `mybot_v_final` merge plan:

- Base: `mybot_v5_candidate`
- Borrow from `mybot_v5_low_variance`:
  - tighter playable preflop call thresholds in multiway/big-pressure spots;
  - lower weak steal frequency;
  - stricter draw calling when pressure is high.
- Borrow from `mybot_v5_anti_balanced`:
  - river discipline against large bets with marginal made hands;
  - flop dry-board small-bet defense only when made hand exists.
- Do not merge:
  - `range_light_v3` range pressure;
  - full anti-balanced trap frequency;
  - high-frequency bluff/semi-bluff from earlier balanced variants.

## Reports

- `docs/mybot-round-1-v3-report.md`
- `docs/mybot-round-2-v4-report.md`
- `docs/mybot-round-3-v5-report.md`

## Push status

All three round commits were pushed successfully to:

`https://github.com/BouillieAnonymous/4fullhouse`

Untracked local directory still present and intentionally not committed:

`docs/fullhouse-lan-demo/`
