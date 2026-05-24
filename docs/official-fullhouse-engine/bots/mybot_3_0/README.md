# MyBot 3.0

## 状态

MyBot 3.0 当前处于 Phase 1 完成 / Phase 2 待授权阶段。尚未创建 `bot.py`。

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

## Phase 1 结果：Baseline 重验

10 个候选 baseline + 5 个 Pav skantbot（7, 7_3, 7_4, 7_5, 7_6）作为强参考池。
500 场 match（10 candidates × 5 pools × 5 seeds × 2 rounds × 100 hands），6-max。

### Core A / B / C 选定

| 角色 | Bot | total_delta | loss_2000 | bust | collapse | 定位 |
|---|---|---|---|---|---|---|
| **Core A** | `mybot_v_final_c` | +117,156 | 10 | 3 | 5 | 主赚钱底座 |
| **Core B** | `mybot_final_drawdiscipline_v1` | +47,425 | 15 | 6 | 10 | 安全/抽牌纪律，保守备用 |
| **Core C** | `mybot_v5_candidate` | +46,818 | 13 | 6 | 12 | Pav 适应性对照，pav_latest +24k |

B 是安全假设（draw discipline 保守），C 是 Pav 适应性假设（强参考池更有韧性）。Phase 2 同时给三条线加 safety veto，比较后决定主线。

### 完整排名

| rank | candidate | total_delta | loss_2000 | bust | collapse |
|---|---:|---:|---:|---:|---:|
| 1 | mybot_v_final_c | +117,156 | 10 | 3 | 5 |
| 2 | mybot_value_risk_v3 | +49,417 | 15 | 7 | 9 |
| 3 | mybot_final_drawdiscipline_v1 | +47,425 | 15 | 6 | 10 |
| 4 | mybot_v5_candidate | +46,818 | 13 | 6 | 12 |
| 5 | mybot_v_final | +41,626 | 16 | 6 | 7 |
| 6 | mybot_v5_anti_balanced | +22,213 | 20 | 9 | 14 |
| 7 | mybot_v5_low_variance | +21,471 | 15 | 8 | 10 |
| 8 | mybot_risk_v2 | +17,573 | 22 | 7 | 12 |
| 9 | mybot_stable_v4 | +1,535 | 15 | 7 | 10 |
| 10 | mybot_v4_high_ev_guarded | -9,413 | 16 | 8 | 12 |

### Pav 池关键发现

**全部候选在 `pav_version_stack` 中均亏损** — 与 MyBot 2.2 holdout 失败模式一致。

| Core | vs pav_latest | vs pav_version_stack |
|---|---|---|
| Core A (v_final_c) | -19,658 | -23,650 |
| Core C (v5_candidate) | **+24,364** | -28,747 |

### Per-Pool 明细（10 candidates × 5 pools）

| candidate | reference_mix | historical_strong | strong_reference | pav_latest | pav_version_stack | **total** |
|---|---:|---:|---:|---:|---:|---:|
| mybot_v_final_c | +93,949 | +26,169 | +40,346 | -19,658 | -23,650 | **+117,156** |
| mybot_value_risk_v3 | +45,186 | +35,576 | +11,619 | -2,164 | -40,800 | +49,417 |
| mybot_final_drawdisc | +46,049 | +32,537 | +2,775 | +7,586 | -41,522 | +47,425 |
| mybot_v5_candidate | +22,352 | +9,722 | +19,127 | +24,364 | -28,747 | +46,818 |
| mybot_v_final | +22,782 | +25,962 | +6,246 | -12,636 | -728 | +41,626 |
| mybot_v5_anti_balanced | +45,780 | +26,381 | -2,955 | -3,021 | -43,972 | +22,213 |
| mybot_v5_low_variance | +48,400 | -3,394 | +17,576 | -19,744 | -21,367 | +21,471 |
| mybot_risk_v2 | +57,263 | +5,920 | -19,234 | +30,622 | -56,998 | +17,573 |
| mybot_stable_v4 | +40,385 | +16,337 | +1,784 | -15,829 | -41,142 | +1,535 |
| mybot_v4_high_ev_guarded | +7,036 | +12,415 | +4,419 | +76 | -33,359 | **-9,413** |

