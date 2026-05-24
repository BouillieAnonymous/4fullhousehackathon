# MyBot 2.2 Safety Tuning Research Report

## 1. 研究问题

MyBot 2.1 的参数空间已经不能解决尾部风险：`cycle_2` 重新搜索后仍然得到 `valid_parent_count = 0`，因此 MyBot 2.2 引入显式灾难风险变量与 hard safety gates。

核心研究问题：

- `catastrophic_loss_risk` 是否能减少大亏手？
- `raise_fold_disaster_risk` 是否能降低 raise-fold 大亏？
- `shared_board_trap_risk` 是否能避免公共牌共享陷阱？
- `river_polarization_risk` / `all_in_call_risk` 是否能减少 river / all-in 错误跟注？
- `thin_value_overplay_risk` 是否能减少薄价值打过头？
- MyBot 2.2 是否能重新产生 risk-gate-passing parents？

## 2. 方法

- MyBot 2.2 从 MyBot 2.1 独立复制并进行结构性升级，不覆盖 MyBot 2.1。
- 2.2 新增 v22 风险变量、概率限制和 hard safety gates。
- 先以 synthetic audit 检查新增风险门控是否可运行并符合预设场景。
- 再运行小规模 safety-first tuning，以尾部风险指标筛选临时 candidate。
- 本轮实验用于验证结构 patch，不用于选择最终正式 bot。

## 3. 实验设置

| setting | value |
|---|---|
| campaign_name | `autotune_campaign_2201` |
| seed | `2201` |
| max_cycles | `2` |
| population_per_cycle | `24` |
| total_trials_evaluated | `48` |
| match_worker_timeout_s | `180` |
| official_decide_timeout_s | `2` |
| run_mode | `full_campaign` |
| checkpoint | per-stage commit + push |

## 4. 结果

| metric | MyBot 2.1 cycle_2 | MyBot 2.2 safety tuning |
|---|---:|---:|
| valid_parent_count | 0 | 15 |
| bust_count | 3 | 0 |
| timeout_count | 0 | 0 |
| error_count | 0 | 0 |
| count_loss_2000 | high / failed risk gate | 0 |
| worst_min_hand_delta | -9625 | -5784 |
| best_trial_id | none safe | `c0_0024` |
| best_min_hand_delta | unsafe | -200 |
| next_action | `structural_patch_needed_or_expand_param_space` | `run_medium_holdout_validation` |

MyBot 2.2 的 safety-first tuning 恢复了可通过风险门控的 parent 输出；该结果仍需通过 holdout 验证。

## 5. 最好候选 c0_0024

| metric | value |
|---|---:|
| profile | `balanced_recovery` |
| robust_score | 3712.95 |
| total_delta | 1998 |
| min_hand_delta | -200 |
| count_loss_2000 | 0 |
| bust_count | 0 |
| raise_fold_big_loss_count | 0 |
| positive_seed_rate | 1.0 |
| label | `candidate` |

`c0_0024` 只能作为 holdout candidate，不能直接应用到正式 bot。

## 6. 解释

- 2.2 的新增变量可能有效降低尾部风险。
- 当前结论基于 48 个 trial 的小样本。
- 最好 candidate 可能对当前 cycle seeds 过拟合。
- 在应用任何参数前，需要 medium holdout validation。

## 7. 风险

- 小样本过拟合。
- 过度保守可能降低长期收益。
- `strong_reference_pool` 尚未经过充分 holdout 验证。
- medium holdout 可能暴露新的大亏手。
- `c0_0024` 不能直接成为正式 bot。

## 8. 下一步

- 由 Claude Code 执行 medium holdout validation。
- 不修改 `bot.py`。
- 不应用 `best_config`。
- 仅验证 top parents 与 `c0_0024` 等 risk-gate-passing candidates。
- 生成独立 holdout report。
- holdout 有安全 survivor 后，依据 `tuning/TUNING_ARCHITECTURE.md` 规划独立 safety-only calibration；后续 aggression recovery 与 long holdout 均需新的确认。
