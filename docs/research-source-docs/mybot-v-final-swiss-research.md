# MyBot V Final Swiss Research

Date: 2026-05-18

This round continues the Fullhouse poker bot research with a Swiss-style qualifier focus. The goal is no longer broad route exploration or battle royale peak performance. The target is qualifier-style robustness: high cumulative chip delta, acceptable median, good positive rate, low bust count, and no collapse after being paired into stronger tables.

## Why Swiss Changed The Earlier Conclusion

Battle royale results rewarded versions that could spike a few huge wins in mixed pools. Swiss pairing is harsher. A bot that wins early is promoted into stronger tables, so a strategy with loose draw calls, high semi-bluff pressure, or weak tail-risk control can look good in battle royale but then lose median and positive rate in Swiss.

The earlier `mybot_v5_candidate` was strong in broad battle royale testing, but Swiss exposed weaker median and positive rate. `mybot_v5_low_variance` reduced some tail risk, but did not score enough in 9-max Swiss. `mybot_stable_v4` remained the best Swiss-style base before this round, so this experiment created three final candidates around that base rather than opening more routes.

## Created Bots

All three candidates are based on `mybot_stable_v4`.

| Bot | BOT_NAME | Design |
|---|---|---|
| `mybot_v_final_a` | `RangeFinderFinalA` | Closest to the previous recommendation. It borrows low-variance gates: tighter expensive preflop calls, tighter high-pressure draw calls, and lower weak steal frequency. |
| `mybot_v_final_b` | `RangeFinderFinalB` | More conservative. It tightens multiway marginal calls, turn/river pressure calls, weak steals, non-nut draw calls, and thin showdown calls. |
| `mybot_v_final_c` | `RangeFinderFinalC` | Slightly higher EV attempt. It allows very low-frequency semi-bluffing with strong draws only in low-pressure, heads-up or short-handed spots. |
| `mybot_v_final` | `RangeFinderFinal` | Final copied submission candidate after testing. It is a clean copy of `mybot_stable_v4` with a final BOT_NAME, because A/B/C did not beat stable_v4 overall. |

Avoided on purpose:

- No range pressure module.
- No anti-balanced trap expansion.
- No `v5_candidate` strong-draw aggression as-is.
- No runtime solver or large tree search, no file writes during gameplay, and no network calls. This is an engineering choice for this candidate; the official rules allow compliant read-only `data/` such as blueprints, weights, or equity tables when loaded at import time.

## Validator Results

All final candidates passed validator.

| Bot | Validator | Errors | Notes |
|---|---|---:|---|
| `mybot_v_final_a` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final_b` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final_c` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final` | Passed | 0 | Created after Swiss results from stable_v4 base. |

Commands:

```powershell
$env:PYTHONUTF8 = "1"
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_a\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_b\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_c\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final\bot.py --json
```

## Swiss Commands And Raw Data

Required 6-round Swiss runs:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2301 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2302 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2303 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2401 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2402 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2403 --json
```