### Phase 1A → 1B 排名变化（Pav pools 的区分效应）

加入 Pav pools 后：

| candidate | Phase 1A rank | Phase 1B rank | 变化 |
|---|---|---|---|
| mybot_risk_v2 | #1 | #8 | **-7** |
| mybot_v_final_c | #5 | #1 | **+4** |
| mybot_v4_high_ev_guarded | #4 | #10 | **-6** |
| mybot_v5_anti_balanced | #2 | #6 | -4 |
| mybot_v_final | #10 | #5 | +5 |

Pav pools 的加入彻底改变了排名——`mybot_risk_v2` 从第 1 跌至第 8，`mybot_v_final_c` 从第 5 跃升至第 1。这证明 **Pav 强参考池是区分 baseline 真实强度的必要组成部分**。

### Phase 1 产生的文件

```
mybot_3_0/experiments/baseline_selection/
  candidate_manifest.json
  results.json
  results.csv
  baseline-selection-report.md
  selected_cores.json

scripts/
  evaluate_mybot_3_0_baselines.py
```

## 初始 Veto 范围

初版仅实现四类 veto：

1. all-in call veto
2. river polarized call veto
3. shared-board raise veto
4. raise-fold disaster veto

普通 open、普通 value bet、普通 call 由选定的 baseline 控制——除非已记录的 veto 条件触发。

## 开发顺序

| 阶段 | 工作项 | 产出 | 状态 |
|---|---|---|---|
| 1 | 重新验证旧 baseline bot | `Core A` 与 `Core B` 选择报告 | **已完成** |
| 2 | 构建固定真实损失回归语料 | 手牌 fixtures 与预期安全标签 | **已完成（37 fixtures, 13 positive）** |
| 2.5 | 升级 regression runner + 声明 ledger-level | `run_regression.py` 可对比基线/候选 | **当前阶段** |
| 3 | 实现独立的 `mybot_3_0/bot.py` | baseline + raise_fold_disaster + catastrophic_loss veto（仅两个） | 待 Phase 2.5 |
| 4 | 仅调 veto 阈值 | 小候选集 | 待 Phase 3 |
| 5 | 运行 CRN A/B 对比 | 配对安全/收益报告 | 待 Phase 4 |
| 6 | 运行最终 Swiss holdout | 仅验收报告 | 待 Phase 5 |

**Phase 3 初版范围：** 只实现 raise_fold_disaster_veto + catastrophic_loss_veto。暂不实现 river_polarized、shared_board、all_in_call veto。回归是 ledger-level（重跑 seeds/pools 对比手级 delta），非 state-level replay。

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
- `experiments/baseline_selection/baseline-selection-report.md`：Phase 1 完整结果。

## 证据来源

- MyBot 2.2 medium holdout：
  `../mybot_2_2/tuning/autotune_campaign_2201/medium-holdout-report.md`
- MyBot 2.2 失败取证：
  `../mybot_2_2/tuning/autotune_campaign_2201/forensics/stage-a-failure-forensics-report.md`
- MyBot 3.0 Phase 1 结果：
  `experiments/baseline_selection/baseline-selection-report.md`
- Pav `skantbot7.6` 发现：
  <https://github.com/Pav1602/fullhouse-engine/blob/main/STAGE_EF_FINDINGS.md>
- Pav 参数扫描设计：
  <https://github.com/Pav1602/fullhouse-engine/blob/main/harness/sweep.py>
- 本地 Pav 强参考 bot（5 个已验证）：
  `../external_pav_skantbot7`, `7_3`, `7_4`, `7_5`, `7_6`
