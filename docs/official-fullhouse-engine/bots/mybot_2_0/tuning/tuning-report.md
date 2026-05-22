# MyBot 2.0 Parameter Tuning Report

## Run configuration

- Trials requested: `30`
- Trials completed: `30`
- Sampler seed: `9001`
- Quick mode: `True`
- Direct 6-max hands: `100`
- Swiss seeds: `3201, 3202, 3203`
- Swiss rounds/hands: `2` rounds x `100` hands
- Keep top in report: `5`
- Elapsed seconds: `2296.55`

## Objective

```text
score = mean_delta + 0.5 * median_delta + 0.35 * worst_delta
        - 12000 * bust_rate
        - 20000 * error_count
        - 6000 * negative_10000_count
```

## Best trial

- Trial: `0007`
- Score: `-37325.0`
- mean_delta: `-8854.0`
- median_delta: `-6942`
- worst_delta: `-20000`
- bust_count: `4`
- bust_rate: `0.5`
- negative_10000_count: `2`
- error_count: `0`

Best searched params:

```json
{
  "call_w_pressure": -0.85,
  "call_w_risk": -0.85,
  "call_w_stack_risk": -1.15,
  "fold_w_pressure": 1.1,
  "fold_w_risk": 1.55,
  "fold_w_stack_risk": 1.5,
  "max_bluff_prob": 0.02,
  "max_raise_prob": 0.24,
  "safety_allin_buffer": 0.08,
  "safety_max_stack_risk_marginal": 0.24,
  "size_large": 0.75,
  "temperature": 0.5
}
```

## Top 5 trials

| Rank | Trial | Score | Mean | Median | Worst | Busts | -10000 count | Errors |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0007 | -37325.0 | -8854.0 | -6942 | -20000 | 4 | 2 | 0 |
| 2 | 0011 | -37891.6 | -8430.6 | -5922 | -20000 | 5 | 2 | 0 |
| 3 | 0002 | -39518.4 | -518.4 | -10000 | -20000 | 6 | 3 | 0 |
| 4 | 0024 | -45534.6 | -9534.6 | -10000 | -20000 | 4 | 3 | 0 |
| 5 | 0004 | -46571.2 | -9071.2 | -10000 | -20000 | 5 | 3 | 0 |

## Files

- `trials.jsonl`: full trial records.
- `summary.csv`: objective-sorted summary.
- `best_config.json`: best config payload; this is not written back to `bot.py`.
- `tuning-report.md`: this report.

## Notes

- The script does not modify `engine/`, `sandbox/`, old bots, or canonical `mybot_2_0/bot.py`.
- Temporary trial bot directories are removed after each trial so Swiss discovery is not polluted by previous trials.
- `best_config.json` is the handoff artifact for review before any later manual bot.py update.
