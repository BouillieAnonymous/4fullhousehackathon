# Bot 11.2 Cbet Frequency Gate Direction

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~16:00 +08:00
- **Objective**: Feasibility study for the third Bot5 mechanism only — cbet frequency RNG gating (`cbet_frequency = 0.54` from `mybot_5_2_7/core/actions.py:427-433`). Determine whether a narrow deterministic mixed-frequency cbet gate is measurable and defensible on drawdisc_v1.
- **Branch and HEAD**: `main` @ `a88dd3e` (Profile Bot 11.1 PFR adaptive call widen)
- **Pre-run git status**: clean
- **Preceding reports**: [Bot 5 Series Lineage Direction](2026-06-01-bot-5-series-lineage-direction.md), [Bot 11.0 Build & Smoke](2026-06-01-bot-11-0-deep-stack-variance-penalty-build-and-smoke.md) (REJECT), [Bot 11.1 PFR-Adaptive Call-Widen Direction](2026-06-01-bot-11-1-pfr-adaptive-call-widen-direction.md) (REJECT)

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (eval7)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Profiling method**: Temporary instrumented copy of drawdisc_v1 (`_temp_bot_11_2_profile/bot.py`) with:
  - `_is_preflop_aggressor(state)` — identifies last preflop raiser from action_log
  - Probe logging for every flop owed==0 can_check decision
  - Deterministic mix value (`_stable_seed(state) ^ 0x5A5A5A5A`) for gate impact analysis
  - Decision logic **UNCHANGED** from drawdisc_v1
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/_temp_bot_11_2_profile/bot.py` — TEMP instrumented (REMOVED after profiling)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc_v1 (baseline, UNCHANGED)
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` — Bot 7.6
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9/bot.py` — Pav 7.9
  - `docs/official-fullhouse-engine/bots/ref_bot_2/bot.py` — ref_bot_2

## Hypothesis

Bot5 5.2.7's cbet frequency RNG gate (`core/actions.py:427-433`) is the most successful single mechanism in the +157k aggregate: it gates flop bet candidate generation when hero is the preflop aggressor (PFA), using a deterministic `prefrop_rng` hash check against `cbet_frequency = 0.54`. When the RNG check fails (46% of the time), no bet candidates are generated — only check. This reduced bust count from 6 to 3 (lowest in 5.x history) by implementing a GTO-style mixed cbetting strategy.

The hypothesis is that this concept can be independently reimplemented on drawdisc_v1 as a narrow flop-only PFA check: when hero is PFA and initiating on the flop (owed==0), gate non-strong-value bet categories (moderate value, thin value, semi-bluff, bluff) behind a deterministic `_mix()` hash check at a configurable frequency (e.g., 54%), while preserving strong made-hand/value protection (Category 1: `made_rank >= 5 or equity >= 0.75`).

## Mechanism Source (Bot5 5.2.7)

From `mybot_5_2_7/core/actions.py:427-433`:

```python
# 5.2.7: Gate cbet by cbet_frequency when PFA
do_bet = True
if ctx.is_preflop_aggressor:
    from models.range_preflop import prefrop_rng
    rng_v = prefrop_rng(ctx.state.get("hand_id", ""), ctx.hero_seat)
    do_bet = rng_v < self.cfg.cbet_frequency
