# MyBot 3.0 Development Design Log

## 1. Direction

MyBot 3.0 is a hybrid policy architecture:

```text
old strong baseline decides ordinary poker action
v22-derived evaluator identifies demonstrated high-risk action lines
veto controller replaces only dangerous baseline actions
```

This route replaces the previous assumption that MyBot 2.2 should be tuned
into the entire playing policy. MyBot 2.2 remains preserved as a completed
research branch and a source of safety features.

## 2. Evidence for the Architecture Change

### 2.1 MyBot 2.2 medium holdout

The safety-first tuning campaign generated 15 valid parents from 48 search
trials. Its best bootstrap candidate, `c0_0024`, had:

| metric | value |
|---|---:|
| search total_delta | 1,998 |
| search min_hand_delta | -200 |
| search count_loss_2000 | 0 |
| search bust_count | 0 |

On medium holdout seeds, the two selected candidates produced:

| candidate | total_delta | min_hand_delta | count_loss_2000 | raise_fold_big_loss_count | all_in_loss |
|---|---:|---:|---:|---:|---:|
| `c0_0024` | -81,306 | -5,869 | 5 | 6 | 0 |
| `c1_0001` | -85,507 | -4,392 | 6 | 6 | 0 |

### 2.2 Failure localization

The full-log extraction contains 18,000 hands. Severe losses were concentrated
in the strong reference pool:

| candidate | pool | hands | loss_2000 | raise_fold_big_loss | total_delta | min_hand_delta |
|---|---|---:|---:|---:|---:|---:|
| `c0_0024` | `strong_reference_pool` | 4,500 | 5 | 6 | -60,440 | -5,869 |
| `c0_0024` | `style_mix` | 4,500 | 0 | 0 | -20,866 | -1,208 |
| `c1_0001` | `strong_reference_pool` | 4,500 | 6 | 6 | -61,370 | -4,392 |
| `c1_0001` | `style_mix` | 4,500 | 0 | 0 | -24,137 | -1,448 |

Observed high-loss lines include:

```text
flop raise -> re-raise -> call -> turn call -> river fold: -5869
turn raise -> re-raise -> fold:                         -4392
river raise -> re-raise -> fold:                        -4392
multi-street calls -> river fold:                       -4699
```

In this dataset `all_in_loss = 0`. The first MyBot 3.0 implementation should
therefore prioritize high-cost non-all-in commitment and raise/fold control;
the all-in veto remains included as a regression boundary, not the primary
observed failure.

### 2.3 Pav comparison

Pav's public `skantbot7.6` route provides a useful engineering reference:

- explicit preflop ranges and action-specific branches come before tuning;
- the public sweep exposes a small set of high-leverage parameters;
- each candidate is measured on train mean, worst-opponent performance and
  unseen validation performance;
- a tuned candidate was rejected when a concrete catastrophic-hand regression
  appeared;
- the next change repaired action-line/range structure and determinism before
  accepting further tuning results.

MyBot 3.0 follows the same principle: tune only after a specific architecture
can represent the failure to be prevented.

## 3. Non-Goals

This version does not:

- tune MyBot 2.2 into a main playing policy;
- rewrite any existing baseline bot;
- change `engine/` or `sandbox/`;
- optimize against Pav as a single target;
- apply a selected config automatically;
- use Swiss standings as the tuning inner loop.

Pav-derived bots are optional members of `strong_reference_pool`, alongside
local strong historical bots.

## 4. Component Design

### 4.1 Baseline Core

Two baseline roles must be selected before the Hybrid V3 bot is implemented:

| role | definition |
|---|---|
| `Core A` | highest profit baseline that remains within explicit tail-risk limits |
| `Core B` | lowest tail-risk baseline that still preserves useful positive performance |

Initial candidates:

```text
mybot_value_risk_v3
mybot_v_final
mybot_stable_v4
mybot_final_drawdiscipline_v1
mybot_risk_v2
mybot_v_final_c
mybot_v5_candidate
mybot_v4_high_ev_guarded
mybot_v5_anti_balanced
mybot_v5_low_variance
```

Baseline files are immutable inputs. After selection, MyBot 3.0 may copy an
approved baseline policy into its independent submission file; it must never
import another bot at runtime or edit the original file.

### 4.2 Safety Evaluator

The safety evaluator is derived from MyBot 2.2's risk feature work, but it
does not choose normal actions. It returns observables such as:

```text
catastrophic_loss_risk
raise_fold_disaster_risk
shared_board_trap_risk
river_polarization_risk
all_in_call_risk
thin_value_overplay_risk
strong_hand_protection
private_contribution_score
equity_margin
showdown_value
```

The evaluator must be callable independently in regression tests so that a
fixture can report the risk fields that caused a veto or allowed an override.

### 4.3 Veto Controller

The controller receives the baseline action and safety signals:

```python
baseline_action = baseline_decide(state)
risk = v22_safety_evaluate(state)

if safety_veto_blocks(baseline_action, risk, state):
    return safe_fallback(state, baseline_action, risk)

return baseline_action
```

Initial behavior limits:

- never turn a baseline fold into aggression;
- never introduce a raise where baseline did not raise;
- only alter `call`, `raise`, or `all_in` actions identified by a narrow veto;
- return a legal action in every fallback branch;
- allow a clearly documented strong-value override only where private value and
  nut/commitment evidence are high.

### 4.4 Initial Veto Set

| veto | applies when baseline proposes | first implementation target |
|---|---|---|
| `all_in_call_veto` | call against all-in | insufficient equity margin/private made value |
| `river_polarized_call_veto` | call on river | large polarized river bet with weak private/showdown value |
| `shared_board_raise_veto` | raise | board strength is public while private contribution is weak |
| `raise_fold_disaster_veto` | raise/re-raise | proposed investment creates high escape/commitment risk |

