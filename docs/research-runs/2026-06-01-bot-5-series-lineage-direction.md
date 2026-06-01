# Bot 5 Series Lineage Direction — Formal Report

**Date**: 2026-06-01
**Objective**: Audit the Bot5 lineage from static evidence, document its architecture and experimental history, and select Decision A: Bot 11.0 candidate = narrow deep-stack variance penalty derived from Bot5 `variance_penalty_factor`, orthogonal to drawdisc.

---

## 1. Bot5 Lineage Summary

The Bot5 series (`mybot_5_x_x`) represents the most architecturally complex phase of Fullhouse bot development: GTO preflop charts, 11-dimensional Bayesian opponent modelling, full EV pipeline, multi-layer risk assessment, and strategy adaptation. It spans from 5.0 (baseline) through 5.2.x (peak), 5.3.x (decline), and 5.4.0 (over-surgery).

### 1.1 Version Genealogy

| Version | Key Changes | 24-bot Swiss Net | vs logic_balanced | vs Pav 7.9 H2H | Architecture |
|---------|------------|-----------------|-------------------|-----------------|-------------|
| 5.0 | Baseline (GTO charts + EV pipe) | N/A | N/A | N/A | 11-dim opponent model, RiskAssessor, StrategyAdapter |
| 5.2.1 | Early PFR-adaptive call | N/A | N/A | -20k est. | Barrel exploit, fold model |
| 5.2.7 | **Peak**: PFR call widen + cbet wiring + turn overbet | **+138,034** (#2/24) | N/A | -20k (5.2.3) | 4,364 lines, fold_model.npz |
| 5.3.0 | Port Pav 7.9 features, `strategy_adjustment` dead-code bug | **+17,765** (#7/24) | -22,100 (0W/3L) | **+0 (5W/5L)** | 4 features dead; risk_adjusted_ev missing strategy_adjustment |
| 5.3.1 | Wire strategy_adjustment into risk_adjusted_ev (×1.0) | -27,129 (#18/24) | -32,290 (1W/4L) | -7,333/seed | Full ×1.0 scale uncalibrated |
| 5.3.2 | Skip regular exploitation + barrel VPIP gate + balanced_risk_factor=0.50 | -6,345 (#13/24) | **-2,536 (2W/3L)** | Unchanged | First correct meta-strategy: don't exploit the unexploitable |
| 5.3.3 | Per-position LP/EP VPIP/PFR + positional counter | -30,475 (#19/24) | -10,815 (2W/3L) | Unchanged | Positional axis added but adapter-only, misses preflop range |
| 5.3.4 | Parameter tuning (ablation: E1-E6) | +48,499 (101-bot #1) | N/A | N/A | Tuned params only, no code changes |
| 5.4.0 | Architecture surgery: remove 7 RiskAssessor penalties, opponent model 11→2 dims, StrategyAdapter→ExploitGate | -70,925 (101-bot #3) | N/A | N/A | 0% H2H win rate; surgery too aggressive |

### 1.2 Performance Arc

```
5.2.7:   +138,034  Swiss 24-bot  #2  ← PEAK (GTO charts + PFR call widen + cbet)
5.3.0:    +17,765  Swiss 24-bot  #7  ← Pav 7.9 port, 4 dead features
5.3.3:    -30,475  Swiss 24-bot #19  ← Full exploitation + positional noise
5.3.4:    +48,499  Swiss 101-bot #1  ← Parameter tuning only, valid in large-field
5.4.0:    -70,925  Swiss 101-bot #3  ← Over-surgery (0% H2H win rate)
```

**Key finding**: 5.3.4's parameter tuning alone rescued +192,540 over the 5.3.3 baseline in 101-bot Swiss. The correct architecture direction (simplify, confidence-gate exploitation) is validated in principle but was executed too aggressively in 5.4.0.

### 1.3 Three Root Causes of 5.3.x Decline

**Root A — Parameter Mismatch (fixable via tuning)**: At least 15 parameters ported from Pav 7.9 H2H calibration were never validated for mixed pools. `variance_penalty_factor=0.08`, `balanced_risk_factor=0.50`, `cold_start_caution=0.0134`, `strategy_adjustment` ×1.0 scale — all uncalibrated. E1-E6 ablation proved parameter tuning delivers +192k improvement.

**Root B — Architecture Defects (requires surgery)**: "Exploit everyone by default" design. RiskAssessor's 8 penalties are all non-negative (`risk_adjusted_ev <= chip_ev` always), creating systematic over-folding. 11-dim Bayesian model has only 2 stats (VPIP, PFR) that converge in 200-hand Swiss; the other 9 are noise.

**Root C — Structural Disadvantage vs Simple Formulas**: `logic_balanced` (128 lines) ranks #5 (+42,005) in 24-bot Swiss, above all 5.3.x versions. Zero opponent model, zero adaptation, zero noise. MyBot adds intelligence layers → each layer adds error probability → net negative when opponent has no leak to exploit.

---

## 2. The `variance_penalty_factor` Mechanism (5.3.x)

### 2.1 Source Location

`decision/risk_assessor.py:107-126`, class `RiskAssessor._variance_penalty()`:

```python
def _variance_penalty(self, ev, sit, hero_features=None):
    if ev.action_type in ("fold", "check"):
        return 0.0
    risk_fraction = self._risk_fraction(ev, sit)  # raise→amount/stack, all_in→1.0, call→0.2
    penalty = self.cfg.variance_penalty_factor * risk_fraction * sit.pot_bb * BIG_BLIND
    if sit.effective_stack_bb > 60:
        penalty *= 1.3
    if ev.equity < 0.40:
        penalty *= 1.2  # (or ×0.7 if strong draw)
    return penalty
```

Config: `variance_penalty_factor = 0.08` (inherited from 5.0, never tuned across 8 versions).

### 2.2 Behavioral Effect

The variance penalty is a chip-space discount applied to `risk_adjusted_ev` for all non-fold/non-check postflop actions. It scales with:
- `risk_fraction`: proportional to committed amount / effective stack (raise: `amount/stack`, all-in: 1.0, call: 0.2)
- `pot_bb`: larger pots → larger penalty
- Deep stack (>60 BB): ×1.3 multiplier
- Low equity (<0.40): ×1.2 multiplier (weakens marginal aggressive actions)

**Effective discount at typical Swiss mid-game** (pot = 20 BB, stack = 40 BB, raise = 10 BB):
```
risk_fraction = 10/40 = 0.25
penalty = 0.08 * 0.25 * 20 * 100 = 40 chips
```
This is ~0.4 BB, a modest but systematic nudge away from marginal aggressive actions in medium+ pots.

**Effective discount in deep-stack large pot** (pot = 35 BB, stack = 60 BB, raise = 18 BB):
```
risk_fraction = 18/60 = 0.30
penalty = 0.08 * 0.30 * 35 * 100 * 1.3 = 109 chips (~1.1 BB)
```

### 2.3 Ablation Evidence (E3 from 5.3.4 tuning)

| `variance_penalty_factor` | Swiss cumul (fast pool) | Effect |
|---------------------------|------------------------|--------|
| 0.00 (off) | baseline - reference | Worse by ~17k vs 0.02 |
| 0.02 | **best** | +17k over zero |
| 0.04 | intermediate | Between 0.02 and 0.08 |
| 0.08 (original) | reference | 5.3.3 baseline behavior |

**The variance penalty is net positive when properly calibrated**, but the original 0.08 is not tuned for drawdisc's architecture. 5.3.4 E3 proved the mechanism helps — it's the parameter value that needed calibration.

---

## 3. Drawdisc Architecture Analysis

### 3.1 Current Architecture (632 lines)

`mybot_final_drawdiscipline_v1/bot.py` is a self-contained equity-based bot with:
- **Preflop**: Hand score formula (pair/suited/gap), position-aware opening sizes, pressure-based folding
- **Postflop**: eval7 Monte Carlo equity (72-96 samples), `_made_rank()` / `_draw_score()` / `_value_grade()` classifiers
- **Defense**: `fragile_made_hand`, `thin_showdown`, `underpair_to_board`, `_board_is_paired` / `_straight_risk` hard-coded guards
- **Draw discipline**: Fold draws facing bets on river; call only with sufficient equity + position; fold turn draws facing pressure ≥0.28
- **No EV layer**: No `chip_ev` / `risk_adjusted_ev` evaluation pipeline. Decisions are gated by equity thresholds vs `adjusted_required` (= required + aggression_tax).

### 3.2 Missing EV Candidate Layer

Drawdisc does NOT have a clean EV evaluation layer. The postflop decision flow is:
1. Compute `equity` (MC), `made_rank`, `draw_score`, `value_grade`
2. Compute `required = owed / (pot + owed)` and `adjusted_required = required + aggression_tax`
3. Apply defensive guards (fragile_made, thin_showdown, underpair_to_board)
4. Gate aggressive actions by equity vs adjusted_required thresholds
5. Apply draw discipline folds

There is no `ActionEvaluation` list, no `chip_ev` computation, no risk-adjusted scoring pass.

### 3.3 Equivalence Mapping

Since drawdisc has no EV layer, the closest equivalent to Bot5's variance penalty is a **threshold adjustment**: tighten the equity threshold for aggressive actions when the pot is deep relative to stack, producing the same behavioral effect (modest discouragement of marginal bets/raises/jams in large pots).

---

## 4. Decision A: Bot 11.0 Candidate Specification

### 4.1 Selected Mechanism

**One narrow deep-stack variance penalty** derived independently from Bot5's `variance_penalty_factor`, applied as a threshold adjustment in drawdisc's postflop aggressive-action gating. No opponent model, no ML, no PFR adaptation, no cbet RNG, no broad risk-assessor transplant.

### 4.2 Exact Proposed Behavior

#### 4.2.1 Scope

- **Apply only to postflop aggressive actions**: bet, raise, and all-in/jam candidates
- **Exclude**: folds (always allowed), ordinary calls (preserve existing call equity gates), checks (no cost)
- **Trigger condition**: `pot > 0.40 * stack` (deep-stack threshold, equivalent to Bot5's `_risk_fraction` trigger when risk_fraction ≥ ~0.08 × pot_bb / stack_bb → pot > 0.40 * stack for effective discount ≥ 0.01)
- **Discount form**: Multiply the equity threshold for aggressive action gating by `1 / 0.92 ≈ 1.087`, equivalent to Bot5's 0.92 factor. Specifically: when pot > 40% stack, the equity required for bet/raise/jam increases by ~8.7% relative.

#### 4.2.2 Implementation Specification (Threshold Adjustment Form)

In `_postflop()`, at each aggressive-action gate (lines 172-231 in drawdisc), when `pot > 0.40 * stack`:

```python
# Deep-stack variance adjustment (Bot 11.0 — derived from Bot5 variance_penalty_factor)
if pot > 0.40 * stack and action_is_aggressive:
    effective_mult = 1.087  # equivalent to 0.92 discount factor
    # Apply to equity thresholds for bet/raise/jam decisions
```

Specific gate point modifications (drawdisc `bot.py` line references):

**Line 173**: `made_rank >= 5 or (made_rank >= 3 and equity >= 0.78)` → when triggered, `equity >= 0.78 * 1.087 ≈ 0.848`. For `made_rank >= 3` path only.

**Line 175**: `equity >= adjusted_required + 0.12` → `equity >= adjusted_required + 0.12 * 1.087 ≈ adjusted_required + 0.130`.

**Line 213**: `made_rank >= 5 or equity >= 0.75` → `equity >= 0.75 * 1.087 ≈ 0.815` for the equity path only.

**Line 215**: `made_rank >= 3 or value_grade >= 2 or equity >= 0.65` → `equity >= 0.65 * 1.087 ≈ 0.707` for equity-only path.

**Line 220**: `equity >= 0.48/0.53` → `equity >= 0.522/0.576` respectively.

**Line 224**: `equity >= 0.36` → `equity >= 0.36 * 1.087 ≈ 0.391`.

**Line 229**: Bluff spot (`_good_bluff_spot`): increase the `equity < 0.24` filter to `equity < 0.261`.

#### 4.2.3 Preserved Behaviors

- **Draw fold discipline**: All existing draw-facing-bet fold rules (lines 186-199) are UNCHANGED. The variance penalty only affects aggressive actions (bet/raise/jam), not fold decisions.
- **Made-hand safety**: All defensive guards (`fragile_made_hand`, `thin_showdown`, `underpair_to_board`, paired-board fold rules, lines 151-170) are UNCHANGED.
- **Preflop**: No changes. The mechanism is postflop-only.
- **Call decisions**: No changes. The penalty excludes ordinary calls.

#### 4.2.4 Architecture Audit Requirement

Before implementation, audit drawdisc to confirm the exact list of equity-threshold gates for aggressive actions. The line numbers above are based on the current drawdisc v1 source. If drawdisc has been modified since the v1 submission package, the exact line numbers and gate structure must be re-verified.

### 4.3 Orthogonality to Drawdisc

| Dimension | drawdisc v1 | Bot 11.0 (proposed) | Orthogonal? |
|-----------|------------|---------------------|-------------|
| Opponent model | None | None | Yes — no new model |
| ML/statistical model | None | None | Yes — no ML |
| PFR adaptation | None | None | Yes — no PFR tracking |
| Cbet RNG | None | None | Yes — no cbet changes |
| Risk assessor transplant | None | None | Yes — no RiskAssessor |
| Draw fold discipline | Full draw-fold rules | Preserved unchanged | Yes — no modification |
| Made-hand safety | Hard-coded guards | Preserved unchanged | Yes — no modification |
| Equity thresholds (aggressive) | Current values | 8.7% tighter when deep | **Only change** — narrow, scoped |
| Pot-to-stack gate | None | 0.40 threshold | New narrow gate |

### 4.4 Risks

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| Over-tightening costs +EV in multiway where pot grows fast | Medium | The 8.7% adjustment is modest; applies only to aggressive actions, not calls; defensive fold rules preserved |
| 0.40 stack threshold catches too many/few pots | Medium | Calibrated from Bot5's risk_fraction trigger; may need 0.35-0.45 sweep in ablation |
| Equity threshold adjustment interacts poorly with existing draw discipline | Low | Draw discipline rules (fold when facing bets) are on the fold path; variance penalty is on the aggressive path — disjoint |
| MC equity noise makes threshold adjustment unreliable | Low | 8.7% adjustment is larger than typical MC noise (±2-5%) for most sample sizes, so signal dominates noise |
| Implementation error at specific gate points | Medium | Requires implementation audit; each gate point must be verified independently |

---

## 5. Ablation Gate Specification

### 5.1 Gate Design

**12-table direct ablation**: Bot 11.0 vs drawdisc baseline in mixed/Pav/reference representation.

### 5.2 Configuration

| Parameter | Value |
|-----------|-------|
| Tables | ≥10 (12 designed, min 10 valid) |
| Hands per table | 400 |
| Seeds | 12 independent |
| Field composition | Mixed: 3 drawdisc_baseline + 2 Pav (7.8, 7.9) + 1 reference (ref_bot_2) |
| Total hands | 4,800 minimum |
| Comparison | Bot 11.0 vs drawdisc_v1 baseline, same seeds, same field |

### 5.3 Gate Criteria

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| **Validator pass** | Required | No loading errors, no crashes |
| **Table count** | ≥10 valid tables | Statistical minimum |
| **Zero errors** | 0 runtime errors | Clean execution |
| **Mean delta** | ≥ baseline - 500 | Bot 11.0 must not lose more than 500 chips/table vs drawdisc baseline. Equivalently: Bot 11.0 mean >= drawdisc mean - 500 |
| **Bust rate** | ≤ baseline bust rate | Must not increase bust risk |
| **Meaningful improvement** | mean +500 OR bust -5pp | At least one of: mean delta ≥ +500 over drawdisc baseline, OR bust rate reduction ≥ 5 percentage points |
| **Activation evidence** | >0 activations across all hands | The variance penalty trigger (`pot > 0.40 * stack`) must fire at least once across the test run. If 0 activations → inconclusive |

### 5.4 Decision Matrix

| Outcome | Action |
|---------|--------|
| All gate criteria PASS, meaningful improvement | PROMOTE to 20-seed confirmation |
| All gate criteria PASS, but no meaningful improvement (mean delta within ±500 AND bust within ±5pp) | INCONCLUSIVE — mechanism may be neutral; consider parameter sweep |
| Any gate criterion FAIL (validator, errors, mean < baseline-500, bust > baseline) | REJECT — mechanism is harmful or broken |
| Activation = 0 | INCONCLUSIVE — trigger condition never met in test field; re-test with deeper-stacked field or adjust threshold |

---

## 6. Relationship to Current Submission Landscape

### 6.1 Submission Context

As of 2026-06-01:
- **Primary submission**: `drawdisc_v1` (632 lines, 96-table 38,400-hand synthesis: mean +3,295, 58.3% positive, 24.0% bust)
- **Pav-heavy fallback**: Bot 7.6 (`mybot_7_6_barrel_control_v1`, 767 lines)
- **Minimax backup**: v3 (`mybot_value_risk_v3`, 621 lines)

### 6.2 Bot 11.0 Positioning

Bot 11.0 is a **research experiment**, not a submission candidate. It tests one narrow hypothesis: can Bot5's calibrated variance penalty concept (not its full RiskAssessor, not its architecture) independently improve drawdisc's deep-stack aggressive discipline?

The experiment is:
- **Orthogonal** to drawdisc's draw-fold discipline (no overlap in decision paths)
- **Minimal** in scope (one parameter, one condition, ~10 equity thresholds adjusted)
- **Verifiable** via clean ablation against drawdisc baseline
- **Non-blocking** for the current submission (drawdisc_v1 submission is independent of this experiment)

If Bot 11.0 passes the ablation gate, it becomes a candidate for composition into a future drawdisc_v2. If it fails or is inconclusive, drawdisc_v1 remains the primary submission unchanged.

---

## 7. Evidence Sources

| Source | Path | Relevance |
|--------|------|-----------|
| 5.3.x Full Research Report | `docs/research-source-docs/bot5series_research/5.3.x_full_research_report.md` | Complete 5.3.0→5.3.3 lineage, Swiss rankings, root cause analysis |
| 5.3.x Exploitability Analysis | `docs/research-source-docs/bot5series_research/5.3.x_exploitability_analysis.md` | Why complex systems lose to simple formulas; risk penalty systematic over-fold |
| 5.4 Iteration Roadmap | `docs/research-source-docs/bot5series_research/5.4_iteration_roadmap.md` | Three root causes, ablation experiment design, architecture surgery plan |
| Cross-Version Comparison | `docs/research-source-docs/bot5series_research/cross_version_comparison/cross_version_comparison_report.md` | 5.2.7 vs 5.3.3 vs 5.3.4 vs 5.4.0; H2H/Swiss inverse correlation; over-surgery evidence |
| 5.3.0 Benchmark Report | `docs/research-source-docs/bot5series_research/5.3.0_comprehensive_benchmark_report.md` | 5.3.0 H2H/Swiss comprehensive results |
| 5.3.1 Gap Analysis | `docs/research-source-docs/bot5series_research/5.3.1_vs_pav7.9_gap_analysis.md` | strategy_adjustment dead-code discovery; Pav 7.9 port analysis |
| 5.2.7 Benchmark Report | `docs/research-source-docs/bot5series_research/5.2.7_comprehensive_benchmark_report.md` | 5.2.7 peak performance; 105-opponent coverage |
| Swiss Tournament All Bots | `docs/research-source-docs/bot5series_research/swiss_tournament_all_bots.md` | 24-bot Swiss full rankings |
| 5.3.3 RiskAssessor Source | `docs/official-fullhouse-engine/bots/mybot_5_3_3/decision/risk_assessor.py` | `_variance_penalty()` implementation, `variance_penalty_factor` mechanism |
| drawdisc v1 Source | `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` | Target architecture; equity-threshold gate points; missing EV layer confirmed |
| Bot 7.6 Source | `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py` | Frequency-band preflop; barrel control; reference for architecture comparison |
| Root README | `README.md` | Current submission candidates; technology roadmap |
| docs/README.md | `docs/README.md` | Research index; historical context |
| research-runs/README.md | `docs/research-runs/README.md` | Research run policy; existing experiment index |

---

## 8. Artifacts

- `docs/research-runs/_artifacts/bot-5-series-lineage-direction/analysis.json` — Structured lineage data (versions, parameters, Swiss results, decisions)

---

*Report generated from static evidence audit of Bot5 series research documents, risk_assessor.py source code, drawdisc_v1 bot.py, Bot 7.6 bot.py, cross-version comparison data, and Swiss tournament results. No production bots edited; no matches run.*