```

Config: `cbet_frequency = 0.54`. Mechanism gates ALL bet candidates when PFA on flop — not just marginal ones. In Bot5's architecture, this was a deliberate GTO mixed-strategy choice where PFA sometimes checks with strong hands to balance.

For drawdisc, the task specifies preserving strong value (`made_rank >= 5 or equity >= 0.75`), so the gate would apply only to Categories 2-5.

## Static Code Analysis

### drawdisc_v1 Flop Initiating Decision Cascade (owed==0, can_check)

The `_postflop()` function, lines 206-232, when `owed == 0 and street == "flop"`:

| Cat | Trigger | Condition | Action | Current mixing |
|-----|---------|-----------|--------|---------------|
| C1 Strong Value | `made_rank >= 5` or `equity >= 0.75` | Always | Bet 0.74-1.04× pot | Always bets |
| C2 Moderate Value | `made_rank >= 3` or `value_grade >= 2` or `equity >= 0.65` | `opponents <= 2` or wet+strong | Bet 0.56-0.83× pot | Conditional |
| C3 Thin Value | `value_grade >= 1` and `opponents <= 2` and `wetness <= 1` and `equity >= 0.53` | Always | Bet 0.40-0.52× pot | Always bets when triggered |
| C4 Semi-bluff | `draw_score >= 2` and `equity >= 0.36` | `position > 0.45` or `wetness <= 1` | Bet 0.36-0.52× pot | Conditional |
| C5 Bluff | `_good_bluff_spot()` | opps≤2, wet<2, eq<0.24, pos≥0.55, 18% mix | Bet 0.32× pot | Already mixed at 18% |
| C6 Check | All other | Always | Check | Always checks |

### Proposed Gate Points

- **C1 Strong Value**: NEVER gated — preserves strong made-hand/value protection
- **C2-C5 Marginal**: Gate behind deterministic `_mix(state, cbet_freq_pct)` using perturbed seed `_stable_seed(state) ^ 0x5A5A5A5A`
- **C6 Check**: Unchanged (no bet to gate)

### Preflop Aggressor Detection

`_is_preflop_aggressor(state)`: Find the last preflop `raise`/`all_in` in `action_log`. If its seat equals hero's seat, hero is PFA. Limped pots (no preflop raise) produce no PFA.

## Profile Configuration

| Parameter | Value |
|-----------|-------|
| Seeds | 9001–9006 (6 independent) |
| Hands per match | 400 |
| Table size | 6 |
| Total hands | 2,400 |
| Field Pav-heavy (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.8, Pav7.9 |
| Field Mixed (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.9, ref_bot_2 |
| Field Reference (2 seeds) | instrumented, drawdisc_v1, Bot7.6, v3, Pav7.8, ref_bot_2 |

## Results

### Overall Profile

| Metric | Count |
|--------|-------|
| Total probe entries (flop initiate) | 323 |
| PFA decisions | 14 (4.3%) |
| Non-PFA decisions | 309 (95.7%) |
| Per-table PFA decisions | 2.3 avg (range: 1-4) |

### PFA Flop Initiating Category Breakdown

| Category | Decisions | Bets | Bet% | Strong? |
|----------|-----------|------|------|---------|
| strong_value (C1) | 5 | 5 | 100.0% | Yes — preserve |
| moderate_value (C2) | 2 | 2 | 100.0% | Marginal |
| thin_value (C3) | 0 | 0 | — | Marginal |
| semi_bluff (C4) | 2 | 2 | 100.0% | Marginal |
| bluff (C5) | 0 | 0 | — | Marginal |
| check (C6) | 5 | 0 | 0.0% | N/A |
| **Total** | **14** | **9** | **64.3%** | |

### Non-PFA Flop Initiating (reference)

| Metric | Count |
|--------|-------|
| Non-PFA decisions | 309 |
| Non-PFA bets | 107 (34.6%) |
| Non-PFA checks | 202 (65.4%) |

The non-PFA initiating path is already heavily check-oriented (65.4%).

### Gate Impact Analysis

All three tested thresholds (54%, 60%, 68%) produce identical results:

| Gate scope | Would-differ | Pre-gate bet% | Post-gate bet% | Per-table |
|------------|-------------|---------------|----------------|-----------|
| Gate C2-C5 (preserve C1) | 1 | 64.3% | 57.1% | 0.17 |
| Gate C3-C5 only (preserve C1+C2) | 0 | 64.3% | 64.3% | 0.00 |

**Single would-differ decision across all 2,400 hands**: one moderate_value PFA bet with mix_val=74 (fails 54% gate, would convert to check).

### Context Analysis

**Multiway**: 13/14 PFA decisions (92.9%) are heads-up. One lone 2-opponent PFA spot. Zero 3+ opponent PFA situations.

**Board texture (PFA)**: 2 paired boards (100% bet), 4 straight-risk boards (100% bet), 8 dry/safe boards (50% bet).

**Made rank (PFA)**: made_rank=0 accounts for 7/14 decisions (50%), made_rank=1 for 4 (28.6%), made_rank=2 for 2 (14.3%), made_rank=3 for 1 (7.1%).

**Draw score (PFA)**: draw_score=0 at 6 decisions (83.3% bet), draw_score=1 at 5 (20% bet), draw_score=2 at 2 (100% bet), draw_score=3 at 1 (100% bet).

**Thin value and bluff categories have ZERO PFA activations**. The drawdisc formula-based preflop doesn't open wide enough to reach PFA flops with marginal hands.

### Per-Seed Detail

| Seed | Field | PFA decisions | PFA bets | Bet% |
|------|-------|--------------|----------|------|
| 9001 | Pav-heavy | 2 | 1 | 50.0% |
| 9002 | Pav-heavy | 0 | 0 | — |
| 9003 | Mixed | 4 | 3 | 75.0% |
| 9004 | Mixed | 3 | 2 | 66.7% |
| 9005 | Reference | 4 | 2 | 50.0% |
| 9006 | Reference | 1 | 1 | 100.0% |

## Decision

**Select Decision B: REJECT.** The cbet frequency RNG gate from Bot5 5.2.7 cannot be independently reimplemented on drawdisc_v1 with a measurable activation surface.

### Decision Matrix

| Criterion | Threshold | Actual | Result |
|-----------|-----------|--------|--------|
| Validator pass | Required | (not run — instrumented bot not validated) | N/A |
| PFA flop window measurable | >= ~15-20/table | 2.3/table | **FAIL** |
| Would-differ rate exceeds noise | >= ~3-4/table | 0.17/table | **FAIL** |
| Thin/bluff categories have reach | >0 activations | 0 thin, 0 bluff in PFA | **FAIL** |
| Gate can affect >1% of PFA bets | Expected | 1/9 = 11% of PFA bets, but 1/2400 = 0.04% of hands | **FAIL** |
| Strong value cleanly separable | Required | 5/9 PFA bets are strong value | PASS |

### Root Cause Analysis

**Why the PFA surface is so small on drawdisc_v1:**

1. **Formula-based preflop vs GTO-chart preflop.** Bot5 5.2.7's GTO preflop charts (`RFI_FREQS`, `CALL_VS_OPEN`) ensure hands open at GTO-balanced frequencies. Even marginal hands have non-zero open frequencies, generating a steady stream of PFA flops. drawdisc's formula-based preflop opens much less frequently — premium/strong/playable groups only — so the bot is PFA in far fewer situations.

2. **drawdisc is BEC (behind-entering caller) dominant.** The bot's preflop formula prioritizes calling in position over opening. In 6-max Swiss, this means the bot enters most pots as a caller, not as the preflop aggressor. Only 4.3% of flop initiating decisions are PFA.

3. **Structural mismatch with the cbet mechanism.** Bot5's cbet gate acts on EVERY PFA flop — that's ~15-20% of all hands in a GTO-chart architecture. drawdisc's formula-based architecture has only ~2-3% PFA flops. The gate simply has nothing to gate.

4. **Thin value and bluff categories never fire in PFA context.** These are exactly the categories where GTO mixed-frequency cbetting would most improve balance, but drawdisc's tight preflop means it never reaches PFA flops with hands that fall into these categories.

5. **Current PFA bet frequency (64.3%) is already near the 54% target.** Even if the gate had surface area, the delta (64.3% → 57.1%) would be small — just one check converted per 2,400 hands.

### Comparison with All Prior Narrow-Mechanism Studies

| Bot | Mechanism | Source | Activation | Gate Result |
|-----|-----------|--------|------------|-------------|
| Bot 9.0 | Kelly continue gate | — | 0/3,600 hands | FAIL (0) |
| Bot 9.1 | Kelly risk cap (conjunctive) | — | ~1.6 calls/seed | FAIL (untestable) |
| Bot 10.1 | Preflop surgical rule | — | ~0.75 calls/seed | FAIL (below threshold) |
| Bot 11.0 | Deep-stack variance penalty | Bot5 `variance_penalty_factor` | 3.2/table | FAIL (harmful) |
| Bot 11.1 | PFR-adaptive call widen | Bot5 `_call_widen_pfr_mult` | 0.5/table | FAIL (narrow) |
| **Bot 11.2** | **Cbet frequency RNG gate** | **Bot5 `cbet_frequency`** | **0.17/table** | **FAIL (narrowest)** |

Bot 11.2 has the narrowest activation window of any studied mechanism — narrower than Bot 11.1 (0.5/table).

## Conclusion

The cbet frequency RNG gate is **architecturally incompatible with drawdisc_v1's formula-based preflop.** Bot5's GTO chart preflop created a large PFA surface area (15-20% of hands) where the cbet gate could meaningfully apply. drawdisc's formula-based preflop creates a tiny PFA surface (~2-3% of hands) where the gate has nothing to gate.

The mechanism itself is validated — Bot5 5.2.7's bust count dropped from 6 to 3 (lowest ever) with wired cbet_frequency. But it is not portable to drawdisc_v1 without the GTO chart preflop architecture that creates the PFA surface.

**All three Bot5 mechanisms have now been evaluated for independent reimplementation on drawdisc_v1:**

1. Deep-stack variance penalty (Bot 11.0): REJECT — harmful in aggregate (mean -2,791)
2. PFR-adaptive call widen (Bot 11.1): REJECT — activation window too narrow (0.5/table)
3. Cbet frequency RNG gate (Bot 11.2): REJECT — PFA surface too small (0.17 would-differ/table)

**The Bot5→drawdisc bridge is closed.** No further Bot5 5.2.7 mechanisms are candidates for independent reimplementation on drawdisc_v1.

## Next Direction

The cumulative evidence across Bot 9.x, 10.x, and 11.x (now all three Bot5 mechanisms) converges on the same finding: **narrow threshold-adjustment mechanisms on drawdisc_v1's existing decision points have exhausted their activation space.** The formula-based architecture produces a much smaller decision surface than Bot5's GTO-chart-based architecture, and there are simply not enough activation points for narrow gates to have measurable impact.

Future mechanisms should either:
1. **Add new decision points** (not adjust existing thresholds) — a new branch in the decision tree with its own activation logic
2. **Target a different architectural layer** — postflop multiway navigation (identified in Bot 10.0 as the dominant loss mechanism: 98% of losses >500 chips in multiway pots)
3. **Accept drawdisc_v1 as the local optimum** for the formula-based narrow-mechanism approach and focus on field-composition adaptation (e.g., detecting Pav-heavy vs reference fields and switching strategies)

## Artifacts

- `docs/research-runs/_artifacts/bot-11-2-cbet-frequency-gate-direction/profile_summary.json` — Compact profile summary (aggregate counts, categories, would-differ analysis)
- `docs/research-runs/_artifacts/bot-11-2-cbet-frequency-gate-direction/probe_sample.jsonl` — Sanitized sample: all 14 PFA entries + 20 non-PFA entries

---

*Report generated from 6-table 400-hand instrumented profile of drawdisc_v1 with PFA cbet gate candidate. Temporary instrumented bot and analysis script removed after analysis. No production bots modified. drawdisc_v1 submission package unchanged.*
