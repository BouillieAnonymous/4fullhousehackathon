# Kelly-Style EV Risk-Control Feasibility Study

## Metadata

- **Timestamp / timezone**: `2026-05-31 23:45 +08:00`
- **Objective**: Evaluate whether a fractional-Kelly-inspired risk system is mathematically appropriate and practically testable in the Fullhouse qualifier format, and define at most one future isolated experiment.
- **Branch and HEAD**: `main` @ `8c8e622` (Profile Bot 8.0 composition direction.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310`, local sandbox (non-Docker)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Source files inspected**:
  - `docs/official-fullhouse-engine/engine/game.py` — `PokerEngine._build_state()` schema, all constants
  - `docs/official-fullhouse-engine/sandbox/match.py` — match orchestration, `_inject_match_log`, scoring
  - `docs/official-fullhouse-engine/sandbox/runner.py` — bot execution, timeout handling
  - `docs/official-fullhouse-engine/engine/tournament.py` — Swiss pairing, standings, finalist selection
  - `docs/official-fullhouse-engine/db/schema.sql` — leaderboard schema (cumulative_delta ranking)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — current submission bot (768 lines)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — strongest objective-Swiss baseline (621 lines)
  - `docs/official-fullhouse-engine/bots/mybot_6_0_alpha/bot.py` — GTO-prior architecture (94 lines core + modules)
  - `docs/fullhouse-bot-math-zero-base-guide.zh.md` — math foundations doc, Section 4.12 Risk Control

## 1. Available State Variables at Decision Time

All values are drawn from `PokerEngine._build_state()` (`game.py:566-585`) and the bot code inspection.

### Directly Available (Engine-Provided, Exact)

| Variable | Type | Key | Notes |
|---|---|---|---|
| Hand ID | `str` | `hand_id` | Stable per hand |
| Street | `str` | `street` | `"preflop"` / `"flop"` / `"turn"` / `"river"` |
| Seat to act | `int` | `seat_to_act` | Zero-indexed |
| Pot | `int` | `pot` | Total chips in pot |
| Community cards | `[str]` | `community_cards` | 0-5 cards in string form (`"As"`, `"Kh"`, etc.) |
| Current bet level | `int` | `current_bet` | Highest bet on this street |
| Min raise to | `int` | `min_raise_to` | `current_bet + min_raise` |
| Owed (to call) | `int` | `amount_owed` | `current_bet - your_bet_this_street` |
| Can check | `bool` | `can_check` | `owed == 0` |
| Your cards | `[str]` | `your_cards` | 2 card strings |
| Your stack | `int` | `your_stack` | Remaining chips (excludes bets on this street) |
| Your bet this street | `int` | `your_bet_this_street` | Chips invested so far on this street |
| Player list | `[{...}]` | `players` | Per player: `seat`, `bot_id`, `stack`, `state`, `is_folded`, `is_all_in`, `bet_this_street` |
| Action log | `[{...}]` | `action_log` | All actions in this hand: `seat`, `action`, `amount` |
| Match action log | `[{...}]` | `match_action_log` | Cross-hand rolling log (max 200 entries, injected by match.py) |

### Derived/Estimated in Bot Code (Deterministic or Monte Carlo)

| Variable | Estimation Method | Source Function | Reliability |
|---|---|---|---|
| Hand strength (`made_rank`) | Exact from `eval7.evaluate()` | `_made_rank()` | Exact for known cards |
| Equity vs N opponents | Monte Carlo, 36-96 samples, uniform random opponent hands | `_estimate_equity()` | Noisy (sampling + uniform assumption) |
| Draw score | Exact from known cards | `_draw_score()` | Exact (flush draw, straight draw, overcards) |
| Live opponents count | Exact from player states | `_live_opponents()` | Exact |
| Board wetness | Exact from board texture | `_board_wetness()` | Exact (0-3 scale) |
| Position | Estimated from seat distance / first actor | `_position_score()` | Approximate (uses action_log heuristics) |
| Value grade | Heuristic (overpair, top pair good kicker) | `_value_grade()` | Approximate, hand-strength proxy |
| Fragile made hand | Heuristic (vulnerability detection) | `_fragile_made_hand()` | Approximate, risk proxy |
| Preflop hand score/group | Formula on rank values + suited + gap | `_preflop_score()` | Approximate (premium/strong/playable/weak) |
| Pressure (preflop) | Raise count + owed/pot ratio | `_preflop_pressure()` | Heuristic |
| Call % of stack | `owed / stack` | Inline | Exact ratio |
| Effective stack | NOT directly derived | — | Could be derived as `min(your_stack + owed, max opponent stack)`, currently unused |

### NOT Available (No Engine Exposure)

- Opponent hole cards (hidden until showdown)
- True equity (only estimated against uniform random)
- Opponent belief distributions / range estimates
- Hand number within match (available only in `hand_id` string, not as structured field)
- Match hands remaining / table horizon
- Tournament round / standings
- Starting stack of current hand (could snapshot from `hand_id`, not engine-provided)
- Blind levels (fixed at 50/100, no escalation)

### Key Engine Constants

```
SMALL_BLIND = 50
BIG_BLIND = 100
STARTING_STACK = 10,000   (100 BB)
MAX_PLAYERS = 9           (6 in qualifier format)
ACTION_TIMEOUT = 2s per decision
HANDS_PER_MATCH = 400
```

### Competition Scoring (from `tournament.py` and `schema.sql`)

- **Primary rank**: `cumulative_delta DESC` (sum of chip deltas across all matches)
- **Tiebreaker 1**: `matches_played ASC` (fewer matches = stronger)
- **Tiebreaker 2**: `best_match_delta DESC`
- **Tiebreaker 3**: `bot_id ASC` (deterministic)
- **Finalist selection**: Top 64 by cumulative chip delta
- **Format**: Swiss pairing — bots with similar cumulative delta are grouped at the same table each round. Strength of opposition increases with rank.

## 2. Classical Kelly Betting Assumptions vs. This Competition

### Classical Kelly Assumptions

The Kelly criterion (`f* = (bp - q) / b` for binary bets) assumes:

1. **Independent sequential bets**: Each betting opportunity's outcome is independent of prior outcomes.
2. **Known edge and odds**: Win probability `p` and net odds `b` are known exactly.
3. **Continuous bet sizing**: The gambler can choose any fraction `f ∈ [0, 1]` of bankroll.
4. **Single decision-maker against nature**: No adversary adjusting strategy in response.
5. **Unlimited repetition**: Bankroll compounds indefinitely; object is to maximize expected log-wealth.
6. **Bankroll elasticity**: Partial loss is possible (fractional bets); losing a bet doesn't end the game.
7. **Stationary opportunity set**: The edge and odds distribution doesn't change with bankroll size.
8. **No transaction costs**: No blinds, no antes, no forced contributions.

### Fullhouse Competition Reality

1. **Dependent sequential decisions**: Every hand's outcome changes the stack, which changes bet sizing options and opponent perception in subsequent hands. Within a hand, each street decision changes the pot size, which changes future required equity. This is a Markov decision process, not independent bets.

2. **Unknown opponent ranges — equity is estimated, not known**: `_estimate_equity()` uses 36-96 Monte Carlo samples against uniform random opponent hands. This has two error sources: (a) sampling variance (~±5-8 percentage points at 72 samples), and (b) model error from assuming uniform random opponent ranges rather than conditional ranges given observed actions. The true equity against actual opponent strategies is unknown.

3. **Discrete legal bet sizes**: Bets must be at least `min_raise_to`, in integer chip amounts, and any raise >= remaining stack becomes all-in. There is no continuous fraction-of-stack bet sizing. The action space is `{fold, check, call, raise(amount), all_in}`.

4. **Multiway pots**: With up to 6 (or 9) players, equity is non-linear in the number of opponents. Kelly assumes binary outcomes against a known distribution; multiway poker has n-player distribution with side pots, implicit collusion, and non-monotonic equity curves.

5. **Stack reset / table horizon**: Stacks carry across hands within a match (400 hands), but there is no blind escalation. The match has a fixed horizon — the objective is to maximize chip delta at hand 400, not log-wealth at infinity. After the match, stacks reset to 10,000 for the next match. This means:
   - There is no long-run bankroll compounding — only short-run (400-hand) chip accumulation.
   - The utility function is expected chip delta, not expected log-wealth.
   - In a fixed-horizon game with no compounding, Kelly-optimal sizing is not generally chip-delta-optimal.

6. **Knockout / zero-stack behavior**: When `your_stack == 0`, the bot is eliminated from the match (no further decisions). When stack < owed, the bot can only fold or call all-in. This creates a non-linear utility discontinuity: going from 1 chip to 0 chips is infinitely worse than going from 100 chips to 99 chips (loss of all future +EV opportunities in the match). Classical Kelly has no such discontinuity.

7. **Qualification ranking by chip delta, not wealth**: The tournament ranks bots by cumulative chip delta across matches. This has two implications:
   - Extreme positive outcomes are disproportionately valuable (top-heavy payout — only top 64 advance).
   - The objective function is closer to "maximize expected rank" than "maximize expected log-wealth."
   - In some regime, taking more risk for higher variance might be correct (if top-64 cutoff requires outperforming).
   - In another regime, avoiding busts (which produce -10,000 delta) might dominate.

8. **Equity-estimation uncertainty**: The Monte Carlo equity estimate `e_hat` has sampling error `σ ≈ sqrt(e(1-e)/n)`. With n=72 and e=0.5, σ ≈ 5.9pp. A "Kelly fraction" computed from `e_hat` would inherit this noise and could suggest wildly different sizing from one estimate to the next, adding variance rather than controlling it.

9. **Game-theoretic interaction**: Opponents are strategic agents who observe and adapt. A bot that always bets Kelly-sized fractions reveals its hand strength assessment and can be exploited. Kelly optimization is single-agent; poker is game-theoretic.

### What Should NOT Be Implemented

1. **Global Kelly fraction applied as constant multiplier to all bet sizes** — equivalent to tuning a single parameter; not a "Kelly system."
2. **Full-Kelly bankroll management across hands** — no compounding objective, no continuous bankroll, knockout discontinuity makes log-wealth ill-defined.
3. **Multi-street Kelly planning** — requires solving a game tree with unknown opponent strategies; computationally infeasible within 2s budget.
4. **Kelly-based preflop sizing** — preflop equity against uniform random is too coarse; preflop value derives from playability and position, not raw all-in equity.
5. **"Kelly fraction of pot" as universal sizing rule** — the bot already uses pot-fraction-based sizing; rebranding it "Kelly" adds no value.
6. **Opponent-range-aware Kelly** — requires accurate range estimation, which is the hardest part of poker AI; layering Kelly on top of noisy ranges amplifies errors.

## 3. Pragmatic Fractional-Kelly-Style Proxy

### Justification

Despite the theoretical mismatches above, one Kelly insight carries over: **when facing a positive-EV but high-variance decision, the fraction of stack risked should be bounded by the estimated edge**. This is already done qualitatively in the existing bot code (risk gates, pressure thresholds, `call_pct_stack` caps). A "Kelly-style proxy" would make this quantitative rather than threshold-based, potentially:
- Smoothing the boundary between "call" and "fold" for marginal +EV spots
- Reducing bust risk from large calls with small positive edge
- Avoiding the cliff-edge behavior of hard thresholds

### Core Formula

For a facing-bet call decision:

```
Given:
  e       = estimated equity (from Monte Carlo)
  o       = pot odds = owed / (pot + owed)
  edge    = e - o                     # raw edge over pot odds
  S       = your_stack (remaining chips)

Classical Kelly fraction for binary bet:
  f* = (b*p - q) / b   where b = pot/owed, p = e, q = 1-e
     = (e * (pot/owed) - (1-e)) / (pot/owed)
     = e - (1-e) * owed/pot

Simplified for the poker case (approximately):
  k_raw = edge / (1 - o)             # normalized edge, ∈ [0, 1] when e >= o
  k_clip = max(0.0, min(0.25, k_raw))  # fractional Kelly, capped at 25% of stack

  # Uncertainty haircut:
  k_effective = k_clip * H

  where H = 0.7  if Monte Carlo samples < 100   (estimation noise)
          = 0.5  if opponents >= 3               (multiway equity error)
          = 0.7 * 0.5 = 0.35 if both conditions hold

  # Continue gate:
  call_pct = owed / max(1, S)
  if call_pct > k_effective:
      FOLD   # risk budget exceeded; good spot but too expensive
  else:
      CALL   # risk budget accommodates this call
```

### Bet Sizing Proxy (Separate from Call Gate)

For unopened postflop value betting:

```
Given:
  edge = e - 0.5            # edge over 50% (break-even vs random)
  k_size = min(0.25, max(0.05, edge * 0.5))
  # 0.5 multiplier: fractional-half-Kelly style

  bet_amount = pot * k_size * H
  # Same H haircut as above
  # Clip: bet_amount ∈ [min_bet, min(stack, max_bet)]
  # max_bet = min(stack, pot * 1.5)  # don't overbet more than 1.5x pot
```

### Insertion Points (Independent)

The call gate and bet sizing are separable. Either can be implemented without the other.

**Call gate insertion** — in `_postflop()` (line 253 of bot 7.6), inside the `if owed > 0:` block, just before each `return {"action": "call"}`:

```python
# After computing: equity, required, adjusted_required, stack, owed, pot
# Before each call decision:
edge = equity - adjusted_required
if edge > 0:
    o = owed / (pot + owed)
    k_raw = edge / (1.0 - o)
    k_clip = max(0.0, min(0.25, k_raw))
    h = 0.7  # base
    if opponents >= 3:
        h *= 0.5
    k_eff = k_clip * h
    if owed / max(1, stack) > k_eff:
        return {"action": "fold"}  # risk budget exceeded
```

**Bet sizing insertion** — in `_bet_size()` (line 684), adding an optional Kelly-based cap:

```python
# After computing bet size from fraction:
# Apply Kelly cap if edge estimate available:
if edge is not None and edge > 0:
    k_size = min(0.25, max(0.05, edge * 0.5))
    kelly_cap = int(pot * k_size * h)
    raw = min(raw, kelly_cap)
```

### Clipping, Haircut, and Stability

| Parameter | Value | Rationale |
|---|---|---|
| `k_max` | 0.25 | Fractional quarter-Kelly — never risk >25% of remaining stack on one call |
| `k_min` | 0.05 | Floor — below this, the edge is too thin to measure reliably |
| `H_base` | 0.7 | Monte Carlo noise haircut (~5pp std error → ~30% discount) |
| `H_multiway` | 0.5 | Multiway opponent model error — equity overestimates more often |
| `H_combined` | 0.35 | Product when both conditions apply |
| `bet_cap_mult` | 1.5 | Max bet size as multiple of pot (prevents overbet-jam in marginal spots) |

### Limitations

1. **Edge estimation noise dominates**: With MC equity noise of ~±5pp, the `k_raw` value can swing by ~±0.10 between identical situations. This adds variance rather than controlling it.
2. **Threshold behavior remains**: The `k_effective` is still a threshold; the boundary is now edge-dependent rather than fixed, but still binary (call or fold).
3. **Doesn't account for future streets**: A marginally +EV call on the flop may face another bet on the turn; the Kelly proxy doesn't model this implied odds problem.
4. **No adaptation to match state**: Doesn't consider whether we need to accumulate chips (early match) or protect a lead (late match).

## 4. Comparison of Future Experiments

### Experiment A: Kelly-Style Raise Sizing in Unopened Postflop Value Spots

**Scope**: Only affects `_bet_size()` for value raises when can_check is True and equity >= 0.55.

**Expected change**: Bet sizes in value spots would be edge-proportional rather than fixed pot fractions. A 55% equity hand bets smaller than a 75% equity hand.

**Tradeoffs**:
- (+) Smooth, principled sizing — stronger hands bet bigger
- (+) Very narrow change — unlikely to break anything
- (+) Independent of call/fold decisions
- (-) Second-order effect — sizing changes matter less than decision changes
- (-) Already approximately achieved via wetness-modulated fractions

**Directory**: `mybot_8_1_kelly_sizing_v1` or `mybot_9_1_kelly_sizing_v1`

### Experiment B: Kelly-Style Continue Gate for Large Facing-Bet Calls

**Scope**: Adds a `k_effective` gate before any postflop call where `owed / stack > 0.10`.

**Expected change**: Folds some +EV-but-expensive calls that the current bot would make. The Bot 7.8 study showed the current bot already folds ALL turn/river facing-bet decisions, so this would actually *add back* selective calls only in high-edge spots.

**Tradeoffs**:
- (+) Directly addresses bust mechanism (large calls with marginal edge)
- (+) Complements existing risk gates (adds edge-awareness to call decisions)
- (+) Binary (call/fold) — easier to test and ablate than continuous sizing
- (+) Independent of barrel-control and draw-discipline mechanisms
- (-) May fold some genuinely +EV spots, reducing chip accumulation
- (-) Edge noise means some calls are incorrectly gated

**Directory**: `mybot_8_1_kelly_continue_gate_v1` or `mybot_9_1_kelly_continue_gate_v1`

**Qualification-format ablation gate**:
- Direct ablation vs Bot 8.0 baseline (or 7.6 if 8.0 not finalized)
- 10-seed strong field (Pav 7.8 + Pav 7.9 + Bot 7.0/v3 + drawdisc_v1 + ref_bot_2)
- 400 hands/seed
- **PASS if**: bust rate reduction >= 5pp AND mean delta within 10% of baseline
- **FAIL if**: mean delta drops >10% (folding too many +EV spots) OR bust rate unchanged/increased

### Experiment C: Stack-Risk Budget for All Actions

**Scope**: Global risk budget applied to every bet, raise, and call decision.

**Expected change**: Every action's sizing/continuation is capped by `k_effective * stack`.

**Tradeoffs**:
- (+) Comprehensive — covers all risk exposure
- (-) High complexity, many parameters to tune
- (-) Likely conflicts with existing risk gates in 7.6/8.0
- (-) Hard to ablate — too many interacting mechanisms
- (-) Risk of making the bot too passive

**Verdict**: NOT RECOMMENDED as first experiment. Too broad, too many parameters, too likely to interact destructively with existing mechanisms.

### Experiment D: Do Not Pursue Kelly Route

**Justification**: The theoretical mismatch between Kelly assumptions and the Fullhouse format is fundamental. The noise in equity estimation means any "Kelly fraction" is itself noisy, potentially adding variance rather than controlling it. The existing ad-hoc risk gates in the bot code (stack-to-call thresholds, pressure thresholds, fragility detection) already serve the same function without the theoretical pretense.

**Tradeoffs**:
- (+) Saves engineering effort for higher-priority mechanisms (barrel control, draw discipline)
- (+) Avoids adding a noisy layer on top of noisy inputs
- (-) Misses potential edge from principled risk budgeting
- (-) Leaves risk control as qualitative thresholds rather than quantitative edge-based decisions

### Recommendation: B (Kelly-Style Continue Gate), AFTER Bot 8.0

**Recommendation**: Experiment B — Kelly-style continue gate for large facing-bet calls.

**Reasons**:
1. The Bot 7.8 study confirmed the bot currently makes ZERO facing-bet calls on turn/river. This means a continue gate starts from a blank slate — there's no existing call behavior to break, only calls to selectively add.
2. The gate is narrow (one decision type: large calls), making ablation clean.
3. It addresses the most direct bust mechanism: calling large bets with marginal edge.
4. It's independent of the Bot 8.0 barrel-control + draw-discipline composition — it operates on a different code path (facing-bet decisions vs. unopened aggression).
5. If effective, it could reduce bust rate without sacrificing much chip accumulation (since current bot already folds these spots anyway).

**Timing**: Should wait until AFTER Bot 8.0 is finalized and confirmed. Rationale:
- Bot 8.0 changes the same `_postflop()` code region for barrel control and draw discipline
- The continue gate would need re-tuning after 8.0's decision logic changes
- Bot 8.0 is the priority: barrel control + draw discipline composition has clear evidence of value
- The Kelly experiment is speculative — don't delay 8.0 for it

**Proposed directory** (future): `docs/official-fullhouse-engine/bots/mybot_9_0_kelly_continue_gate_v1/` — Bot 9.x line, pick the next available minor version after 8.0.

## 5. Feasibility Verdict

**Verdict**: CONDITIONALLY FEASIBLE — Experiment B only, as a narrow post-8.0 exploration.

**Key formula**:

```
k_effective = min(0.25, max(0.0, (equity - required) / (1.0 - required))) * H
continue if: owed / stack <= k_effective
where H = 0.7 (base) * 0.5 (if opponents >= 3)
```

**Not feasible**: Full Kelly bankroll management, multi-street Kelly planning, Kelly-based preflop sizing, or global stack-risk budget (Experiment C). The theoretical mismatch is fundamental — chip-delta maximization ≠ log-wealth maximization in a fixed-horizon knockout format.

## Sources

- `docs/official-fullhouse-engine/engine/game.py:566-585` — `_build_state()`, the complete state schema
- `docs/official-fullhouse-engine/engine/game.py:27-30` — engine constants (SB=50, BB=100, STARTING_STACK=10000)
- `docs/official-fullhouse-engine/sandbox/match.py:219-283` — match orchestration, `run_match()`, chip delta scoring
- `docs/official-fullhouse-engine/engine/tournament.py:34-75` — `compute_standings()`, ranking by cumulative_delta
- `docs/official-fullhouse-engine/db/schema.sql:158-168` — leaderboard schema, cumulative_delta ranking
- `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py:253-363` — `_postflop()`, current decision logic
- `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py:408-465` — `_estimate_equity()`, Monte Carlo equity estimation (36-96 samples)
- `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py:114-221` — v3 `_postflop()`, baseline risk gates
- `docs/research-runs/2026-05-31-bot-7-8-facing-bet-decision.md` — Bot 7.8 study: zero facing-bet calls observed
- `docs/fullhouse-bot-math-zero-base-guide.zh.md:349-364` — Section 4.12 Risk Control, bust/tail-risk concepts
- Kelly, J. L. (1956). "A New Interpretation of Information Rate." *Bell System Technical Journal*, 35(4), 917-926.
- Thorp, E. O. (1997). "The Kelly Criterion in Blackjack, Sports Betting, and the Stock Market." In *Handbook of Asset and Liability Management*.

## Assumptions

1. Chip delta (not final stack, not log-wealth) is the correct objective function for qualifier ranking.
2. Monte Carlo equity estimates have ~±5-8pp standard error at 72-96 samples against uniform random opponent hands.
3. The bot cannot observe opponent hole cards or true equity — all equity is estimated.
4. The 400-hand match horizon is fixed; there is no blind escalation.
5. Bot 8.0 draw-discipline composition will modify `_postflop()` code paths; the Kelly gate must be re-tuned after 8.0 stabilizes.
6. The qualifier format is 6-max Swiss with top-64 advancement by cumulative chip delta.

## Next Experiment

**Experiment B**: Kelly-style continue gate for large facing-bet calls.
- **Directory**: `docs/official-fullhouse-engine/bots/mybot_9_0_kelly_continue_gate_v1/` (Bot 9.x line)
- **Baseline**: Bot 8.0 (after finalization)
- **Ablation**: 10-seed strong field, 400 hands/seed, direct comparison vs Bot 8.0
- **Gate**: bust rate reduction >= 5pp AND mean delta within 10% of baseline
- **Timing**: After Bot 8.0 is finalized and confirmed in mixed/reference fields
- **Do not proceed** if Bot 8.0 already achieves bust rate <= 10% in strong-field confirmation

## Artifacts

N/A — this is a theoretical feasibility study with code inspection only. No simulations were run.

## Reproducibility Notes

All code paths referenced are at the commit listed in Metadata. The state schema is from `PokerEngine._build_state()` line 566-585 in `game.py`. The equity estimation method is `_estimate_equity()` line 408-465 in `mybot_7_6_barrel_control_v1/bot.py`. All bot and engine code was read but not modified. The `提交/7.6-barrel-control-v1/bot.py` submission package was NOT changed.
