# MyBot 3.0 开发设计日志

## 1. 方向

MyBot 3.0 是一种混合策略架构：

```text
旧强 baseline 决定普通扑克动作
v22 衍生评估器识别已证明的高风险动作线
veto 控制器仅替换危险的 baseline 动作
```

这条路线替代了之前"将 MyBot 2.2 调参为完整打牌策略"的假设。MyBot 2.2 保持不变，作为已完成的研究分支和安全特性的来源。

## 2. 架构变更的证据

### 2.1 MyBot 2.2 medium holdout

安全优先调参 campaign 从 48 个搜索 trial 中产生了 15 个 valid parent。其最佳 bootstrap candidate `c0_0024` 表现：

| 指标 | 值 |
|---|---:|
| 搜索 total_delta | 1,998 |
| 搜索 min_hand_delta | -200 |
| 搜索 count_loss_2000 | 0 |
| 搜索 bust_count | 0 |

在 medium holdout seeds 上，两个入选 candidate 产出：

| candidate | total_delta | min_hand_delta | count_loss_2000 | raise_fold_big_loss_count | all_in_loss |
|---|---:|---:|---:|---:|---:|
| `c0_0024` | -81,306 | -5,869 | 5 | 6 | 0 |
| `c1_0001` | -85,507 | -4,392 | 6 | 6 | 0 |

### 2.2 失败定位

全量手牌提取包含 18,000 手。严重损失集中在强参考池：

| candidate | pool | hands | loss_2000 | raise_fold_big_loss | total_delta | min_hand_delta |
|---|---|---:|---:|---:|---:|---:|
| `c0_0024` | `strong_reference_pool` | 4,500 | 5 | 6 | -60,440 | -5,869 |
| `c0_0024` | `style_mix` | 4,500 | 0 | 0 | -20,866 | -1,208 |
| `c1_0001` | `strong_reference_pool` | 4,500 | 6 | 6 | -61,370 | -4,392 |
| `c1_0001` | `style_mix` | 4,500 | 0 | 0 | -24,137 | -1,448 |

观测到的高损失动作线包括：

```text
flop raise -> re-raise -> call -> turn call -> river fold: -5869
turn raise -> re-raise -> fold:                         -4392
river raise -> re-raise -> fold:                        -4392
multi-street calls -> river fold:                       -4699
```

该数据集中 `all_in_loss = 0`。因此 MyBot 3.0 初版应优先处理高代价非 all-in commitment 和 raise/fold 控制；all-in veto 作为回归边界保留，而非已观测到的主要失败。

### 2.3 Pav 对比

Pav 公开的 `skantbot7.6` 路线提供了有用的工程参考：

- 显式翻前范围表和动作特定分支先于调参存在；
- 公开的 sweep 暴露了少量高杠杆参数；
- 每个 candidate 按 train mean、最差对手表现和 unseen validation 三项指标评估；
- 当一个具体的灾难手回归出现时，已调参 candidate 被判定不可发布；
- 下一步修改修复了动作线/范围结构和确定性，此后才接受进一步的调参结果。

MyBot 3.0 遵循相同原则：只在特定架构能表示待预防的失败之后，才对此架构进行调参。

## 3. 非目标

此版本不：

- 将 MyBot 2.2 调参为主打牌策略；
- 重写任何现有 baseline bot；
- 修改 `engine/` 或 `sandbox/`；
- 将 Pav 作为单一优化目标；
- 自动应用选定的配置；
- 将 Swiss 排名用作调参内环。

Pav 衍生 bot 可选成为 `strong_reference_pool` 成员，与本地强历史 bot 并列。

## 4. 组件设计

### 4.1 Baseline Core

实现 Hybrid V3 bot 之前必须选定三个 baseline 角色：

| 角色 | 定义 |
|---|---|
| `Core A` | 在显式 tail-risk 限制内收益最高的 baseline — 主赚钱底座 |
| `Core B` | tail-risk 最低且仍有可用收益的 baseline — 安全/保守备用 |
| `Core C` | Pav 强参考池中适应性最好的 baseline — 强对手场景对照 |

