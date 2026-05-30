# MyBot 6.0 Gamma 开发计划

> 日期: 2026-05-30 | 父版本: 6.0 Beta
> 设计: 结合 anti_balanced_v1 (#1, +155k) + Pav 8 系列 + 求解器校准

---

## 一、架构设计

### 1.1 三阶段管道

```
Phase 1: 对手扫描 (anti_balanced_v1 风格)
  每决策重扫 match_action_log → OpponentProfile
  - 4原始计数: raises, calls, folds, allins (全街聚合)
  - VPIP/PFR 独立追踪 (翻前首次行动)
  - 无持久化, 无贝叶斯先验, 无dedup bug

Phase 2: GTO 基线
  - 翻前: GTO图表驱动 (5.2.7, PokerCoaching来源)
  - 翻后: 公式驱动 (anti_balanced_v1 精确逻辑)

Phase 3: 内联剥削
  - 4离散标志 → 修改决策阈值
  - call_margin = baseline + exploit_delta × intensity
  - bet_size = baseline × (1 + value_bonus × intensity)
```

### 1.2 与 Beta 的核心差异

| 层 | Beta | Gamma | 理由 |
|----|------|-------|------|
| 统计 | 持久化 OpponentModel (dedup逻辑) | 每决策重扫 match_action_log | anti_balanced_v1 #1 验证 |
| 分类 | 4离散标志 | 4离散标志 + 动态强度 | 数据越少越保守 |
| 调整 | Δ值(固定) | Δ值 × intensity | Step 2 加入 |

---

## 二、分步实施

### Step 1: 骨架移植（预计 1小时, 零调参）

**目标**: 用 anti_balanced_v1 的精确值跑通新架构。

**改动清单**:

1. `models/opponent.py` — 重写
   - 删除 OpponentModel (持久化类)
   - 新建 `scan_opponent(state, bot_id)` — 扫描 match_action_log
   - 新建 `scan_primary(state, hero_seat, hero_id)` — 找主对手
   - OpponentProfile 保持相同接口 (is_loose_aggro 等4标志)

2. `bot.py` — 轻改
   - 删除 `OPPONENT_MODEL = OpponentModel(CFG)` 全局单例
   - 删除 `OPPONENT_MODEL.refresh(ctx)` 
   - 替换为 `opponent_id, opponent = scan_primary(state, ...)`
   - 其余管道不变

3. `config.py` — bot_name → MYBOT_6_0_GAMMA

4. `decision/gto_postflop.py` — 不加 intensity (Step 1 intensity=1.0)

**验证标准**:
- 编译通过, 沙箱0错误
- H2H vs shark: 至少和 Beta 持平 (-550/200手)
- 12-bot Swiss: 至少和 Beta 持平 (-23,950)

**参数**: 全部来自 anti_balanced_v1, 零新增参数。

---

### Step 2: 动态强度（预计 30分钟, 调参2分钟）

**目标**: 在 Step 1 基础上加入 intensity 系数。

**改动清单**:

1. `models/opponent.py` — OpponentProfile 已有 `intensity` 属性
   ```python
   @property
   def intensity(self):
       return min(1.0, self.total / 40.0)  # N=40 为候选值
   ```

2. `decision/gto_postflop.py` — exploit deltas × intensity
   ```python
   # 原来:
   e["call_margin_delta"] += 0.045
   # 改为:
   e["call_margin_delta"] += 0.045 * opponent.intensity
   ```

**调参**: 只调 intensity 分母 N
- 候选值: 20 / 30 / 40 / 50
- 每轮12-bot Swiss × 30秒 × 3种子 = ~30秒/候选
- 4候选 = 2分钟机时

**验证标准**:
- 12-bot Swiss 排名 ≥ Step 1
- 弱场 + 强场双重验证

---

## 三、调用关系图

```
decide(state)
  │
  ├─ DecisionContext.from_state(state, cfg)     # 解析引擎状态
  │
  ├─ scan_primary(state, hero_seat, hero_id)    # 扫描对手 (新增)
  │   └─ scan_opponent(state, bot_id)
  │       └─ 遍历 match_action_log
  │           ├─ raises/calls/folds/allins += 1
  │           └─ VPIP/PFR机会 += 1 (翻前首次行动)
  │       └─ 返回 OpponentProfile (4标志 + intensity)
  │
  ├─ gto_preflop(ctx, opponent, cfg)            # GTO翻前 (不变)
  │   └─ PFR自适应跟注 (5.2.7 MVP)
  │
  ├─ gto_postflop(ctx, opponent, cfg)           # GTO翻后 (加intensity)
  │   └─ _compute_exploit(opponent, cfg)
  │       └─ 4标志 → call_margin_delta, value_bonus
  │       └─ × opponent.intensity (Step 2 新增)
  │   └─ _facing_bet / _initiating
  │       └─ 阈值 = baseline + exploit_delta
  │
  └─ _legalize(action, ctx)                     # 合法化 (不变)
```

---

## 四、文件清单

| 文件 | 改动 | 说明 |
|------|------|------|
| `models/opponent.py` | **重写** | scan_opponent + scan_primary |
| `bot.py` | **轻改** | 删除持久化模型, 替换为扫描 |
| `config.py` | 改名 | bot_name → GAMMA |
| `decision/gto_postflop.py` | Step2轻改 | exploit × intensity |
| `decision/gto_preflop.py` | 不变 | 仍然用 opponent.pfr 等 |
| `core/context.py` | 不变 | |
| `core/actions.py` | 不变 | |
| `models/equity.py` | 不变 | |
| `models/hand.py` | 不变 | |
| `bundle.py` | 不变 | |

**总改动量**: 1个文件重写 (~120行), 1个文件轻改 (~10行), 1个文件改名。

---

## 五、预期表现

基于 anti_balanced_v1 (#1, +155k) 和 Beta (-23,950) 的数据:

| 阶段 | 弱场(12-bot) 预估 | 强场(20-bot) 预估 | 爆冷率 |
|------|-----------------|-----------------|--------|
| Beta (当前) | -23,950 | -41,000 | 0% |
| Gamma Step 1 | **-15,000 ~ -20,000** | -35,000 ~ -40,000 | 0% |
| Gamma Step 2 | **-10,000 ~ -15,000** | -30,000 ~ -35,000 | 0% |
| anti_balanced_v1 | +29,182 | +18,543 | 有爆冷 |

**Gamma 不可能达到 anti_balanced_v1 的弱场成绩** — 因为 anti_balanced_v1 用公式翻前，弱场中更灵活。但 Gamma 保持 GTO 图表翻前 + 0爆冷的安全底线，这是 anti_balanced_v1 没有的。
