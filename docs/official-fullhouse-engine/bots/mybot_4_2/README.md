# MyBot 4.2

## Status

Bugfix release. Three core fixes on top of 4.1 architecture:
1. StrategyMixer now actually re-samples actions
2. OpponentModel statistical collection fixed
3. RiskPolicy recalibrated — removed broken guards, fixed preflop equity

Target: rf_big_loss ≤ 15 (from 27), Pav latest td ≥ -30k (from -56k).
