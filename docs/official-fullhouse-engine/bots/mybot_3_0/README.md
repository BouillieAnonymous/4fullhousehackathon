# MyBot 3.0

## Status

MyBot 3.0 is currently in the design and baseline-selection phase. No `bot.py`
has been created for this version yet.

MyBot 3.0 is a new hybrid route. It does not continue the attempt to tune
MyBot 2.2 as a complete policy.

## Architecture

```text
selected profitable baseline action
        +
v22-derived safety risk evaluator
        |
        v
narrow veto controller for dangerous actions only
        |
        v
legal final action
```

The operating model is:

```text
baseline core = profit-producing policy
safety veto   = narrow protection against demonstrated catastrophic lines
```

## Why This Version Exists

MyBot 2.2 bootstrap tuning produced risk-gate-passing parents on its search
seeds, but its medium holdout failed:

| metric | `c0_0024` medium holdout | `c1_0001` medium holdout |
|---|---:|---:|
| total_delta | -81,306 | -85,507 |
| min_hand_delta | -5,869 | -4,392 |
| count_loss_2000 | 5 | 6 |
| raise_fold_big_loss_count | 6 | 6 |
| all_in_loss | 0 | 0 |

The failure forensics localized severe losses to `strong_reference_pool`,
especially large non-all-in losses and raise/fold lines. MyBot 3.0 therefore
keeps safety logic as a selective guard instead of making it responsible for
all normal profitable action selection.

## Initial Veto Scope

The first implementation is limited to four veto classes:

1. all-in call veto;
2. river polarized call veto;
3. shared-board raise veto;
4. raise-fold disaster veto.

Ordinary opens, ordinary value bets, and ordinary calls remain controlled by
the selected baseline unless a documented veto condition fires.

## Development Order

| phase | work item | output |
|---|---|---|
| 1 | Revalidate old baseline bots | `Core A` and `Core B` selection report |
| 2 | Build fixed real-loss regression corpus | hand fixtures and expected safety labels |
| 3 | Implement independent `mybot_3_0/bot.py` | baseline plus safety veto |
| 4 | Tune only veto thresholds | small candidate set |
| 5 | Run CRN A/B comparisons | paired safety/profit report |
| 6 | Run final Swiss holdout | acceptance report only |

## Protected Files

MyBot 3.0 work must not overwrite:

- `bots/mybot_2_1/bot.py`
- `bots/mybot_2_2/bot.py`
- any historical baseline bot used as a candidate core
- `engine/`
- `sandbox/`

No best configuration is applied automatically.

## Primary Documents

- `development-design-log.md`: architecture, experimental protocol and stage gates.
- `CLAUDE_PHASE1_BASELINE_REVALIDATION_PROMPT.md`: first controlled execution
  instruction for Claude Code.

## Evidence Sources

- MyBot 2.2 medium holdout:
  `../mybot_2_2/tuning/autotune_campaign_2201/medium-holdout-report.md`
- MyBot 2.2 failure forensics:
  `../mybot_2_2/tuning/autotune_campaign_2201/forensics/stage-a-failure-forensics-report.md`
- Pav `skantbot7.6` findings:
  <https://github.com/Pav1602/fullhouse-engine/blob/main/STAGE_EF_FINDINGS.md>
- Pav parameter sweep design:
  <https://github.com/Pav1602/fullhouse-engine/blob/main/harness/sweep.py>

