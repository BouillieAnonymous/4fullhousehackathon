# MyBot Swiss Qualifier Simulation

Date: 2026-05-18

This report adds a Swiss-style qualifier simulation to the local Fullhouse test suite. The goal is to better approximate the real qualifier format: each match is about 400 hands, pairings are based on cumulative chip delta, and final ranking is by cumulative chip delta rather than isolated table performance.

## Simulator Design

Script:

`scripts/run_swiss_qualifier.py`

Key behavior:

- Discovers all bot directories under `docs/official-fullhouse-engine/bots/` that contain `bot.py`.
- Ensures the required pool is included: `mybot`, v5 variants, v4/v3 variants, logic bots, `shark`, `template`, `mathematician`, `ref_bot_2`, `aggressor`, and `logic_random`.
- At the start of every Swiss round, sorts bots by cumulative chip delta.
- Groups nearby scores into tables of `--table-size 6` or `--table-size 9`.
- Calls official `sandbox/match.py` for each table.
- Parses match JSON and updates each bot's cumulative chip delta.
- Tracks per-bot metrics: cumulative delta, average delta, median delta, positive rate, bust count, worst match, best match, worst-3 average, errors.
- In `--json` mode, also emits per-bot `table_history` and `rank_history`.

Important implementation detail:

- The script prefers `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` for match execution, so it can find the official local dependencies such as `eval7`.

## Commands Run

6-max:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2101
```

9-max:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201
```

Both runs used the default 33-bot pool. No bot errors were reported.

## 6-Max Swiss Results

Config: 33 bots, 6 rounds, 6-max, 400 hands, seed `2101`.