Phase 2 同时为三条线加 safety veto，比较后决定主线。不提前二选一。

初始候选：

```text
mybot_value_risk_v3
mybot_v_final
mybot_stable_v4
mybot_final_drawdiscipline_v1
mybot_risk_v2
mybot_v_final_c
mybot_v5_candidate
mybot_v4_high_ev_guarded
mybot_v5_anti_balanced
mybot_v5_low_variance
```

Baseline 文件是不可变输入。选定后，MyBot 3.0 可以将批准的 baseline 策略复制到其独立的提交文件中；绝不能运行时 import 其他 bot，也不能编辑原始文件。

### 4.2 安全评估器

安全评估器源自 MyBot 2.2 的风险特性工作，但它不选择正常动作。它返回如下可观测量：

```text
catastrophic_loss_risk
raise_fold_disaster_risk
shared_board_trap_risk
river_polarization_risk
all_in_call_risk
thin_value_overplay_risk
strong_hand_protection
private_contribution_score
equity_margin
showdown_value
```

评估器必须在回归测试中可独立调用，使 fixture 能报告触发 veto 或允许 override 的风险字段。

#### 4.2.1 风险分数的校准要求

不能直接整段复制 2.2 的决策链。只抽 evaluator 所需逻辑，且必须用真实 loss corpus 校准：

```text
这个 risk 高，是否真的对应真实大亏？
这个 risk 低，是否真的不该 veto？
```

否则会把 2.2 原来的误判也带进 3.0。2.2 的 holdout 失败本身已经证明：bootstrap 上看似有效的 risk score，在 unseen seeds 上并不可靠。3.0 的 veto 必须建立在 Phase 2 回归语料的逐手验证之上，而非信任 2.2 的分数原样。

### 4.3 Veto 控制器

控制器接收 baseline 动作和安全信号：

```python
baseline_action = baseline_decide(state)
risk = v22_safety_evaluate(state)

if safety_veto_blocks(baseline_action, risk, state):
    return safe_fallback(state, baseline_action, risk)

return baseline_action
```

初始行为限制：

- 绝不将 baseline fold 转为攻击；
- 绝不引入 baseline 未产生的 raise；
- 仅修改被窄 veto 识别的 `call`、`raise` 或 `all_in` 动作；
- 每个 fallback 分支都返回合法动作；
- 仅当 private value 和 nut/commitment 证据充足时，允许明确记录的 strong-value override。

### 4.4 初始 Veto 集

| veto | baseline 提议动作 | 初版实现目标 |
|---|---|---|
| `all_in_call_veto` | call 面对 all-in | equity margin / private made value 不足 |
| `river_polarized_call_veto` | river 上的 call | river 大极化注且 private/showdown value 弱 |
| `shared_board_raise_veto` | raise | 牌力在公共牌而私牌贡献弱 |
| `raise_fold_disaster_veto` | raise/re-raise | 提议投入造成高 escape/commitment 风险 |

第一个 patch 不应仅因全局安全分数非零就否决普通 value raise 或小额 call。

## 5. 阶段计划

### Phase 1：Baseline 重验

目的：选择 `Core A` 和 `Core B`；hybrid bot 尚不存在。

指标：

```text
total_delta
mean_delta
median_delta
positive_rate
bust_count
collapse_count
worst_match
worst_3_average
count_loss_1000
count_loss_2000
raise_fold_big_loss_count
all_in_loss_count
error_count
timeout_count
```

产出：

```text
mybot_3_0/experiments/baseline_selection/
  candidate_manifest.json
  results.json
  results.csv
  baseline-selection-report.md
  selected_cores.json
```

进入 Phase 2 的门控：

- 所有被评估 candidate 均有稳定且完整的结果；
- 选定的 core 决策引用实测指标；
- 不单独依赖 `total_delta` 选定任何 core。

### Phase 2：真实损失回归语料

目的：在实现 veto 行为前创建固定的手牌级测试。

输入：

