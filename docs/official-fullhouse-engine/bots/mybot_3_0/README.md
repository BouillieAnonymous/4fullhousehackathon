# MyBot 3.0

## 状态

MyBot 3.0 当前处于 Phase 5.7 完成阶段。`mybot_3_0_atlas_c` 已作为主线候选，在 4 轮独立验证中稳定超越 baseline C。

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
| 1 | Baseline 重验 | Core A/B/C 选择 | **已完成** (500 matches) |
| 2 | Regression corpus | 60 hand-level fixtures | **已完成** |
| 3 | Hybrid V3 (safety veto) | A/B/C hybrid bots | **已完成** (veto 路线失败) |
| 4 | Hand forensics | A/B/C 手牌级验尸 | **已完成** (三线 overcommit) |
| 5 | Strategy Atlas | atlas_c 数据驱动 guardian | **已完成** (v3 主线候选) |

### Atlas 验证汇总

| 轮次 | Seeds | td Δ | loss2k Δ | bust Δ |
|---|---|---|---|---|
| Train | 3906-3908 | +54,686 | -1 | -1 |
| Unseen | 3916-3920 | +11,032 | -3 | -5 |
| Holdout | 3926-3935 | +117,247 | -10 | -6 |
| Adversarial | 3931-3935 | +62,947 | -11 | -5 |

**Atlas v3:** 2 条数据驱动规则（river wbp≥50% → downgrade, turn wbp≥20-30% → downgrade），2007 telemetry rows。Turn 规则 style-aware（aggressive 环境豁免）。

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