| Rank | Bot | Cumulative | Avg | Median | Positive rate | Busts | Worst-3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_range_light_v3` | 68598 | 11433.00 | 4989.5 | 66.7% | 2 | -5796.67 |
| 2 | `mybot_risk_v2` | 53985 | 8997.50 | 5916 | 50.0% | 2 | -8490.00 |
| 3 | `mybot_value_risk_v3` | 52541 | 8756.83 | 10325.5 | 83.3% | 0 | -175.33 |
| 4 | `mybot_value_v2` | 49544 | 8257.33 | 6755 | 66.7% | 2 | -5204.67 |
| 5 | `mybot_stable_v4` | 48753 | 8125.50 | 4101 | 66.7% | 0 | -2241.33 |
| 6 | `mybot_range_v2` | 38872 | 6478.67 | 3223 | 50.0% | 3 | -10000.00 |
| 7 | `mybot_balanced_exploit_v3` | 22111 | 3685.17 | -2617 | 33.3% | 2 | -7771.67 |
| 8 | `logic_texture` | 20952 | 3492.00 | 2272.5 | 50.0% | 1 | -4180.67 |
| 9 | `mybot_v5_low_variance` | 20002 | 3333.67 | 398 | 50.0% | 3 | -10000.00 |
| 10 | `logic_tuning` | 17888 | 2981.33 | 3427 | 66.7% | 1 | -4482.67 |
| 11 | `mybot_v5_candidate` | 13377 | 2229.50 | -3614.5 | 50.0% | 3 | -10000.00 |
| 12 | `logic_balanced` | 6993 | 1165.50 | -6987 | 33.3% | 3 | -10000.00 |
| 13 | `mybot_anti_balanced_v2` | 2829 | 471.50 | -5528.5 | 33.3% | 3 | -10000.00 |
| 14 | `mybot_exploit_v2` | 2086 | 347.67 | -2719 | 50.0% | 3 | -10000.00 |
| 15 | `mybot_v4_high_ev_guarded` | 925 | 154.17 | -2646.5 | 33.3% | 1 | -5850.00 |
| 16 | `mybot_v3_core` | -144 | -24.00 | -4745 | 33.3% | 2 | -9084.00 |
| 17 | `logic_exploit` | -1548 | -258.00 | -5553.5 | 33.3% | 0 | -6233.33 |
| 18 | `logic_bluff` | -1608 | -268.00 | -5474 | 33.3% | 3 | -10000.00 |
| 19 | `mybot_v5_anti_balanced` | -5910 | -985.00 | -7115.5 | 33.3% | 3 | -10000.00 |
| 20 | `logic_position` | -13557 | -2259.50 | -4659 | 33.3% | 2 | -8729.33 |
| 21 | `mybot_anti_balanced_v1` | -14240 | -2373.33 | -10000 | 33.3% | 4 | -10000.00 |
| 22 | `logic_range` | -17722 | -2953.67 | -10000 | 33.3% | 4 | -10000.00 |
| 23 | `mybot` | -24480 | -4080.00 | -10000 | 33.3% | 4 | -10000.00 |
| 24 | `mathematician` | -24624 | -4104.00 | -2368 | 0.0% | 1 | -7105.00 |
| 25 | `logic_risk` | -28667 | -4777.83 | -4550 | 16.7% | 1 | -8275.00 |
| 26 | `template` | -28825 | -4804.17 | -3775.5 | 0.0% | 1 | -7187.00 |
| 27 | `mybot_balanced_v2` | -28983 | -4830.50 | -8640 | 16.7% | 3 | -10000.00 |
| 28 | `aggressor` | -30000 | -5000.00 | -10000 | 16.7% | 5 | -10000.00 |
| 29 | `logic_pot_odds` | -30000 | -5000.00 | -10000 | 16.7% | 5 | -10000.00 |
| 30 | `shark` | -30108 | -5018.00 | -5644 | 16.7% | 2 | -8679.33 |
| 31 | `logic_value` | -38153 | -6358.83 | -7200 | 0.0% | 3 | -10000.00 |
| 32 | `ref_bot_2` | -43412 | -7235.33 | -10000 | 0.0% | 4 | -10000.00 |
| 33 | `logic_random` | -57475 | -9579.17 | -10000 | 0.0% | 5 | -10000.00 |

6-max reading:

- `mybot_value_risk_v3` and `mybot_stable_v4` are the best risk-adjusted MyBot-family results: both have high cumulative delta, good median, and 0 bust.
- `mybot_range_light_v3` ranked first by cumulative delta, but it still had 2 busts and this route had poor historical evidence. Treat it as a high-variance outlier, not a final candidate.
- `mybot_v5_low_variance` beat `mybot_v5_candidate` in cumulative delta and median, but both had 3 busts in this 6-max run.

## 9-Max Swiss Results

Config: 33 bots, 6 rounds, 9-max, 400 hands, seed `2201`.

| Rank | Bot | Cumulative | Avg | Median | Positive rate | Busts | Worst-3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_range_v2` | 82295 | 13715.83 | 12044 | 50.0% | 2 | -9498.00 |
| 2 | `mybot_stable_v4` | 76122 | 12687.00 | 11580 | 83.3% | 1 | 649.67 |
| 3 | `logic_balanced` | 73421 | 12236.83 | 14789.5 | 83.3% | 1 | 594.67 |
| 4 | `mybot_value_risk_v3` | 51329 | 8554.83 | -10000 | 33.3% | 4 | -10000.00 |
| 5 | `mybot_v4_high_ev_guarded` | 40511 | 6751.83 | 9293.5 | 83.3% | 1 | -171.67 |
| 6 | `mybot_balanced_exploit_v3` | 34449 | 5741.50 | 6090.5 | 66.7% | 2 | -4970.67 |
| 7 | `mybot_range_light_v3` | 33275 | 5545.83 | -2840 | 50.0% | 3 | -10000.00 |
| 8 | `mybot_v5_candidate` | 19358 | 3226.33 | -2724.5 | 33.3% | 1 | -6645.00 |
| 9 | `mybot_risk_v2` | 17546 | 2924.33 | 3425 | 66.7% | 2 | -5694.33 |
| 10 | `mybot_value_v2` | 15777 | 2629.50 | -8637 | 33.3% | 3 | -10000.00 |
| 11 | `mybot_v3_core` | 15387 | 2564.50 | -121 | 50.0% | 3 | -10000.00 |
| 12 | `logic_tuning` | 10444 | 1740.67 | -4050.5 | 50.0% | 2 | -9922.67 |
| 13 | `mybot_v5_low_variance` | 4641 | 773.50 | -733.5 | 50.0% | 1 | -8082.67 |
| 14 | `logic_pot_odds` | 2049 | 341.50 | -10000 | 33.3% | 4 | -10000.00 |
| 15 | `aggressor` | 0 | 0.00 | -10000 | 16.7% | 5 | -10000.00 |
| 16 | `mybot_anti_balanced_v2` | -726 | -121.00 | -4401.5 | 33.3% | 2 | -8432.00 |
| 17 | `logic_exploit` | -6906 | -1151.00 | -10000 | 33.3% | 4 | -10000.00 |
| 18 | `mybot_v5_anti_balanced` | -13003 | -2167.17 | -2909 | 50.0% | 2 | -8613.33 |
| 19 | `logic_value` | -14112 | -2352.00 | -1932.5 | 33.3% | 2 | -7759.00 |
| 20 | `mybot_anti_balanced_v1` | -14135 | -2355.83 | -10000 | 33.3% | 4 | -10000.00 |
| 21 | `logic_texture` | -14963 | -2493.83 | -2773 | 33.3% | 2 | -7821.00 |
| 22 | `mybot_balanced_v2` | -23095 | -3849.17 | -10000 | 16.7% | 4 | -10000.00 |
| 23 | `mybot` | -23355 | -3892.50 | -10000 | 16.7% | 4 | -10000.00 |
| 24 | `logic_range` | -24081 | -4013.50 | -7832 | 33.3% | 3 | -10000.00 |
| 25 | `template` | -25919 | -4319.83 | -4299.5 | 16.7% | 1 | -7728.33 |
| 26 | `ref_bot_2` | -28818 | -4803.00 | -4730.5 | 0.0% | 0 | -6249.00 |
| 27 | `logic_risk` | -29850 | -4975.00 | -5250 | 16.7% | 2 | -9033.33 |
| 28 | `logic_bluff` | -32001 | -5333.50 | -10000 | 33.3% | 4 | -10000.00 |
| 29 | `mathematician` | -33604 | -5600.67 | -4494 | 0.0% | 2 | -8512.33 |
| 30 | `mybot_exploit_v2` | -39110 | -6518.33 | -10000 | 16.7% | 5 | -10000.00 |
| 31 | `shark` | -42260 | -7043.33 | -7937.5 | 0.0% | 3 | -10000.00 |
| 32 | `logic_position` | -50666 | -8444.33 | -10000 | 0.0% | 5 | -10000.00 |
| 33 | `logic_random` | -60000 | -10000.00 | -10000 | 0.0% | 6 | -10000.00 |

