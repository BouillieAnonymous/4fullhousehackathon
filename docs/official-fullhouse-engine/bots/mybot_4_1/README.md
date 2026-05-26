# MyBot 4.1

## Status

Architecture baseline v2. 5-layer structured decision architecture with expanded risk controls, Bayesian opponent profiling, and Pav-level range depth.

## Changes from 4.0

- RiskPolicy: 2 → 8 rules
- OpponentProfile: 5 signals → 12 signals with Bayesian priors
- RangeModel: Pav-like range charts with villain range inference
- Street policies: single BasePolicy → Preflop/Flop/Turn/River
- New: StrategyMixer, TournamentObjective

## File

Single-file bot (`bot.py`), submission-rule compliant.
