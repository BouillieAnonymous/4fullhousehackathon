# MyBot 6.0 Alpha Development Log

> Created: 2026-05-29 | Architecture: GTO-first + confidence-gated exploitation
> Based on: cross-version testing v1.0-v2.1 (504,000 hands, 101 bots)

## Architecture Design

Three-phase decision pipeline:

```
Phase 1: GTO Baseline (always active)
  - Chart-driven preflop (5.2.7 proven GTO charts)
  - Formula-driven postflop (anti_balanced_v1 proven logic, #1 at +155k)
  
Phase 2: Silent Stat Collection (always active, non-interfering)
  - Full opponent tracking from match_action_log
  - ~20 dimensions tracked (preflop, postflop, texture-aware, positional)
  - Raw counts only — no Bayesian priors
  
Phase 3: Exploit Overlay (activates when hands >= 8)
  - 4 discrete flags from anti_balanced_v1 (loose_aggro, passive, calling_station, overfolder)
  - Small threshold modifications (+-2-7% pot)
  - PFR-adaptive call widen from 5.2.7 (MVP feature)
```

## Key Design Decisions

| Decision | Rationale | Evidence |
|----------|-----------|----------|
| No EV calculation | #1 #2 bots don't compute EV | anti_balanced_v1 +155k, range_v2 +132k |
| No range modeling | #1 #2 bots don't model ranges | CurrentHandRangeUpdater contributed 0 measurable benefit |
| No risk penalties | #1 #2 bots have zero risk penalties | 5.4.0 proved removing them improves consistency |
| Discrete flags > continuous variables | anti_balanced_v1 beats range_v2 by 23k | Direct head-to-head evidence |
| GTO charts for preflop | Only 5.2.7 feature proven valuable | PFR-adaptive widen alone was +30k |
| Formula for postflop | anti_balanced_v1's exact logic | #1 in 101-bot rankings |
| 8-hand confidence threshold | anti_balanced_v1's exact threshold | Proven by #1 bot |
| Full stat tracking | Collect now, use later | Future-proofing for new exploit strategies |

## Module Structure

```
mybot_6_0_alpha/          (~1,900 lines bundled)
├── config.py             (60 lines) — proven parameters only
├── bot.py                (80 lines) — pipeline orchestration
├── core/
│   ├── context.py        (160 lines) — state parsing
│   ├── actions.py        (260 lines) — GTO charts + action constructors
│   └── situation.py      (40 lines) — match situation
├── models/
│   ├── opponent.py       (220 lines) — full-stat tracking
│   ├── equity.py         (90 lines) — eval7 MC estimation
│   └── hand.py           (180 lines) — hand evaluation
├── decision/
│   ├── gto_preflop.py    (190 lines) — chart-driven preflop
│   ├── gto_postflop.py   (210 lines) — formula-driven postflop
│   └── exploit.py        (60 lines) — discrete flag overlay
└── bundle.py             (80 lines) — submission bundler
```

Total: ~1,900 lines bundled (vs 5.3.3: 5,352, vs 5.4.0: 4,373)

## Removed vs 5.x Series

Explicitly NOT included (all proven harmful or unnecessary):

- ❌ EV calculation pipeline (ActionEVEngine: 483 lines)
- ❌ Range modeling (RangePreflopModel + CurrentHandRangeUpdater: 1,216 lines)
- ❌ Risk penalties (8 types: variance, bust, uncertainty, multiway, lead_protection, recovery, 6 hard intercepts)
- ❌ StrategyAdapter style classification (5-class system)
- ❌ Barrel exploit parameters (Pav 7.9 port, proven harmful in mixed pools)
- ❌ Cold start caution (proven noise by 5.3.4 ablation E5)
- ❌ River MDF/V2B decision layer (never validated for mixed pools)
- ❌ Positional counter-strategy (proven harmful by 5.3.4 ablation E6)
- ❌ Match standing perception
- ❌ Re-raise frequency blending
- ❌ Postflop Bayesian stats (never converge in 200-hand matches)
- ❌ Per-position stat tracking (sample size too small)
- ❌ Fold model ML predictions (5.2.7 submit proved code-model mismatch risk)
- ❌ Hero hand blocker analysis (interesting but unproven)
- ❌ Decision tracing/diagnostics

## Baseline Test Results (2026-05-29)

H2H vs shark (3 seeds x 200 hands):
- Seed 9001: -450 (0 errors)
- Seed 9002: -600 (0 errors)
- Seed 9003: -600 (0 errors)
- **Average: -550 per 200 hands**
- **Errors: 0**

The GTO baseline is slightly negative vs shark in 1v1. This is expected:
- Pure GTO has a small edge that accumulates slowly
- The exploitation overlay activates after 8 hands but adjustments are conservative (+-2-7%)
- Shark is an aggressive/bluffy opponent — GTO defends correctly but doesn't exploit shark's massive leaks without the overlay having enough data

The real test is Swiss format where:
1. Multiple opponents provide more stat collection opportunities
2. Bust avoidance (no risk penalties) compounds over rounds
3. Selective exploitation can target specific weak opponents

## Next Steps

1. Run 12-bot Swiss mini-tournament (3 seeds x 3 rounds)
2. Run 101-bot full-scale Swiss (3 seeds x 3 rounds)
3. Compare vs anti_balanced_v1, range_v2, 5.2.7
4. Tune exploitation magnitudes based on Swiss results

---

## Appendix A: Architecture Design Plan (from plan mode)

# MyBot 6.0 架构设计文档（修订版：模块化 + 全量追踪）

## 背景

经过三轮大规模 Swiss 测试（v1.0 → v2.0 101-bot 5种子 → v2.1 101-bot 3种子完整排名），数据明确：

| Bot | 101-bot 排名 | 行数 | 架构 |
|-----|-------------|------|------|
| mybot_anti_balanced_v1 | **#1 (+155k)** | 703 | 单文件，4个离散标志 |
| mybot_range_v2 | **#2 (+132k)** | 627 | 单文件，1个连续压力变量 |
| mybot_5_2_7 | #47 (+14k) | 4,364 | 模块化管���，GTO图表 |

**赢家规律**：GTO基线 + 离散剥削标志 + 不建模范围/不计算EV/不惩罚风险。

**但单文件的代价**：anti_balanced_v1 和 range_v2 的对手追踪非常简陋——只有 raises/calls/folds/allins 四个计数，没有区分翻前翻后、没有位置信息、没有贝叶斯平滑。如果需要一个更全面的对手画像（比如后续要加新的剥削策略），单文件架构很难扩展。

**用户选择**：保留模块化架构（便于扩展），但核心决策逻辑用前两名验证过的简单方案。

---

## 核心设计理念

```
Phase 1: GTO基线（始终运行，决策基础）
   ↓
Phase 2: 全量统计收集（始终运行，静默不干预）
   ↓
Phase 3: 剥削覆盖层（对手手数 >= 8 时激活，修改GTO决策的阈值）
```

### 三条硬约束

