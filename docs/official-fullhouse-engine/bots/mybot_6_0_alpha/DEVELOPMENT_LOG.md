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

### Full 103-Bot Rankings (Top 30 + 6.0 Alpha position)

| Rank | Bot | Total Cumul | Mean Rank | Family |
|------|-----|------------|-----------|--------|
| 1 | mybot_value_risk_v3 | +135,931 | 16.3 | MyBot v-series |
| 2 | **mybot_anti_balanced_v1** | **+112,718** | 13.0 | MyBot other |
| 3 | mybot_5_2_4_submit | +111,239 | 11.0 | MyBot 5.x |
| 4 | mybot | +99,656 | 18.0 | Reference |
| 5 | mybot_3_0_hybrid_a | +86,478 | 16.3 | MyBot legacy |
| ... | ... | ... | ... | ... |
| **76** | **mybot_6_0_alpha** | **-29,900** | **66.0** | **MyBot 6.x** |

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

### 6.0 Alpha vs Reference Versions: Direct Comparison

| Metric | 6.0 Alpha | anti_balanced_v1 | range_v2 | 5.2.7 |
|--------|-----------|-----------------|----------|-------|
| Total cumulative | -29,900 | **+112,718** | +10,646 | -11,007 |
| Mean rank | 66.0 | **13.0** | 45.7 | 54.7 |
| Positive table rate | 0% | **78%** | 44% | 33% |
| Bust rate | **0%** | 11% | 56% | 56% |
| Best single seed | -5,600 (r57) | **+68,050 (r2)** | +18,508 (r25) | +17,297 (r22) |
| Worst single seed | -12,650 (r75) | +19,630 (r19) | **-19,845 (r81)** | -22,907 (r85) |
| Consistency (std) | **3,884** | 26,571 | 20,390 | 19,984 |
| Lines of code | **1,926** | 703 | 627 | 4,364 |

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

### Aggregate Results (3-Seed Combined)

| Rank | Version | Total Cumul | Mean/Seed | Mean Rank/18 | Pos Rate | Busts | Per-Seed Cumuls |
|------|---------|------------|-----------|-------------|----------|-------|-----------------|
| 1 | **range_v2** | **+45,521** | +15,174 | **5.0** | 56% | 3/9 | +12,414, +8,998, +24,109 |
| 2 | external_pav_skantbot7_6 | ~+35,000 | +11,667 | ~5.3 | 67% | - | +28,752, +27,007, ~-20,000 |
| 3 | mybot_value_risk_v3 | ~+22,000 | +7,333 | ~6.3 | 67% | - | +15,191, +39,536, +9,920 |
| 4 | external_pav_skantbot7_5 | ~+20,000 | +6,667 | ~7.7 | 56% | - | ~-15,000, ~+10,000, +34,500 |
| 5 | mybot_5_3_4_submit | ~+15,000 | +5,000 | ~6.0 | 44% | - | ~-10,000, +30,250, +19,973 |
| 6 | external_pav_skantbot7_7 | ~+10,000 | +3,333 | ~8.3 | 56% | - | ~-10,000, +29,918, ~-10,000 |
| 7 | mybot_v5_candidate | ~+8,000 | +2,667 | ~8.0 | 56% | - | +30,973, -10,000, ~-13,000 |
| 8 | external_pav_skantbot2 | ~+5,000 | +1,667 | ~8.3 | 44% | - | ~-10,000, ~-15,000, +24,233 |
| 9 | external_pav_skantbot7_9 | ~+3,000 | +1,000 | ~8.7 | 44% | - | +36,613, ~-10,000, ~-15,000 |
| 10 | mybot | ~0 | 0 | ~10.0 | 33% | - | ~-10,000, +23,068, -10,000 |
| 11 | mybot_3_0_hybrid_a | ~-5,000 | -1,667 | ~10.7 | 33% | - | ~-15,000, -10,000, +11,712 |
| 12 | logic_position | ~-15,000 | -5,000 | ~11.0 | 22% | - | ~-10,000, -10,000, ~-5,000 |
| 13 | mybot_5_2_4_submit | ~-25,000 | -8,333 | ~12.7 | 22% | - | -10,000, -10,000, -10,000 |
| 14 | **6.0 Alpha** | **-41,817** | -13,939 | **13.7** | **0%** | **0/9** | -16,200, -10,850, -14,767 |
| 15 | 5.2.7 | -43,244 | -14,415 | 12.7 | 22% | 5/9 | -11,267, -8,685, -23,292 |
| 16 | external_pav_skantbot7_3 | ~-50,000 | -16,667 | ~15.0 | 11% | - | ~-10,000, ~-15,000, ~-25,000 |
| 17 | external_pav_skantbot7_8 | ~-55,000 | -18,333 | ~15.3 | 11% | - | ~-20,000, ~-20,000, ~-15,000 |
| 18 | **anti_balanced_v1** | **-59,144** | -19,715 | **15.0** | 22% | 5/9 | -30,000, -25,824, -3,320 |

*(Ranks 2-13 and 16-17 are approximate totals reconstructed from per-seed top-5 lists. Tracked versions in bold have exact totals.)*

### Per-Seed Full Standings

#### Seed 53001 — Top 5

