# Pav Bot 家族技术分析报告

> 日期: 2026-05-30
> 分析对象: Pav skantbot 全系列 (v1 → v8.1, 23个版本)
> 数据来源: https://github.com/Pav1602/fullhouse-engine
> 交叉验证: MyBot 6.0 Beta 101-Bot Swiss + 强场 Swiss 数据

---

## 一、核心发现

### 1.1 GTO 图表自 v7.10 起完全冻结

对比 skantbot7.10、7.11、7.12、7.13、8.0、8.1 六个版本的翻前图表，**所有 RFI/3bet/Call/4bet/5bet/HU 范围字符串完全一致，一个字符都没改。**

```
来源: PokerCoaching "Implementable GTO", 100bb cash, no rake
格式: 缩写字符串 (如 "66+,A3s+,K8s+...") → expand_to_freq_dict() → {hand: 1.0}
性质: 二进制 (全有或全无，无混合策略)
```

这意味着 Pav 的版本迭代全部集中在**翻后决策逻辑**，图表只是基础，不是竞争力来源。

### 1.2 性能分化来自剥削层，不是图表

| 版本 | 强场表现 | 图表 | 剥削层 |
|------|---------|------|--------|
| Pav7_3 | **#1 (+71k)** | 早期 RFI 字典 | 激进范围收窄 |
| Pav7_5 | **#2 (+68k)** | 同上 | 微调参数 |
| Pav7_9 | **垫底 (-76k)** | 同上 | 过度调优 |

**同样的图表，不同剥削参数，差距 147k。** 这直接验证了 MyBot 6.0 开发文档的核心判断。

### 1.3 图表与 MyBot 当前图表的差异

| 维度 | Pav GTO | MyBot 6.0 Beta (原始) |
|------|---------|----------------------|
| 来源 | PokerCoaching solver | mybot_4.3 手工编制 |
| LJ 手数 | 38 | 38 |
| BTN 手数 | 91 | ~65 |
| SB 手数 | 91 | ~64 |
| 3bet 位置对 | 15 对 (完整) | 15 对 (部分覆盖) |
| BB flat vs BTN | 92 手 | ~30 手 |
| HU BTN open | 137 手 | ~80 手 |
| 混合频率 | 无 (全 1.0) | 有 (如 77:0.80) |
| 方向性正确 | ✅ | ✅ |

**结论**: Pav 的图表覆盖更广（更多边界手牌），但 MyBot 的图表在关键手牌上有混合频率（更接近真实 GTO 求解器输出）。两者方向一致，没有矛盾。

---

## 二、Pav 的技术迭代路线

### 2.1 阶段一: 基础建设 (skantbot → skantbot4)

- **架构**: 纯剥削型，固定频率字典
- **特点**: 无对手模型，无 GTO 图表概念
- **代码量**: 1,000-1,200 行

### 2.2 阶段二: 架构现代化 (skantbot6 系列)

- **关键创新**: BehaviouralProfile 类 (首个对手建模)
- **Config dataclass**: 所有阈值参数化
- **Phase 体系**: 结构化 A/B 测试框架
- **代码量**: 1,300-1,600 行

### 2.3 阶段三: 剥削系统成熟 (skantbot7.0-7.9)

- **三阶段决策管道**: GTO 基线 → 统计收集 → 剥削覆盖
- **PFR 自适应跟注**: 对手 PFR 高 → 放宽跟注范围
- **离散标志系统**: 松凶/被动/跟注站/过度弃牌
- **代码量**: 1,590-1,765 行

### 2.4 阶段四: 结构性修复 (skantbot7.10-7.13)

**7.10 — 范围收窄重写** (+274 行):
- `aggressor_likely_range()` 函数重写
- 根据对手动作序列缩小其可能手牌范围
- 这是 Pav 系列最重要的单个技术特性

**7.11 — 平跟场景修复** (+59 行):
- 新增 `LIMP_FREQS` — 处理对手平跟进入的场景
- Phase 2a 取消收窄门控 (bug fix)

**7.12 — 3bet/4bet 路径修复** (+264 行):
- 冷跟注 3bet 范围
- 4bet 路径分支完善
- 多个位置对的防守范围补全

**7.13 — HU 稳定版** (+66 行):
- 修复 aggressors 分支过载 bug (BB 防守 vs SB 面对 3bet)
- 修复 5bet 尺寸错误 (部分 5bet → 全下或弃牌)
- 这是 Swiss 比赛提交的版本

### 2.5 阶段五: 结构升级 V81 (skantbot8.0-8.1)

基于 V80b 失败 (60 维 Optuna sweep 灾难性过拟合) 的教训:

**V81 #1 — Bet-sizing 信号范围收窄**:
- `bet_to_pot_ratio >= 0.75` → 对手范围立即收窄到价值牌
- 解决 hero-call 太多的核心问题

**V81 #2 — 按对手类型的差异化收窄** (计划中):
- Nit (AF<0.5): 收窄更多 → 更尊重其加注
- Maniac (AF>1.5): 收窄更少 → 更敢抓诈唬

**V81 #5 — 前瞻性跟注** (计划中，高风险):
- 跟注前计算通过后续街道的预期总成本
- 如果总成本 > 赢利 + buffer → 弃牌（即使当前赔率合适）

