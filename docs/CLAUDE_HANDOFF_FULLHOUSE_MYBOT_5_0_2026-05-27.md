# Fullhouse Poker Bot / MyBot 5.0 - Claude Continuation Handoff

> Prepared on: 2026-05-27 (Europe/London)  
> Workspace: `REPO_ROOT`  
> Purpose: continue the official-engine poker bot refactor and code review in Claude without losing the recoverable project context.

## 0. Scope and Integrity Note

This document contains the complete recoverable engineering context available in the current thread:

- visible user requests and user-authored design statements;
- repository and Git state observed on 2026-05-27;
- architecture and design direction already written into repository documents;
- validated code-review findings, repairs already present in the working tree, and verification output;
- an executable continuation plan.

It is not a byte-for-byte export of private system/developer instructions, tool internals, or hidden chain-of-thought. Earlier assistant wording that is no longer retained verbatim after conversation compaction cannot be represented as an exact transcript; its engineering outcomes are reconstructed from visible context, committed history, repository artifacts, and rerun verification.

## 1. User's Actual Objective

The user is building a Texas Hold'em bot for the official Fullhouse engine and wants to continue the work in Claude.

The trajectory of the work is:

1. Understand how the official engine selects and runs bots.
2. Compare the user's bot with the official engine and Pav bot variants.
3. Learn useful architectural ideas from Pav, without copying unreliable assumptions.
4. Abandon continued patching of the Stage 4 / 4.x design as the primary route.
5. Build `mybot_5_0` around a new, explainable decision pipeline.
6. Ensure suit-aware hand/range/equity logic, reliable opponent history use, situation-aware risk control, legal output, submission bundling, tests, and eventually evaluation against opponents.

The final design objective is:

```text
以对手范围为认知核心，以风险调整后的预期收益为动作选择核心，
通过态势感知和可验证的历史信息控制高风险投入。
```

Equivalent technical pipeline:

```text
Opponent Range -> Equity -> Action EV -> RiskAdjustedEV -> Final Action
```

## 2. Visible User Conversation History (Verbatim Recoverable Requests)

The following messages are retained in the current conversation context, in order:

1. `这个引擎怎么用啊 官方引擎`
2. `我怎么改要哪个bot来打`
3. `帮我访问一下官方引擎的GitHub看看有没有更新`
4. `帮我下载一份然后逐个对比吧 吧更新了的东西都换成最新的 然后push`
5. `你弄完了吗`
6. `bot有更新吗`
7. `解读一下官方bot的逻辑`
8. `pav的逻辑呢`
9. `你再去访问一下pav的库看看有没有什么新的改变有的话加到我的库里面`
10. `帮我写一下pav的详细逻辑吧`
11. `所以他的程序架构是什么 你讲一下`
12. `你在分析一下我的结构 我感觉我应该学习他的结构设计`
13. `给我生成一个新的框架吧`
14. `帮我画一下结构图 再用文字表述一下`
15. `提交以下`
16. `这个结构和pav的对比一下`
17. `下一步应该做什么`
18. User supplied the architecture question and diagram reproduced in Section 3.1.
19. `他和pav的框架差了什么我可以实现对手历史画像吗`
20. User supplied the strategy taxonomy reproduced in Section 3.2, ending with: `以这个框架还有pav的框架 分析我的框架该如何搭建`
21. `分析一下最新的4.1这个框架 有什么改善还和pav有什么差距`
22. `帮我继续吧三个的结构图画出来吧`
23. `分析4.2的结构`
24. `分析4.3然后看看路线对比`
25. User supplied the expected play-decision logic reproduced in Section 3.3.
26. `停我想继续重构bot的结构了 所以我们不看stage4的东西按照刚才分析的结构重构我要 我的问题目前是风险判断那个环节我们是不是依然要引入对手数据还有我们的历史数据包括场上的态势信息`
27. `好的结合这个回答还有上个回答 给出最全面的框架还有开发逻辑`
28. User selected the risk-layer text reproduced in Section 3.4 and requested: `态势感知这里也加上 把这些开发信息总结一个开发文档`
29. `生成完了你看眼`
30. `是不是牌力计算包括整局打的时候没考虑花色啊`
31. `读一下我的改动`
32. `为什么bot里面没啥东西函数都写在外面那怎么调用啊`
33. `读一下`
34. `读库`
35. `读库`
36. `读库`
37. `读库`
38. `读库`
39. `读库`
40. `读库`
41. `读库`
42. `读库`
43. `dk`
44. `读库`
45. `读库`
46. `把你这段对话的逻辑 历史记录等等所有信息一丝不差得生成一个文档 然后输出 我需要在Claude上面继续这项工作`

