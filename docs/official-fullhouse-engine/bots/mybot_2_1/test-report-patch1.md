# MyBot 2.1 Patch 1 Test Report

## Engineering Checks

| Check | Result | Notes |
|---|---|---|
| `py_compile bot.py` | pass | `docs/official-fullhouse-engine/bots/mybot_2_1/bot.py` |
| `py_compile audit script` | pass | `scripts/audit_mybot_2_1_behavior.py` |
| validator | pass | no errors, no warnings |

## Behavior Audit

Command:

```bash
python scripts/audit_mybot_2_1_behavior.py --output-prefix behavior-audit-v21-patch1
```

| Total spots | Pass | Warning | Fail |
|---:|---:|---:|---:|
| 15 | 13 | 2 | 0 |

## Patch 1 Target Checks

| Target | Before | After | Result |
|---|---:|---:|---|
| B2 final action | fold | call | fixed |
| B2 raw equity | 0.913 | 0.913 | preserved |
| B2 effective equity | 0.509 | 0.7444 | improved |
| B2 raw pressure penalty | 0.4041 | 0.3658 | lower range base |
| B2 adjusted pressure penalty | n/a | 0.1687 | strong-hand protection applied |
| D4 raise_prob_sum | 0.34 | 0.0300 | fixed |
| C1 flop half-pot narrowness | 0.819 | 0.6500 | fixed |
| C2 turn half-pot narrowness | 0.9234 | 0.7800 | fixed |
| C3 river half-pot narrowness | 1.0 | 0.8800 | fixed |
| C4 river all-in narrowness | should remain high | 1.0000 | preserved |

Remaining audit warnings:

- `A2_no_bet_strong_draw_flop`: raise confidence remains below 0.25.
- `D2_two_pair_wet_turn_can_bet`: raise confidence remains below 0.35.

## Heads-Up Smoke

| Opponent | Hands | Seed | mybot_2_1 delta | Errors |
|---|---:|---:|---:|---|
| template | 50 | 2101 | +400 | none |
| shark | 50 | 2102 | +50 | none |

## 6-Max Smoke

| Seed | Table | mybot_2_1 delta | Errors | Notes |
|---:|---|---:|---|---|
| 3101 | aggressor, mathematician, template, shark, mybot_v_final | -623 | none | no bust; mybot_v_final +2153 |

## Short Swiss

| Seed | Rounds | Hands | mybot_2_1 delta | Rank | Busts | Errors |
|---:|---:|---:|---:|---:|---:|---|
| 3201 | 2 | 100 | -12257 | 8/8 | 1 | none |

Swiss notes:

- Patch 1 fixed the targeted synthetic behavior issues.
- Short Swiss performance is still weak and includes one bust.
- This patch should not be treated as competitive improvement evidence.

## Recommendation

Patch 1 should be accepted as a behavior-risk fix: it addresses excessive range penalty, strong-hand misfolding, and missing probability caps. It is not enough to enter broad tuning as-is. Run one more focused behavior pass for draw/value betting aggression, then start limited tuning only after the remaining raise-confidence warnings are understood.
