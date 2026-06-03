# Fullhouse Poker Bot Research

Fullhouse Hackathon No-Limit Texas Hold'em Python bot 研发仓库。
6-max 100BB Swiss 赛制。

## 当前提交版本

**`mybot_13_25_fold_to_raise_v1` (fold_to_raise_v1)** — 1,106 行，v25 + 对手 fold-to-raise 追踪。

**三场全过**：强 +1,444 / 中 +9,514 / 混 +2,590（8种子配对 A/B vs v1）。
scoop 8%（中场），bust 持续低于 baseline。

v26 在对手画像中新增 f2r（fold-to-raise）统计，从 match_action_log 纯数学提取。
用于翻前偷盲定位（高 f2r 对手多偷）和翻后诈唬频率调节（高 f2r→30% 诈唬频率）。
双链验证通过（增量 PROMOTE +18,026 vs v25，绝对 PROMOTE +4,516 vs v1）。

v27-v29 尝试了 big-stack pot-control 和 scoop 专项，但需更精细场型门控。
提交包: `提交/13.25-fold-to-raise-v1/bot.zip`。

**`mybot_13_24_gated_lucas_v1` (v25)** — 1,069 行，场型门控 Lucas 三项（首个三场全过）。
**`mybot_13_17_board_filter_v1` (v18)** — 1,047 行，纯数学 board filter。

场型门控：检测对手池特征后自动开关三项 Lucas 改进
- raise discount：仅当桌面存在 PFR>0.25 对手
- call more：仅当桌面存在 moderate 对手（VPIP 0.15-0.50）
- anti-maniac：仅当 raiser PFR>0.40 且桌面有 aggressive
门控阈值来自扑克理论，不拟合任何池子。

同时保持 v18 的 board filter、范围感知 equity、River 刹车、场适应、SPR 几何。
提交包: `提交/13.24-gated-lucas-v1/bot.zip`。

**`mybot_13_17_board_filter_v1` (v18)** — 1,047 行，board filter 纯数学翻后过滤。验证 PROMOTE +6,229 vs v1, 4% scoop。
**`mybot_13_14_frequency_up_v1` (v15)** — 969 行，频率提升。`提交/13.14-frequency-up-v1/bot.zip`。

混合场 8 种子 Swiss：场均 **+4,689**，爆冷率 12.5%，**排名 #1**。
v7 同场 +2,045。首次在混合场击败 Pav 7.9 (+4,014) 和 Pav 8 (+3,655)。

