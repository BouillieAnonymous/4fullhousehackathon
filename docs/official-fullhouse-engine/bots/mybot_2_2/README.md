# MyBot 2.2

## Summary

MyBot 2.2 is a structural safety upgrade over MyBot 2.1. It keeps the v21 table, range, pricing, board ownership and raise commitment pipeline, then adds explicit tail-risk variables before scoring and safety filtering.

## Main changes

- `catastrophic_loss_risk`: single-hand large-loss exposure.
- `raise_fold_disaster_risk`: costly raise and re-raise exposure before a later fold or trapped stack.
- `shared_board_trap_risk`: public-board strength with low private-card contribution.
- `line_escalation_score`: delayed or suddenly enlarged villain action lines.
- `river_polarization_risk`: river large-bet pressure.
- `all_in_call_risk`: dedicated all-in qualification gate.
- `thin_value_overplay_risk`: medium made hands entering oversized pots.

## Goal

First reduce tail risk, then recover aggression through measured tuning. MyBot 2.2 is an experimental structural-safety version, not a declared final submission bot.

## Decision path

```text
v21 table / price / hand / board / range / raise commitment contexts
+ v22 line escalation context
+ v22 disaster risk context
= v22 decision vector
-> v22 action scores
-> v22 probability caps
-> v22 hard safety filter
-> existing sizing and legal action adapter
```

## Do not compare only by total_delta

Primary metrics:

- `bust_count`
- `count_loss_2000`
- `worst_min_hand_delta`
- `raise_fold_big_loss_count`
- `valid_parent_count`
- `positive_seed_rate`
- `strong_reference_pool` stability

## Short checks

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m py_compile docs\official-fullhouse-engine\bots\mybot_2_2\bot.py
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\audit_mybot_2_2_behavior.py
cd docs\official-fullhouse-engine
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_2_2\bot.py --json
```