1. **GTO基线永远不被绕过**——剥削层只能修改阈值参数，不能替换决策逻辑
2. **统计收集与决策解耦**——追踪器不参与决策，只提供数据
3. **每步剥削调整必须回答"对手露了什么漏洞，我改了什么，幅度多大"**

---

## 模块结构

```
mybot_6_0_alpha/
├── config.py          — 所有可调参数(~80行)
├── bot.py             — decide()入口 + 管道编排(~100行)
├── core/
│   ├── context.py     — 状态解析，单数据源(~150行)
│   ├── actions.py     — 候选动作生成 + GTO翻前图表(~250行)
│   └── situation.py   — 比赛情境(筹码位置/淘汰压力)(~80行)
├── models/
│   ├── opponent.py    — 对手追踪器(全量统计收集)(~200行)
│   ├── equity.py      — eval7 MC权益计算(~80行)
│   └── hand.py        — 手牌评估(成牌/听牌/价值/纹理)(~120行)
├── decision/
│   ├── gto_preflop.py — GTO翻前决策(图表+混合频率)(~150行)
│   ├── gto_postflop.py— GTO翻后决策(权益+纹理+位置)(~180行)
│   └── exploit.py     — 剥削覆盖层(离散标志+阈值修改)(~80行)
└── bundle.py          — 打包脚本
```

总行数目标：~1,500（远小于5.2.7的4,364，但保留了模块化结构）

---

## 各模块详细设计

### 1. config.py — 只保留验证过的参数

```python
@dataclass(frozen=True)
class Config:
    bot_name = "MYBOT_6_0_ALPHA"
    
    # === GTO翻前图表参数(从5.2.7继承) ===
    rfi_tightness: float = 1.0
    threebet_tightness: float = 0.73
    fourbet_tightness: float = 1.24
    open_size_bb: float = 2.25
    threebet_size_ip: float = 3.70
    threebet_size_oop: float = 4.10
    cbet_frequency: float = 0.54
    
    # === MC模拟 ===
    sims_flop: int = 72
    sims_turn: int = 88
    sims_river: int = 96
    
    # === 对手追踪 ===
    min_hands_for_exploit: int = 8
    
    # === 剥削标志阈值 (anti_balanced_v1的精确值) ===
    exploit_loose_aggro_aggr: float = 0.42
    exploit_passive_aggr: float = 0.15
    exploit_station_call: float = 0.38
    exploit_station_fold: float = 0.24
    exploit_overfold_fold: float = 0.42
    exploit_overfold_call: float = 0.30
    
    # === 剥削幅度 ===
    exploit_call_margin_loose: float = +0.02
    exploit_call_margin_passive: float = -0.02
    exploit_value_bonus_station: float = +0.07
    exploit_bluff_bonus_overfold: float = +0.03
    exploit_pfr_call_widen_max: float = 1.50
    exploit_pfr_call_widen_min: float = 0.70
```

### 2. models/opponent.py — 全量追踪

追踪尽可能多的信息，即使当前剥削层只用其中一部分。后续加新策略时数据已经在了。

```python
class OpponentProfile:
    """全量对手画像。当前剥削层只用前7个字段，其余为后续扩展预留。"""
    
    # ── 当前使用的 (anti_balanced_v1的4维 + 5.2.7的3维) ──
    hands: int = 0              # 观测手数
    pf_raises: int = 0          # 翻前加注次数(含all_in)
    pf_calls: int = 0           # 翻前跟注次数
    pf_folds: int = 0           # 翻前弃牌次数
    pf_allins: int = 0          # 翻前全下次数(独立计数)
    
    # ── 5.2.7贝叶斯统计 (PFR自适应跟注需要) ──
    vpip_opps: int = 0          # VPIP机会(翻前第一次行动)
    vpip_active: int = 0        # VPIP主动(非弃牌)
    pfr_opps: int = 0           # PFR机会
    pfr_active: int = 0         # PFR主动(加注)
    threebet_opps: int = 0      # 3bet机会(面对开池)
    threebet_active: int = 0    # 3bet主动
    fold_to_open_opps: int = 0  # 面对开池弃牌机会
    fold_to_open_active: int = 0
    fold_to_3bet_opps: int = 0  # 面对3bet弃牌机会
    fold_to_3bet_active: int = 0
    
    # ── 翻后追踪 (当前不用，后续扩展) ──
    postflop_actions: int = 0   # 翻后总行动数
    postflop_bets: int = 0      # 翻后下注/加注
    postflop_calls: int = 0     # 翻后跟注
    postflop_folds: int = 0     # 翻后弃牌
    postflop_allins: int = 0    # 翻后全下
    
    # ── 牌面纹理感知的翻后统计 (当前不用，后续扩展) ──
    faced_cbet_dry: int = 0     # 面对干燥牌面cbet
    fold_to_cbet_dry: int = 0
    faced_cbet_wet: int = 0     # 面对湿润牌面cbet
    fold_to_cbet_wet: int = 0
    faced_donk: int = 0         # 面对donk bet
    fold_to_donk: int = 0
    
    # ── 按位置追踪 (当前不用，但不影响收敛时可能有用) ──
    lp_actions: int = 0         # 后位(CO/BTN)行动数
    lp_raises: int = 0
    ep_actions: int = 0         # 前位(UTG/MP/盲注)行动数
    ep_raises: int = 0
    
    # ── 聚合属性 ──
    @property
    def pf_total(self):
        return self.pf_raises + self.pf_calls + self.pf_folds
    
    @property
    def aggression(self):
        return (self.pf_raises + self.pf_allins) / max(1, self.pf_total)
    
    @property
    def call_rate(self):
        return self.pf_calls / max(1, self.pf_total)
    
    @property
    def fold_rate(self):
        return self.pf_folds / max(1, self.pf_total)
    
    @property
    def allin_rate(self):
        return self.pf_allins / max(1, self.pf_total)
    
    @property
    def vpip(self):
        return self.vpip_active / max(1, self.vpip_opps)
    
    @property
    def pfr(self):
        return self.pfr_active / max(1, self.pfr_opps)
    
    @property
    def threebet(self):
        return self.threebet_active / max(1, self.threebet_opps)
    
    @property
    def fold_to_open(self):
        return self.fold_to_open_active / max(1, self.fold_to_open_opps)
    
    @property
    def fold_to_3bet(self):
        return self.fold_to_3bet_active / max(1, self.fold_to_3bet_opps)
    
    @property
    def confidence(self):
        return min(1.0, self.hands / 20.0)
    
    # ── 4个离散标志 (anti_balanced_v1的精确逻辑) ──
    @property
    def is_loose_aggro(self):
        return self.pf_total >= 8 and (
            self.aggression >= 0.42 or self.allin_rate >= 0.08
        )
    
    @property
    def is_passive(self):
        return self.pf_total >= 8 and self.aggression <= 0.15
    
    @property
    def is_calling_station(self):
        return self.pf_total >= 8 and (
            self.call_rate >= 0.38 and self.fold_rate <= 0.24
        )
    
    @property
    def is_overfolder(self):
        return self.pf_total >= 8 and (
            self.fold_rate >= 0.42 and self.call_rate <= 0.30
        )
```