The first patch should not veto ordinary value raises or small calls merely
because a global safety score is non-zero.

## 5. Phase Plan

### Phase 1: Baseline Revalidation

Purpose: select `Core A` and `Core B`; no hybrid bot exists yet.

Metrics:

```text
total_delta
mean_delta
median_delta
positive_rate
bust_count
collapse_count
worst_match
worst_3_average
count_loss_1000
count_loss_2000
raise_fold_big_loss_count
all_in_loss_count
error_count
timeout_count
```

Outputs:

```text
mybot_3_0/experiments/baseline_selection/
  candidate_manifest.json
  results.json
  results.csv
  baseline-selection-report.md
  selected_cores.json
```

Gate to Phase 2:

- all evaluated candidates have stable and complete results;
- selected core decisions cite the measured metrics;
- no core is selected solely by `total_delta`.

### Phase 2: Real-Loss Regression Corpus

Purpose: create fixed hand-level tests before implementing veto behavior.

Inputs:

- MyBot 2.2 Stage A full-log `big_loss_hands.json`;
- MyBot 2.2 Stage A `raise_fold_loss_hands.json`;
- prior MyBot 2.1 known loss fixtures where action states can be reconstructed;
- positive control hands with strong private value.

Fixture categories:

```text
raise_fold_big_loss
large_non_showdown_loss
river_large_bet_call_loss
all_in_call_loss_if_available
shared_board_overplay
strong_private_value_allow
```

Each fixture must record:

```text
source_match_id
source_hand_id
state_or_state_reconstruction_status
baseline_action
risk_fields
expected_veto_class
expected_action_constraint
positive_control
```

Gate to Phase 3:

- fixture format is stable;
- at least the observed raise/fold losses are represented;
- positive controls exist so safety cannot pass by folding everything.

### Phase 3: Hybrid V3 Implementation

Purpose: create `mybot_3_0/bot.py` as an independent bot.

Allowed implementation:

- embed the selected baseline core;
- implement safety evaluator and four narrow vetoes;
- add a dedicated audit/regression runner;
- preserve source baselines and MyBot 2.2 unchanged.

Gate to Phase 4:

- compilation and official validator pass;
- regression suite passes for harmful and positive-control hands;
- no long experiment is run before this gate.

### Phase 4: Veto Threshold Search

Purpose: tune only the narrow safety layer.

Maximum initial tunable set:

```text
all_in_call_risk_threshold
river_polarization_risk_threshold
shared_board_trap_threshold
raise_fold_disaster_threshold
min_equity_margin_allin_call
min_showdown_value_river_call
min_private_contribution_raise
min_strong_hand_protection_override
```

Do not tune baseline scoring, baseline raise sizing or broad action
probabilities in this phase.

### Phase 5: CRN A/B Validation

Purpose: compare each hybrid directly against its unchanged core with low
variance.

Protocol requirements:

- identical seed list for baseline and hybrid;
- identical opponent/table composition;
- stable target seat alias where the runner supports it;
- normal and seat-swapped arrangements;
- full hand ledger for finalists only;
- direct paired differences, not only independent tournament ranks.

Metrics:

```text
paired_diff_mean
paired_diff_median
per_opponent_paired_diff
count_loss_2000_diff
bust_count_diff
collapse_count_diff
raise_fold_big_loss_diff
all_in_loss_diff
positive_pair_rate
```

Candidate gate:

- no validator/runtime failures;
- regression remains passing;
- no material profit degradation against its own baseline;
- catastrophic loss metrics improve or stay no worse under fixed limits.

### Phase 6: Final Holdout

Only finalists enter larger Swiss or mixed-format evaluation.

Compare:

```text
Core A
Core B
Hybrid V3 Core A
Hybrid V3 Core B
formal MyBot 2.2
strong_reference_pool
other top local baselines
```

Final output is an acceptance report. No configuration is automatically applied.

## 6. Experimental Rules

### 6.1 Do Not Use Swiss as the Search Inner Loop

Swiss is retained for final acceptance because it resembles the event. It is
not an efficient low-noise signal for selecting veto thresholds. Threshold
search uses CRN A/B direct comparisons first.

### 6.2 Seed Discipline

Keep non-overlapping splits:

| split | purpose |
|---|---|
| baseline selection | select unchanged cores only |
| regression fixtures | fixed hand-level behavior tests |
| threshold training | choose veto thresholds |
| threshold validation | remove overfit candidates |
| final holdout | single final evaluation only |

No final-holdout result should be fed back into repeated tuning.

### 6.3 Opponent Pools

Use a diverse pool. `strong_reference_pool` may include Pav-derived bots that
pass validation, but no experiment is framed as an anti-Pav optimization.

### 6.4 Checkpoint Boundaries

Each completed execution phase may produce one commit and one push. Experiment
outputs must be committed separately from future strategy code changes.

## 7. Responsibilities

| responsibility | Codex | Claude Code |
|---|---|---|
| architecture and gates | owns | reads and follows |
| strategy code changes | owns unless explicitly delegated | must not make autonomously |
| Phase 1 baseline runner/results | reviews protocol | implements/runs under prompt |
| long experiment execution | reviews output | runs approved command |
| result interpretation | owns final technical decision | reports metrics only |
| application of candidate | only after user authorization | prohibited |

## 8. Current Next Action

Current authorized next execution stage for Claude is **Phase 1 baseline
revalidation only**.

Do not create `mybot_3_0/bot.py` until:

1. `Core A` and `Core B` are selected from recorded baseline data; and
2. the user authorizes the implementation phase.

