# MyBot Final Strong-Table Endurance Study

Date: 2026-05-18

This study is a narrow Swiss qualifier follow-up. It does not create broad new strategy routes. It starts from `mybot_v_final` and tests only three small hypotheses about why the bot can collapse after promotion into stronger Swiss tables.

Important context:

- The previous `mybot_v_final` was a clean copy of `mybot_stable_v4`.
- Existing Swiss JSON before this study therefore contains `mybot_stable_v4`, not `mybot_v_final`.
- For historical collapse analysis, `mybot_stable_v4` is treated as the equivalent old final.
- The available Swiss JSON has table history and rank history, but not street-by-street hand history. So the collapse analysis can identify when and against whom collapses happened, but cannot prove whether the exact hand-level cause was turn/river pressure, draw calls, or thin value.

## Historical Collapse Analysis

Existing equivalent final data showed three common patterns:

1. Sudden busts, not slow bleed.
   Most collapse events were single-match `-10000` deltas rather than a long sequence of small losses.

2. Some collapses happened after promotion.
   Examples:
   - `swiss_6max_seed2301`: rank `23>7>3`, then round 3 `-10000` at a top table, followed by more busts in rounds 5 and 6.
   - `swiss_6max_seed2302`: recovered from an early bust to rank 1, then took a late `-8504` at table 1.
   - `swiss_9max_rounds8_seed2601`: after reaching mid-table ranks, it took repeated `-10000` results in rounds 5, 6, and 7.

3. Opponent pools in collapse rounds were usually strong or volatile.
   Collapses often occurred against mixes of MyBot variants, range/light variants, value/risk variants, and aggressive logic bots.

What cannot be concluded from current JSON:

- We cannot confirm that any specific collapse was caused by a turn/river call.
- We cannot confirm that a draw call or thin value bet caused a bust.
- To prove that, the next tool would need hand-history logging with street, board, action, pot size, equity estimate, and final showdown.

## Created Narrow Branches

All branches were copied from the previous `mybot_v_final`.

| Bot | BOT_NAME | Scope |
|---|---|---|
| `mybot_final_pressure_v1` | `RangeFinderPressureV1` | Only changes turn/river facing-bet call gates. It folds more one-pair, weak two-pair, and non-nut made hands under high pressure. No preflop changes and no bluff changes. |
| `mybot_final_potcontrol_v1` | `RangeFinderPotControlV1` | Only changes no-bet postflop betting. It reduces thin value, marginal protection, and draw-driven betting while preserving clear strong-hand value. |
| `mybot_final_drawdiscipline_v1` | `RangeFinderDrawDisciplineV1` | Only changes high-pressure draw calls. Low-pressure strong draws can continue, but multiway, turn, river, and non-nut draw calls are stricter. No new semi-bluff aggression was added. |

After testing, `mybot_final_drawdiscipline_v1` met the replacement standard. `mybot_v_final` was updated to use the draw-discipline logic while keeping `BOT_NAME = "RangeFinderFinal"`.

## Validator Results

All branches passed validator.

| Bot | Validator | Errors |
|---|---|---:|
| `mybot_final_pressure_v1` | Passed | 0 |
| `mybot_final_potcontrol_v1` | Passed | 0 |
| `mybot_final_drawdiscipline_v1` | Passed | 0 |
| updated `mybot_v_final` | Passed | 0 |

## Swiss Commands

Mandatory 6-max tests:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2701 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2702 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2703 --json
```

Extended 6-max tests:

```powershell
--seed 2704
--seed 2705
--seed 2706
--seed 2707
--seed 2708
--seed 2709
--seed 2710
```

9-max stress:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 8 --hands 400 --seed 2801 --json
```

Workload:

| Set | Runs | Matches | Hands |
|---|---:|---:|---:|
| 6-max 8-round, seeds 2701..2710 | 10 | 560 | 224,000 |
| 9-max 8-round, seed 2801 | 1 | 40 | 16,000 |
| Total | 11 | 600 | 240,000 |

Raw and aggregate data:

- `docs/swiss-endurance-results/swiss_6max_rounds8_seed2701.json` through `swiss_6max_rounds8_seed2710.json`
- `docs/swiss-endurance-results/swiss_9max_rounds8_seed2801.json`
- `docs/swiss-endurance-results/mybot_final_endurance_aggregate.json`
- `docs/swiss-endurance-results/mybot_final_endurance_tables.md`

The raw JSON includes every bot's `table_history`, `rank_history`, round number, table index, opponents, match delta, cumulative delta after each match, and errors.

## 6-Max 8-Round Swiss Results

Main result: seeds `2701..2710`, 40-bot default pool, 8 rounds, 400 hands per match.

