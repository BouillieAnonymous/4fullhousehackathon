# Claude Code Prompt: MyBot 3.0 Phase 1 Baseline Revalidation

Copy the text below into Claude Code.

```text
你正在修改仓库：

BouillieAnonymous/4fullhouse

任务：
执行 MyBot 3.0 的 Phase 1：旧强 baseline 重验与 Core A / Core B 选择。

MyBot 3.0 架构不是继续调 MyBot 2.2。它的计划是：

baseline core 负责正常盈利动作；
v22-derived safety veto 以后只拦截已证明危险的动作。

当前阶段只选择 baseline core，不实现 hybrid bot，不调 veto threshold。

============================================================
一、开始前先阅读
============================================================

必须先阅读：

docs/official-fullhouse-engine/bots/mybot_3_0/README.md
docs/official-fullhouse-engine/bots/mybot_3_0/development-design-log.md
docs/official-fullhouse-engine/bots/mybot_2_2/tuning/autotune_campaign_2201/medium-holdout-report.md
docs/official-fullhouse-engine/bots/mybot_2_2/tuning/autotune_campaign_2201/forensics/stage-a-failure-forensics-report.md

============================================================
二、严格禁止
============================================================

禁止修改：

- docs/official-fullhouse-engine/bots/mybot_2_1/bot.py
- docs/official-fullhouse-engine/bots/mybot_2_2/bot.py
- 任何被评估的历史 baseline bot.py
- docs/official-fullhouse-engine/engine/
- docs/official-fullhouse-engine/sandbox/

本阶段禁止：

- 不要创建 docs/official-fullhouse-engine/bots/mybot_3_0/bot.py
- 不要实现 safety veto
- 不要修改任何策略逻辑
- 不要运行 MyBot 2.2 tuning
- 不要运行新的参数 search cycle
- 不要应用 best_config
- 不要把 Pav 作为唯一测试目标
- 不要用 Swiss 排名作为唯一选择标准

允许：

- 新增 Phase 1 专用评估脚本
- 读取现有 bot 和结果文档
- 对候选 bot 做短 validator/compile 检查
- 使用 run_match() 执行 baseline 对比
- 写 MyBot 3.0 Phase 1 实验结果
- commit + push 本阶段脚本与结果

============================================================
三、候选 baseline
============================================================

优先评估以下实际存在的 bot：

- mybot_value_risk_v3
- mybot_v_final
- mybot_stable_v4
- mybot_final_drawdiscipline_v1
- mybot_risk_v2
- mybot_v_final_c
- mybot_v5_candidate
- mybot_v4_high_ev_guarded
- mybot_v5_anti_balanced
- mybot_v5_low_variance

可以加入 `mybot_2_1` 作为历史对照，但不得作为默认最优结论。

Pav-derived local bot 只允许作为 `strong_reference_pool` 的成员：

- 如果 validator 通过，可加入 `external_pav_skantbot7_6` 或当前最高有效版本；
- 如果 validator 不通过，记录 skipped_validator_failed；
- 不要为 Pav 单独构造优化目标。

============================================================
四、新增脚本与输出目录
============================================================

如当前不存在合适脚本，新增：

scripts/evaluate_mybot_3_0_baselines.py

输出到：

docs/official-fullhouse-engine/bots/mybot_3_0/experiments/baseline_selection/

必须生成：

- candidate_manifest.json
- results.json
- results.csv
- baseline-selection-report.md
- selected_cores.json
- raw/ 或 extracted/ 中的可复查结果文件

不要覆盖 MyBot 2.1 / 2.2 campaign 目录。

============================================================
五、评估方式
============================================================

这是 baseline 重验，不是参数 tuning。

要求：

1. 对所有候选使用相同 seeds 和相同对手池。
2. 尽量使用 common random numbers：
   - 相同 `seed`
   - 相同 `match_id` 生成规则
   - 相同 table slot
   - 支持时增加 seat-swapped 对照
3. 不通过 CLI 截断逐手信息；需要手级 tail-risk 指标时直接调用
   `sandbox.match.run_match()`.
4. 对候选使用稳定 target alias 或等价设计，避免 bot 名称差异破坏
   可比较性；若不能做到，报告中明确记录 limitation。
5. 第一阶段使用 direct matched tables / fixed pools，不使用 Swiss 作为
   选核内环。

建议固定 pools：

Pool A: reference_mix
- candidate
- mybot_2_1
- shark
- aggressor
- mathematician
- template

Pool B: historical_strong_mix
- candidate
- mybot_value_risk_v3（若 candidate 本人则用下一个候选替代）
- mybot_v_final（若 candidate 本人则用下一个候选替代）
- mybot_stable_v4
- mybot_v5_candidate
- mybot_v4_high_ev_guarded

Pool C: strong_reference_pool
- candidate
- strongest valid local historical bots
- valid Pav-derived bot if available
- 不少于一个不同风格 baseline

如果 pool 中出现 candidate 重复，必须替换为另一个已验证可运行 bot；
不能让候选与自己占多个 seat。

建议 Phase 1 seeds：

- screening seeds: 3601-3610
- confirmation seeds: 3611-3620

hands 与具体规模可以根据运行时间合理设置，但必须在报告中记录实际值。
这一阶段的目的不是找到最终 submission，而是可靠选出两个 baseline core。

============================================================
六、必须输出的指标
============================================================

对每个 candidate，至少记录：

- total_delta
- mean_delta
- median_delta
- positive_rate
- positive_pool_rate
- bust_count
- collapse_count
- worst_match
- worst_3_average
- min_hand_delta
- count_loss_1000
- count_loss_2000
- raise_fold_big_loss_count
- all_in_loss_count
- timeout_count
- error_count
- per_pool metrics
- per_seed metrics

定义：

- `collapse_count`: table result 中 `target_delta <= -5000` 或
  `target_final_stack <= 0` 的次数。
- `worst_3_average`: 最差三个 table delta 的均值；如果不足三个，
  对已有 table delta 求均值。
- `raise_fold_big_loss_count`: 单手 `delta <= -700`、我方本手先出现
  raise 后出现 fold、且没有 showdown。

============================================================
七、Core A / Core B 选择规则
============================================================

不要只按 total_delta 排名。

Core A:
- 目标：收益最高的可接受风险 baseline。
- 必须 runtime/validator 无错误。
- `bust_count` 与 `collapse_count` 必须记录并参与选择。
- 如果最高收益候选的尾部风险显著恶化，不能直接选为 Core A。

Core B:
- 目标：尾部风险最低且仍有可用收益的 baseline。
- 优先低 `count_loss_2000`、低 `raise_fold_big_loss_count`、
  较好的 `worst_3_average` 与 `min_hand_delta`。
- 不允许选一个完全没有收益能力的纯保守 bot，除非数据明确写作
  control_only 而不是 Core B。

`selected_cores.json` 必须包含：

{
  "core_a": {
    "bot_name": "...",
    "role": "profit_core",
    "metrics": {...},
    "selection_reason_codes": [...]
  },
  "core_b": {
    "bot_name": "...",
    "role": "tail_risk_core",
    "metrics": {...},
    "selection_reason_codes": [...]
  },
  "phase_2_authorized": false,
  "formal_bot_modified": false,
  "best_config_applied": false
}

============================================================
八、报告要求
============================================================

`baseline-selection-report.md` 必须包含：

- scope 与禁止事项
- candidates validated/skipped
- actual evaluation config
- per-candidate ranking table
- per-pool table
- Core A selection data
- Core B selection data
- limitations
- files written
- next_action

next_action 固定为以下之一：

- `review_core_selection_before_regression_corpus`
- `fix_baseline_evaluator_before_selection`
- `no_suitable_core_found`

即使选出 Core A/Core B，也不要直接实现 hybrid，先等待用户/Codex 审查。

============================================================
九、Git 安全边界
============================================================

提交前运行：

- git status
- git diff --check

只能 git add：

- scripts/evaluate_mybot_3_0_baselines.py（若新增）
- docs/official-fullhouse-engine/bots/mybot_3_0/experiments/baseline_selection/

不要 stage：

- `.claude/`
- `_tmp_*`
- `.match_worker_results/`
- mybot_2_1/bot.py
- mybot_2_2/bot.py
- engine/
- sandbox/
- 被评估历史 bot 的代码

commit message：

Evaluate MyBot 3.0 baseline cores

push 成功后停止。

============================================================
十、最终回复
============================================================

最终只汇报：

- branch
- commit hash
- push status
- candidates evaluated
- candidates skipped
- actual seeds/hands/pools
- Core A bot name and metrics
- Core B bot name and metrics
- next_action
- formal bot modified: must be false
- mybot_2_1/bot.py modified: must be false
- mybot_2_2/bot.py modified: must be false
- engine/sandbox modified: must be false
- best_config applied: must be false
```