- MyBot 2.2 Stage A 全量日志 `big_loss_hands.json`；
- MyBot 2.2 Stage A `raise_fold_loss_hands.json`；
- 可重建动作状态的 MyBot 2.1 先验已知损失 fixtures；
- 具有强 private value 的正面对照手牌。

Fixture 类别：

```text
raise_fold_big_loss
large_non_showdown_loss
river_large_bet_call_loss
all_in_call_loss（如有可用）
shared_board_overplay
strong_private_value_allow
```

每个 fixture 须记录：

```text
source_match_id
source_hand_id
state 或 state 重建状态
baseline_action
risk_fields
expected_veto_class
expected_action_constraint
positive_control
```

进入 Phase 3 的门控：

- fixture 格式稳定；
- 至少覆盖已观测到的 raise/fold 损失；
- **必须包含两类 positive controls**：
  1. **强 private value 面对 aggression**：bot 持有强私牌（顶对+、draw 完成等），面对对手 aggression，veto 不得拦截 call 或 raise；
  2. **baseline 正常 value raise**：bot 持有中等以上私牌且公共牌风险低，正常 value raise 不得被 shared_board / raise_fold veto 误杀；
- 正面对控的存在确保安全系统不能靠"fold 所有牌"或"误杀盈利 spot"通过回归；
- 如果安全系统将 positive control 误判为需要 veto，必须记录为回归失败，阻止进入 Phase 3。

### Phase 3：Hybrid V3 实现

目的：创建 `mybot_3_0/bot.py` 作为独立 bot。

**初版范围（Phase 2.5 → 3）：**

1. 嵌入 Core A（mybot_v_final_c）的 decide 逻辑作为 baseline；
2. 从 MyBot 2.2 提取 v22 safety evaluator（仅 risk signal 计算，不含 action scoring）；
3. 实现两个窄 veto：
   - `raise_fold_disaster_veto`：baseline 提议 raise 且 raise_fold_disaster_risk > 阈值时，降级为 call
   - `catastrophic_loss_veto`：baseline 提议 call/raise 且 catastrophic_loss_risk > 阈值且保护不足时，降级为 fold/check
4. 暂不实现 river_polarized_call_veto 和 shared_board_raise_veto（Forensics 数据中 raise_fold_big_loss 是最主要的失败模式）；
5. 暂不实现 all_in_call_veto（2.2 holdout 中 all_in_loss = 0）；
6. 添加专用 regression runner：重跑 baseline vs hybrid 的同一批 seeds/pools，比较手级 delta。

允许的实现：

- 嵌入选定的 baseline core（复制代码，不 import）；
- 实现安全评估器与两个窄 veto；
- 保持源 baseline 和 MyBot 2.2 不变。

进入 Phase 4 的门控：

- 编译和正式 validator 通过；
- 对有害手牌和正面对照手牌均通过回归套件；
- 此门控之前不运行长时间实验。

### Phase 4：Veto 阈值搜索

目的：仅调窄安全层。

最大初始可调集合：

```text
all_in_call_risk_threshold
river_polarization_risk_threshold
shared_board_trap_threshold
raise_fold_disaster_threshold
min_equity_margin_allin_call
min_showdown_value_river_call
min_private_contribution_raise
min_strong_hand_protection_override
```

本阶段不调 baseline 评分、baseline raise sizing 或宽泛动作概率。

### Phase 5：CRN A/B 验证

目的：以低方差将每个 hybrid 与其未修改的 core 直接对比。

协议要求：

- baseline 和 hybrid 使用相同 seed 列表；
- 相同对手/桌型组成；
- runner 支持时使用稳定的 target seat alias；
- normal 和 seat-swapped 安排；
- 仅对 finalist 保存全手牌 ledger；
- 直接配对差异，而非仅独立锦标赛排名。

指标：

```text
paired_diff_mean
paired_diff_median
per_opponent_paired_diff
count_loss_2000_diff
bust_count_diff
collapse_count_diff
raise_fold_big_loss_diff
all_in_loss_diff
positive_pair_rate
```

Candidate 门控：