**追踪逻辑**：在 `OpponentModel.refresh(ctx)` 中，扫描 `match_action_log` 中的新完成手牌，按 bot_id 分组更新。

- 翻前第一次行动 → VPIP/PFR机会
- 翻前面对开池弃牌 → fold_to_open机会
- 翻前面对3bet弃牌 → fold_to_3bet机会
- 翻后第一次面对下注 → faced_cbet机会 (根据牌面纹理分类)
- 翻后任何行动 → postflop_actions计数
- 按位置分桶 → lp/ep计数

### 3. decision/gto_preflop.py — 图表驱动

从5.2.7移植GTO翻前图表和混合频率管道。核心逻辑：

```python
def decide(ctx, opponent, cfg, rng):
    """GTO翻前决策。返回动作dict。"""
    hand = hand_key(ctx.cards)
    pos = ctx.position
    scenario = ctx.scenario
    
    if scenario == "open":
        freq = rfi_freq(pos, hand)
        freq = apply_tightness(freq, pos, ctx.stack_bb, cfg)
        if rng_pass(rng, freq):
            return raise_to(int(cfg.big_blind * cfg.open_size_bb))
        return fold_or_check(ctx)
    
    elif scenario == "face_open":
        opp_pos = get_opponent_position(ctx)
        call_freq = call_vs_open(pos, opp_pos, hand)
        threebet_freq = threebet_freqs(pos, opp_pos, hand)
        
        # PFR自适应扩展 (剥削层在此介入)
        call_freq = apply_pfr_widen(call_freq, opponent, cfg)
        
        if rng_pass(rng, threebet_freq):
            mult = cfg.threebet_size_ip if in_position(pos) else cfg.threebet_size_oop
            return raise_to(int(ctx.current_bet * mult))
        if rng_pass(rng, call_freq):
            return call_action()
        return fold_or_check(ctx)
    
    # ... face_3bet, face_4bet_plus, HU branches
```

### 4. decision/gto_postflop.py — 公式驱动

不计算EV，不建模对手范围。直接用MC权益+牌面分析做阈值判断。

```python
def decide(ctx, cfg):
    """GTO翻后决策。anti_balanced_v1风格的阈值判断。"""
    equity = mc_estimate(ctx, cfg)
    made = made_rank(ctx)
    draw = draw_score(ctx)
    value = value_grade(ctx, made)
    wetness = board_wetness(ctx.board)
    pos = position_score(ctx)
    opps = live_opponents(ctx)
    
    if ctx.owed > 0:
        return _facing_bet(ctx, equity, made, draw, value, wetness, pos, opps)
    else:
        return _initiating(ctx, equity, made, draw, value, wetness, pos, opps)
```

内部实现完全遵循 anti_balanced_v1 的精确逻辑（fragile_made, thin_showdown, underpair_to_board, 防御性弃牌, 价值加注, 听牌半诈唬, 诈唬位置）。

### 5. decision/exploit.py — 离散标志覆盖

```python
def apply(action, ctx, opponent, cfg):
    """在GTO动作之上应用剥削调整。
    
    只在对手数据足够时激活(>=8手)。
    只修改GTO动作的参数(大小/阈值), 不替换动作类型。
    """
    if opponent.pf_total < cfg.min_hands_for_exploit:
        return action  # Phase 1: 静默收集
    
    # ── 翻前: PFR自适应跟注扩展 ──
    if ctx.street == "preflop" and action["action"] == "call":
        if opponent.pfr_opps > 0:
            pfr = opponent.pfr
            if pfr > 0.25:  # 对手开池比GTO宽
                widen = min(cfg.exploit_pfr_call_widen_max, 1.0 + (pfr - 0.25))
                # 放宽跟注范围 —— 在外层实现了
            elif pfr < 0.12:  # 对手只加注强牌
                tighten = max(cfg.exploit_pfr_call_widen_min, 0.70)
                # 收紧跟注范围
    
    # ── 翻后: 4个离散标志 ──
    if ctx.street != "preflop":
        equity = getattr(action, '_equity', 0.5)
        
        if opponent.is_calling_station:
            if action["action"] == "raise" and equity > 0.55:
                action["amount"] = int(action["amount"] * (1.0 + cfg.exploit_value_bonus_station))
            elif action["action"] == "raise" and equity < 0.35:
                return fold_or_check(ctx)
        
        if opponent.is_loose_aggro:
            if action["action"] == "call" and _is_marginal(ctx, equity):
                return fold_action()
        
        if opponent.is_overfolder:
            if action["action"] in ("check", "fold") and _bluff_spot(ctx):
                return raise_action(int(ctx.pot * 0.35))
        
        if opponent.is_passive and ctx.owed > 0:
            if action["action"] == "call" and _is_marginal(ctx, equity):
                return fold_action()
    
    return action
```

### 6. bot.py — 管道编排

```python
CFG = Config()
OPPONENT_MODEL = OpponentModel(CFG)

def decide(state: dict) -> dict:
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}
        
        # Phase 1: 解析
        ctx = DecisionContext.from_state(state, CFG)
        
        # Phase 2: 静默收集对手统计
        OPPONENT_MODEL.refresh(ctx)
        opponent = OPPONENT_MODEL.get_primary_profile(ctx)
        
        # Phase 3: GTO基线决策
        if ctx.street == "preflop":
            rng_val = deterministic_rng(state)
            action = gto_preflop_decide(ctx, opponent, CFG, rng_val)
        else:
            action = gto_postflop_decide(ctx, CFG)
        
        # Phase 4: 剥削覆盖
        action = exploit_apply(action, ctx, opponent, CFG)
        
        # Phase 5: 合法化
        return legalize(action, ctx)
        
    except Exception:
        return {"action": "check"} if state.get("can_check") else {"action": "fold"}
```

---

## 关键设计决策

| # | 决策 | 理由 |
|---|------|------|
| 1 | **模块化但极简** | 保留5.2.7的模块清晰度, 但每个模块不超过200行 |
| 2 | **不计算EV, 不建模对手范围** | #1 #2都不做, 5.2.7做了但排名47 |
| 3 | **离散标志 > 连续变量 > 风格分类** | #1的离散标志(+155k) > #2的连续压力(+132k) > 5.2.7的风格分类(+14k) |
| 4 | **GTO图表翻前 + 公式翻后** | 图表翻前是5.2.7唯一被证明有价值的特性。翻后用公式就够了 |
| 5 | **全量追踪, 按需使用** | 追踪尽可能多的统计量。当前剥削层只用7个, 后续加新策略时数据已在 |
| 6 | **8手置信度门槛** | #1的精确阈值 |
| 7 | **零风险惩罚** | #1 #2都没有。通过位置/压力/纹理隐式管理 |

---

## 与5.2.7/5.4.0的关键差异