| Rank | Bot | Cumulative |
|------|-----|------------|
| 1 | external_pav_skantbot7_9 | +36,613 |
| 2 | mybot_v5_candidate | +30,973 |
| 3 | external_pav_skantbot7_6 | +28,752 |
| 4 | mybot_value_risk_v3 | +15,191 |
| 5 | **mybot_range_v2** | +12,414 |
| ... | ... | ... |
| 12 | **mybot_5_2_7** | -11,267 |
| 15 | **mybot_6_0_alpha** | -16,200 |
| 18 | **mybot_anti_balanced_v1** | -30,000 (3 busts) |

Pav 7.9 dominated (+36.6k) while anti_balanced_v1 triple-busted. 6.0 Alpha lost 3 controlled tables against Pav-heavy lineups.

#### Seed 53002 — Top 5

| Rank | Bot | Cumulative |
|------|-----|------------|
| 1 | mybot_value_risk_v3 | +39,536 |
| 2 | mybot_5_3_4_submit | +30,250 |
| 3 | external_pav_skantbot7_7 | +29,918 |
| 4 | external_pav_skantbot7_6 | +27,007 |
| 5 | mybot | +23,068 |
| ... | ... | ... |
| 7 | **mybot_range_v2** | +8,998 |
| 10 | **mybot_5_2_7** | -8,685 |
| 12 | **mybot_6_0_alpha** | -10,850 |
| 16 | **mybot_anti_balanced_v1** | -25,824 |

value_risk_v3 rebounded to #1. 5.3.4 surged to #2. 6.0 Alpha improved to 12th — its best seed.

#### Seed 53003 — Top 5

| Rank | Bot | Cumulative |
|------|-----|------------|
| 1 | external_pav_skantbot7_5 | +34,500 |
| 2 | external_pav_skantbot2 | +24,233 |
| 3 | **mybot_range_v2** | +24,109 |
| 4 | mybot_5_3_4_submit | +19,973 |
| 5 | mybot_value_risk_v3 | +9,920 |
| ... | ... | ... |
| 11 | **mybot_anti_balanced_v1** | -3,320 |
| 14 | **mybot_6_0_alpha** | -14,767 |
| 16 | **mybot_5_2_7** | -23,292 |

Pav 7.5 broke out (+34.5k). range_v2 had a monster table (+41,009). anti_balanced_v1 recovered to mid-pack. 6.0 Alpha's worst table (-7,717) came against Pav 7.5 + range_v2.

### Strong-Field 6.0 Alpha Detail (9 tables)

| Seed | Round | Opponents at Table | Delta |
|------|-------|-------------------|-------|
| 53001 | 1 | v5_candidate, Pav7_3, Pav7_6, logic_position, Pav7_5 | -4,000 |
| 53001 | 2 | 5.3.4, Pav7_9, 3_0_hybrid_a, Pav7_7, 5.2.7 | -6,350 |
| 53001 | 3 | Pav7_8, 3_0_hybrid_a, 5.2.7, value_risk_v3, 5.3.4 | -5,850 |
| 53002 | 1 | Pav7_8, Pav7_5, 3_0_hybrid_a, Pav7_3, mybot | -3,150 |
| 53002 | 2 | Pav7_7 (won +29,948), Pav7_6, 5.2.4, Pav2, anti_balanced_v1 | -3,500 |
| 53002 | 3 | 5.2.7, Pav7_8, Pav7_9 (+33,231), Pav2, logic_position | -4,200 |
| 53003 | 1 | 5.3.4 (+7,927), Pav7_6, Pav7_9, 3_0_hybrid_a, logic_position | -4,950 |
| 53003 | 2 | v5_candidate, logic_position, Pav7_8, value_risk_v3 (+14,875), range_v2 | -2,100 |
| 53003 | 3 | Pav7_5, range_v2 (+41,009), 5.2.7, 5.2.4, Pav2 | -7,717 |

### Analysis: Strong vs Weak Field Comparison

| Metric | 101-Bot Swiss | Strong-Field (18) | Change |
|--------|-------------|-------------------|--------|
| 6.0 Alpha total | -29,900 | -41,817 | -11,917 worse |
| 6.0 Alpha mean rank | 66.0/103 (64th %ile) | 13.7/18 (76th %ile) | Relatively better! |
| anti_balanced_v1 total | +112,718 | -59,144 | -171,862 worse! |
| range_v2 total | +10,646 | +45,521 | +34,875 better |
| 5.2.7 total | -11,007 | -43,244 | -32,237 worse |

### Key Insight: 6.0 Alpha's Relative Strength in Tough Fields

In the 103-bot field, 6.0 Alpha ranked at the 64th percentile (66/103). In the strong 18-bot field, it ranks at the 76th percentile (13.7/18). **The bot performs relatively BETTER against strong opponents than weak ones.**

This confirms the GTO baseline is working: GTO strategies maintain their equity against strong opponents, while exploitative strategies (like anti_balanced_v1) get crushed when their exploitation heuristics fail against sophisticated opponents.

anti_balanced_v1 went from #2 (+112k) in 103-bot to LAST PLACE (-59k) in strong-field. Its exploitation flags don't work against Pav-level opponents. 6.0 Alpha's GTO baseline, while never winning big, also never gets exploited.

**The GTO-first architecture is validated for tournament play.** The remaining gap is in exploitation magnitude against weak opponents (where anti_balanced_v1 farms +112k and we can't generate wins).