- 无 validator/runtime 失败；
- 回归保持通过；
- 相对于自身 baseline 无实质收益退化；
- 灾难损失指标在固定限度内改善或不变差。

### Phase 6：最终 Holdout

仅 finalist 进入较大 Swiss 或混合格式评估。

对比：

```text
Core A
Core B
Hybrid V3 Core A
Hybrid V3 Core B
正式 MyBot 2.2
strong_reference_pool
其他 top local baseline
```

最终产出为验收报告。不自动应用任何配置。

## 6. 实验规则

### 6.1 不用 Swiss 作为搜索内环

Swiss 保留用于最终验收，因为它近似赛事。它对于选择 veto 阈值不是高效低噪声信号。阈值搜索优先使用 CRN A/B 直接对比。

### 6.2 Seed 纪律

保持不重叠切分：

| 切分 | 用途 |
|---|---|
| baseline selection | 仅选不变的 core |
| regression fixtures | 固定手牌级行为测试 |
| threshold training | 选择 veto 阈值 |
| threshold validation | 移除去过拟合 candidate |
| final holdout | 仅单次最终评估 |

Final holdout 结果不得反复馈入调参。

### 6.3 对手池

使用多样化池。`strong_reference_pool` 可包含通过验证的 Pav 衍生 bot，但不以 anti-Pav 优化框架设计任何实验。

### 6.4 Checkpoint 边界

每个完成的执行阶段最多产生一次 commit 和一次 push。实验产出必须与未来策略代码变更分开提交。

## 7. 职责

| 职责 | Codex | Claude Code |
|---|---|---|
| 架构与门控 | 主导 | 阅读并遵循 |
| 策略代码变更 | 主导（除非显式委托） | 不得自主进行 |
| Phase 1 baseline runner/results | 审查协议 | 按 prompt 实现/运行 |
| 长时间实验执行 | 审查输出 | 运行已批准的指令 |
| 结果解读 | 拥有最终技术决策权 | 仅汇报指标 |
| candidate 应用 | 仅在用户授权后 | 禁止 |

## 8. Phase 1 执行结果

### 8.1 测试配置

- 候选：10 个 baseline bot
- Pav 强参考：5 个 skantbot（7, 7_3, 7_4, 7_5, 7_6），全部通过 validator
- Pools：reference_mix, historical_strong_mix, strong_reference_pool, pav_latest_reference, pav_version_stack
- Seeds：3601-3605（5 screening seeds）
- Rounds：2/seed，Hands：100/match，6-max
- 总场次：500 matches（~8.5 分钟）

### 8.2 选定 Core

三条线，各对应不同假设：

| 角色 | Bot | total_delta | loss_2000 | bust | collapse | 假设 |
|---|---|---|---|---|---|---|
| **Core A** | `mybot_v_final_c` | +117,156 | 10 | 3 | 5 | 最高收益，加 veto 后稳住就是主线 |
| **Core B** | `mybot_final_drawdiscipline_v1` | +47,425 | 15 | 6 | 10 | 保守 + draw discipline，安全假设 |
| **Core C** | `mybot_v5_candidate` | +46,818 | 13 | 6 | 12 | pav_latest +24k，Pav 适应性假设 |

Phase 2 同时给三条线加 safety veto，比较收益/大亏/误杀后决定主线。不提前二选一。

### 8.3 全部排名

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

### 8.4 Per-Pool 明细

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

### 8.5 Pav 池关键发现

**全部候选在 `pav_version_stack` 中均亏损。** 这与 MyBot 2.2 medium holdout 的失败模式一致——strong pool 暴露了 baseline 在强对手面前的系统性弱点。

| Core | vs pav_latest_reference | vs pav_version_stack |
|---|---|---|
| Core A (v_final_c) | -19,658 | -23,650 |
| Core C (v5_candidate) | +24,364 | -28,747 |

Core B 是唯一在 `pav_latest_reference` 中仍保持正收益的候选之一。

### 8.6 Phase 1A → 1B 排名变化

加入 Pav pools 后排名变化：

