# MyBot 3.0

## 状态

MyBot 3.0 当前处于设计与 baseline 选择阶段。该版本尚未创建 `bot.py`。

MyBot 3.0 是一条新的混合路线。它不再继续尝试将 MyBot 2.2 调参为完整策略。

## 架构

```text
选定的盈利 baseline 动作
        +
v22 衍生安全风险评估器
        |
        v
窄 veto 控制器（仅拦截危险动作）
        |
        v
合法最终动作
```

运作模型：

```text
baseline core = 负责赚钱的策略
safety veto   = 窄范围保护，仅拦截已证明的灾难动作线
```

## 为何存在此版本

MyBot 2.2 bootstrap 调参在其搜索 seeds 上产出了通过 risk gate 的 parent，但 medium holdout 失败：

| 指标 | `c0_0024` medium holdout | `c1_0001` medium holdout |
|---|---:|---:|
| total_delta | -81,306 | -85,507 |
| min_hand_delta | -5,869 | -4,392 |
| count_loss_2000 | 5 | 6 |
| raise_fold_big_loss_count | 6 | 6 |
| all_in_loss | 0 | 0 |

失败取证将严重损失定位到 `strong_reference_pool`，尤其是大额非 all-in 损失和 raise/fold 动作线。因此 MyBot 3.0 将安全逻辑保留为选择性守护，而非让其负责所有正常盈利动作选择。

## 初始 Veto 范围

初版仅实现四类 veto：

1. all-in call veto
2. river polarized call veto
3. shared-board raise veto
4. raise-fold disaster veto

普通 open、普通 value bet、普通 call 由选定的 baseline 控制——除非已记录的 veto 条件触发。

## 开发顺序

| 阶段 | 工作项 | 产出 |
|---|---|---|
| 1 | 重新验证旧 baseline bot | `Core A` 与 `Core B` 选择报告 |
| 2 | 构建固定真实损失回归语料 | 手牌 fixtures 与预期安全标签 |
| 3 | 实现独立的 `mybot_3_0/bot.py` | baseline + safety veto |
| 4 | 仅调 veto 阈值 | 小候选集 |
| 5 | 运行 CRN A/B 对比 | 配对安全/收益报告 |
| 6 | 运行最终 Swiss holdout | 仅验收报告 |

## 受保护文件

MyBot 3.0 工作不可覆盖：

- `bots/mybot_2_1/bot.py`
- `bots/mybot_2_2/bot.py`
- 任何被用作候选 core 的历史 baseline bot
- `engine/`
- `sandbox/`

不自动应用任何 best configuration。

## 主要文档

- `development-design-log.md`：架构、实验协议与阶段门控。
- `CLAUDE_PHASE1_BASELINE_REVALIDATION_PROMPT.md`：给 Claude Code 的首个受控执行指令。

## 证据来源

- MyBot 2.2 medium holdout：
  `../mybot_2_2/tuning/autotune_campaign_2201/medium-holdout-report.md`
- MyBot 2.2 失败取证：
  `../mybot_2_2/tuning/autotune_campaign_2201/forensics/stage-a-failure-forensics-report.md`
- Pav `skantbot7.6` 发现：
  <https://github.com/Pav1602/fullhouse-engine/blob/main/STAGE_EF_FINDINGS.md>
- Pav 参数扫描设计：
  <https://github.com/Pav1602/fullhouse-engine/blob/main/harness/sweep.py>
