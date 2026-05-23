# MyBot 2.1 - Vector Space v2

## 设计目标

MyBot 2.1 是新的 experimental main direction。它不覆盖 MyBot 2.0，也不把自己标记为正式提交 bot。2.1 的目标是把 2.0 的“hero hand + 粗风险”变量空间升级为更接近真实牌局决策的结构：

```text
hero hand strength
+ table action context
+ villain current-hand range strength
+ price / stack risk
+ board ownership
+ multiway pressure
= effective_equity / fold_pressure / call_confidence / raise_confidence
```

外部接口仍然是 `decide(game_state: dict) -> dict`，比赛入口不变。

## 和 MyBot 2.0 的区别

MyBot 2.0 已经建立了 continuous decision engine，但 tuning 暴露出一个问题：只靠 hero equity、made strength、board risk、stack risk 很难解释多人大底池里为什么应该弃牌。2.1 保留 2.0 的工程接口和部分 helper，但 `decide()` 不再直接调用旧的 `extract_features()`、`build_decision_vector()`、`score_actions()`、`hard_safety_filter()`。

2.1 新增这些 v21 模块：

- `build_table_action_context_v21()`
- `build_price_context_v21()`
- `build_hand_features_v21()`
- `build_board_features_v21()`
- `build_villain_range_context_v21()`
- `build_decision_vector_v21()`
- `score_actions_v21()`
- `hard_safety_filter_v21()`

## 新变量空间

2.1 的核心 vector 不再只问“我有多强”，而是同时问：

- 当前行动线是否代表强 range。
- 跟注价格是否需要额外 equity buffer。
- 这手牌强度是否主要来自公共牌。
- 私牌对成牌贡献有多大。
- 多人底池和湿牌面是否叠加了压力。
- 当前筹码投入是否破坏 stack preservation。

最终抽象为：

- `effective_equity`
- `required_equity`
- `equity_margin`
- `fold_pressure`
- `call_confidence`
- `raise_confidence`
- `board_lock_risk`
- `multiway_board_pressure_risk`

## Table Action Context

`build_table_action_context_v21()` 只分析行动结构，不判断具体牌力。它输出：

- active players / opponents / multiway 状态
- 当前街 bettor / caller / raiser 数量
- 本手牌 aggressor 数量
- 是否 facing bet / raise / 3bet+
- 最近非 hero aggressor 的 seat、action、amount、bet pct pot
- `street_action_pressure`
- `multiway_pressure_risk`

如果 action log 缺少 street 字段，2.1 会用最近行动做 conservative fallback，保证不 crash。

## Villain Range Context

`build_villain_range_context_v21()` 不判断对手具体是什么牌，只估计当前行动线代表的 range strength：

- no aggressor / free check：range strength 低
- facing bet：中等
- facing raise：偏高
- facing 3bet+：高
- all-in：极高
- turn / river 强动作乘以更高 multiplier
- 大下注、多人大底池、tight/station 主动下注都会提高 value density
- aggression 高会提高 bluff density，并略降低 range narrowness

核心输出包括：

- `last_aggressor_strength`
- `villain_range_narrowness`
- `villain_value_density`
- `villain_bluff_density`
- `pressure_equity_penalty`
- `effective_equity_multiplier`
- `range_adjusted_required_buffer`

## Price / Stack Context

`build_price_context_v21()` 把 pot odds 升级为 required equity：

```text
required_equity =
  pot_odds
  + normal buffer
  + multiway buffer
  + turn/river buffer
  + variance penalty
```

同时输出：

- `effective_call_risk`
- `call_commitment`
- `spr`
- `spr_score`
- `stack_preservation_pressure`
- `commitment_risk`
- `raise_min_risk`
- `raise_big_risk`

这让 call 不再只看 price，也看投入是否破坏后续存活空间。

## Board Ownership

2.1 新增 board ownership 逻辑：

- `board_only_strength_score(board)` 估计公共牌自己已经有多强。
- `private_contribution_score(hole, board, made, board_only)` 估计 hero 私牌到底贡献了多少。

当 board-only strength 很高、hero private contribution 很低时，2.1 会降低 showdown/value/raise confidence，并提高 board-only safety gate 的触发概率。

## Hard Safety Gates

`hard_safety_filter_v21()` 包含这些兜底：

- can-check 不 fold。
- 不能 raise 时降级。
- large call gate。
- strong villain range gate。
- multiway wet pressure gate。
- board-only gate。
- low-quality raise gate。
- big raise gate。

这些 gate 只处理极端风险，不替代 softmax 主策略。

## 当前风险

- action_log 缺少 street 信息时，table context 只能使用最近行动近似。
- villain range strength 是启发式估计，不是 range solver。
- board ownership helper 是轻量规则，不能完全识别所有 blocker / nut composition。
- 2.1 初始参数未经过大样本 CRN tuning。
- 6-max smoke 未 bust，但仍明显落后 `mybot_v_final`。

## 测试命令

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m py_compile docs\official-fullhouse-engine\bots\mybot_2_1\bot.py
cd docs\official-fullhouse-engine
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_1\bot.py --json
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_2_1\bot.py bots\template\bot.py --hands 50 --seed 2101 --json
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_2_1\bot.py bots\shark\bot.py --hands 50 --seed 2102 --json
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_2_1\bot.py bots\aggressor\bot.py bots\mathematician\bot.py bots\template\bot.py bots\shark\bot.py bots\mybot_v_final\bot.py --hands 100 --seed 3101 --json
```

短 Swiss：

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 2 --hands 100 --seed 3201 --bots mybot_2_1 mybot_2_0 mybot_v_final mybot_value_risk_v3 shark aggressor mathematician template --json
```
