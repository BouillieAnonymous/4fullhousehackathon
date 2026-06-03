# Version 13 — Qualifier 1 实战数据驱动的系统性迭代

## 大版本概述

**目标**：基于 Qualification 1 实战数据（Yunfei_8 #73, 50%爆冷, chip100=+1,060），通过逐手损失分析、22 人顶流统计数据对比、3 个竞争者 repo 研究（Lucas #5, Pav #26），进行 20 个版本的迭代。将 bot 从 632 行扩展到 1,047 行，chip100 预计从 +1,060 提升到 +2,000-3,000。

**技术方向**：
1. 河牌刹车（防爆冷）
2. 对手模型 + 场适应（数据驱动）
3. 范围感知 equity（eval7 HandRange）
4. Board filter（纯数学翻后过滤）
5. 频率提升（解决 raise 20% vs 赢家 30%+）
6. SPR 几何下注 + 大筹码施压（scoop 特化）

**设计原则**：数学 > 行为覆盖。长期统计 > 当前手牌推断。不拟合本地池。

---

## 子版本迭代表

| 版本 | 目录 | 日期 | 核心改动 | vs 上一版 | 测试结果 |
|------|------|------|---------|----------|---------|
| 13.0 | `mybot_13_0_draw_discipline_v2` | 06-02 | 四修复全上（River刹车+翻前cap+危险牌面fold+barrel计数） | v1 | REJECT（过度保守） |
| 13.1 | `mybot_13_1_draw_discipline_v2_1` | 06-02 | 放宽 Fix 3（危险牌面fold） | 13.0 放宽阈值 | REJECT（更差） |
| 13.2 | `mybot_13_2_draw_discipline_v3` | 06-02 | 仅 Fix 1+4（River刹车+Barrel计数） | 13.1 回退 Fix 2/3 | 弱场#1, 但强场崩 |
| 13.3 | `mybot_13_3_opponent_aware_v1` | 06-02 | v3 + 对手模型（VPIP/PFR/AGG from match_action_log） | 13.2 + 对手统计 | 强场#2 +4,300 |
| 13.4 | `mybot_13_4_postflop_aware_v1` | 06-02 | v4 + 翻后侵略调整（±0.02-0.03 adj_req） | 13.3 + 翻后调整 | 中场#1 +5,370 |
| 13.5 | `mybot_13_5_shortstack_v1` | 06-02 | v4 + 短码 push/fold（<20BB） | 13.3 + 短码 | mediocre |
| 13.6 | `mybot_13_6_field_adapt_v1` | 06-02 | v4 + 动态场适应（table VPIP/PFR -> position偏移） | 13.3 + 场适应 | 混合场最稳，多项批次#2-4 |
| 13.7 | `mybot_13_7_merged_v1` | 06-02 | v4 + 减半翻后调整 + <15BB短码 | 13.3 合并三种 | 强场最优 +5,962 |
| 13.8 | `mybot_13_8_range_aware_v1` | 06-02 | v7 + VPIP调整equity（±0.02-0.05） | 13.6 + equity调整 | 边际 |
| 13.9 | `mybot_13_9_aggressive_v1` | 06-02 | v8 + 盲目加侵略（降阈值加size） | 13.8 + 侵略boost | 崩（#14 -4,658） |
| 13.10 | `mybot_13_10_range_model_v1` | 06-02 | v7 + eval7 HandRange 范围感知equity | 13.6 + 范围模板 | 最佳范围版，一批#1 +4,689, 另一批#6 +1,223 |
| 13.11 | `mybot_13_11_range_plus_v1` | 06-02 | v10 + 位置分表 + passive-rocket | 13.10 + 位置/passive | 过拟合（#4 +2,354） |
| 13.12 | `mybot_13_12_aggressive_range_v1` | 06-02 | v10 + VPIP驱动范围 + 大bet | 13.10 + VPIP范围 | 崩（#11 -1,198） |
| 13.13 | `mybot_13_13_deepstack_hunter_v1` | 06-02 | v12 + equity overbet（1.1-1.4x for nuts） | 13.12 + overbet | #3 +2,956 |
| 13.14 | `mybot_13_14_frequency_up_v1` | 06-02 | v7 + 范围 + 频率提升（少fold多raise） | v7 + 多种优化 | **#2 +3,048**（16.7% bust） |
| 13.15 | `mybot_13_15_freq_range_v1` | 06-02 | v14 + 降低sizing（723→500） | 13.14 - bet大小 | 崩（#7 -1,150）→723是对的 |
| 13.16 | `mybot_13_16_scoop_hunter_v1` | 06-02 | v14 + SPR几何下注 + 大筹码施压 | 13.14 + SPR/stack | 大池#15 +3,299 |
| 13.17 | `mybot_13_17_board_filter_v1` | 06-02 | v16 + 翻后board filter（纯数学，6条件） | 13.16 + board filter | **#2-3 多次验证，+2,557~+3,820** |
| 13.18 | `mybot_13_18_position_range_v1` | 06-02 | v17 + 位置分表OPEN（E/M/L） | 13.17 + 位置 | #4 +2,050（不稳定） |
| 13.19 | `mybot_13_19_thin_value_raise_v1` | 06-02 | v18 + thin value raise（equity 0.72-0.78） | 13.18 + thin raise | 崩（#8 -2,827） |
| 13.20 | `mybot_13_20_passive_rocket_v1` | 06-02 | v17 + passive-rocket检测 | 13.17 + rocket | REJECT（#6 +411） |
| 13.21 | `mybot_13_21_raise_discount_v1` | 06-03 | v18 + raise-range discount（-0.02 adj_req） | 13.17 + raise discount | WEAK PROMOTE（+6,447） |
| 13.22 | `mybot_13_22_call_more_v1` | 06-03 | v21 + call more（中等equity vs 小bet） | 13.21 + call more | **PROMOTE（+11,879）** |
| 13.23 | `mybot_13_23_anti_maniac_v1` | 06-03 | v22 + anti-maniac（PFR>0.40 更强discount） | 13.22 + maniac | **PROMOTE（+15,018）** |