## 3. User-Authored Requirements and Mental Model

### 3.1 Earlier Proposed Framework Asked About by User

The user asked whether implementation followed this shape:

```mermaid
flowchart TD
    A["decide(state)"] --> B["DecisionContext.from_state()"]
    B --> C["Config"]
    B --> D["PreflopRangePolicy"]
    B --> E["EquityModel"]
    B --> F["OpponentModel from match_action_log"]
    D --> G["BasePolicy"]
    E --> G
    F --> G
    G --> H["RiskPolicy / Atlas Modifier"]
    H --> I["LegalActionBuilder"]
    I --> J["final action"]
```

This is the earlier 4.x-style concept. It was later superseded by the 5.0 pipeline because it did not make current-hand dynamic opponent range the central decision object.

### 3.2 User's Poker Strategy Taxonomy

```text
德州扑克策略
│
├── 数学逻辑类
│   ├── GTO 均衡策略
│   ├── Exploit 剥削策略
│   ├── EV 最大化策略
│   ├── Equity 权益策略
│   ├── Range 范围策略
│   ├── Mixed Frequency 混合频率策略
│   └── ICM 锦标赛策略
│
├── 玩家风格类
│   ├── TAG 紧凶
│   ├── LAG 松凶
│   ├── Nit 极紧
│   ├── Calling Station 跟注站
│   ├── Maniac 疯凶
│   └── Loose-Passive 松弱
│
├── 目的导向类
│   ├── Value 价值导向
│   ├── Bluff 诈唬导向
│   ├── Small-Ball 小球
│   ├── Big-Pot 大底池
│   ├── Short Stack 短码
│   └── Deep Stack 深码
│
└── 街道策略类
    ├── Preflop 翻前
    ├── Flop 翻牌
    ├── Turn 转牌
    └── River 河牌
```

Architectural interpretation agreed during the work:

- Mathematical concepts belong primarily in `Range`, `Equity`, `ActionEV`, and `RiskAdjustedEV`.
- Player styles are not the core strategy engine; they are evidence-derived profile hints used carefully by `Range` and limited `StrategyAdapter` logic.
- Goal-oriented behavior is expressed through candidate sizing, EV comparison, and risk modes, not independent conflicting policies.
- Street information is essential for updating the opponent range from current-hand actions.

### 3.3 User's Desired End-to-End Playing Logic

The user's stated logic was:

```text
拿牌然后判断牌力
读取对手历史信息
读取自己筹码，如果太少就保守一点
综合判断行动

中间两步是：
读取牌面
读取对手行动
猜测对手手牌
读取池底
读取自己下注多少
读取自己剩余筹码
结合对手历史信息
最大化预期收益打牌

长此以往，每一步判断都是往预期收益最好的地方行动。
还有额外的风险管理：如果自己手牌很少或者 raise 很激进，
就要多一轮判断或者判断之后拦一下这种激进的行动。
```

Refined technical interpretation:

- Do not predict one exact opponent hand; infer a weighted opponent `Range`.
- Do not treat short stack as always conservative; strong short-stack hands need explicit `shove/fold` or `rejam` handling.
- Choose actions by expected value after modeling range and equity.
- Audit high-risk actions with stack situation, uncertainty, multiway exposure, and elimination consequences.

### 3.4 User-Selected Risk / Situation Awareness Rule

The user explicitly selected this requirement for the development documentation:

| 情况 | 风险层调整 |
|---|---|
| 已大幅领先 | 降低边缘 all-in、超大诈唬、薄价值大池 |
| 已严重落后 | 允许正 EV 且有足够权益的高波动动作 |
| 接近出局阈值 | 严格控制边缘 call 与大额 bluff |
| 短码 | 切换到明确的 shove/fold 风险模型，而不是一味保守 |
| 连续发生大额投入 | 检查是否策略持续高波动，而不是因为“连输”倾斜 |