**V81 工程方法论创新**:
- 单一加权标量替代多目标 Pareto
- 15 params / 2000 trials (130/dim) 替代 60 params / 1110 trials
- 分层池设计 (每个行为群在 train/heldout 都有代表)
- Gate Check 体系: A→B→C→D→E，任何失败即回滚

---

## 三、与 MyBot 6.0 的对比

### 3.1 架构对比

```
Pav skantbot8.1:
  decide()
    ├── Phase 1: Preflop (GTO chart lookup)
    ├── Phase 2: aggressor_likely_range() ← 范围收窄
    ├── Phase 2a: re-raise freq scaling
    ├── Phase 3: equity thresholds + stack preservation
    └── Phase 4: postflop action

MyBot 6.0 Beta:
  decide()
    ├── Phase 1: GTO Preflop (chart lookup) ← 同 Pav
    ├── Phase 2: Silent Collection (opponent stats)
    ├── Phase 3: Inline Exploit (threshold shifts) ← 不同方法
    └── Postflop: Formula-driven + exploit modifiers
```

### 3.2 关键差异

| 维度 | Pav 8.1 | MyBot 6.0 Beta |
|------|---------|-----------------|
| **范围建模** | aggressor_likely_range() 主动缩小 | 不建模 |
| **剥削方式** | 范围收窄 + equity 阈值调整 | 内联阈值偏移 (call_margin ±5-10%) |
| **对手分类** | BehaviouralProfile (~20 特征) | 4 离散标志 |
| **风险控制** | stack_preservation + multiway_penalty + cold_start | 零风险惩罚 |
| **参数优化** | Optuna TPE sweep | 手工 (基于 Swiss 数据) |
| **代码复杂度** | 2,284 行 | ~1,900 行 |

### 3.3 性能预估

根据 Swiss 交叉验证数据:

| 场景 | Pav 表现 | MyBot 6.0 Beta 预估 |
|------|---------|-------------------|
| 弱场 (101-bot) | Pav7_5 #2 (+68k) | 估计 #30-50 (纯 GTO 不够激进) |
| 强场 (18-bot) | Pav7_3 #1 (+71k) | 估计 #10-15 (0% 爆冷优势) |
| 稳定性 | 高方差 (Pav7_9 强场垫底) | 零爆冷率 (最稳定) |

---

## 四、建议

### 4.1 立即可以采用的 (低风险)

1. **GTO 图表已集成** ✅ — `core/charts_pav.py`，通过 `chart_source = "pav"` 切换
2. **LIMP_FREQS** — 从 Pav 7.11 移植平跟场景处理（当前 MyBot 没有）
3. **BB vs SB 防守范围** — Pav 有完整覆盖，当前 MyBot 缺失

### 4.2 验证后可以采用的 (中风险)

4. **aggressor_likely_range()** — 范围收窄是 Pav 最有价值的技术，但需要验证与 MyBot 的公式翻后是否兼容
5. **stack_preservation guard** — Pav 的堆栈保护机制，可能减少爆冷（虽然 MyBot 已经是 0%）

### 4.3 不建议采用的 (高风险)

6. **Optuna sweep** — V80b 证明容易过拟合，不如 MyBot 的 Swiss 驱动手工调参
7. **前瞻性跟注 (#5)** — 未经验证，V81 plan 自己也标为 HIGH RISK
8. **BehaviouralProfile** — 过于复杂；MyBot 的 4 离散标志已被 anti_balanced_v1 验证更有效

---

## 五、数据附录

### A. 版本规模增长

```
v1 (skantbot):    1,007 行
v2:               1,149 行 (+14%)
v4:               1,227 行 (+7%)
v6:               1,576 行 (+28%) ← 对手模型引入
v7:               1,590 行 (+1%)
v7.10:            1,857 行 (+17%) ← 范围收窄
v7.13:            2,246 行 (+21%) ← 稳定版
v8.1:             2,284 行 (+2%)  ← V81
```

### B. 瑞士比赛关键数据

| 版本 | 大池排名 | 大池累计 | 强场排名 | 强场累计 |
|------|---------|---------|---------|---------|
| Pav2 | #6/103 | +83,256 | #11/18 | -11,536 |
| Pav7_3 | #33/103 | +13,249 | **#1/18** | **+71,001** |
| Pav7_5 | #12/103 | +66,225 | #2/18 | +67,561 |
| Pav7_6 | #13/103 | +60,271 | #5/18 | +42,194 |
| Pav7_9 | #40/103 | +6,048 | **#18/18** | **-76,259** |

### C. GTO 图表覆盖对比

| 场景 | Pav | MyBot 原始 |
|------|-----|-----------|
| RFI LJ | 38 手 | 38 手 (混合频率) |
| RFI HJ | 47 手 | ~42 手 |
| RFI CO | 62 手 | ~54 手 |
| RFI BTN | 91 手 | ~65 手 |
| RFI SB | 91 手 | ~64 手 |
| 3bet 位置对 | 15 对 | 15 对 |
| Call vs Open | 8 对 (完整) | 部分覆盖 |
| HU BTN Open | 137 手 | ~80 手 |
| HU BB Call | 108 手 | ~50 手 |
| 混合频率 | 无 | 有 |

---

*分析基于 23 个 Pav 版本的完整源代码、MyBot 101-Bot Swiss 数据、V81_PLAN_SKANTBOT8.md 技术规划文档。*
