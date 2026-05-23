# MyBot 2.1 Alpha Test Report

## Engineering checks

| Check | Result | Command | Notes |
|---|---|---|---|
| py_compile | pass | `.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m py_compile docs\official-fullhouse-engine\bots\mybot_2_1\bot.py` | No syntax errors. |
| validator | pass | `.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_1\bot.py --json` | 4/4 validator states passed. |
| forbidden keyword scan | pass | `Select-String -Path bots\mybot_2_1\bot.py -Pattern "print\(|open\(|subprocess|threading|asyncio|requests|socket"` | No matches. |

Validator actions:

```text
preflop_call_or_fold: call
postflop_can_check: check
river_facing_large_bet: fold
short_stack_all_in_decision: fold
```

## HU smoke results

| Opponent | Hands | Seed | mybot_2_1 delta | Errors | Notes |
|---|---:|---:|---:|---|---|
| `template` | 50 | 2101 | `+500` | none | No crash, timeout, illegal action, or bust. |
| `shark` | 50 | 2102 | `+320` | none | No crash, timeout, illegal action, or bust. |

## 6-max smoke result

Command:

```text
.\.venv310\Scripts\python.exe sandbox\match.py bots\mybot_2_1\bot.py bots\aggressor\bot.py bots\mathematician\bot.py bots\template\bot.py bots\shark\bot.py bots\mybot_v_final\bot.py --hands 100 --seed 3101 --json
```

| Seed | mybot_2_1 delta | Final stack | Rank signal | Errors | Notes |
|---:|---:|---:|---|---|---|
| 3101 | `-6404` | `3596` | Behind `mybot_v_final` (`+13342`) and `template` (`+5205`) | none | Did not bust; still weak in this 6-max table. |

Full deltas:

```text
mybot_2_1: -6404
aggressor: -10000
mathematician: -1813
template: +5205
shark: -330
mybot_v_final: +13342
```

## Swiss result

Command:

```text
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 2 --hands 100 --seed 3201 --bots mybot_2_1 mybot_2_0 mybot_v_final mybot_value_risk_v3 shark aggressor mathematician template --json
```

| Seed | Rounds | Hands | mybot_2_1 delta | Rank | Busts | Errors | Notes |
|---:|---:|---:|---:|---:|---:|---|---|
| 3201 | 2 | 100 | `+3783` | `2/8` | 0 | none | Behind `mybot_value_risk_v3`, ahead of `mybot_v_final`, `mybot_2_0`, and reference bots in this short pool. |

Swiss mybot_2_1 table history:

```text
round 1 seed 4202: +4761
round 2 seed 5202: -978
```

## Observed issues

- No crash, timeout, validator failure, or illegal action observed.
- 6-max smoke still shows weak chip EV versus `mybot_v_final`.
- Short Swiss is encouraging but too small to treat as strength evidence.
- 2.1 variable space reduced the immediate 6-max bust problem in this test, but still needs CRN and tuning.
- Board ownership and villain range strength are heuristic; hand-history review is needed for false folds and missed value spots.

## Recommendation

- Engineering status: pass.
- Suggested status: enter tuning, not formal submission.
- Next step: create MyBot 2.1-specific tuning space for range/price/safety parameters.
- Do not write 2.1 config into 2.0.
- Do not replace `mybot_v_final` / `mybot_value_risk_v3` as stable baselines yet.
