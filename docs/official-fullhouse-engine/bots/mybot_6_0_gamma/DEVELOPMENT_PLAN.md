# MyBot 6.0 Gamma 开发计划

> 日期: 2026-05-30 | 父版本: 6.0 Beta (-23,950 弱场, -41,000 强场, 0爆冷)
> 设计: 结合 anti_balanced_v1 (#1, +155k) + Pav 8 系列 + 求解器校准

---

## 一、Step 1: GTO 图表选型 ✅ 已完成

### 1.1 第一次测试（错误方法）

用 Beta（original 图表）vs Pav 7.9（PokerCoaching 图表）直接对比。Pav79 5-0 碾压。

**问题**: 两个 bot 的翻后引擎、剥削深度完全不同——测的是整个 bot，不是图表。

### 1.2 第二次测试（正确方法）

构建两个完全相同的 Beta 变体，**只换翻前图表**：

```
ChartTest_original: Beta框架 + 5.2.7手工图表（混合频率）
ChartTest_pav:      Beta框架 + PokerCoaching求解器图表（纯策略）
```

**同框架直接 H2H:**
| 种子 | pav vs original |
|------|----------------|
| 9001 | **+0 (平)** |
| 9002 | **+0 (平)** |
| 9003 | **+0 (平)** |

完全打平——两个图表在 Beta 框架下表现相同。

**同框架分别对共同对手:**
| 对手 | original | PokerCoaching | 差距 | 胜者 |
|------|----------|--------------|------|------|
| shark | -1,050 | -1,050 | +0 | TIE |
| logic_balanced | **-5,550** | -7,350 | -1,800 | original |
| logic_position | **-12,200** | -13,800 | -1,600 | original |
| anti_balanced_v1 | **-4,150** | -4,950 | -800 | original |
| toby_loose_aggr | -20,000 | -20,000 | +0 | TIE |

**original 3-0-2 略胜，差距 -4,200。**

### 1.3 第三次测试：Hybrid（Pav 范围 + 0.75 混合频率）

Pav79 的 PokerCoaching 范围用求解器验证了"应该玩哪些牌"，但全部用纯策略（1.0）。我们的 tightness 管线需要混合频率才有区分度。取两者的优点：Pav 的范围选择 + 混合频率。

**Hybrid 同框架对比:**

| 对手 | original | PokerCoaching(纯) | Hybrid(混合) | 最佳 |
|------|----------|-------------------|-------------|------|
| Direct H2H | 0 | 0 | 0 | 全部打平 |
| vs shark | -1,050 | -1,050 | -1,050 | 全部打平 |
| vs logic_balanced | **-5,550** | -7,350 | -7,350 | original |
| vs anti_balanced_v1 | **-3,950** | -4,950 | -4,950 | original |
| 总差距 | 基线 | -4,200 | -3,000 | |

### 1.4 结论

**三种图表在 Beta 框架下差异在噪声范围内（±3,000 在 6 场 200 手比赛中）。翻前图表不是瓶颈。**

| 图表 | 相比 original 差距 | 特点 |
|------|-----------------|------|
| original (5.2.7) | 基线 | 手工编制，混合频率 |
| PokerCoaching (Pav纯1.0) | -4,200 | 求解器验证范围，纯策略 |
| Hybrid (Pav范围+0.75) | -3,000 | 求解器范围 + 混合频率 |

第一次测试中 Pav79 碾压 Beta 5-0 的原因：**翻后引擎和剥削深度的差异**，不是图表。

**Gamma 保留 original 图表。** 翻前图表不是当前瓶颈——翻后剥削才是。后续有求解器了可以重新生成带精确频率的图表，但优先级低于 Step 3-5。

---

## 二、5 步总览

| Step | 内容 | 开发 | 调参 | 预期弱场 | 预期强场 |
|------|------|------|------|---------|---------|
| 1 | GTO图表选型 | 已完成 | 0 | — | — |
| 2 | Gamma 骨架移植 | 1.5h | 0 | -15k~-20k | -35k~-40k |
| 3 | 求解器校准翻后 | 0.5h + 35min机时 | 0 | -12k~-17k | -30k~-35k |
| 4 | intensity 动态强度 | 0.3h | 2min | -8k~-12k | -28k~-33k |
| 5 | 弱场收割策略 | 2h | 20min | **-3k~+8k** | -28k~-33k |
| 合计 | | ~5h | ~25min | | |

分步说明:

- **Step 1-2 确定架构下限**（骨架正确，零调参）
- **Step 3-4 提升决策精度**（求解器给准确 baseline，intensity 防过拟合）
- **Step 5 拉高弱场上限**（翻前自适应 + 弱场专项剥削）

---

## 三、Step 2: Gamma 骨架移植

**目标**: 用 anti_balanced_v1 的精确值跑通新架构。翻前图表用 PokerCoaching。

### 3.1 架构设计

```
Phase 1: 对手扫描 (anti_balanced_v1 风格)
  每决策重扫 match_action_log → OpponentProfile
  - 4原始计数: raises, calls, folds, allins (全街聚合)
  - VPIP/PFR 独立追踪 (翻前首次行动)
  - 无持久化, 无贝叶斯先验, 无dedup bug

Phase 2: GTO 基线
  - 翻前: 5.2.7 original 图表（混合频率，同框架对比验证优于 PokerCoaching 纯策略）
  - 翻后: anti_balanced_v1 公式

Phase 3: 内联剥削
  - 4离散标志 → 修改决策阈值
  - call_margin += anti_balanced_v1 delta
  - bet_size += anti_balanced_v1 value_bonus
```

### 3.2 改动清单

| 文件 | 改动 | 说明 |
|------|------|------|
| `core/actions.py` | 不变 | 保留 original 5.2.7 混合频率图表 |
| `models/opponent.py` | **重写** | scan_opponent + scan_primary (anti_balanced_v1 风格) |
| `bot.py` | **轻改** | 删除持久化模型, 替换为扫描 |
| `config.py` | 改名 | bot_name → GAMMA |
| `decision/gto_postflop.py` | 不变 | 保持 anti_balanced_v1 逻辑 |
| `decision/gto_preflop.py` | **轻改** | 适配 PokerCoaching 图表接口 |
| 其他文件 | 不变 | |

### 3.3 验证

- 编译 + 沙箱 0 错误
- H2H vs shark: ≥ Beta 水平
- 12-bot Swiss: ≥ Beta (-23,950), 0 爆冷

---

## 四、Step 3: 求解器校准翻后

**目标**: 用 TexasSolver 校准翻后公式参数，替换手工常数。

### 4.1 校准内容

| 参数 | 当前(手工) | 校准后 |
|------|-----------|--------|
| call_margin | 0.035 | 牌面依赖 (dry/medium/wet) |
| cbet 频率 | 固定 54% | 牌面依赖 |
| IP 防守加成 | 无 | solver 推导 |
| 价值下注大小 | 0.78+0.09*wet | solver 精确值 |

### 4.2 实施

运行 `solver_external/calibrate_postflop.py`（13场景, ~35分钟机时），输出 `calibrated_params.json`。将聚合参数写入 `gto_postflop.py`。

**注意**: 求解器校准只改 baseline 常数，不动 exploit delta。所以 Step 2 的剥削逻辑在 Step 3 后仍然有效。

---

## 五、Step 4: intensity 动态强度

**目标**: 数据越少，剥削越保守。

### 5.1 实现

```python
# models/opponent.py
@property
def intensity(self):
    return min(1.0, self.total / 40.0)

# decision/gto_postflop.py
e["call_margin_delta"] += 0.045 * opponent.intensity  # 原来无 intensity
```

### 5.2 调参

只调分母 N。候选 20/30/40/50，4轮 12-bot Swiss = 2分钟。

---

## 六、Step 5: 弱场收割策略

**目标**: 拉高弱场上限，同时不影响强场稳定。

### 6.1 核心思路

弱场的对手有大量明确漏洞，GTO 图表太紧会错失 +EV。但完全换公式又会在强场被反制。解决方案: **翻前紧度根据对手自适应**。

### 6.2 实现

```python
def adaptive_tightness(opponent):
    """对手越弱, 开池越松"""
    if opponent is None or opponent.total < 8:
        return 1.0           # 无数据 → GTO
    if opponent.is_calling_station or opponent.is_passive:
        return 1.30          # 弱 → 放宽 30%
    if opponent.is_overfolder:
        return 1.20          # 过度弃牌 → 放宽 20%
    if opponent.is_loose_aggro:
        return 1.0           # 松凶 → GTO (翻后会犯错)
    return 1.0               # 未知 → GTO

# gto_preflop.py:
eff_freq = base_freq * adaptive_tightness(opponent)
```

### 6.3 调参

2 个参数: `RFI_TIGHTNESS_WEAK` (试 1.15/1.30/1.45), 触发标志组合。~15 分钟。

### 6.4 预期

- 弱场: -8k~-12k → **-3k~+8k**（翻前多偷弱盲注的 EV）
- 强场: 不受影响（强敌不触发弱标志，tightness 保持 1.0）
- 爆冷率: 不变（翻前松不影响翻后纪律）

### 6.5 长期扩展方向

Pav 在弱场能 +200k 收割的原因不止翻前。后续可以加:
- 对过度弃牌者增加翻后 cbet 频率
- 对跟注站在河牌加大价值下注（超出当前 +0.10）
- 对被动对手在翻牌圈自动小注偷取

但这些增加复杂度——当前 priority 是先让 Gamma 骨架跑通并稳定。

---

## 七、调用关系图

```
decide(state)
  │
  ├─ DecisionContext.from_state(state, cfg)
  │
  ├─ scan_primary(state, hero_seat, hero_id)     # Step 2 新增
  │   └─ scan_opponent(state, bot_id)
  │       └─ 遍历 match_action_log → OpponentProfile
  │           ├─ raises/calls/folds/allins (全街)
  │           ├─ VPIP/PFR (翻前首次)
  │           └─ 4离散标志 + intensity
  │
  ├─ gto_preflop(ctx, opponent, cfg)
  │   ├─ original 5.2.7 图表（混合频率，Step 1 验证优于纯策略）
  │   ├─ PFR自适应跟注 (5.2.7 MVP)
  │   └─ adaptive_tightness(opponent) (Step 5)
  │
  ├─ gto_postflop(ctx, opponent, cfg)
  │   ├─ solver 校准 baseline (Step 3)
  │   └─ _compute_exploit(opponent, cfg)
  │       └─ anti_balanced_v1 delta × intensity (Step 2+4)
  │
  └─ _legalize(action, ctx)
```

---

## 八、与 anti_balanced_v1 的差距分析

| 维度 | anti_balanced_v1 | Gamma 最终 | 差距 |
|------|-----------------|-----------|------|
| 翻前 | 公式 | PokerCoaching图表 + 自适应紧度 | 接近，弱场略输 |
| 翻后基线 | 公式（手工参数） | 求解器校准 | Gamma 更精确 |
| 剥削 | 固定幅度 | × intensity 渐变 | Gamma 更安全 |
| 爆冷率 | 有爆冷 | **0 爆冷** | Gamma 优势 |
| 弱场总分 | +155k (大池 #1) | -3k~+8k (预估) | 差距在翻前灵活度 |
| 强场总分 | +18k (#5) | -28k~-33k (预估) | 差距在整体剥削深度 |

**Gamma 不可能在弱场追平 anti_balanced_v1**——它的 GTO 图表底盘限制了弱场天花板。但它提供 anti_balanced_v1 没有的零爆冷保证，在需要生存的赛制中更有价值。