Critical boundary:

```text
历史数据决定风险预算，不直接决定牌该怎么打。
```

The user then required situation awareness to be added to the development framework. That result is embodied in `mybot_5_0/development-plan.md`.

## 4. Architecture Route: What Was Rejected and What Is Current

### 4.1 Old Route: 4.0 to 4.3

The 4.x line explored a modular bot but increasingly required patches around policy classes and mixer/risk interactions.

`mybot_4_0_framework` architecture:

```text
decide(state)
  -> DecisionContext.from_state()
  -> OpponentModel.refresh(match_action_log)
  -> BasePolicy
       -> PreflopRanges
       -> EquityModel
  -> RiskPolicy
  -> Actions
```

Known evolution in repository design logs:

| Version | Main change | Main lesson |
|---|---|---|
| 4.0 | Runnable modular baseline with `DecisionContext`, `OpponentModel`, `BasePolicy`, `RiskPolicy` | Architecture scaffold alone was not sufficient; strategy/risk quality was weak. |
| 4.1 | More detailed context, Bayesian opponent signals, per-street policies, `StrategyMixer`, expanded `RiskPolicy`, tournament objective | Several intended adjustments were not actually connected or not reliably observable. |
| 4.2 | Fixed mixer resampling, removed unreliable historical postflop signals, recalibrated risk rules | Only use statistics the official log can support. |
| 4.3 | Fixed negative samples, preflop/postflop contamination, meaningful range shrinkage, moved mixer before sampling, removed dead river paths | Even corrected 4.3 remained policy-branch centered rather than current-range/EV centered. |

The user then explicitly stopped continuing the Stage 4 direction and requested a rebuild based on the newly analyzed architecture.

### 4.2 Current Route: MyBot 5.0

The current target is not “copy Pav's files.” It is to implement Pav-like useful poker reasoning inside a modular, testable architecture compatible with the official engine's available data.

```mermaid
flowchart TD
    A["Game State"] --> B["DecisionContext"]
    B --> C["MatchSituationModel<br/>stack / SPR / risk_mode / self risk history"]
    B --> D["OpponentModel<br/>reliable history + confidence"]
    B --> E["TargetOpponentResolver"]
    B --> F["RangePreflopModel"]
    C --> G["CandidateActionGenerator"]
    D --> E
    E --> F
    F --> H["CurrentHandRangeUpdater<br/>street-by-street weighted combos"]
    B --> H
    B --> I["HeroHandAnalyzer<br/>made hand / draw / blocker / texture"]
    H --> J["EquityModel<br/>hero vs weighted range"]
    I --> J
    G --> K["ActionEVEngine<br/>ChipEV + fold probability"]
    J --> K
    D --> L["StrategyAdapter<br/>limited profile-gated modifiers"]
    K --> L
    C --> M["RiskAssessor<br/>RiskAdjustedEV + intercepts"]
    H --> M
    L --> M
    M --> N["ActionSelector"]
    N --> O["LegalActionBuilder"]
    O --> P["Final Engine Action"]
```

Core separation:

```text
Range / Equity / ActionEV:
    determines what is profitable or defensible from poker evidence.

StrategyAdapter:
    applies limited, confidence-gated exploitation; it must not invent
    aggressive decisions outside the EV pipeline.

RiskAssessor:
    determines whether an otherwise profitable candidate is acceptable
    given variance, bust risk, uncertainty, multiway exposure and chip state.
```

## 5. Data Reliability Contract

This principle is essential and must not regress:

```text
Do not consume an engine field as historical evidence unless the official
runtime actually provides it reliably.
```

Current intended data use:

| Information | Source | Allowed use |
|---|---|---|
| Hero cards, board, street, pot, stack, legal actions | current `state` / `DecisionContext` | Core live decision data |
| Current-hand action sequence | `action_log` | Street-by-street range narrowing |
| Historical VPIP/PFR and specifically observable preflop opportunity statistics | `match_action_log` | Opponent profile, with positive and negative observations plus confidence |
| Historical c-bet/fold-to-cbet/river bluff if no reliable street/board/pot information is present | not reliable in baseline engine data | Do not use as learned evidence |