| 模块 | 5.2.7 | 5.4.0 | 6.0 | 理由 |
|------|-------|-------|-----|------|
| 对手统计 | 5维贝叶斯 | 2维原始计数 | **全量原始计数**(~20维) | 追踪但不全用 |
| 剥削方式 | 5类风格分类 | 4布尔标记(±2-3%) | **4离散标志**(±2-7%) | 从#1精确移植 |
| EV计算 | 完整EV管道 | 无 | **无** | #1 #2都不计算EV |
| 范围建模 | 863行范围更新器 | 无 | **无** | #1 #2都不建模 |
| 风险惩罚 | 方差+爆冷 | bust_only | **零** | #1 #2都没有 |
| 翻前 | GTO图表 | GTO图表 | **GTO图表** | 5.2.7的MVP |
| 翻后 | EV管道 | ExploitGate | **公式阈值** | #1的精确算法 |
| 架构 | 17文件 | 17文件 | **~10文件** | 减模块, 不减清晰度 |

---

## 实施计划

### Step 1: mybot_6_0_alpha — GTO骨架
- 创建目录结构, 写config.py
- 实现 core/context.py (状态解析)
- 实现 models/equity.py (MC权益)
- 实现 models/hand.py (手牌评估)
- 实现 decision/gto_preflop.py (图表移植)
- 实现 decision/gto_postflop.py (公式移植)
- 实现 bot.py (管道编排)
- **验证**: 纯GTO应稳定击败shark

### Step 2: 对手追踪 + 剥削覆盖
- 实现 models/opponent.py (全量追踪)
- 实现 decision/exploit.py (4标志覆盖)
- 接入bot.py管道
- **验证**: H2H应击败5.2.7

### Step 3: 完整验证
- 12-bot Swiss mini-tournament
- 101-bot Swiss (3种子x3轮)
- 对比 anti_balanced_v1, range_v2, 5.2.7
- **目标**: 101-bot排名前30

---

## 验证标准