Optional 8-round stress runs:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2501 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 8 --hands 400 --seed 2601 --json
```

Raw data:

- `docs/swiss-final-results/swiss_6max_seed2301.json`
- `docs/swiss-final-results/swiss_6max_seed2302.json`
- `docs/swiss-final-results/swiss_6max_seed2303.json`
- `docs/swiss-final-results/swiss_9max_seed2401.json`
- `docs/swiss-final-results/swiss_9max_seed2402.json`
- `docs/swiss-final-results/swiss_9max_seed2403.json`
- `docs/swiss-final-results/swiss_6max_rounds8_seed2501.json`
- `docs/swiss-final-results/swiss_9max_rounds8_seed2601.json`
- `docs/swiss-final-results/mybot_v_final_swiss_aggregate.json`
- `docs/swiss-final-results/mybot_v_final_swiss_aggregate_tables.md`

Each JSON file records every bot's `table_history`, `rank_history`, per-match delta, per-round rank movement, and errors.

Workload:

| Set | Runs | Matches | Hands |
|---|---:|---:|---:|
| Required 6-max, 3 seeds | 3 | 108 | 43,200 |
| Required 9-max, 3 seeds | 3 | 72 | 28,800 |
| Optional 6-max 8-round | 1 | 48 | 19,200 |
| Optional 9-max 8-round | 1 | 32 | 12,800 |
| Total | 8 | 260 | 104,000 |

No bot errors were reported in these Swiss runs.

## 6-Max Swiss Summary

Required 6-max: seeds `2301`, `2302`, `2303`; 36 bots; 6 rounds; 400 hands per match.

| Bot | Aggregate rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_stable_v4` | 6 | 72005 | 4000.28 | 2051.0 | 55.6% | 4 | -10000 | 35167 | -10000.00 | 28539.67 | 9.33 |
| `mybot_v_final_a` | 17 | 24057 | 1336.50 | 1292.5 | 55.6% | 6 | -10000 | 28409 | -10000.00 | 18157.67 | 14.67 |
| `mybot_v_final_b` | 19 | 23362 | 1297.89 | 480.0 | 55.6% | 6 | -10000 | 28064 | -10000.00 | 17567.00 | 15.67 |
| `mybot_v_final_c` | 16 | 25313 | 1406.28 | -10000.0 | 33.3% | 11 | -10000 | 33425 | -10000.00 | 28900.67 | 17.67 |
| `mybot_v5_candidate` | 15 | 27000 | 1500.00 | 416.5 | 50.0% | 3 | -10000 | 13392 | -10000.00 | 11930.00 | 15.00 |
| `mybot_v5_low_variance` | 7 | 67761 | 3764.50 | -3654.5 | 38.9% | 7 | -10000 | 50000 | -10000.00 | 34072.67 | 9.33 |

6-max reading:

- `mybot_stable_v4` remained the best focus candidate by cumulative delta, median, bust-adjusted profile, and average final rank.
- `mybot_v5_low_variance` was close in cumulative but had a negative median and more busts.
- `mybot_v_final_c` had high upside but unacceptable median and bust count in 6-max.
- `mybot_v_final_a` and `mybot_v_final_b` were safer in positive rate but lost too much cumulative EV compared with stable_v4.

## 9-Max Swiss Summary

Required 9-max: seeds `2401`, `2402`, `2403`; 36 bots; 6 rounds; 400 hands per match.