从 rank12 v16_ship (Q1 #5) 借鉴范围模板，独立验证后精简实现：
- eval7 HandRange 模板：WIDE (~55%) / OPEN (~22%) / THREEBET (~7%) / NUTTED (~3%)
- 翻前行动阶梯选择范围（4bet→NUTTED, 3bet→THREEBET, open→OPEN, call→WIDE）
- eval7.py_hand_vs_range_monte_carlo (HU fast path) + 组合级采样 (多人)
- 回退到随机 MC 当范围数据不足
- 位置分表和 passive-rocket 经 v12 验证后退回（过拟合噪音）

提交包: `提交/13.10-range-model-v1/bot.zip`。

**`mybot_13_6_field_adapt_v1` (field_adapt_v1)** — 810 行，v4 + 动态场适应。

**混合场 10 种子 Swiss（30 场）：场均 +6,187，爆冷率 6.7%，排名 #2**（仅次于 Pav 8.1）。
全版本混合场排名：v7(#2) > v1(#4) > v8(#6) > v2(#5) > v5(#7) > v4(#8) > v3(#10) > v6(#14) > v2.1(#11)。

v7 的场适应在异质对手池中效果显著——根据桌面 VPIP/PFR 动态调整位置阈值。
真实比赛是混合场（强中弱对手都有），v7 6.7% 爆冷预计远好于 v1 的真实 50%。

提交包: `提交/13.6-field-adapt-v1/bot.zip`。

**各场最优版本：**
| 场型 | 最优 | Avg | Bust |
|------|------|-----|------|
| 混合场（≈真实） | **v7 (13.6)** | +6,187 | 6.7% |
| 强场 | v8 (13.7) | +5,962 | 20.8% |
| 中场 | v5 (13.4) | +5,370 | 12.5% |
| 弱场 | v4 (13.3) | +3,924 | 16.7% |
30 场 Swiss：场均 +7,413 (#1/17)，爆冷 6.7%（v1 同场 +633, 40%）。提交包: `提交/13.2-drawdiscipline-v3/bot.zip`。

**`mybot_final_drawdiscipline_v1` (drawdisc_v1)** — 632 行，Draw Discipline。Q1 提交。
96 桌 38,400 手合成：均值 +3,295 (58.3% 正, 24.0% 爆冷, mean rank 2.14)。

**Pav-heavy 回退**: Bot 7.6 (`mybot_7_6_barrel_control_v1`, 767 行) — `提交/7.6-barrel-control-v1/bot.zip`。
**Minimax 备选**: v3 (`mybot_value_risk_v3`, 621 行)。

历史基线: `mybot_anti_balanced_v1` — 29-bot Swiss #3 (+77,955), 101-bot Swiss #2 (+112,718)。

## Qualification 1 官方快照

`round1data/` portal 快照显示 `Yunfei_8` 在 Qualification 1 排名 **#31**：12 场，总计 **+122,516**，平均 **+10,210/场**，胜率 41.7%。可见 Top 64 cutoff 为 **+5,884/场**，当前领先 **+4,326/场**。

用户确认后续还有 Qualification 2，两轮结果结合后决定 Top 64。失败分析已纠正本地聚合口径：只统计 `status=complete` 后，`Yunfei_8` 本地 12 场 `+122,516` 与 portal 官方行完全一致；5 条 failed 记录独立归档，不混入策略收益。当前 #31 有缓冲，但不能据此冒险做宽泛策略重写；下一优先级是只读 unopened-pot / steal 方向剖析。

详见 `docs/research-runs/2026-06-02-round-1-official-field-analysis.md` 和 `docs/research-runs/2026-06-02-round-1-failure-analysis.md`

## 技术路线全景

```
v3 系列 (2026-05 初)          v4/v5 系列              5.x 系列                 6.0 系列
规则引擎 + 手牌公式           框架化 + 基线收敛        GTO 图表 + EV 管道       GTO 优先 + 轻量剥削
                                                   
mybot_3_0_atlas_c            mybot_4_0_framework     mybot_5_0 (基线)         mybot_6_0_alpha ← 最优
mybot_3_0_hybrid_a           mybot_4_1               mybot_5_2_1 (+78k)       mybot_6_0_beta
mybot_3_0_guarded_c          mybot_4_2               mybot_5_2_7 (+157k)      mybot_6_0_gamma
mybot_3_0_observer_c         mybot_4_3               mybot_5_3_3 (-30k)       
                              mybot_stable_v4         mybot_5_4_0 (-35k)       
                              mybot_v5_candidate      mybot_5_4_1
                              mybot_v_final / _a/b/c
                              
特点:                        特点:                    特点:                    特点:
- 纯规则 + eval7 MC         - 模块化架构              - GTO 翻前图表             - 删除 EV 管道/范围建模
- 手牌评分公式               - 对手模型雏形            - 贝叶斯对手模型(5→11维)   - 零风险惩罚
- 离散剥削标志               - Swiss 验证方法论        - EV 计算 + 风险评估       - 离散标志内联剥削
- 703 行 (#1 +155k)          - 稳定基线确立            - 参数消融框架             - 0 爆冷
                                                     - 4,364 行                 - 1,795 行
```

```
7.x 系列                      8.0 系列                 9.0/9.1 系列             drawdisc / 提交
选择性机制迭代                 Draw Discipline 组合     Kelly 风控方向研究        独立 Draw Discipline

mybot_7_0_value_risk_v4       mybot_8_0_draw_          mybot_9_0_kelly_          mybot_final_drawdiscipline_v1
mybot_7_3_escalation_cap_v1   discipline_ablation_v1   continue_gate_v1          ← Primary 提交候选
mybot_7_6_barrel_control_v1 ← Pav-heavy 回退                                  Bot 7.6 ← Pav-heavy 回退
mybot_7_7_barrel_control_v2                            mybot_9_1 (方向停止)     v3 ← Minimax 备选

特点:                        特点:                    特点:                    特点:
- v3/anti_balanced 基线       - 移植到 7.6 barrel       - Kelly 风控可行性研究    - 从 scratch 构建
- 单机制消融验证               - 门控失败 (67% 爆冷)     - 9.0 0 次激活 (窗口过窄)  - 632 行
- 7.6 晋级: barrel 控制        - 翻前 regime 混杂        - 9.1 停止 Kelly 路线     - 96 桌合成均值 +3,295
- 7.7 耗尽, 7.8 方向停止                               - 方向研究，无有效实现     - 58.3% 正, 24.0% 爆冷

10.x/11.x/12.x 系列 — 证据门控迭代

10.0 残差损失剖析 → 10.1 翻前决策追踪 (停止: 证据不足，无可手术规则)
11.0 深栈方差惩罚 (已实现 → REJECT) → 11.1 PFR 自适应 (方向 REJECT) → 11.2 Cbet 频率 (方向 REJECT)
12.0 drawdisc 默认 + 高置信度 exploit override (已实现 → INCONCLUSIVE: 0 次激活) → 12.1 小多路剥削方向 (REJECT: 零合格候选)

特点:
- 10.x: 98% 多路/翻前对抗损失集中，无法分离单条代码级缺陷，翻前侵略率爆冷/存活接近 (21.3% vs 23.1%)
- 10.x 停止是审慎证据门控，非放弃未完成实现 — 防止无依据的宽泛翻前重写
- 11.x: Bot5→drawdisc 三大机制独立移植，11.0 消融 REJECT，11.1/11.2 方向 REJECT (激活窗口低于门槛)，桥梁关闭
- 12.x: 保留 drawdisc 默认策略，只允许证据充分的窄带剥削 override；12.0 heads-up 条件在 6-max 中结构性零激活；12.1 两对手单次加注窗口也结构性为零；两个独立研究累计 404 个 call-site reaches，0 次激活

13.x 系列 — Q1 实战数据驱动的窄带修复

mybot_13_0_draw_discipline_v2 (4 修复 → 过度保守, REJECT)
  → mybot_13_1_draw_discipline_v2_1 (放宽 Fix 3 → 更差, REJECT)
  → mybot_13_2_draw_discipline_v3 (仅 Fix 1+4 → #1/17, PRIMARY)

特点:
- Q1 6 场爆冷逐手分析 → 4 代码级漏洞 → 3 版本迭代
- v2/v2.1 实验证明: 翻前 cap 收紧 + river 危险牌面 auto-fold 在多人局反而有害
- v3 极简取用: 仅 River 加注刹车 + Barrel 计数 (~70 行新增)
- 30 场 Swiss: +7,413 场均 (6.7% 爆冷) vs v1 +633 (40% 爆冷)，排名 #1/17
- 提交包: `提交/13.2-drawdiscipline-v3/bot.zip`
```

### v3 系列 (规则引擎 + 手牌公式)
最早的验证过的架构。纯规则驱动，手牌评分公式 + eval7 MC 权益 + 位置/压力/牌面纹理。
代表: `mybot_anti_balanced_v1` (703 行, #1 +155k), `mybot_stable_v4` (633 行), `mybot_range_v2` (627 行, #2 +132k)。
核心洞察: 简单公式 + 离散标志 > 复杂建模。

### v4/v5 系列 (框架化 + 基线收敛)
模块化架构确立。Context → Situation → Opponent → Range → Equity → EV → Risk → Action 管道。
代表: `mybot_4_3` (GTO 图表首次引入), `mybot_v_final` (Swiss 提交基线)。
建立了 Swiss 验证方法论和跨版本对比框架。

### 5.x 系列 (GTO 图表 + EV 管道)
最复杂的架构。贝叶斯对手模型、完整 EV 计算、多维度风险惩罚、策略适配器。
峰值: `mybot_5_2_7` (+157k aggregate)，核心特性为 PFR 自适应跟注 (+30k) + GTO 混合频率。
衰落: `mybot_5_3.x` 因端口 Pav 7.9 特性、11 维贝叶斯噪声、默认启动剥削导致 -30k。
手术: `mybot_5_4.0` 删除 18% 代码 (-979 行)，但手术过度。
独立路线: 5.2.7 作为独立架构 vs drawdisc 直接对比 **REJECT** (12 桌, mean -488 vs +8,471, bust 75.0%, 极端场依赖性)。5.3.4 参数调优架构 **REJECT** (12 桌, mean -82 vs +385, bust 66.7%, Reference 100% 爆冷)。见 `docs/research-runs/2026-06-01-bot-5-2-7-independent-direct-comparison.md`, `docs/research-runs/2026-06-01-bot-5-3-4-independent-direct-comparison.md`
教训: 复杂 ≠ 好。每增加一个"智能层"就是增加一个犯错的机会。

### 6.0 系列 (GTO 优先 + 选择性剥削)

| 版本 | 行数 | 29-bot | 特点 |
|------|------|--------|------|
| 6.0 Alpha | 1,926 | #18 (-24k) | GTO 图表翻前 + 公式翻后，0 爆冷 |
| 6.0 Beta | 1,950 | #25 (-39k) | + 内联剥削 + 全街统计 |
| 6.0 Gamma | 1,795 | #21 (-27k) | + 扫描统计 + 动态强度 |

核心教训: GTO 图表 + anti_balanced_v1 翻后 = 结构性不匹配。
简单 > 复杂，再次被验证。

### 7.x 系列 (选择性机制迭代 — anti_balanced_v1/v3 基线)

从 v3/anti_balanced_v1 基线出发的窄带机制迭代。每个版本只改一个机制，消融验证。

| 版本 | 行数 | 状态 | 特点 |
|------|------|------|------|
| 7.0 | 621 | 基线 | `mybot_7_0_value_risk_v4`，v3 频率带衍生，未超越 v3 |
| 7.1 | 658 | 失败 | `mybot_7_1_postflop_risk_v1`，5 重风控，耐力失败 (-5,972 mean, 80% 爆冷) |
| 7.2 | 636 | 失败 | `mybot_7_2_v4_stack_throttle_v1`，栈深节流，Phase A 失败 (88% 爆冷) |
| 7.3 | 642 | 方向验证 | `mybot_7_3_escalation_cap_v1`，递增跟注上限，爆冷 -12pp 但未过 35% 晋级门控 |
| 7.4/7.5 | — | 无晋级 | 阈值扫描 (30%/35%/40%)，35% 近最优但场依赖性强，未超越 7.0 无上限版 |
| 7.6 | 767 | **提交候选** | `mybot_7_6_barrel_control_v1`，选择性 Barrel 控制 (配对面河牌 checkback)，62 种子 PASSer ≥22pp 爆冷降低，提交包 `提交/7.6-barrel-control-v1/bot.zip`，Pav-heavy 回退 |
| 7.7 | 792 | 失败 | `mybot_7_7_barrel_control_v2`，扩展两对桶控，门控失败 (爆冷 30% vs 30%) |
| 7.8 | — | 方向研究 | 800 手行动日志分析，零次 turn/river 面对下注行动，现有 fold 代码已最大化保守，停止迭代，转向 draw discipline 组合 |

核心路径: 7.0 基线 → 7.3 方向验证 → 7.6 晋级 → 提交候选。7.7/7.8 耗尽。

### 8.0 系列 (Draw Discipline 组合)

Draw discipline (听牌面对下注 fold) 作为组合机制移植到 7.6 barrel 控制。

| 版本 | 状态 | 特点 |
|------|------|------|
| 8.0 | **失败 (消融)** | `mybot_8_0_draw_discipline_ablation_v1`，门控失败 (爆冷 67% vs 25%, mean -4,284 vs +5,582)，翻前 regime 混杂确认 |

详见 `docs/research-runs/2026-05-31-bot-8-0-composition-direction.md`、`docs/research-runs/2026-05-31-bot-8-0-draw-discipline-build-and-smoke.md`

### 9.0/9.1 系列 (Kelly 风控方向研究)

Kelly 风格 EV 风控应用于 turn/river continue 决策。

| 版本 | 状态 | 特点 |
|------|------|------|
| 9.0 | **失败 (消融)** | `mybot_9_0_kelly_continue_gate_v1`，Kelly continue gate 0 次激活 (3,600 手)，窗口过窄 |
| 9.1 | 方向停止 | Kelly risk cap 分析，合取式过滤 ~1.6 calls/seed，替换模式 68.6% folds 过宽，决策 C: 停止 Kelly 路线 |

详见 `docs/research-runs/2026-05-31-kelly-style-risk-control-feasibility.md`、`docs/research-runs/2026-05-31-bot-9-0-kelly-continue-gate-build-and-smoke.md`、`docs/research-runs/2026-05-31-bot-9-1-kelly-risk-cap-direction.md`

### 10.0/10.1 系列 (残差损失方向研究 — 仅分析，无实现)

Bot 7.6 在 Pav-heavy 场的逐手残差损失分析，无 bot.py 实现。两次 profiling 均未找到可手术的单条代码级规则，审慎停止。

**为什么 10.x 路线未产出生产 bot：审慎证据门控，非放弃未完成实现。**

| 版本 | 状态 | 特点 |
|------|------|------|
| 10.0 | 方向研究 | 8 种子残差损失剖析: 多路底池占 98% 损失 >500 chips，翻前对抗主导损失分布顶部。爆冷 vs 存活侵略率接近 (PF 12.6% vs 12.3%，flop/turn/river 均 <0.5pp 差)。无法从逐手事件分类中分离单条代码级缺陷 — 损失分散在翻前对抗、摊牌 bleed、方差之间。结论: 需翻前决策级 profiling。 |
| 10.1 | 方向停止 | 4 爆冷 + 4 存活种子翻前决策级 instrumented profiling。关键发现: (a) 爆冷 vs 存活翻前侵略率 21.3% vs 23.1% (差 1.8pp)，行为近同; (b) 全部 8 次 all-in 均为强牌 (AA/KK/QQ/AKo)，jam gate 正确; (c) 仅 3 次 playable/weak raise-reraise 跟注 cps ≥ 0.12 (~0.75/爆冷种子)，低于可测量消融门槛。决策 B: 无可手术的翻前规则。 |

**证据门控逻辑**: Bot 10.0 发现多路/翻前对抗是主要损失源，但无法指定代码级规则。Bot 10.1 的决策级追踪显示现有 v4 翻前风控门 (risk_weak_pressure、risk_playable_pressure、risk_stack_committed) 已正确运作，残差可疑跟注频率太低无法在标准消融中测量。在此证据基础上强行实施宽泛翻前重写将是 ungrounded — 与 7.2 (栈节流: 7/8 爆冷)、8.0 (draw discipline 移植: 67% 爆冷) 等已验证失败模式一致。**停止 10.x 路线是审慎决策，防止无依据的破坏性修改，并非未完成实现。**

详见 `docs/research-runs/2026-05-31-bot-10-0-residual-loss-direction.md`、`docs/research-runs/2026-05-31-bot-10-1-preflop-bust-trace-direction.md`

### 11.0/11.1/11.2 系列 (Bot5 机制独立移植方向研究)

Bot5 5.2.7 三大机制（深栈方差惩罚、PFR 自适应跟注扩大、cbet 频率 RNG 门控）在 drawdisc_v1 上的独立可行性评估。**全部 REJECT。** 11.0 已实现并消融验证后拒绝；11.1/11.2 为方向研究 (instrumented profile)，在实现前拒绝。Bot5→drawdisc 桥梁关闭。**反向路线 (Bot5.2.7 独立架构 vs drawdisc) 也 REJECT** (12 桌 mean -488 vs +8,471, bust 75.0%) — Bot5 双向路线均关闭。

| 版本 | 状态 | 类型 | 特点 |
|------|------|------|------|
| 11.0 | **REJECT** | 已实现 → 消融 | 深栈方差惩罚 (Bot5 `variance_penalty_factor` 阈值调整形式)，12 桌 3 场消融 mean -2,791 vs drawdisc，爆冷 +8.3pp，Pav-heavy +5,900 但 Reference -14,570 崩溃。场依赖性过强，REJECT。 |
| 11.1 | **REJECT** | 方向研究 (未实现) | PFR 自适应跟注扩大 (Bot5 `_call_widen_pfr_mult`)，6 桌 2,400 手 instrumented profile。`match_action_log` 充分但激活窗口过窄: 仅 0.5 would-differ/桌 (0.66%)，低于测量门槛。实现前 REJECT。 |
| 11.2 | **REJECT** | 方向研究 (未实现) | Cbet 频率 RNG 门控 (Bot5 `cbet_frequency=0.54`)，6 桌 2,400 手 instrumented profile。PFA 窗口仅 14 决策 (4.3%)，0.17 would-differ/桌。drawdisc betting 架构与 Bot5 candidate-generation 架构不兼容。实现前 REJECT。Bot5→drawdisc 桥梁确认关闭。 |

详见 `docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md`、`docs/research-runs/2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md`、`docs/research-runs/2026-06-01-bot-11-1-pfr-adaptive-call-widen-direction.md`、`docs/research-runs/2026-06-01-bot-11-2-cbet-frequency-gate-direction.md`、`docs/research-runs/2026-06-01-bot-5-2-7-independent-direct-comparison.md`

### 12.0 系列 (drawdisc 默认 + 高置信度剥削 override)

Bot5 完整架构在特定场景中有剥削收益，但未知场泛化失败。12.x 不再移植 Bot5 模块，而是保留 drawdisc_v1 作为默认动作，仅在样本和场景同时满足硬门槛时开放单一 override。

| 版本 | 状态 | 类型 | 特点 |
|------|------|------|------|
| 12.0 | **INCONCLUSIVE / 结构性 blocker** | 已实现 → 12 桌剖析 | `mybot_12_0_confidence_exploit_override_v1`。至少 20 次观察、opener PFR ≥0.40、单一 opener、heads-up、低 call pressure 时，允许 baseline 会 fold 的 playable 手牌保守跟注。validator PASS；4,800 手中到达 call site 369 次，但全部被 heads-up 条件挡住，0 次激活。分数差异不可归因于 override。 |
| 12.1 | **REJECT (方向研究)** | Instrumented profile → 6 桌剖析 | 在 instrumented drawdisc_v1 上剖析两对手单次加注剥削 override 窗口。6 桌 2,400 手: 35 两对手候选，全部被 g1 (单次加注) 挡住，0 合格。持久化 probe 未记录 raise_count，因此不进一步区分 0 次或多次加注。12.x 两个独立研究累计: 404 call-site reaches，0 激活。决策 B: playable-fold call site 在 6-max 中缺乏可利用激活面。 |

详见 `docs/research-runs/2026-06-01-bot-12-0-confidence-exploit-override-build-and-smoke.md`、`docs/research-runs/2026-06-01-bot-12-1-small-multiway-exploit-direction.md`

### drawdisc (Draw Discipline 系列 — Q2 Primary)

从 scratch 构建的独立 Draw Discipline bot，Q1 实战验证后经 3 版本迭代到 v3。

| 版本 | 状态 | 特点 |
|------|------|------|
| drawdisc_v1 | Q1 Primary | `mybot_final_drawdiscipline_v1`，632 行，96 桌合成均值 +3,295 (58.3% 正, 24.0% 爆冷)，提交包 `提交/drawdiscipline-v1-confirmed/bot.zip` |
| drawdisc_v2 (13.0) | **REJECT** | 四修复全上，30 场 Swiss +3,916 (20% 爆冷)，过度保守 |
| drawdisc_v2.1 (13.1) | **REJECT** | 放宽 Fix 3，30 场 +1,592 (33.3% 爆冷)，更差 |
| **drawdisc_v3 (13.2)** | **Q2 Primary** | 仅 Fix 1+4，30 场 Swiss **#1/17 +7,413 (6.7% 爆冷)**，提交包 `提交/13.2-drawdiscipline-v3/bot.zip` |

### 提交候选决策总结

| 候选 | 包路径 | 角色 | 依据 |
|------|--------|------|------|
| **drawdisc_v3** | `提交/13.2-drawdiscipline-v3/bot.zip` | **Q2 Primary** | 30 场 Swiss #1 +7,413 (6.7% 爆冷)，碾压 v1 #8 +633 (40% 爆冷) |
| drawdisc_v1 | `提交/drawdiscipline-v1-confirmed/bot.zip` | Q1 Primary / Q2 备选 | 未知场先验下综合最优，96 桌合成验证 |
| Bot 7.6 | `提交/7.6-barrel-control-v1/bot.zip` | Pav-heavy 回退 | Pav 权重 >64.5% 时反超 |
| v3 | `mybot_value_risk_v3` | Minimax 备选 | 混合场最优 (+4,633 mean, 20.8% 爆冷) |

详见 `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md`

## 大规模测试基础设施

### 测试脚本

| 脚本 | 用途 |
|------|------|
| `scripts/swiss_full_rankings.py` | 全 bot Swiss，保存完整排名 |
| `scripts/swiss_massive_v2.py` | 101-bot 大规模 Swiss |
| `scripts/compare_versions.py` | 跨版本 H2H + Swiss 对比 |
| `scripts/ablation_5_3_4.py` | 参数消融测试框架 |
| `scripts/validate_*.py` | 各版本专项验证 |

### 求解器

TexasSolver v0.2.0 console 版 (`solver_external/`)。
13 场景翻后参数校准脚本: `solver_external/calibrate_postflop.py`。
结论: GTO 平衡频率 ≠ 混合池最优参数。需谨慎使用。

## 关键研究文档

| 文档 | 内容 |
|------|------|
| `docs/research-source-docs/final_swiss_report.md` | 29-bot Swiss 结果与提交建议 (历史基线) |
| `docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md` | Bot5 系列方向审计: Decision A — Bot 11.0 候选 (窄带深栈方差惩罚，与 drawdisc 正交) |
| `docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md` | **当前** 提交决策: 先验权重审计，drawdisc_v1 primary |
| `docs/research-source-docs/swiss_strong_v3/report.md` | 18-bot 强场 + Pav 全系对比 |
| `docs/research-source-docs/bot5series_research/5.4_iteration_roadmap.md` | 5.4 迭代路线图 |
| `docs/research-source-docs/bot5series_research/cross_version_comparison/cross_version_comparison_report.md` | 5.2.7 vs 5.3.x vs 5.4.0 vs 6.0 完整对比 |
| `docs/official-fullhouse-engine/bots/mybot_6_0_alpha/DEVELOPMENT_LOG.md` | 6.0 Alpha 完整开发记录 |
| `docs/official-fullhouse-engine/bots/mybot_6_0_gamma/DEVELOPMENT_LOG.md` | 6.0 Gamma 7 步演化总结 |

## 项目结构

```
├── README.md
├── docs/
│   ├── official-fullhouse-engine/     # 官方引擎本地副本
│   │   ├── sandbox/                   # validator.py, match.py, runner.py
│   │   ├── engine/                    # 游戏引擎
│   │   └── bots/                      # 100+ 个 bot (mybot 系列 + Pav 系列 + Logic 系列 + Toby 系列)
│   └── research-source-docs/          # 研究报告
├── scripts/                           # 测试和分析脚本
├── solver_external/                   # TexasSolver + 校准脚本
└── tools/                             # research_dashboard.py 等
```

## 本地环境

```powershell
# 虚拟环境
docs\official-fullhouse-engine\.venv310\

# 进入目录
cd docs\official-fullhouse-engine

# 运行 validator
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_anti_balanced_v1\bot.py --json

# 运行 2-bot match
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_anti_balanced_v1\bot.py bots\shark\bot.py --hands 400 --seed 42 --json

# 运行大规模 Swiss
.\.venv310\Scripts\python.exe scripts\swiss_massive_v2.py
```

## 官方限制

- 每次行动 2 秒超时
- 不联网，不调用外部 API
- 运行时不写文件
- 可用只读 `data/` 目录（CFR blueprint / 权重 / equity table）
- 每 bot ~768 MB RAM, ~0.5 CPU core

## 研究运行索引 (Research Runs)

| 日期 | 报告 | 内容 |
|------|------|------|
| 2026-06-02 | [drawdisc v2 Build & Smoke](docs/research-runs/2026-06-02-drawdisc-v2-build-and-smoke/2026-06-02-drawdisc-v2构建与冒烟测试.md) | v2 构建、沙盒验证、H2H vs v1 (3-0)，v2 过度保守导致 Swiss 爆冷率上升 |
| 2026-06-02 | [Q1 Bust Deep Loss Analysis](docs/research-runs/2026-06-02-qualification-1-bust-analysis/2026-06-02-Q1爆冷比赛深度损失分析.md) | 6 场爆冷 1,736 手逐手分析；23 个大额损失分类为 5 模式；drawdisc_v1 代码审计定位 4 漏洞；预期 65 行修复挽回 110-140k |
| 2026-06-02 | [Qualification 1 Failure Analysis](docs/research-runs/2026-06-02-round-1-failure-analysis.md) | 失败记录口径纠正：5 条 `status=failed` 中 3 条无计分占位、2 条部分结果；失败记录不混入策略收益。纠正后 `Yunfei_8` 本地 12 场 complete 合计 +122,516，与 portal 官方行完全一致；下一步只读 unopened-pot / steal 剖析 |
| 2026-06-02 | [Qualification 1 Official Field Analysis](docs/research-runs/2026-06-02-round-1-official-field-analysis.md) | 主办方 portal 快照与本地下载子集分析；`Yunfei_8` Qualification 1 排名 #31，平均 +10,210/场，对可见 Top 64 cutoff +5,884/场领先 +4,326；12 个完整日志共 5,276 手，77.90% 手牌翻前结束；5 条 failed 记录与策略收益分离；后续优先做只读 unopened-pot / steal 剖析 |
| 2026-06-01 | [Bot 12.1 Small-Multiway Exploit Direction](docs/research-runs/2026-06-01-bot-12-1-small-multiway-exploit-direction.md) | 方向研究: instrumented drawdisc_v1 上两对手单次加注剥削 override 剖析；6 桌 2,400 手，35 候选，所有被 g1 (单次加注) 挡住，0 合格；playable-fold call site 在 6-max 中缺乏可利用面；决策 B: REJECT；12.x 两个独立研究累计 404 个 call-site reaches，0 激活 |
| 2026-06-01 | [Bot 12.0 Confidence Exploit Override Build & Smoke](docs/research-runs/2026-06-01-bot-12-0-confidence-exploit-override-build-and-smoke.md) | 已实现 drawdisc 默认 + 高置信度翻前 exploit override；validator PASS，12/12 桌完成；369 个 playable fold 候选全部被 heads-up 条件挡住，0 次激活；结论 INCONCLUSIVE / 结构性 blocker；提交包不变 |
| 2026-06-01 | [Bot 5.3.4 Independent Route Direct Comparison](docs/research-runs/2026-06-01-bot-5-3-4-independent-direct-comparison.md) | **REJECT**: 12桌4,799手资格赛格式直接对比；Bot5.3.4 mean -82 vs drawdisc +385 (gap -467); bust 66.7% vs 50.0%；Mixed场改进 (+9,217) 但Reference场100%爆冷；5.2.7和5.3.4双向REJECT；Bot5架构评估完成 |
| 2026-06-01 | [Bot 5 Independent Route Compliance Audit](docs/research-runs/2026-06-01-bot-5-independent-route-compliance-audit.md) | Bot5 5.2.7和5.3.4独立路线合规审计；两候选均通过本地validator；Decision A: 5.2.7为独立12桌三场轮换对比drawdisc候选；打包方案: bundle.py → bot.py + data/ → bot.zip；门控指定，未执行 |
| 2026-06-01 | [Bot 5.2.7 Independent Route Direct Comparison](docs/research-runs/2026-06-01-bot-5-2-7-independent-direct-comparison.md) | **REJECT**: 12桌4,800手资格赛格式直接对比；Bot5.2.7 mean -488 vs drawdisc +8,471 (gap -8,959)；bust 75.0% vs 33.3%；极端场依赖性 (Pav +14,535, Reference -10,000 100% bust)；drawdisc_v1 primary提交候选确认；Bot5独立路线关闭 |
| 2026-06-01 | [Bot 11.2 Cbet Frequency Gate Direction](docs/research-runs/2026-06-01-bot-11-2-cbet-frequency-gate-direction.md) | Bot5第三个机制方向研究；6桌2,400手instrumented profile；PFA窗口仅14决策 (4.3%)，0.17 would-differ/桌；决策B: REJECT (PFA surface too small)；三大Bot5机制全部REJECT；Bot5→drawdisc桥梁确认关闭 |
| 2026-06-01 | [Bot 11.0 Deep Stack Variance Penalty Build & Smoke](docs/research-runs/2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md) | 12桌400手三场消融；Bot5方差惩罚概念移植到drawdisc；门控REJECT (mean +2,043 vs +4,834, delta -2,791; bust 25.0% vs 16.7%); Pav-heavy +5,900但Reference -14,570; drawdisc_v1提交包不变 |
| 2026-06-01 | [Bot 11.1 PFR-Adaptive Call-Widen Direction](docs/research-runs/2026-06-01-bot-11-1-pfr-adaptive-call-widen-direction.md) | Bot5第二个机制方向研究；6桌2,400手instrumented profile；match_action_log充分但激活窗口过窄 (0.5 would-differ/桌，0.66%)；决策B: REJECT；Bot5→drawdisc桥梁关闭 |
| 2026-06-01 | [Bot 5 Series Lineage Direction](docs/research-runs/2026-06-01-bot-5-series-lineage-direction.md) | Bot5 系列静态证据审计: Decision A — Bot 11.0 候选 = 窄带深栈方差惩罚 (源自 `variance_penalty_factor`), 与 drawdisc 正交, 阈值调整形式, 12桌消融门控 |
| 2026-06-01 | [Prior-Weight Audit & drawdisc Package](docs/research-runs/2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md) | **决策纠正**: 未知场先验下 drawdisc_v1 为 primary；Bot 7.6 仅在 Pav 权重大于 64.5% 时反超；Bot 7.6 为 Pav-heavy 回退；v3 为 minimax 备选；drawdisc_v1 提交包确认 |
| 2026-06-01 | [Submission Decision Synthesis](docs/research-runs/2026-06-01-submission-decision-synthesis.md) | 96桌38,400手完整合成；Bot 7.6 保持提交推荐 (Pav-heavy保险)；drawdisc_v1 综合最优 (Pav-light备选)；v3 混合场最优 |
| 2026-05-31 | [Kelly-Style Risk Control Feasibility](docs/research-runs/2026-05-31-kelly-style-risk-control-feasibility.md) | Kelly 风格 EV 风控可行性研究；推荐实验 B (continue gate)，Bot 9.x 线，在 8.0 之后 |
| 2026-05-31 | [Bot 8.0 Composition Direction](docs/research-runs/2026-05-31-bot-8-0-composition-direction.md) | drawdisc_v1 机制分解；选择 A (draw discipline facing-bet)；Bot 8.0 实施规范 |
| 2026-05-31 | [Bot 7.8 Facing Bet Direction](docs/research-runs/2026-05-31-bot-7-8-facing-bet-decision.md) | 800手行动日志分析；零次 turn/river 面对下注行动；建议 draw discipline 组合 |
| 2026-05-31 | [Bot 7.6 Mixed/Reference Confirmation](docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md) | 30种子混合/参考场确认；总证据 62种子/24,800手；7.6替换7.0提交 |
| 2026-05-31 | [Bot 7.6 Strong-Field Confirmation](docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md) | 20种子强场确认；爆冷率从80%降至50%；-30pp优势 |
| 2026-05-31 | [Qualifier Format Confirmation Matrix](docs/research-runs/2026-05-31-qualifier-format-confirmation-matrix.md) | 30桌400手资格赛距离矩阵；Bot 7.0 v4 跨场均值+2,475 #1 |
| 2026-05-31 | [Bot 7.7 Barrel Control V2 Build & Smoke](docs/research-runs/2026-05-31-bot-7-7-barrel-control-v2-build-and-smoke.md) | 10种子消融；门控失败 (爆冷30% vs 30%) |
| 2026-05-31 | [Bot 7.7 Direction](docs/research-runs/2026-05-31-bot-7-7-direction.md) | 800手完整行动日志；96% 河牌损失在配对面；建议两对桶控扩展 |
| 2026-06-01 | [drawdisc v1 Submission-Candidate Confirmation](docs/research-runs/2026-06-01-drawdisc-v1-submission-candidate-confirmation.md) | 36桌400手资格赛确认；门控失败 (drawdisc均值+3,590 vs 7.6 +2,601, 差距+989>500, 爆冷19.4%<41.7% but 仅赢1/3场)；7.6保持提交推荐 |
| 2026-06-01 | [v3 Submission-Candidate Confirmation](docs/research-runs/2026-06-01-v3-submission-candidate-confirmation.md) | 36桌400手资格赛确认；门控失败 (v3均值+1,120 vs 7.6 +1,073, 差距+48<500)；drawdisc_v1 +4,223最优；7.6保持提交推荐 |
| 2026-06-01 | [Submission-Candidate Robustness Matrix](docs/research-runs/2026-06-01-submission-candidate-robustness-matrix.md) | 24桌三场资格赛矩阵；v3均值+4,633 #1 爆冷20.8%；选择B (v3需单独确认)；7.6保持当前提交 |
| 2026-05-31 | [Bot 7.6 Barrel Control Build & Smoke](docs/research-runs/2026-05-31-bot-7-6-barrel-control-build-and-smoke.md) | 12种子消融；-8.3pp爆冷；门控通过 |
| 2026-05-31 | [Bot 8.0 Draw Discipline Build & Smoke](docs/research-runs/2026-05-31-bot-8-0-draw-discipline-build-and-smoke.md) | 12种子消融；门控失败 (爆冷67% vs 25%, mean -4,284)；翻前confound确认 |
| 2026-05-31 | [Bot 9.0 Kelly Continue Gate Build & Smoke](docs/research-runs/2026-05-31-bot-9-0-kelly-continue-gate-build-and-smoke.md) | 12种子消融；门控失败 (0次激活/3,600手)；窗口过窄 |
| 2026-06-01 | [Bot 9.1 Kelly Risk Cap Direction](docs/research-runs/2026-05-31-bot-9-1-kelly-risk-cap-direction.md) | 决策级分析；合取过滤~1.6 calls/种子；决策C: 停止Kelly路线 |
| 2026-06-01 | [Bot 10.0 Residual-Loss Direction](docs/research-runs/2026-05-31-bot-10-0-residual-loss-direction.md) | 残差损失剖析；多路底池98%大额损失；决策B: 需翻前决策级profiling |
| 2026-06-01 | [Bot 10.1 Preflop Bust-Trace Direction](docs/research-runs/2026-05-31-bot-10-1-preflop-bust-trace-direction.md) | 翻前决策profiling；jam gate正确；无可手术规则；决策B: 停止翻前线 |