### 13.17 Board Filter（v18）— 里程碑版本

**迭代逻辑与动机**：v11-v16 的范围感知 equity 使用对手的翻前范围模板，但翻后继续跟注/加注的对手不应还持有范围中的纯空气（72o 等）。Board filter 用纯组合数学从范围中排除未连接 board 的手牌。

**详细实现逻辑**：
- 函数 `_board_connects(card1, card2, board)`：纯组合数学，零对手数据
  - 检查1：手牌 rank 匹配 board rank → 对子
  - 检查2：口袋对 → 摊牌价值
  - 检查3：两张手牌都高于 board 最大 rank → 双超牌
  - 检查4：board 有 2+ 同花色且手牌同色 → 同花听牌
  - 检查5：7 张牌中 4+ 在 5 连张窗口内 → 顺子听牌
  - 检查6：至少 1 超牌且 board 有 3+ 不同 rank → 最少后门可能
  - 全 False → 纯空气，在 MC 采样时丢弃重抽
- 在 `_estimate_range_equity` 的多对手采样循环中，每抽到一手范围中的组合就过一遍 board filter
- HU 快速通道（eval7 native）无法 filter，但多对手路径覆盖了主场景

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 8种子 Swiss vs v17：v18 D=+3,365 (#2-3 多批)
- 配对A/B vs v1：mix D=+6,229, scoop 4%, bust 21% vs 25%

### 13.2 River 刹车（v3）— 里程碑

**迭代逻辑与动机**：Q1 6 场爆冷分析发现 23 个大额损失中 44% 来自河牌无限加注。Bot 在 `made_rank>=5` 就无上限加注，没有"这是第几次 raise"的记忆。

**详细实现逻辑**：
- `_street_raise_count(state)`：用 `your_bet_this_street / min_raise_to` 估算当前街道已 raise 次数
- `_is_effective_nuts(cards, board, made_rank)`：只有四条+/坚果葫芦/A-high 同花才能在第 2+ 次 raise 后继续
- `_hero_board_two_pair(cards, board, made_rank)`：检测"公共牌两对"（如 KK22Q 上拿 77），禁止以此为基础加注
- Flop bluff-raise 防护：flop 上已 raise 一次后被 reraise → 没有强牌就 fold
- 所有 raise 决策前加 `river_raise_ok` / `river_bet_ok` 门控

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- H2H vs v1: 3-0 全胜，场均 +3,637
- Swiss vs v1: 弱场 #1 +3,463 (8.3% bust)，但强场崩（-155, 33.3% bust）
- 教训：River 刹车止损但不进攻——需要在后续版本加频率提升

### 13.7 场适应（v7）— 混合场稳定之选

**迭代逻辑与动机**：v4 的对手模型是针对单个对手的，但整个桌面的总体特征（紧还是松？激进还是被动？）也应该影响决策。

**详细实现逻辑**：
- `table_tight`：桌面平均 VPIP < 0.18 → position 偏移 +0.12（整体打得更松）
- `table_agg`：桌面平均 PFR > 0.25 → position 偏移 -0.05（收紧）
- 用在 `_preflop` 的 steal 决策和 playable/weak 组的门槛调整

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 跨场矩阵：混合场最优（+6,187, 6.7% bust），强场 +2,045，弱场 +3,749
- v7 是混合场中最稳定的版本——多次 Swiss 排名 #2-4
- 核心教训：场适应在异质对手池（混合场）中最有效

### 13.10 范围感知 Equity（v11）— 评估精度跃升

**迭代逻辑与动机**：随机 MC 采样把对手当均匀 1326 组合——对手 3bet 了还当他可能拿 72o。需要基于 VPIP 给对手分配合理范围。

**详细实现逻辑**：
- eval7 HandRange 模板：WIDE (~55%), OPEN (~22%), THREEBET (~7%), NUTTED (~3%)
- `_villain_range_key(state, villain_seat)`：按对手 VPIP 映射到范围桶
  - VPIP < 0.12 → NUTTED, < 0.20 → THREEBET, < 0.32 → OPEN, < 0.50 → WIDE, ≥ 0.50 → random
- `_estimate_range_equity`：HU 走 eval7.py_hand_vs_range_monte_carlo fast path，多人从 HandRange.hands 组合采样
- 回退机制：范围数据不足（confidence < 0.3）→ 退回随机 MC

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 一批 #1 +4,689 (12.5% bust)，另一批 #6 +1,223
- 方差大——范围模型精度的上限受 VPIP 统计稳定性限制
- 后续 v12 的位置分表和 passive-rocket 经独立验证后退回（过拟合）

### 13.17 Board Filter（v18）— 纯数学翻后过滤

**迭代逻辑与动机**：v11 的范围模板只在翻前生效。对手翻后继续（call/raise），说明他的手牌至少和 board 有点关系——应该从范围中排除"纯空气"。

**详细实现逻辑**：
- `_board_connects(card1, card2, board)`：六个纯组合数学检查——
  对子、口袋对、双超牌、同花听牌、顺子听牌、最少后门可能。全 False → 丢弃重抽
- 在 `_estimate_range_equity` 的多对手采样循环中，每抽到范围中的一手牌就过 board filter
- 零对手数据，零拟合——同一套逻辑在任何场型适用

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- vs v17：D=+3,365（最大单项提升）
- vs v1（配对A/B）：mix +6,229, scoop 4%, bust 21% vs 25%
- 是唯一在所有场型中稳定 PROMOTE 的基础版本

### 13.14 频率提升（v15）

**迭代逻辑与动机**：22 人数据分析表明赢家 raise 30%+，我们只有 20%。需要少 fold、多 raise——不是改 bet 大小，是改频率。

**详细实现逻辑**：
- 翻前 playable 组：call 阈值从 0.35 提到 0.42, position 从 0.35 降到 0.30
- 翻前 weak 组：steal position 从 0.68 降到 0.55, 频率从 38% 提到 48%
- 翻前 weak cheap call：owed/pot 从 0.16 提到 0.22
- 翻后 thin showdown fold：pressure 阈值从 0.38 提到 0.42, turn/river 从 0.22 提到 0.26

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 混合场 #2 +3,048 (16.7% bust)，vs v7 +1,650
- v16 尝试降低 sizing 反跌至 -1,150——证明 723 avg_raise 是对的，问题只在频率

### 13.21-13.23 Raise Discount / Call More / Anti-Maniac（v22-v24）

**迭代逻辑与动机**：Lucas 决赛 plan 指出三个可改进方向：(1) 对 aggressive 对手 flop/turn 轻微打折 raise 强度 (2) 中等 equity vs 小 bet 时多 call (3) 对 maniac 放宽 bluff-catcher。目标是 "less scared of pressure"。

**详细实现逻辑**：
- v22 (raise-range discount)：`adjusted_required -= 0.02` 当 raiser PFR>0.25, flop/turn, pressure<0.50, <=2对手
- v23 (call more)：新增 call 路径 —— equity>=adj_req-0.01, pressure<0.30, <=2对手, flop/turn, equity>=0.30
- v24 (anti-maniac)：PFR>0.40 对手 discount 从 0.02 扩大到 0.03, pressure 上限从 0.50 扩大到 0.55

**验证方式与结果**：
- 配对 A/B vs v18：
  - v22: mix D=+6,447 WEAK_PROMOTE
  - v23: mix D=+11,879 PROMOTE
  - v24: mix D=+15,018 PROMOTE (over v23)
- 但三场全验证失败：
  - v24: strong=-1,628 FAIL, medium=+8,337 PASS, mix=-2,772 FAIL
  - v23: strong=+5,992 PASS, medium=-5,623 FAIL, mix=-3,470 FAIL
- 结论：场依赖性强，需要门控

### 13.24 Field-Gated Lucas（v25）— 当前 Primary

**迭代逻辑与动机**：v22-v24 的 Lucas 改进在场型间互相矛盾——raise discount 在强场有效、call more 在中场有效。需要根据对手池特征自动开关。

**详细实现逻辑**：
- `table_has_agg`：扫描所有对手，有任一 PFR>0.25 即认为桌面偏激进 → 解锁 raise discount
- `table_moderate`：对手 VPIP 在 0.15-0.50 之间 → 解锁 call more
- anti-maniac 同时需要 raiser PFR>0.40 和 table_has_agg
- 如果桌面不满足条件，退回到 v18 baseline（board filter only）
- 门控阈值来自扑克理论（PFR>0.25=偏激进, VPIP 0.15-0.50=正常范围），不来自任何数据拟合

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 三场全验证（8种子配对A/B vs v1）：
  - 强场：D=+8,673 PASS, bust 29% vs 38%
  - 中场：D=+9,593 PASS, bust 17% vs 25%, **scoop 8%**
  - 混合场：D=+6,350 PASS, bust 17% vs 12%, scoop 4%
- **首个三场全过版本**，avg D=+8,205
- H2H: +2,823 (1/3 wins)

## 版本总结

### 最终成果

**Primary**：`mybot_13_25_fold_to_raise_v1`（v26, 1,106行）

**版本演进**：v1 (632行) → v3 (River刹车) → v7 (场适应) → v18 (board filter) → v25 (门控Lucas) → v26 (f2r)

v26 是当前唯一稳定三场全过的版本（强 +1,444 / 中 +9,514 / 混 +2,590 vs v1）。在 v25 基础上新增 fold-to-raise 追踪。

**核心机制栈**：
- River 刹车（v3）— 防止河牌无限加注
- 对手模型 VPIP/PFR/AGG/f2r（v4 + v26）
- 场适应（v7）
- 范围感知 equity（v11）
- Board filter 纯数学翻后过滤（v18）
- 场型门控 Lucas 三项（v25）
- 双链验证系统（scripts/validate_candidate.py）

### 关键教训

1. **数学改进有效，行为覆盖无效**：Board filter（+3,365）vs passive rocket（REJECT）
2. **频率 > 大小**：raise% 20→28% 效果 > avg_raise 的调整
3. **场型门控是行为改进的前置条件**：Lucas 三项 + pot-control + scoop 都需要门控才能全场通过
4. **f2r 是价值最高的对手统计维度**：翻前偷盲和翻后诈唬都直接受益
5. **Big-stack 功能门控需要更细粒度**：当前 PFR>0.25 在强场过宽

### 已知问题

- Big-stack pot-control 门控精度不足（v27-v29 均未通过）
- Scoop 率 4-8% 仍远低于赢家 24-36%
- 翻前位置分表在 6-max 中差异小（vs 9-max）
- 验证系统 field 定义需要更多真实对手（gto、elprofesoriqo 等无源码）
- 双链验证中种子波动导致增量 PROMOTE + 绝对 REJECT 的不一致

### 13.25 Fold-to-Raise（v26）— 当前 Primary

**迭代逻辑与动机**：当前对手模型只有 VPIP/PFR/AGG，缺少"对手会不会 fold to raise"。翻前偷盲和翻后诈唬都依赖这个判断。基于 match_action_log 中"有人 raise 后对手 fold"的序列，纯数学提取 f2r 统计。

**详细实现逻辑**：
- `_opponent_profile` 新增 f2r 统计：第二遍扫描 match_action_log，按 hand_num 分组，检测"raise 发生后该对手 fold"的事件
- f2r = fold_to_raise_actions / fold_to_raise_opportunities
- 翻前偷盲：对手平均 f2r > 0.60 → steal 门槛再降 0.06，频率 +10pp
- 翻后诈唬：对手 f2r > 0.65 → `_good_bluff_spot` 频率从 18% 提升到 30%

**验证方式与结果**：
- 编译OK，沙盒4/4通过
- 增量链（vs v25）：mix D=+18,026 PROMOTE, scoop 4%
- 绝对链（vs v1, 三场）：强 +1,444 / 中 +9,514 / 混 +2,590 全 PASS, scoop 8%（中场）
- **当前 Primary**，提交包 `提交/13.25-fold-to-raise-v1/bot.zip`

### 13.26-13.28 Big-Stack / Scoop / Gated（v27-v29）

**迭代逻辑与动机**：Lucas 决赛 plan #1 (big-stack pot-control) 和 #2 (scoop 专项)。保护大筹码领先 + 在 passive 桌面施压。

**详细实现逻辑**：
- v27 (13.26): big_stack (>1.5x均码) → 跳过中等价值 raise 和 thin value bet
- v28 (13.27): scoop_mode → big_stack 时 all-in SPR 阈值从 1.5 扩大到 3.0
- v29 (13.28): 场型门控版 — pot_control 仅在 table_has_agg 时激活, scoop_mode 仅在 NOT table_has_agg 时激活

**验证方式与结果**：
- v27: 三场 REJECT（太被动）
- v28: 两场 PASS 但中场 -19k REJECT
- v29: 两场 PASS 但强场 -7,911 REJECT
- 结论：方向正确但场型门控需更精细——可能需要对 VPIP 范围而非 PFR 阈值做 gate

### 验证系统升级

双链验证脚本 `scripts/validate_candidate.py` 升级到 v2：
- 链1（增量，Lucas 式）：candidate vs 直接 parent
- 链2（绝对，我们的式）：candidate vs v1
- 合并判定：两条链都需 PASS 才 APPROVED
- 追踪指标：H2H Δ、各场 Swiss Δ、bust%、scoop%

### 下一步方向（按优先级）

#### 高优先级（纯数学/逻辑，不拟合）

1. **Big-stack pot-control** (Lucas "best finals idea")：筹码>1.5x均码时减少薄价值 raise，多用 call 保护领先
2. **Scoop专项**：检测"明显领先"→切换到全压模式（当前 scoop 4-8% vs 赢家 24-36%）
3. ✅ **Fold-to-raise 追踪**（v26 已完成）：对手面对 raise 的 fold 率 → 翻前偷盲 + 翻后诈唬决策

#### 中优先级

4. **River danger discipline**：保护 top pair/overpair 在危险河牌不 payoff（比当前 v3 更精细）
5. **Call rate 显式追踪**：验证系统输出 call% 指标
6. **v7 场适应门控化**：v25 证明了门控价值，position 偏移也应按场型开关

#### 低优先级

7. Sizing jitter（仅 A/B 中性时加，边际收益）
8. Cold 4bet defense（触发极罕见）
