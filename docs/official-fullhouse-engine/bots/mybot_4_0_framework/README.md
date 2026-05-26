# MyBot 4.0 Framework

`mybot_4_0_framework` is a runnable architecture baseline for the next bot
generation. It does not replace `mybot_3_0_atlas_c`, which remains the
validated comparison candidate.

## Architecture

```text
decide(state)
  -> DecisionContext.from_state()
  -> OpponentModel.refresh(match_action_log)
  -> BasePolicy
       -> PreflopRanges
       -> EquityModel
  -> RiskPolicy
  -> Actions (legal output construction)
```

## Design Decisions

- `Config` contains tunable policy values instead of burying thresholds in
  branches.
- `DecisionContext` is the only component that reads the official state
  schema. It uses `seat_to_act`, `players`, and `action_log`; it does not rely
  on non-existent `player="hero"` or `opponents_at_table` fields.
- `OpponentModel` consumes completed hands available through the official
  `match_action_log` extension. The official runner does not send
  `hand_complete` to bots, so this avoids the integration assumption used by
  imported Pav bots.
- `PreflopRanges` is position and scenario based rather than a single hand
  score.
- `EquityModel` offers both random-opponent and weighted-range equity paths.
- `RiskPolicy` preserves the useful idea behind Strategy Atlas: it modifies a
  narrow class of risky actions after a base strategy has selected them.

## Status

This version is scaffolding with conservative initial rules. It should be
validated and benchmarked as a new experimental line, not promoted based on
architecture alone.

## Next Experiments

1. Benchmark against `mybot_3_0_atlas_c` across the existing reference and
   Pav pools, including `external_pav_skantbot7_9`.
2. Replace provisional preflop ranges with tuned charts and parameter sweeps.
3. Expand postflop range inference using `match_action_log` styles and
   current-hand aggression.
4. Add telemetry derived from the same `DecisionContext` fields used in live
   decisions.