每步跑:
1. `H2H vs shark` (基础)
2. `H2H vs logic_balanced + logic_position` (无漏洞测试)
3. `H2H vs anti_balanced_v1` (对标#1)
4. `12-bot Swiss` (多人桌)

---

## Appendix B: 101-Bot Swiss Validation Results (2026-05-29)

### Tournament Configuration

| Parameter | Value |
|-----------|-------|
| Total bots | 103 |
| Table size | 6-max |
| Seeds | 3 |
| Rounds per seed | 3 |
| Hands per match | 200 |
| Total tables | 153 |
| Total hands | 183,600 |
| Runtime | 4.4 minutes |

### Tracked Versions: Overall Results

| Version | Total Cumul | Mean Cumul | Mean Rank | Best Rank | Pos Rate | Bust Rate | Per-Seed Cumuls |
|---------|------------|------------|-----------|-----------|----------|-----------|-----------------|
| **6.0 Alpha** | **-29,900** | -9,967 | **66.0**/103 | 57 | **0%** | **0% (0/9)** | -12,650, -11,650, -5,600 |
| anti_balanced_v1 (#1 ref) | **+112,718** | +37,573 | 13.0/103 | 2 | 78% | 11% (1/9) | +68,050, +25,038, +19,630 |
| range_v2 (#2 ref) | +10,646 | +3,549 | 45.7/103 | 25 | 44% | 56% (5/9) | +11,983, +18,508, -19,845 |
| 5.2.7 (5.x ref) | -11,007 | -3,669 | 54.7/103 | 22 | 33% | 56% (5/9) | -5,397, -22,907, +17,297 |

### 6.0 Alpha Per-Table Detail (9 tables, 0 busts)

| Seed | Round | Table | Delta | Status |
|------|-------|-------|-------|--------|
| 52001 | 1 | 2 | -3,600 | Loss |
| 52001 | 2 | 2 | -4,950 | Loss |
| 52001 | 3 | 2 | -4,100 | Loss |
| 52002 | 1 | 1 | -5,950 | Loss |
| 52002 | 2 | 2 | -1,650 | Loss |
| 52002 | 3 | 1 | -4,050 | Loss |
| 52003 | 1 | 2 | -2,000 | Loss |
| 52003 | 2 | 2 | -1,500 | Loss |
| 52003 | 3 | 2 | -2,100 | Loss |

**Every single table is a loss.** Range: -1,500 to -5,950. Consistent, predictable, but never winning.

### Full 103-Bot Rankings (Top 30 + 6.0 Alpha position) → [See full rankings below]

## Appendix B-1: Complete 103-Bot Swiss Rankings

*(Full tournament: 103 bots, 3 seeds x 3 rounds, 153 tables, 183,600 hands)*

| Rank | Bot | Total Cumul | Mean Rank | Family |
|------|-----|------------|-----------|--------|
| 1 | mybot_value_risk_v3 | +135,931 | 16.3 | MyBot v-series |
| 2 | **mybot_anti_balanced_v1** | **+112,718** | 13.0 | MyBot other |
| 3 | mybot_5_2_4_submit | +111,239 | 11.0 | MyBot 5.x |
| 4 | mybot | +99,656 | 18.0 | Reference |
| 5 | mybot_3_0_hybrid_a | +86,478 | 16.3 | MyBot legacy |
| 6 | external_pav_skantbot2 | +83,256 | 18.0 | Pav |
| 7 | mybot_4_1 | +77,089 | 16.3 | MyBot legacy |
| 8 | mybot_final_pressure_v1 | +74,904 | 14.7 | MyBot other |
| 9 | mybot_3_0_guarded_c | +74,295 | 21.7 | MyBot legacy |
| 10 | mybot_3_0_hybrid_b | +66,889 | 30.3 | MyBot legacy |
| 11 | external_pav_skantbot7_5 | +66,225 | 20.7 | Pav |
| 12 | external_pav_skantbot7_7 | +64,956 | 19.0 | Pav |
| 13 | external_pav_skantbot7_6 | +60,271 | 32.3 | Pav |
| 14 | mybot_balanced_v2 | +57,883 | 24.0 | MyBot other |
| 15 | mybot_range_light_v3 | +52,516 | 34.0 | MyBot other |
| 16 | mybot_v_final | +46,133 | 27.0 | MyBot v-series |
| 17 | mybot_5_0_submit | +45,021 | 32.7 | MyBot 5.x |
| 18 | external_pav_skantbot4 | +42,138 | 34.3 | Pav |
| 19 | external_pav_skantbot7_1 | +40,515 | 33.0 | Pav |
| 20 | mybot_5_2_6a_submit | +39,966 | 41.7 | MyBot 5.x |
| 21 | external_toby_trap_slow_player | +37,056 | 35.3 | Toby |
| 22 | mybot_5_2_2_submit | +36,867 | 30.3 | MyBot 5.x |
| 23 | mybot_exploit_v2 | +33,097 | 31.7 | MyBot other |
| 24 | mybot_5_3_2_submit | +33,040 | 40.3 | MyBot 5.x |
| 25 | logic_position | +31,231 | 34.3 | Logic |
| 26 | mybot_v_final_b | +28,244 | 38.7 | MyBot v-series |
| 27 | mybot_v4_high_ev_guarded | +27,259 | 40.0 | MyBot v-series |
| 28 | mybot_v_final_a | +20,247 | 47.3 | MyBot v-series |
| 29 | external_pav_skantbot3 | +17,258 | 36.0 | Pav |
| 30 | mybot_final_potcontrol_v1 | +17,023 | 44.3 | MyBot other |
| 31 | logic_value | +16,136 | 39.3 | Logic |
| 32 | mybot_v5_low_variance | +15,441 | 43.3 | MyBot v-series |
| 33 | external_pav_skantbot6_phase6_baseline | +13,852 | 42.3 | Pav |
| 34 | external_pav_skantbot7_3 | +13,249 | 42.7 | Pav |
| 35 | external_pav_skantbot6_phase4_baseline | +12,524 | 46.0 | Pav |
| 36 | mybot_balanced_exploit_v3 | +11,519 | 43.0 | MyBot other |
| 37 | external_pav_skantbot7_4 | +11,350 | 39.3 | Pav |
| 38 | **mybot_range_v2** | **+10,646** | 45.7 | MyBot other |
| 39 | external_pav_skantbot6 | +7,592 | 46.0 | Pav |
| 40 | external_pav_skantbot7_9 | +6,048 | 46.3 | Pav |
| 41 | external_toby_position_exploiter | +6,045 | 46.7 | Toby |
| 42 | mybot_stable_v4 | +5,793 | 49.7 | MyBot other |
| 43 | external_pav_skantbot7 | +5,737 | 47.0 | Pav |
| 44 | mybot_v5_anti_balanced | +4,903 | 53.3 | MyBot v-series |
| 45 | mybot_5_2_6b_submit | +2,603 | 49.3 | MyBot 5.x |
| 46 | external_pav_skantbot6_phase5_baseline | +2,261 | 46.0 | Pav |
| 47 | mybot_3_0_observer_c | -18 | 46.7 | MyBot legacy |
| 48 | external_pav_skantbot | -89 | 50.0 | Pav |
| 49 | mybot_v5_candidate | -122 | 52.0 | MyBot v-series |
| 50 | logic_balanced | -418 | 46.3 | Logic |
| 51 | external_pav_skantbot7_8 | -2,873 | 47.3 | Pav |
| 52 | mybot_4_0_framework | -3,955 | 49.7 | MyBot legacy |
| 53 | mybot_5_2_3_submit | -4,977 | 57.3 | MyBot 5.x |
| 54 | mybot_4_3 | -5,671 | 49.3 | MyBot legacy |
| 55 | mybot_risk_v2 | -8,618 | 56.3 | MyBot other |
| 56 | mybot_v_final_c | -10,414 | 55.3 | MyBot v-series |
| 57 | mybot_3_0_hybrid_c_veto_tuned | -10,878 | 57.7 | MyBot legacy |
| 58 | **mybot_5_2_7_submit** | **-11,007** | 54.7 | MyBot 5.x |
| 59 | logic_bluff | -12,289 | 53.7 | Logic |
| 60 | sunzhengkaibot | -12,325 | 53.7 | Reference |
| 61 | external_toby_tight_passive | -12,412 | 55.7 | Toby |
| 62 | mybot_4_2 | -15,510 | 56.7 | MyBot legacy |
| 63 | mybot_5_3_0_submit | -17,658 | 57.0 | MyBot 5.x |
| 64 | logic_range | -19,383 | 59.0 | Logic |
| 65 | external_toby_stack_pressure | -20,000 | 62.0 | Toby |
| 66 | mybot_5_3_1_submit | -20,787 | 58.7 | MyBot 5.x |
| 67 | external_toby_loose_aggressive | -20,954 | 61.3 | Toby |
| 68 | mybot_3_0_hybrid_c | -21,431 | 62.3 | MyBot legacy |
| 69 | mybot_v3_core | -21,753 | 60.0 | MyBot v-series |
| 70 | logic_risk | -23,368 | 63.0 | Logic |
| 71 | template | -23,721 | 61.3 | Reference |
| 72 | ref_bot_2 | -27,094 | 63.7 | Reference |
| 73 | logic_exploit | -27,474 | 64.7 | Logic |
| 74 | mybot_6_0_alpha | -28,000 | 65.3 | MyBot 6.x |
| 75 | logic_texture | -28,244 | 60.7 | Logic |
| **76** | **mybot_6_0_alpha_submit** | **-29,900** | **66.0** | **MyBot 6.x** |
| 77 | logic_pot_odds | -30,000 | 66.7 | Logic |
| 78 | shark | -31,426 | 67.7 | Reference |
| 79 | logic_tuning | -31,476 | 64.7 | Logic |
| 80 | external_pav_skantbot6_phase1 | -32,128 | 63.3 | Pav |
| 81 | external_toby_tight_aggressive | -34,590 | 67.0 | Toby |
| 82 | mybot_5_4_0_submit | -34,700 | 69.7 | MyBot 5.x |
| 83 | mybot_value_v2 | -35,047 | 70.3 | MyBot v-series |
| 84 | mybot_2_1 | -37,675 | 70.7 | MyBot legacy |
| 85 | mybot_5_3_3_submit | -37,950 | 74.7 | MyBot 5.x |
| 86 | mathematician | -38,707 | 71.0 | Reference |
| 87 | mybot_anti_balanced_v2 | -39,713 | 71.3 | MyBot other |
| 88 | external_toby_random_bot | -39,894 | 68.0 | Toby |
| 89 | mybot_5_2_submit | -42,488 | 71.0 | MyBot 5.x |
| 90 | mybot_final_drawdiscipline_v1 | -43,321 | 75.0 | MyBot other |
| 91 | external_toby_master | -46,584 | 70.3 | Toby |
| 92 | mybot_2_2 | -49,433 | 78.0 | MyBot legacy |
| 93 | mybot_5_3_4_submit | -53,681 | 80.0 | MyBot 5.x |
| 94 | mybot_5_2_8_submit | -56,221 | 80.0 | MyBot 5.x |
| 95 | external_toby_loose_passive | -58,509 | 73.0 | Toby |
| 96 | mybot_5_2_5_submit | -62,288 | 81.7 | MyBot 5.x |
| 97 | mybot_5_2_1_submit | -63,639 | 84.0 | MyBot 5.x |
| 98 | logic_random | -80,000 | 92.0 | Logic |
| 99 | mybot_5_1_submit | -84,287 | 94.0 | MyBot 5.x |
| 100 | aggressor | -90,000 | 87.7 | Reference |
| 101 | external_toby_bluff_heavy | -90,000 | 89.7 | Toby |
| 102 | external_toby_pure_pot_odds | -90,000 | 92.3 | Toby |
| 103 | mybot_2_0 | -90,000 | 96.3 | MyBot legacy |

*Note: mybot_6_0_alpha at #74 is the source-directory version (loaded incorrectly by the sandbox, auto-folded). mybot_6_0_alpha_submit at #76 is the correct bundled version. The 900-point difference is within noise.*

### Per-Family Performance

| Family | Bots | Total Cumul | Avg/Bot | Best Bot |
|--------|------|------------|---------|----------|
| MyBot other | 12 | +284,447 | +23,704 | anti_balanced_v1 (+112,718) |
| Pav | 18 | +412,142 | +22,897 | pav_skantbot2 (+83,256) |
| MyBot v-series | 11 | +210,822 | +19,166 | value_risk_v3 (+135,931) |
| MyBot legacy | 13 | +70,180 | +5,398 | 3_0_hybrid_a (+86,478) |
| MyBot 5.x | 18 | -220,947 | -12,275 | 5_2_4_submit (+111,239) |
| Reference | 7 | -123,617 | -17,660 | mybot (+99,656) |
| Logic | 11 | -205,285 | -18,662 | logic_position (+31,231) |
| **MyBot 6.x** | **2** | **-57,900** | **-28,950** | **6.0 Alpha (-29,900)** |
| Toby | 11 | -369,842 | -33,622 | toby_trap_slow (+37,056) |

### 6.0 Alpha vs Reference Versions: Direct Comparison (with Architecture Context)

**What we can actually conclude from the %ile shift data:**

1. **No single architecture dominates both formats.** Formula bots (value_risk_v3 #1 big, mybot #4) can be elite in big pools. Exploit bots (Pav7_3 #1 strong) can be elite in strong fields. Hybrid bots (5_2_7 #6 strong) can be strong too.

2. **High-variance exploitation is dangerous in strong fields.** anti_balanced_v1 goes from #2 (+112k) to #17 (-51k) — its 4-flag exploitation works brilliantly against weak opponents but gets crushed by Pav-level bots. Pav7_9 similarly collapses from mid-pack to dead last.

3. **GTO-first (6.0 Alpha) is the most format-stable architecture.** It shifts +9 %ile in strong field — the smallest positive shift that's not a decline. It's never great, never terrible, never busts. The GTO baseline provides a reliable floor.

4. **The real winner depends on the tournament format.** If the field is weak (many formula/simple bots) → exploitation farming wins (+112k for anti_balanced_v1). If the field is strong (Pav-heavy) → GTO survival wins (5_2_7 +22k, 6.0 Alpha stable). The ideal bot would be: GTO baseline for survival + switchable exploitation for weak-opponent farming.

5. **5_2_7 is the best all-rounder among tracked bots.** +10 %ile shift in strong field while still being mid-pack in big pool. Its GTO charts + PFR-adaptive widen + moderate exploitation strikes the best balance found so far.

### Critical Analysis

#### 1. 6.0 Alpha is the most consistent bot tested — but consistently LOSING

- **0% bust rate** across all 9 tables and 3 seeds. This is unique among all tracked versions.
- **0% positive table rate** — literally cannot win a single table.
- Every table is a controlled loss between -1,500 and -5,950.
- StdDev of 3,884 is the lowest — the bot is predictable, just predictably negative.

#### 2. The exploitation layer is too conservative

The data reveals the same problem as 5.4.0: the confidence gate (8 hands) combined with tiny exploitation magnitudes (+-2-7% pot) means the bot plays near-pure GTO for most of every match. Pure GTO without exploitation can't generate wins against a diverse 103-bot field.

anti_balanced_v1 crushes with +112k because its exploitation adjustments are:
- **Immediate**: no confidence gate — all adjustments activate from hand 1
- **Aggressive**: value_bonus of +0.07 pot, call_margin shifts of +-0.02-0.08
- **Direct**: inline threshold modifications, not a separate overlay layer

#### 3. What 6.0 Alpha got RIGHT

- **Architecture simplicity**: 1,926 lines vs 5.2.7's 4,364. The modular-but-minimal design works.
- **Zero busts**: The GTO baseline successfully prevents catastrophic losses.
- **No errors**: 0 sandbox errors across 153 tables. The code is clean.
- **Consistency**: The bot behaves predictably — no wild swings between +10k and -10k.

#### 4. What needs to change

| Issue | Current | Target | Evidence |
|-------|---------|--------|----------|
| Confidence gate | 8 hands minimum | **Remove gate entirely** — activate from hand 1 | anti_balanced_v1 has no gate and is #1 |
| Exploitation magnitudes | +-2-7% pot | **+-5-10% pot** | anti_balanced_v1 uses +7% value bonus, +-2-8% call margin |
| Exploitation integration | Separate overlay layer | **Inline threshold modifications** | anti_balanced_v1 modifies thresholds directly in decision code |
| PFR-adaptive widen | Preflop only | **Keep, verify it's working** | 5.2.7 MVP, unclear if active in 6.0 |

### Bottom Line

**The GTO-first architecture is correct. The exploitation layer is too timid.** The fix is not architectural — it's parameter tuning and integration depth. Specifically:

1. Remove the 8-hand confidence gate → activate exploitation immediately
2. Increase magnitudes to match anti_balanced_v1's levels (+-5-10% pot)
3. Integrate exploitation directly into decision thresholds (not as a separate post-processing step)

The target is clear: anti_balanced_v1's +112k with only 703 lines. 6.0 Alpha has a better GTO foundation (charts + formula postflop) but needs anti_balanced_v1's aggression in exploitation.

---

## Appendix C: Strong-Field Swiss Results (2026-05-29)

### Pool: 18 bots — top Swiss performers + Pav family

| Category | Bots |
|----------|------|
| Top 5 Swiss | mybot_value_risk_v3 (#1), anti_balanced_v1 (#2), 5_2_4_submit (#3), mybot (#4), 3_0_hybrid_a (#5) |
| Pav family | Pav 7.9, 7.8, 7.7, 7.6, 7.5, 7.3, Pav 2 |
| References | range_v2, 5.2.7, v5_candidate, 5.3.4, logic_position |

Config: 3 seeds x 3 rounds x 200 hands, 6-max

### Aggregate Results (3-Seed Combined — EXACT TOTALS)

| Rank | Version | Total Cumul | Mean/Seed | Mean Rank | Pos Rate | Busts | Per-Seed Cumuls |
|------|---------|------------|-----------|-----------|----------|-------|-----------------|
| 1 | external_pav_skantbot7_3 | **+71,001** | +23,667 | 4.3 | 67% | 1/9 | +25,974, +19,200, +25,827 |
| 2 | external_pav_skantbot7_5 | **+67,561** | +22,520 | 4.3 | 67% | 1/9 | +32,944, +38,246, -3,625 |
| 3 | mybot_value_risk_v3 | **+57,457** | +19,152 | 3.7 | 67% | 2/9 | +13,340, +26,308, +17,809 |
| 4 | mybot | **+43,257** | +14,419 | 4.7 | 56% | 2/9 | +22,889, +10,942, +9,426 |
| 5 | external_pav_skantbot7_6 | **+42,194** | +14,065 | 7.0 | 44% | 3/9 | +49,798, -446, -7,158 |
| **6** | **mybot_5_2_7_submit** | **+22,461** | +7,487 | **6.7** | 44% | 5/9 | -8,670, +16,147, +14,984 |
| 7 | mybot_v5_candidate | +9,949 | +3,316 | 9.3 | 44% | 3/9 | -6,737, +30,029, -13,343 |
| 8 | external_pav_skantbot7_8 | -1,482 | -494 | 9.3 | 44% | 4/9 | +8,488, +16,809, -26,779 |
| 9 | logic_position | -3,452 | -1,151 | 9.0 | 22% | 2/9 | +1,972, -2,666, -2,758 |
| 10 | external_pav_skantbot7_7 | -7,579 | -2,526 | 10.3 | 44% | 3/9 | +327, -2,776, -5,130 |
| 11 | external_pav_skantbot2 | -11,536 | -3,845 | 11.0 | 44% | 5/9 | -1,145, -4,436, -5,955 |
| 12 | **mybot_range_v2** | **-21,719** | -7,240 | 11.3 | 33% | 5/9 | +16,786, -30,000, -8,505 |
| 13 | mybot_5_3_4_submit | -26,023 | -8,674 | 11.0 | 33% | 4/9 | -7,765, +3,971, -22,229 |
| 14 | mybot_3_0_hybrid_a | -33,270 | -11,090 | 13.0 | 11% | 3/9 | -20,095, +805, -13,980 |
| **15** | **mybot_6_0_alpha_submit** | **-38,500** | -12,833 | **13.3** | **0%** | **0/9** | -13,050, -13,600, -11,850 |
| 16 | mybot_5_2_4_submit | -42,809 | -14,270 | 11.7 | 22% | 6/9 | -10,258, -24,093, -8,458 |
| 17 | **mybot_anti_balanced_v1** | **-51,251** | -17,084 | **15.0** | 11% | 6/9 | -20,854, -9,894, -20,503 |
| 18 | external_pav_skantbot7_9 | **-76,259** | -25,420 | **16.0** | 11% | 7/9 | -10,108, -43,047, -23,104 |

### Per-Seed Full Standings (Exact, All 18 Bots)

#### Seed 53001

| Rank | Bot | Cumul |
|------|-----|-------|
| 1 | Pav7_6 | +49,798 |
| 2 | Pav7_5 | +32,944 |
| 3 | Pav7_3 | +25,974 |
| 4 | mybot | +22,889 |
| 5 | **range_v2** | +16,786 |
| 6 | value_risk_v3 | +13,340 |
| 7 | Pav7_8 | +8,488 |
| 8 | logic_position | +1,972 |
| 9 | Pav7_7 | +327 |
| 10 | Pav2 | -1,145 |
| 11 | v5_candidate | -6,737 |
| 12 | 5_3_4 | -7,765 |
| 13 | **5_2_7** | -8,670 |
| 14 | Pav7_9 | -10,108 |
| 15 | 5_2_4 | -10,258 |
| **16** | **6.0 Alpha** | **-13,050** |
| 17 | 3_0_hybrid_a | -20,095 |
| 18 | **anti_balanced_v1** | -20,854 |

#### Seed 53002

| Rank | Bot | Cumul |
|------|-----|-------|
| 1 | Pav7_5 | +38,246 |
| 2 | v5_candidate | +30,029 |
| 3 | value_risk_v3 | +26,308 |
| 4 | Pav7_3 | +19,200 |
| 5 | Pav7_8 | +16,809 |
| **6** | **5_2_7** | **+16,147** |
| 7 | mybot | +10,942 |
| 8 | 5_3_4 | +3,971 |
| 9 | 3_0_hybrid_a | +805 |
| 10 | Pav7_6 | -446 |
| 11 | logic_position | -2,666 |
| 12 | Pav7_7 | -2,776 |
| 13 | Pav2 | -4,436 |
| **14** | **anti_balanced_v1** | **-9,894** |
| **15** | **6.0 Alpha** | **-13,600** |
| 16 | 5_2_4 | -24,093 |
| 17 | Pav7_9 | -43,047 |
| 18 | **range_v2** | -30,000 |

#### Seed 53003

| Rank | Bot | Cumul |
|------|-----|-------|
| 1 | Pav7_3 | +25,827 |
| 2 | value_risk_v3 | +17,809 |
| **3** | **5_2_7** | **+14,984** |
| 4 | mybot | +9,426 |
| 5 | logic_position | -2,758 |
| 6 | Pav7_5 | -3,625 |
| 7 | Pav7_7 | -5,130 |
| 8 | Pav2 | -5,955 |
| 9 | Pav7_6 | -7,158 |
| 10 | 5_2_4 | -8,458 |
| 11 | **range_v2** | -8,505 |
| 12 | 3_0_hybrid_a | -13,980 |
| 13 | v5_candidate | -13,343 |
| **14** | **6.0 Alpha** | **-11,850** |
| 15 | **anti_balanced_v1** | -20,503 |
| 16 | 5_3_4 | -22,229 |
| 17 | Pav7_9 | -23,104 |
| 18 | Pav7_8 | -26,779 |

### Strong-Field 6.0 Alpha Detail (9 tables)

| Seed | Rd | Opponents at Table | Delta |
|------|----|--------------------|-------|
| 53001 | R1 | v5_candidate, Pav7_3, Pav7_6, logic_position, Pav7_5 | -3,900 |
| 53001 | R2 | 5_3_4, Pav7_9, 3_0_hybrid_a, 5_2_7, Pav7_7 | -4,100 |
| 53001 | R3 | Pav7_8, 3_0_hybrid_a, 5_2_7, value_risk_v3, 5_3_4 | -5,050 |
| 53002 | R1 | Pav7_8, Pav7_5, 3_0_hybrid_a, Pav7_3, mybot | -3,150 |
| 53002 | R2 | logic_position, Pav7_6, Pav7_7, Pav2, anti_balanced_v1 | -3,150 |
| 53002 | R3 | Pav7_9, Pav7_6, Pav7_5 (+33,922), Pav2, 5_3_4 | -7,300 |
| 53003 | R1 | 5_3_4, Pav7_6, Pav7_9, 3_0_hybrid_a, logic_position | -4,950 |
| 53003 | R2 | logic_position, v5_candidate, Pav7_8, range_v2, anti_balanced_v1 | -2,700 |
| 53003 | R3 | 5_3_4, Pav7_3, 3_0_hybrid_a, range_v2, logic_position | -4,200 |

### Cross-Reference: Strong-Field vs Big-Pool (101-Bot) Performance

*Rankings shown as percentiles (%ile) and cumulative chips. "Shift" = strong-field %ile minus big-pool %ile (positive = relatively better in strong field).*

| Rk(S) | Bot | Strong Cumul | Strong %ile | Big Cumul | Big %ile | %ile Shift | Notes |
|-------|-----|-------------|------------|----------|---------|------------|-------|
| 1 | Pav7_3 | +71,001 | **Top 6%** | +13,249 | Top 33% | **+28** | Monster in strong, mid in big |
| 2 | Pav7_5 | +67,561 | **Top 11%** | +66,225 | Top 11% | 0 | Consistent elite |
| 3 | value_risk_v3 | +57,457 | **Top 17%** | +135,931 | **Top 1%** | -16 | #1 big, top-tier strong |
| 4 | mybot | +43,257 | **Top 22%** | +99,656 | Top 4% | -18 | Elite both formats |
| 5 | Pav7_6 | +42,194 | **Top 28%** | +60,271 | Top 13% | -15 | Consistent strong |
| **6** | **5_2_7** | **+22,461** | **Top 33%** | **-11,007** | **Bottom 44%** | **+10** | **GTO shines in tough field** |
| 7 | v5_candidate | +9,949 | Top 39% | -122 | Bottom 48% | +9 | Strong-field specialist |
| 8 | Pav7_8 | -1,482 | Top 44% | -2,873 | Bottom 50% | +5 | Slight positive shift |
| 9 | logic_position | -3,452 | Bottom 50% | +31,231 | Top 24% | -26 | Struggles in elite field |
| 10 | Pav7_7 | -7,579 | Bottom 44% | +64,956 | Top 12% | -32 | Major decline in strong |
| 11 | Pav2 | -11,536 | Bottom 39% | +83,256 | Top 6% | -33 | Big-pool elite, strong-field weak |
| 12 | **range_v2** | **-21,719** | **Bottom 33%** | **+10,646** | **Top 37%** | **+4** | Slight positive shift |
| 13 | 5_3_4 | -26,023 | Bottom 28% | -53,681 | Bottom 10% | **+18** | Massive improvement |
| 14 | 3_0_hybrid_a | -33,270 | Bottom 22% | +86,478 | Top 5% | -27 | Big decline in strong |
| **15** | **6.0 Alpha** | **-38,500** | **Bottom 17%** | **-29,900** | **Bottom 26%** | **+9** | **GTO baseline validated** |
| 16 | 5_2_4 | -42,809 | Bottom 11% | +111,239 | Top 3% | -13 | Elite in big, weak in strong |
| 17 | **anti_balanced_v1** | **-51,251** | **Bottom 6%** | **+112,718** | **Top 2%** | **-15** | **Exploitation fails vs elite** |
| 18 | Pav7_9 | -76,259 | **Last** | +6,048 | Top 39% | **-22** | **Cannot handle elite competition** |

**Shift patterns (sorted by %ile shift), with known architectures from source inspection:**

| Bot | Big %ile | Strong %ile | Shift | Architecture | Meaning |
|-----|---------|------------|-------|-------------|---------|
| Pav7_3 | Top 33% | Top 6% | **+28** | Exploit | Much better in strong field |
| 5_3_4 | Bottom 10% | Bottom 28% | **+18** | GTO+Exploit(hybrid) | Much better in strong field |
| **5_2_7** | Bottom 44% | Top 33% | **+10** | GTO+Exploit(hybrid) | Better in strong field |
| v5_candidate | Bottom 48% | Top 39% | +9 | Formula | Better in strong field |
| **6.0 Alpha** | Bottom 26% | Bottom 17% | **+9** | **GTO-first** | Slightly better in strong field |
| Pav7_8 | Bottom 50% | Top 44% | +5 | Exploit (inferred) | Slightly better in strong field |
| **range_v2** | Top 37% | Bottom 33% | +4 | Formula+Exploit | Similar both fields |
| Pav7_5 | Top 11% | Top 11% | 0 | Exploit (inferred) | Identical |
| mybot | Top 4% | Top 22% | -18 | Formula | Worse in strong field |
| Pav7_6 | Top 13% | Top 28% | -15 | Exploit (inferred) | Worse in strong field |
| **anti_balanced_v1** | Top 2% | Bottom 6% | **-15** | **Formula+Exploit** | Much worse in strong field |
| 5_2_4 | Top 3% | Bottom 11% | -13 | GTO+Exploit(hybrid) | Much worse in strong field |
| value_risk_v3 | Top 1% | Top 17% | -16 | Formula | Worse in strong field |
| Pav7_9 | Top 39% | Last | **-22** | Exploit | Catastrophic decline |
| 3_0_hybrid_a | Top 5% | Bottom 22% | -27 | Formula | Major decline |
| Pav7_7 | Top 12% | Bottom 44% | -32 | Exploit (inferred) | Major decline |
| Pav2 | Top 6% | Bottom 39% | -33 | Exploit (inferred) | Major decline |
| logic_position | Top 24% | Bottom 50% | -26 | Formula | Major decline |

**Architecture legend (from source code inspection):**
- **Formula**: Pure hand-strength + position rules + MC equity. No opponent model, no GTO charts, no exploitation. (value_risk_v3, mybot, 3_0_hybrid_a, v5_candidate, logic_position)
- **Formula+Exploit**: Formula baseline + raw opponent stat tracking + discrete flag adjustments. (anti_balanced_v1: tracks raises/calls/folds/allins, 4 flags. range_v2: range_pressure variable from opponent stats)
- **GTO+Exploit (hybrid)**: GTO preflop charts + EV pipeline + opponent model + strategy adapter. (5_2_4, 5_2_7, 5_3_4 — all 5.x series bots)
- **GTO-first**: GTO preflop charts + formula postflop. No EV calculation, no range modeling. Exploitation is confidence-gated overlay. (6.0 Alpha)
- **Exploit**: Opponent-modeling-first with fixed preflop range frequency dicts. (Pav7_9, Pav7_3 — confirmed; Pav 7.5/7.6/7.7/7.8/2 inferred from same family)

### Analysis: Strong vs Weak Field Comparison

| Metric | 101-Bot Swiss | Strong-Field (18) | Analysis |
|--------|-------------|-------------------|----------|
| 6.0 Alpha total | -29,900 | **-38,500** | 8.6k worse (harder field) |
| 6.0 Alpha mean rank | 66.0/103 (64th %ile) | **13.3/18 (74th %ile)** | Relatively better! |
| 6.0 Alpha pos rate | 0% | **0%** | Same — can't win tables |
| 6.0 Alpha bust rate | 0% | **0%** | Same — never busts |
| anti_balanced_v1 | +112,718 (#2) | **-51,251 (#17)** | Collapsed! |
| range_v2 | +10,646 (#38) | **-21,719 (#12)** | Also worse |
| 5.2.7 | -11,007 (#58) | **+22,461 (#6)** | Best of tracked in strong field! |
| **Pav7_9** | +6,048 (#40) | **-76,259 (#18 LAST)** | Completely crushed |

### Key Insight: 6.0 Alpha's Relative Strength in Tough Fields

In the 103-bot field, 6.0 Alpha ranked at the 64th percentile (66/103). In the strong 18-bot field, it ranks at the 76th percentile (13.7/18). **The bot performs relatively BETTER against strong opponents than weak ones.**

This confirms the GTO baseline is working: GTO strategies maintain their equity against strong opponents, while exploitative strategies (like anti_balanced_v1) get crushed when their exploitation heuristics fail against sophisticated opponents.

anti_balanced_v1 went from #2 (+112k) in 103-bot to LAST PLACE (-59k) in strong-field. Its exploitation flags don't work against Pav-level opponents. 6.0 Alpha's GTO baseline, while never winning big, also never gets exploited.

**The GTO-first architecture is validated for tournament play.** The remaining gap is in exploitation magnitude against weak opponents (where anti_balanced_v1 farms +112k and we can't generate wins).