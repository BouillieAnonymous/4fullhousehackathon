# MyBot 2.0 Alpha Test Report

## Git

- Branch: `main`
- Commit hash: `aa0f5a8`
- Commit checked: `aa0f5a8 Add MyBot 2.0 continuous decision engine`
- Git status before report: clean, up to date with `origin/main`

## Engineering checks

| Check | Command | Result | Notes |
|---|---|---|---|
| py_compile | `.\.venv310\Scripts\python.exe -m py_compile bots\mybot_2_0\bot.py` | pass | No syntax errors. |
| validator | `.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_0\bot.py --json` | pass | 4/4 validator states passed; no warnings or errors. |
| forbidden keyword scan | `Select-String -Path bots\mybot_2_0\bot.py -Pattern "print\(|open\(|subprocess|threading|asyncio|requests|socket"` | pass | No matches. |

Validator detail:

```text
preflop_call_or_fold: call, passed
postflop_can_check: check, passed
river_facing_large_bet: call, passed
short_stack_all_in_decision: fold, passed
```

## Heads-up smoke tests

| Opponent | Hands | Seed | Result | Errors | Notes |
|---|---:|---:|---|---|---|
| `template` | 100 | 3001 | `mybot_2_0` delta `+3400` | none | No crash, timeout, illegal action, or `-10000`. |
| `shark` | 100 | 3002 | `mybot_2_0` delta `+6544` | none | No crash, timeout, illegal action, or `-10000`. |
| `aggressor` | 100 requested / 2 played | 3003 | `mybot_2_0` delta `+10000` | none | Opponent busted in 2 hands; no `mybot_2_0` errors. |
| `mathematician` | 100 | 3004 | `mybot_2_0` delta `+3199` | none | No crash, timeout, illegal action, or `-10000`. |

Heads-up smoke result: engineering-stable and profitable in this small smoke set. The compact match JSON does not expose full action frequencies, but no bot errors were reported.

## 6-max sanity tests

| Seed | Table | mybot_2_0 delta | mybot_2_0 rank | Baseline comparison | Notes |
|---:|---|---:|---:|---|---|
| 3101 | `mybot_2_0`, `shark`, `aggressor`, `mathematician`, `template`, `mybot_v_final` | `-10000` | tied last, 5/6-6/6 | `mybot_v_final` `+12142`; gap vs `mybot_v_final`: `-22142` | `mybot_2_0` busted; no bot errors. |
| 3102 | `mybot_2_0`, `mybot_value_risk_v3`, `mybot_v_final`, `shark`, `aggressor`, `template` | `-10000` | tied last, 5/6-6/6 | `mybot_value_risk_v3` `+22962`; `mybot_v_final` `+288`; gaps: `-32962` and `-10288` | `mybot_2_0` busted; no bot errors. |

Action-frequency diagnostic from deterministic replays:

| Seed | Bust hand | mybot_2_0 actions | Street actions | Explicit all_in actions | Notes |
|---:|---:|---|---|---:|---|
| 3101 | 4 | `call: 9`, `check: 6`, `fold: 2`, `raise: 2` | `preflop: 8`, `flop: 5`, `turn: 4`, `river: 2` | 0 | Early bust without explicit `all_in`; likely high-pressure call/sizing exposure. |
| 3102 | 0 | `call: 2`, `raise: 1` | `preflop: 2`, `flop: 1` | 0 | Busted immediately; no explicit `all_in`, so stack loss likely came through call/raise legalization and safety weakness. |

## Short Swiss sanity

| Seed | Rounds | Hands | mybot_2_0 delta | Rank | Busts | Notes |
|---:|---:|---:|---:|---:|---:|---|
| 3201 | 2 | 100 | `-20000` | 66/67 | 2 | `mybot_2_0` was included; clear bottom cluster; average `-10000`. |
| 3202 | 2 | 100 | `-20000` | 66/67 | 2 | `mybot_2_0` was included; clear bottom cluster; average `-10000`. |
| 3203 | 2 | 100 | `-20000` | 66/67 | 2 | `mybot_2_0` was included; clear bottom cluster; average `-10000`. |

Swiss script discovery: `mybot_2_0` is present in the Swiss output, so no manifest or hardcoded-list issue was observed.

## Observed issues

- Crash / timeout / illegal action: none observed.
- Validator errors: none.
- Forbidden runtime pattern scan: none.
- Overfold: not supported by these results; action diagnostic did not show excessive fold count.
- Overcall: likely. In seed 3101, `call` was 9 of 19 recorded actions before bust; in seed 3102, the bot busted on hand 0 after 2 calls and 1 raise.
- Overraise: not frequent by count, but the current raise/sizing line can still create high stack exposure before safety blocks it.
- All-in frequency: explicit `all_in` actions were 0 in the two 6-max diagnostic replays, but the bot still reached stack 0. This points to implicit all-in by call/raise or insufficient stack-risk filtering.
- River missed draw behavior: insufficient hand-level detail from this test set to isolate; seed 3101 had 2 river actions before bust.
- Board-only strong hand risk: not directly isolated by aggregate tests; should be checked with hand-history replay once action probability logging exists on simulator side.
- Main strategic failure: heads-up smoke looks stable, but multiway/Swiss stability is poor. The current 2.0-alpha policy is not yet safe enough for 6-max pools.

## Recommendation

- Engineering status: pass.
- Strategy status: needs tuning before larger validation.
- Code fix needed now: no clear engineering bug found; do not change strategy code based on these tests alone.
- Can enter next parameter-tuning round: yes, but start with safety and pressure controls before EV-oriented sweep.
- Suggested first parameter changes:
  - Lower `temperature` from `0.62` toward `0.45-0.52`.
  - Lower `max_raise_prob` from `0.34` toward `0.18-0.24`.
  - Lower `max_bluff_prob` from `0.08` toward `0.03-0.05`.
  - Increase `fold_w_risk`, `fold_w_pressure`, and `fold_w_stack_risk`.
  - Make `call_w_risk`, `call_w_pressure`, and `call_w_stack_risk` more negative.
  - Increase `safety_allin_buffer` from `0.055` toward `0.09-0.12`.
  - Lower `safety_max_stack_risk_air` and `safety_max_stack_risk_marginal`.
  - Reduce `size_medium` and `size_large` until 6-max busts disappear in short CRN tests.
  - Add simulator-side action probability logging for bust hands; keep `bot.py` silent.