| Bot | Rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_final_drawdiscipline_v1` | 1 | 349520 | 4369.00 | 504.5 | 51.2% | 16 | -10000 | 42956 | -10000.00 | 41001.67 | 7.90 |
| `mybot_final_potcontrol_v1` | 7 | 198382 | 2479.78 | 1026.0 | 52.5% | 23 | -10000 | 43376 | -10000.00 | 32364.33 | 13.80 |
| `mybot_final_pressure_v1` | 15 | 101383 | 1267.29 | -781.0 | 47.5% | 21 | -10000 | 34365 | -10000.00 | 31062.00 | 15.90 |
| old `mybot_v_final` | 18 | 70023 | 875.29 | -821.5 | 46.2% | 28 | -10000 | 28345 | -10000.00 | 25659.67 | 17.30 |

6-max reading:

- `drawdiscipline_v1` is the clear winner.
- It improved cumulative by `+279497` over the old final across 10 seeds.
- Median improved from `-821.5` to `504.5`.
- Bust count improved from `28` to `16`.
- Average final rank improved from `17.30` to `7.90`.
- Worst-3 stayed at `-10000`, so the branch does not eliminate all tail risk, but it reduces the frequency and improves recovery.

## 9-Max Stress Result

Stress result: seed `2801`, 40-bot default pool, 8 rounds, 400 hands per match.

| Bot | Rank | Cumulative | Avg/match | Median | Positive | Busts | Worst-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_final_pressure_v1` | 1 | 113718 | 14214.75 | 16041.0 | 75.0% | 2 | -5958.00 | 1.00 |
| `mybot_final_potcontrol_v1` | 6 | 46715 | 5839.38 | -837.5 | 50.0% | 3 | -10000.00 | 6.00 |
| `mybot_final_drawdiscipline_v1` | 10 | 26354 | 3294.25 | 3200.0 | 62.5% | 3 | -10000.00 | 10.00 |
| old `mybot_v_final` | 38 | -44202 | -5525.25 | -10000.0 | 25.0% | 5 | -10000.00 | 38.00 |

9-max reading:

- `pressure_v1` had the best single 9-max stress result.
- `drawdiscipline_v1` still clearly beat old final: positive cumulative, positive median, better positive rate, fewer busts.
- Since 6-max Swiss is the main target in this study, pressure_v1 is interesting but does not replace final here.

## Rank Movement

6-max rank movement, seeds `2701..2710`:

| Bot | Rank histories |
|---|---|
| old `mybot_v_final` | 32>17>24>22>23>15>10>8>8; 32>37>7>18>11>9>5>8>5; 32>9>22>29>29>21>22>23>26; 32>14>27>13>21>27>32>24>29; 32>36>38>29>34>33>38>36>31; 32>18>21>31>12>16>21>16>12; 32>40>40>30>15>17>27>29>29; 32>38>21>26>22>25>14>15>18; 32>1>1>5>4>7>10>9>5; 32>13>26>5>6>8>10>10>10 |
| `pressure_v1` | 22>11>6>11>6>11>11>15>11; 22>15>15>16>16>21>19>15>15; 22>22>5>7>5>3>2>3>5; 22>2>6>10>4>5>6>10>11; 22>9>6>8>8>8>4>5>7; 22>37>13>20>30>34>36>34>36; 22>5>5>8>9>13>16>23>30; 22>19>24>23>14>5>6>12>9; 22>13>17>17>18>3>5>6>9; 22>23>34>35>18>20>16>21>26 |
| `potcontrol_v1` | 21>2>9>7>9>12>16>12>10; 21>16>22>15>22>24>27>33>27; 21>1>3>9>10>11>5>8>4; 21>4>10>15>12>3>4>4>2; 21>34>36>33>37>22>20>29>30; 21>36>32>33>22>19>10>12>16; 21>37>3>14>3>2>2>2>2; 21>13>11>19>27>15>10>13>15; 21>33>28>20>29>34>28>20>20; 21>24>13>7>7>10>8>14>12 |
| `drawdiscipline_v1` | 20>14>10>18>22>31>27>17>14; 20>1>1>1>2>1>1>3>4; 20>11>24>31>34>28>7>10>14; 20>18>1>4>5>8>11>15>18; 20>33>8>9>16>7>5>8>10; 20>20>17>11>5>3>5>2>1; 20>9>10>17>8>8>7>11>8; 20>21>1>1>1>2>2>1>2; 20>17>30>28>26>12>3>3>6; 20>2>7>2>2>1>1>2>2 |

Rank movement reading:

- Old final had several unrecovered runs ending in the 20s and 30s.
- `drawdiscipline_v1` still has bad seeds, but it also has repeated promotion-and-survival patterns ending in ranks `1`, `2`, `4`, `6`, `8`, and `10`.
- It is not a single-seed spike: it finished in the top 10 in 6 of 10 seeds and won the aggregate.

## Final Decision

Replacement standard:

1. 6-max cumulative not meaningfully lower than final: passed.
2. Median higher or not lower: passed.
3. Bust count lower: passed.
4. Worst-3 average improved: not passed; both still hit `-10000`.
5. Rank movement more stable: passed on average final rank and top-10 frequency.
6. Not only one seed: passed across 10 seeds.

Decision:

- `mybot_final_drawdiscipline_v1` is worth replacing the old final.
- `mybot_v_final` has been updated to use the draw-discipline logic.
- `pressure_v1` is worth keeping as a future 9-max pressure branch, but it should not replace final yet because 6-max is the main target.
- `potcontrol_v1` improved over old final but was dominated by drawdiscipline_v1 in cumulative and average final rank.

Current final submission candidate:

`docs/official-fullhouse-engine/bots/mybot_v_final/bot.py`

with:

`BOT_NAME = "RangeFinderFinal"`

## Next Step

The next narrow study should use hand-history logging rather than another blind parameter tweak. The biggest remaining unknown is whether the remaining `-10000` tails are:

- unavoidable all-in variance;
- turn/river bluff-catch leaks;
- draw discipline still too loose in specific boards;
- value/protection sizing pushing marginal hands into large pots.

Without street/action logs, further diagnosis would be guesswork.