9-max reading:

- `mybot_stable_v4` is the best risk-adjusted MyBot-family result: rank 2 overall, cumulative `76122`, median `11580`, positive rate `83.3%`, busts `1`, worst-3 average positive at `649.67`.
- `mybot_range_v2` ranked first by cumulative delta but has historically poor evidence and still has 2 busts. I would not resurrect it as the final candidate from one Swiss run.
- `mybot_v5_candidate` remained positive but had weak median and positive rate.
- `mybot_v5_low_variance` was safer than many high-variance branches but did not score enough in 9-max.

## Candidate Comparison

| Format | Bot | Rank | Cumulative | Median | Positive rate | Busts | Worst-3 avg | Judgment |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 6-max | `mybot_v5_candidate` | 11 | 13377 | -3614.5 | 50.0% | 3 | -10000.00 | Too volatile for Swiss. |
| 6-max | `mybot_v5_low_variance` | 9 | 20002 | 398 | 50.0% | 3 | -10000.00 | Better than candidate, but still not stable enough. |
| 6-max | `mybot_stable_v4` | 5 | 48753 | 4101 | 66.7% | 0 | -2241.33 | Best submission-style profile among these three. |
| 9-max | `mybot_v5_candidate` | 8 | 19358 | -2724.5 | 33.3% | 1 | -6645.00 | Positive cumulative, but median and positive rate are weak. |
| 9-max | `mybot_v5_low_variance` | 13 | 4641 | -733.5 | 50.0% | 1 | -8082.67 | Lower EV than candidate in 9-max. |
| 9-max | `mybot_stable_v4` | 2 | 76122 | 11580 | 83.3% | 1 | 649.67 | Clear Swiss-style favorite. |

## Table History and Rank Movement

The simulator records full `table_history` and `rank_history` for every bot when run with `--json`. These fields include:

- round number
- table index
- match seed
- opponents
- match delta
- cumulative delta after the match
- rank after every Swiss round

This is more useful than a single random battle royale table because it shows whether a bot survives promotion into stronger tables. In the Swiss results above:

- `mybot_stable_v4` survived both 6-max and 9-max strong-table pressure better than the v5 branches.
- `mybot_v5_candidate` can win points, but it did not reliably hold median performance once paired upward.
- `mybot_v5_low_variance` improved some tail-risk behavior, but in 9-max it did not collect enough chips from weaker tables.

## Recommendation

Before Swiss testing, `mybot_v5_candidate` was the best broad battle-royale candidate. After Swiss testing, I no longer recommend it as the default qualifier submission.

Current Swiss-style recommendation:

1. Use `mybot_stable_v4` as the base for `mybot_v_final`.
2. Consider borrowing only small pieces from `mybot_v5_low_variance`, especially tighter draw-call and weak-steal gates.
3. Do not switch wholesale to `mybot_v5_low_variance`: it was better than `v5_candidate` in 6-max, but weaker in 9-max.
4. Do not use `mybot_v5_anti_balanced` as a broad qualifier bot: its specialized anti-balanced logic did not hold up in Swiss pools.
5. Keep range variants as research artifacts only. Swiss did produce high finishes for `range_v2`/`range_light_v3`, but those routes have too much historical bust risk to trust as final without more seeds.

## Next Step

Yes, the next engineering step should be to create `mybot_v_final`.

Recommended merge plan:

- Base: `mybot_stable_v4`
- Add from `mybot_v5_low_variance`:
  - tighter playable preflop calls in expensive spots
  - lower weak steal frequency
  - stricter draw calls under pressure
- Avoid:
  - `mybot_v5_candidate` strong-draw aggression as-is
  - anti-balanced trap expansion
  - range pressure modules

This should target the actual Swiss qualifier objective: high cumulative chip delta without collapsing when paired into stronger tables.