Important repository complication: later commits reference adding `street` to `match.py` for better preflop filtering. Claude should verify whether this is part of the official/current execution environment before expanding dependencies on it. A local engine enhancement is not automatically a legal submission-time input contract.

## 6. Current Repository and Git Snapshot

Observed on 2026-05-27 while preparing this handoff:

```text
Repository remote:
origin  https://github.com/BouillieAnonymous/4fullhouse.git

Branch:
main...origin/main

HEAD and origin/main at final verification:
3ee0362 Fix 2 issues: all-in players in pending, fold_mult overwrite
```

Latest committed history:

```text
3ee0362 Fix 2 issues: all-in players in pending, fold_mult overwrite
a773c32 Fix 2 issues: preflop bet state reset, fold multiplier EV update
8c45286 Fix 2 issues: short all-in detection, adapter marker mechanism
9f3bc34 Fix 3 issues: betting-round detection, EV recompute, adapter simplification
45ae008 Fix 3 issues: submission bundle, post-adapter all-in, fold prob model
aa02273 Fix 4 issues: street labeling, pocket pair, raise->all_in, fold prob
ee1ff7c Fix MyBot 5.0 ranges and submission compliance
3a7c36c Fix 4 issues: board-only handtype check, 3bet scope, EV recompute, tests
99ecf3f Fix 4 issues: all-in ceiling, board-only pair, straight draw, fold_to_3bet
e5549e7 Fix 5 issues: EV formula, granular categories, straight draws, fold_to_3bet
f28ddd7 Fix 4 issues: postflop contamination, pair classification, cold-3bet gate
20f65d6 Fix 5 review issues: combo weights, eval7 evaluation, fold_to_3bet
d6586bc Fix 6 review issues: equity combo bridge, card removal, flush detection
f286bf1 Fix 6 review issues: combo-level range, cursor, tiered blockers
b085677 Add suit-aware range evaluation and blocker-aware decisions
```

### 6.1 Working Tree State That Must Be Preserved

During preparation of this document, the two repairs appeared briefly as uncommitted source changes. Before final verification they were committed and pushed as `3ee0362`, including the bundled submission file. At final verification, there were no tracked bot source modifications.

```text
HEAD -> main, origin/main, origin/HEAD: 3ee0362
tracked bot files: clean
new handoff document: untracked until the user chooses to commit it
```

Additional untracked paths were present and appear unrelated to the completed 5.0 fix:

```text
?? .claude/settings.json
?? .claude/settings.local.json
?? docs/CLAUDE_HANDOFF_FULLHOUSE_MYBOT_5_0_2026-05-27.md
?? docs/official-fullhouse-engine/bots/mybot_4_2/experiments/screening/results.json
?? docs/official-fullhouse-engine/bots/mybot_4_3/experiments/screening/results.json
?? scripts/evaluate_mybot_4_2.py
?? scripts/evaluate_mybot_4_3.py
?? 提交/4.0/bot.py
```

Claude should not delete, overwrite, or commit unrelated untracked files without an explicit user request.

### 6.2 Submission Synchronization Status

An intermediate mismatch was observed while the repair was still in progress: the modular source contained both fixes while the submission bundle still reproduced the street-map failure. That mismatch was resolved by commit `3ee0362`.

```text
Fixed and committed source:
docs/official-fullhouse-engine/bots/mybot_5_0/bot.py
docs/official-fullhouse-engine/bots/mybot_5_0/models/range_current_hand.py

Fixed and committed bundle:
docs/official-fullhouse-engine/bots/mybot_5_0_submit/bot.py
```

Final verification confirmed that the modular and bundled street mapper both advance the reproduced all-in/re-raise sequence to `turn`, and the official validator passes for the bundled artifact.

Bundle generator:

```text
docs/official-fullhouse-engine/bots/mybot_5_0/bundle.py
```

Command from engine root:

```powershell
& '.\.venv310\Scripts\python.exe' bots\mybot_5_0\bundle.py
```

## 7. Important Files to Open First in Claude