| Bot | Aggregate rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v_final_c` | 2 | 131501 | 7305.61 | 3809.5 | 61.1% | 7 | -10000 | 36416 | -10000.00 | 34424.00 | 8.67 |
| `mybot_stable_v4` | 5 | 103751 | 5763.94 | 3667.5 | 61.1% | 6 | -10000 | 48181 | -10000.00 | 37428.33 | 9.00 |
| `mybot_v_final_a` | 12 | 36888 | 2049.33 | 1810.0 | 50.0% | 8 | -10000 | 44970 | -10000.00 | 24626.00 | 12.00 |
| `mybot_v_final_b` | 18 | 7825 | 434.72 | -3280.0 | 38.9% | 6 | -10000 | 36032 | -10000.00 | 19557.33 | 15.33 |
| `mybot_v5_candidate` | 20 | -16718 | -928.78 | -2331.0 | 38.9% | 5 | -10000 | 21214 | -10000.00 | 14341.00 | 20.33 |
| `mybot_v5_low_variance` | 15 | 34844 | 1935.78 | -3303.0 | 38.9% | 8 | -10000 | 46649 | -10000.00 | 33297.67 | 19.33 |

9-max reading:

- `mybot_v_final_c` beat stable_v4 on cumulative in 9-max and had similar median and positive rate.
- Stable_v4 was slightly behind final_c in 9-max cumulative, but had fewer busts and far better 6-max behavior.
- `mybot_v5_candidate` failed this multi-seed 9-max Swiss set: negative cumulative, weak median, weak positive rate.
- `mybot_v5_low_variance` remained positive but did not match stable_v4 or final_c.

## Combined Required Swiss Summary

This combines the required 6-max and 9-max multi-seed runs only.

| Bot | Total cumulative | Median | Positive | Busts | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|
| `mybot_stable_v4` | 175756 | 2573.5 | 58.3% | 10 | -10000.00 | 42094.67 | 9.17 |
| `mybot_v_final_c` | 156814 | -5960.5 | 47.2% | 18 | -10000.00 | 34660.33 | 13.17 |
| `mybot_v5_low_variance` | 102605 | -3453.5 | 38.9% | 15 | -10000.00 | 43174.67 | 14.33 |
| `mybot_v_final_a` | 60945 | 1292.5 | 52.8% | 14 | -10000.00 | 29367.00 | 13.33 |
| `mybot_v_final_b` | 31187 | -2105.5 | 47.2% | 12 | -10000.00 | 25590.33 | 15.50 |
| `mybot_v5_candidate` | 10282 | -1604.0 | 44.4% | 8 | -10000.00 | 15696.33 | 17.67 |

Combined reading:

- `mybot_stable_v4` is still the clear Swiss qualifier favorite among the focus candidates.
- `mybot_v_final_c` has strong 9-max upside but collapses too often in 6-max, so it is high variance.
- `mybot_v_final_a` and `mybot_v_final_b` do not improve enough over stable_v4. Their risk gates appear to reduce chip collection more than they reduce tail risk.
- `mybot_v5_candidate` remains a battle royale artifact, not a Swiss default.

## Optional 8-Round Stress Check

The optional longer Swiss run produced useful warnings.

6-max 8-round, seed `2501`:

| Bot | Rank | Cumulative | Median | Positive | Busts | Worst-3 |
|---|---:|---:|---:|---:|---:|---:|
| `mybot_v_final_b` | 4 | 38424 | 3278.0 | 50.0% | 1 | -5679.67 |
| `mybot_stable_v4` | 5 | 31075 | 2318.0 | 62.5% | 0 | -2149.00 |
| `mybot_v5_candidate` | 7 | 29130 | -823.5 | 50.0% | 3 | -10000.00 |
| `mybot_v5_low_variance` | 16 | 3475 | -1286.0 | 37.5% | 3 | -10000.00 |
| `mybot_v_final_c` | 23 | -13522 | -85.5 | 50.0% | 2 | -8575.33 |
| `mybot_v_final_a` | 24 | -18166 | -10000.0 | 37.5% | 5 | -10000.00 |

9-max 8-round, seed `2601`:

| Bot | Rank | Cumulative | Median | Positive | Busts | Worst-3 |
|---|---:|---:|---:|---:|---:|---:|
| `mybot_v5_candidate` | 1 | 85756 | 5258.5 | 75.0% | 1 | -3380.00 |
| `mybot_v_final_b` | 3 | 56163 | -844.0 | 50.0% | 3 | -10000.00 |
| `mybot_v_final_a` | 10 | 30549 | 1929.5 | 50.0% | 2 | -9733.33 |
| `mybot_v_final_c` | 19 | 912 | 2588.0 | 62.5% | 2 | -6799.33 |
| `mybot_stable_v4` | 27 | -20575 | -3870.5 | 50.0% | 3 | -10000.00 |
| `mybot_v5_low_variance` | 8 | 38724 | 265.5 | 50.0% | 4 | -10000.00 |

Stress reading:

- The single 9-max 8-round stress seed is a warning that stable_v4 can still fail under long strong-table pressure.
- However, across all 8 runs combined, stable_v4 still had the highest total cumulative among the focus candidates.
- `final_b` is the most interesting future branch for longer Swiss endurance, but it underperformed in the required multi-seed 6-round set.

## Rank Movement

Rank histories below use `initial>round1>...>final`. Full table histories, opponents, match seeds, and deltas are in the raw JSON files.

### Required 6-Max Rank Movement

| Bot | Seed 2301 | Seed 2302 | Seed 2303 |
|---|---|---|---|
| `mybot_stable_v4` | 23>7>3>3>5>9>13 | 23>32>2>4>1>1>3 | 23>19>11>11>12>12>12 |
| `mybot_v_final_a` | 29>10>20>15>4>4>9 | 29>34>21>28>28>16>14 | 29>35>35>21>23>20>21 |
| `mybot_v_final_b` | 30>17>12>14>18>17>21 | 30>6>3>7>14>5>4 | 30>11>10>14>10>17>22 |
| `mybot_v_final_c` | 31>34>8>16>22>26>17 | 31>2>11>20>25>30>31 | 31>3>2>6>1>3>5 |
| `mybot_v5_candidate` | 27>5>5>8>13>16>20 | 27>9>7>6>5>6>5 | 27>14>13>15>19>25>20 |
| `mybot_v5_low_variance` | 28>33>7>4>9>12>16 | 28>23>8>17>11>7>2 | 28>34>34>31>8>7>10 |

### Required 9-Max Rank Movement

| Bot | Seed 2401 | Seed 2402 | Seed 2403 |
|---|---|---|---|
| `mybot_stable_v4` | 23>32>34>23>17>16>19 | 23>31>24>28>9>3>4 | 23>33>22>15>13>3>4 |
| `mybot_v_final_a` | 29>11>9>12>8>6>8 | 29>34>35>35>35>14>20 | 29>6>11>11>6>7>8 |
| `mybot_v_final_b` | 30>35>19>13>16>24>24 | 30>2>2>4>5>8>11 | 30>16>15>9>14>17>11 |
| `mybot_v_final_c` | 31>2>2>2>7>1>3 | 31>35>5>1>4>1>1 | 31>34>16>25>15>21>22 |
| `mybot_v5_candidate` | 27>7>5>11>15>18>14 | 27>11>13>22>21>23>26 | 27>23>28>30>32>24>21 |
| `mybot_v5_low_variance` | 28>10>14>3>3>3>1 | 28>33>25>29>30>31>33 | 28>3>8>8>11>18>24 |

Rank movement reading:

- Stable_v4 is not always smooth, but it recovered into high ranks in two of the three 9-max seeds and one of the three 6-max seeds.
- FinalC can promote extremely fast, but also collapses hard. That is not ideal for qualifier submission.
- FinalA has less upside than expected and still has bad collapse seeds.
- FinalB has some strong-table endurance signs, but its required-run cumulative is too low.

## StableV4 Vs Final A/B/C

| Question | Result |
|---|---|
| Did final_a improve the recommended low-variance merge? | No. It reduced chip collection and did not reduce busts enough. |
| Did final_b improve tail risk? | Partially in the optional 6-max 8-round run, but not across required multi-seed Swiss. |
| Did final_c improve cumulative? | Yes in 9-max 6-round, but it lost too much 6-max stability. |
| Did any A/B/C beat stable_v4 overall? | No. |

Conclusion: the attempted low-variance gates were too blunt, and the high-EV semi-bluff branch was too format-sensitive. Stable_v4 remains the strongest broad Swiss base.

## V5 Candidate Vs Final Candidates

`mybot_v5_candidate` should not be used as the broad qualifier bot from this evidence.

- Required 6-max: `v5_candidate` total `27000`, median `416.5`; stable_v4 total `72005`, median `2051.0`.
- Required 9-max: `v5_candidate` total `-16718`, median `-2331.0`; stable_v4 total `103751`, median `3667.5`.
- Optional 9-max 8-round: `v5_candidate` won the seed, but this conflicts with its weaker required multi-seed profile.

This is exactly why Swiss needs multi-seed testing. A single long seed can reward one variance profile, while the required six-run pool shows the broader submission risk.

## Recommendation

Best 6-max Swiss candidate:

- `mybot_stable_v4`

Best 9-max Swiss candidate:

- By cumulative only: `mybot_v_final_c`
- By qualifier submission profile: `mybot_stable_v4`

Overall recommendation:

- Submit `mybot_v_final`, which is a clean copy of `mybot_stable_v4` with `BOT_NAME = "RangeFinderFinal"`.

Reason:

- Highest combined required Swiss cumulative among focus candidates.
- Best combined median.
- Best combined positive rate.
- Better average final rank than A/B/C and v5 branches.
- Avoids the 6-max collapse pattern of final_c and the EV loss of final_a/final_b.

The final copy was created at:

`docs/official-fullhouse-engine/bots/mybot_v_final/bot.py`

## Next Research Step

The next improvement should not be a broad merge. It should be a narrow strong-table endurance study:

1. Start from `mybot_v_final`.
2. Use only 9-max 8-round Swiss seeds.
3. Study where stable_v4 collapses after promotion.
4. Test one small adjustment at a time, likely around turn/river pressure calls or post-promotion pot-control.

For now, `mybot_v_final` is the best Swiss qualifier submission candidate from this test set.