| candidate | Phase 1A rank | Phase 1B rank | 变化 |
|---|---|---|---|
| mybot_risk_v2 | #1 | #8 | **-7** |
| mybot_v_final_c | #5 | #1 | **+4** |
| mybot_v4_high_ev_guarded | #4 | #10 | **-6** |
| mybot_v5_anti_balanced | #2 | #6 | -4 |
| mybot_v_final | #10 | #5 | +5 |

Pav pools 的加入彻底改变了排名。`mybot_risk_v2` 从 Phase 1A 的 #1 跌至 #8，`mybot_v_final_c` 从 #5 跃升至 #1。这证明 Pav 强参考池是区分 baseline 真实强度的必要组成部分——没有 Pav pools 的 Phase 1A 会错选 Core A。

### 8.7 其他发现

- `mybot_v_final`（此前代码分析预期的 Core A 候选）排名仅第 5
- `mybot_v4_high_ev_guarded`（代码分析中最激进）是唯一总收益为负的候选
- Pav pools 的区分度远超 reference_mix / historical_strong_mix
- `strong_reference_pool`（含 Pav 7_6, 7, 7_5）已经提供了主要区分度；`pav_version_stack` 进一步放大

## 9. Phase 3-4 执行记录（Safety Veto → Hand Forensics）

### Phase 3 v0: Hybrid V3 (Safety Veto Route)

创建了 A/B/C 三条 hybrid bot（baseline + safety veto）。Regression 初步 PASS，但 unseen confirmation 失败：
- A/B 线 FAIL（收益塌或尾部恶化）
- C 线勉强通过，但整体不稳定
- Veto telemetry 发现 15/15 次触发均在无 reraise 时，误杀 first-raise

**结论：safety veto 路线不可靠。转向 hand forensics。**

### Phase 4.3: C 线 Hand Forensics

5,400 hands 分析。全部 16 手大亏为 `baseline_core_issue` — late-street overcommit（被动进→turn/river raise war→摊牌大亏）。Veto 不是主问题。

### Phase 4.4: A/B 线 Hand Forensics

10,800 hands 分析。A/B/C 三线同源：全部是 late-street overcommit。B 线 hybrid 比 baseline 更差（veto 误杀）。A 保留为 profit reference，B 降级。

### Phase 4.5: Hand-Level Regression Fixtures

60 fixtures (40 negative + 20 positive)，覆盖 A/B/C 三线 + 三大 pool。Ledger-level，非 state-level。

### Phase 4.6-4.9: Pot-Escalation Guard

设计了 4 条 guard 规则，dry-run 62% hit，但 live 过激（td -88%）。收窄后无效果。**手写 guard 路线失败。**

## 10. Phase 5: Strategy Atlas（数据驱动路线）

### Phase 5.0-5.3: Atlas v0-v2

从 Swiss telemetry 收集 2,007 rows，bucket 化为规则表：
- River raise wbp≥50% multi → downgrade_to_call
- Turn raise wbp≥20-30% multi → downgrade_to_call

### Phase 5.4: Pure Holdout Confirmation

10 unseen seeds (3926-3935)：td +117k, loss2k -10, bust -6。**三战全胜**（train/unseen/holdout）。

### Phase 5.5: Adversarial Pool Generalization

Extreme/strong/Pav/mixed 四池：总体 +63k，但 extreme_mix -66k（turn 规则误杀）。

### Phase 5.6: Trigger Forensics

12 次触发，9 次来自 turn 规则。Extreme_mix: 4 次 turn, 0 river。**根因定位：turn rule 在 aggressive 环境中误杀。**

### Phase 5.7: Style-Aware Turn Rule

Turn 规则加 aggressive-environment 豁免（opp_raises≥2 或 opp_all_in≥1）。
- extreme_mix: -66k → **+44k**（翻盘）
- rf 首次中性（不再 +6）
- mixed_swiss 保持正收益

## 11. 当前 Next Action

Atlas v3 为当前主线候选（`mybot_3_0_atlas_c`）。下一步可考虑 Atlas-A transfer 或扩大 telemetry。