| Purpose | Path |
|---|---|
| Full development specification with situation awareness | `docs/official-fullhouse-engine/bots/mybot_5_0/development-plan.md` |
| Implemented architecture and earlier post-review log | `docs/official-fullhouse-engine/bots/mybot_5_0/development-design-log.md` |
| Main orchestration entry point | `docs/official-fullhouse-engine/bots/mybot_5_0/bot.py` |
| Tunable parameters | `docs/official-fullhouse-engine/bots/mybot_5_0/config.py` |
| State parsing | `docs/official-fullhouse-engine/bots/mybot_5_0/core/context.py` |
| Situation/risk history model | `docs/official-fullhouse-engine/bots/mybot_5_0/core/situation.py` |
| Candidate/legal actions | `docs/official-fullhouse-engine/bots/mybot_5_0/core/actions.py` |
| Historical opponent profile | `docs/official-fullhouse-engine/bots/mybot_5_0/models/opponent.py` |
| Main opponent resolution | `docs/official-fullhouse-engine/bots/mybot_5_0/models/target_opponent.py` |
| Preflop range | `docs/official-fullhouse-engine/bots/mybot_5_0/models/range_preflop.py` |
| Current-hand weighted combo range and street map | `docs/official-fullhouse-engine/bots/mybot_5_0/models/range_current_hand.py` |
| Hero suit/blocker features | `docs/official-fullhouse-engine/bots/mybot_5_0/models/hero_hand.py` |
| Monte Carlo equity | `docs/official-fullhouse-engine/bots/mybot_5_0/models/equity.py` |
| Chip EV/fold probability | `docs/official-fullhouse-engine/bots/mybot_5_0/decision/ev_engine.py` |
| Limited exploit modifiers | `docs/official-fullhouse-engine/bots/mybot_5_0/decision/strategy_adapter.py` |
| Risk-adjusted decision layer | `docs/official-fullhouse-engine/bots/mybot_5_0/decision/risk_assessor.py` |
| Selection | `docs/official-fullhouse-engine/bots/mybot_5_0/decision/selector.py` |
| Diagnostics | `docs/official-fullhouse-engine/bots/mybot_5_0/diagnostics/trace.py` |
| Combo/suit tests | `docs/official-fullhouse-engine/bots/mybot_5_0/tests/test_suit_awareness.py` |
| Submission bundle | `docs/official-fullhouse-engine/bots/mybot_5_0_submit/bot.py` |

Pav comparison artifacts available locally:

```text
docs/official-fullhouse-engine/bots/external_pav_skantbot/
docs/official-fullhouse-engine/bots/external_pav_skantbot2/
docs/official-fullhouse-engine/bots/external_pav_skantbot3/
docs/official-fullhouse-engine/bots/external_pav_skantbot4/
docs/official-fullhouse-engine/bots/external_pav_skantbot6/
docs/official-fullhouse-engine/bots/external_pav_skantbot6_phase1/
docs/official-fullhouse-engine/bots/external_pav_skantbot6_phase4_baseline/
docs/official-fullhouse-engine/bots/external_pav_skantbot6_phase5_baseline/
docs/official-fullhouse-engine/bots/external_pav_skantbot6_phase6_baseline/
docs/official-fullhouse-engine/bots/external_pav_skantbot7/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_1/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_3/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_4/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_5/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_6/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_7/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/
docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/
```

The retained conversation context does not contain an exact Pav upstream GitHub URL or a verified latest upstream revision. Do not claim an upstream comparison is current until it is freshly verified.

## 8. MyBot 5.0 Implemented Module Logic

### 8.1 Main Call Chain

`bot.py::decide(game_state)` currently orchestrates:

```text
warmup check
-> DecisionContext.from_state()
-> OpponentModel.refresh(ctx)
-> MatchSituationModel.evaluate(ctx, opponent_stacks)
-> reset current-hand range state when hand_id changes
-> TargetOpponentResolver.primary(ctx)
-> OpponentModel.signals() and confidence()
-> RangePreflopModel.estimate_opponent_range()
-> CurrentHandRangeUpdater.apply_action_log()
-> HeroHandAnalyzer.analyze()
-> EquityModel.estimate()
-> CandidateActionGenerator.generate()
-> ActionEVEngine.evaluate()
-> StrategyAdapter.adapt()
-> normalize raise at stack ceiling into all_in
-> recompute base EV after adaptation
-> re-apply adapter multipliers
-> RiskAssessor.assess()
-> ActionSelector.select()
-> DecisionTracer.record()
-> LegalActionBuilder.build()
-> record self risk exposure
```

### 8.2 Opponent and Range Logic

- `OpponentModel` uses Bayesian-style estimates and only reliable observable history.
- It records positive and negative samples for VPIP/PFR and identifiable preflop opportunity stats.
- `TargetOpponentResolver` allows hero-open/caller situations and postflop aggression to identify the relevant range.
- `RangePreflopModel` supplies position/scenario base ranges.
- `CurrentHandRangeUpdater` expands to specific card combos, filters blocked combinations, and applies action/street multipliers.
- Combo-level ranges feed `EquityModel`; they must not silently fall back to random.

### 8.3 Suit and Board Awareness

The user specifically challenged whether suits were considered. The resulting work added:

- actual `eval7`-based hand evaluation for combo-plus-board strength;
- card-removal filtering for hero and board cards;
- flush and nut/high blocker awareness;
- straight draw handling using unique ranks, including wheel cases;
- river no-draw behavior;
- blocker inputs to fold-equity and risk auditing.

### 8.4 EV and Risk Logic

Intended EV behavior:

```text
EV(fold) = 0
EV(call) = equity * pot - (1 - equity) * call_cost
EV(raise/bet) = fold_probability * pot
              + (1 - fold_probability) * EV_when_called
              - modeled reraising penalty where applicable
```

Key legal sizing detail:

```text
maximum raise-to / all-in ceiling = ctx.stack + ctx.bet_this_street
```

Risk behavior:

```text
RiskAdjustedEV = ChipEV
  - variance penalty
  - bust/elimination penalty
  - uncertainty penalty
  - multiway penalty
  - lead-protection penalty
  + recovery bonus
```

Risk must audit aggressive candidates, but must not suppress clearly justified short-stack strong-hand shoves.

## 9. Review Findings and Current Repair Status

### 9.1 Finding A: Postflop All-In Player Re-entered `pending`

Original issue found in committed `HEAD` (`a773c32`):

- A postflop player goes `all_in`.
- A later player makes a full raise in the same street.
- `_build_street_map()` rebuilt `pending` without subtracting `all_in`.
- The already all-in seat was expected to act again, so the street never closed.
- Later turn actions were mislabeled as flop actions, corrupting current-hand range updates.

Reproduction sequence:

```python
preflop = [
    {"seat": 0, "action": "call", "amount": 100},
    {"seat": 1, "action": "call", "amount": 100},
    {"seat": 2, "action": "check", "amount": 0},
]
postflop = [
    {"seat": 0, "action": "raise", "amount": 300},
    {"seat": 1, "action": "all_in", "amount": 350},  # short raise
    {"seat": 2, "action": "raise", "amount": 800},   # full raise
    {"seat": 0, "action": "call", "amount": 800},    # closes flop
    {"seat": 0, "action": "check", "amount": 0},     # should be turn
    {"seat": 2, "action": "check", "amount": 0},     # should be turn
]
```

The fix was committed in `3ee0362` in:

```text
docs/official-fullhouse-engine/bots/mybot_5_0/models/range_current_hand.py
```

The fix changes both full-raise reopen branches to:

```python
pending = set(participating - folded - all_in - {seat})
```

Verification performed during this handoff:

```text
module [('raise', 'flop'), ('all_in', 'flop'), ('raise', 'flop'),
        ('call', 'flop'), ('check', 'turn'), ('check', 'turn')]

submit [('raise', 'flop'), ('all_in', 'flop'), ('raise', 'flop'),
        ('call', 'flop'), ('check', 'turn'), ('check', 'turn')]
```

Conclusion: after `3ee0362`, both modular source and bundled submission pass this direct street-boundary probe.

### 9.2 Finding B: Nit Fold Multiplier Was Immediately Overwritten

Original issue found in committed `a773c32`:

- `StrategyAdapter` records `_fold_mult = 1.4` for suitable bluff candidates versus a `nit`.
- `bot.py` multiplied `ev.fold_probability` by `_fold_mult`.
- It then called `EV_ENGINE.recompute_ev(...)`.
- `recompute_ev()` calls `_estimate_fold_probability()` and overwrote the multiplied probability.
- Therefore `nit_bluff_freq_up` appeared in reasons, but the actual fold probability and ChipEV were unchanged.

Prior production-order reproduction before the repair:

```text
station    base (0.273, 200.3) final 0.273 120.18 ['station_reduce_bluff']
nit        base (0.273, 200.3) final 0.273 200.3  ['nit_bluff_freq_up']
aggressive base (0.168, 84.8)  final 0.168 72.08  ['aggressive_reduce_bluff']
```

The repair was committed in `3ee0362` in both:

```text
docs/official-fullhouse-engine/bots/mybot_5_0/bot.py
docs/official-fullhouse-engine/bots/mybot_5_0_submit/bot.py
```

It no longer calls `recompute_ev()` after applying the fold multiplier; instead it recomputes `chip_ev` using the already modified `ev.fold_probability`. The bundled submission contains the same repair.

Final production-order probe after `3ee0362`, forcing a low-equity candidate against a high-confidence nit:

```text
module_nit [(600, 0.546, 473.36, ['nit_bluff_freq_up']),
            (330, 0.364, 365.27, ['nit_bluff_freq_up'])]
submit_nit [(600, 0.546, 473.36, ['nit_bluff_freq_up']),
            (330, 0.364, 365.27, ['nit_bluff_freq_up'])]
```

Conclusion: the modifier now survives in both modular and bundled pipelines; it still needs a permanent automated regression test.

### 9.3 Previously Confirmed Repairs in Committed Line

From committed history and prior reruns:

- Preflop bet state is reset when postflop street reconstruction begins.
- A simple short all-in that does not reopen action can correctly advance the street.
- Folded participants are accounted for in earlier betting-round reconstruction.
- Adapter `station` and `aggressive` chip multipliers survive the base EV recomputation.
- Raise candidates hitting the legal ceiling are normalized to `all_in` before risk evaluation.
- Board-only pair/two-pair/trips are not incorrectly credited to hero hole cards.
- Combo-level range weighting, card removal, flush evaluation and straight draw handling were repaired in earlier commits.

## 10. Verification Performed for This Handoff

Working directory for these commands:

```text
REPO_ROOT\docs\official-fullhouse-engine
```

Commands and results:

```powershell
& '.\.venv310\Scripts\python.exe' sandbox\validator.py bots\mybot_5_0_submit\bot.py --json
```

Result:

```text
passed: true
errors: []
warnings: []
smoke actions passed:
- preflop_call_or_fold -> call
- postflop_can_check -> check
- river_facing_large_bet -> raise amount 5000
- short_stack_all_in_decision -> all_in
```

Important interpretation: this validates loadability and smoke legality of the bundled submission after commit `3ee0362`. The additional direct regression probe below checks the newly repaired street-map behavior specifically.

```powershell
& '.\.venv310\Scripts\python.exe' -m pytest -q tests
```

Result:

```text
8 passed, 7 warnings in 0.05s
```

Warnings are third-party `eval7` / `pyparsing` deprecation warnings.

```powershell
& '.\.venv310\Scripts\python.exe' bots\mybot_5_0\tests\test_suit_awareness.py
```

Result:

```text
All combo-level tests passed.  # 21 listed PASS checks
```

Additional direct regression probe:

```text
module [('raise', 'flop'), ('all_in', 'flop'), ('raise', 'flop'),
        ('call', 'flop'), ('check', 'turn'), ('check', 'turn')]

submit [('raise', 'flop'), ('all_in', 'flop'), ('raise', 'flop'),
        ('call', 'flop'), ('check', 'turn'), ('check', 'turn')]
```

Additional nit-modifier pipeline probe after `3ee0362`:

```text
module_nit [(600, 0.546, 473.36, ['nit_bluff_freq_up']),
            (330, 0.364, 365.27, ['nit_bluff_freq_up'])]
submit_nit [(600, 0.546, 473.36, ['nit_bluff_freq_up']),
            (330, 0.364, 365.27, ['nit_bluff_freq_up'])]
```

Commit `3ee0362` changed the two modular files and the bundled submission file. It did not add tests covering these two repaired failures.

## 11. Immediate Continuation Plan for Claude

Proceed in this order:

1. Read commit `3ee0362` and confirm the modular source and bundled submission remain in sync.
2. Add focused regression tests to preserve the now-completed fixes:
   - street mapping for `short all_in -> later full raise -> next street`;
   - strategy adapter pipeline test proving `nit_bluff_freq_up` changes final `fold_probability` and `chip_ev`, not only a reason marker.
3. If tests require no production changes, avoid rebundling or touching the already synchronized submit artifact unnecessarily.
4. Run the existing suites and validator after adding tests.
5. Review the resulting Git diff so only intended tests and any deliberately updated documentation are included.
6. Commit and push the regression-test addition only if requested or as part of continued implementation work; preserve unrelated untracked files.
7. Resume evaluation versus reference/Pav pools and inspect trace output for large-loss actions rather than tuning solely by total winnings.

## 12. Suggested Tests to Add

### 12.1 Street Boundary Regression

Expected behavior:

```text
flop: bet/raise -> short all_in (not reopening) -> full raise by remaining player -> call
turn: next two checks must be labeled turn, not flop
```

Test must be run both against the modular source and, after rebundling, against submission behavior or validator-integrated behavior.

### 12.2 Nit Adapter Modifier Regression

Expected behavior for a low-equity raise candidate against a sufficiently observed `nit`:

```text
before adapter:
    base fold_probability = p
    base chip_ev = x

after complete production pipeline:
    reason contains "nit_bluff_freq_up"
    final fold_probability = min(0.65, p * config.k_bluff_freq_vs_nit)
    final chip_ev is recalculated from final fold_probability
    final chip_ev != x where the cap does not erase the distinction
```

The test must call the real pipeline order in `bot.py`, because the historical defect was caused by the sequence of otherwise reasonable helper calls.

## 13. Known Limitations That Are Not Yet Fixes

These are design constraints or pending capability gaps rather than newly demonstrated regressions:

- Current-hand range updates are still rule-driven multipliers, not a solver or learned model.
- Historical postflop profile features are restricted by official engine data reliability.
- Multiway modeling remains less rich than an ideal independent-range equity model.
- Risk uses stack/situation heuristics, not true ICM or prize-pool equity.
- Candidate sizes are discrete rather than continuously optimized.
- Pav upstream freshness has not been reverified in the retained context; only local imported Pav artifacts are known.

## 14. Commit/Submission Safety Notes

- The current branch is `main`, tracking and aligned with `origin/main` at `3ee0362`; both reviewed repairs and the regenerated submission bundle are committed.
- The new handoff document itself is untracked at final verification unless it is later deliberately committed.
- Do not use destructive reset/checkout operations because unrelated untracked artifacts exist.
- For every future production-source modification, regenerate and validate the bundled file, because official submission executes the single `bot.py` artifact rather than the modular source directory.

## 15. Claude Starter Prompt

Paste this prompt to Claude together with this repository/document:

```text
Continue the Fullhouse poker-bot work from docs/CLAUDE_HANDOFF_FULLHOUSE_MYBOT_5_0_2026-05-27.md.

Start by reading the handoff, git status, commit 3ee0362, mybot_5_0 source,
the bundled submission, and the existing tests. Preserve unrelated untracked files.

The two most recent correctness repairs are already committed and pushed:
1. postflop all-in players are excluded from pending when later full raises reopen action;
2. nit fold-probability strategy modifiers survive final ChipEV calculation.

The immediate task is to add focused regression tests for both repaired failures.
Run all relevant tests and validator afterward. Only regenerate the bundle if production
source changes are made; it is currently synchronized and the direct all-in/re-raise
street-map probe passes in both module and submit artifact.

After regression coverage is in place, continue controlled evaluation against reference
and Pav pools with trace-based analysis of large losses. Do not tune solely on aggregate profit.
```

## 16. Bottom Line

The project has moved from a patched 4.x policy architecture to a 5.0 range-driven, suit-aware, risk-adjusted architecture. The latest two correctness repairs are committed and pushed in `3ee0362`, and the bundled submission now passes the reproduced all-in/re-raise street-boundary probe and validator. The concrete remaining engineering gap identified in this handoff is regression coverage for those two repaired failures before further Pav evaluation or strategy tuning.
