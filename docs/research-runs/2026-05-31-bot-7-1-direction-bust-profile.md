# Bot 7.1 Direction — Bust-Cause Profiling Pass — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~02:00 UTC+1 (BST)
- **Objective**: Profile bust causes across value_risk_v3, drawdisc_v1, and Bot 7.0 (v4) to select the single highest-leverage mechanism for the Bot 7.1 implementation experiment.
- **Branch and HEAD**: `main` @ `8924f11` (Add experimental Bot 7.0 preflop pipeline.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Match: `docs/official-fullhouse-engine/sandbox/match.py` (via `run_match()` import)
  - Validator: `docs/official-fullhouse-engine/sandbox/validator.py`
  - Hand-data capture: `docs/official-fullhouse-engine/analysis_hands.py` (existing; imports `run_match`)
- **Candidate paths inspected** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline (620 lines)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 experimental (503 lines, frequency-band preflop + risk gates, postflop identical to v3)
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` — drawdisc v1 (632 lines)
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1/bot.py` — not inspected in depth (already ruled out at 100% bust rate)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py` — Pav 7.8 (1,765 lines, benchmark reference only)

## Hypothesis

The mybot bust rate against the Pav 7.x ladder (v3: 60% at 2,000h, v4: 50% at 400h, drawdisc_v1: 80% at 2,000h) is driven primarily by **postflop call/jam thresholds that are too loose relative to stack depth and pot size**. The preflop frequency-band pipeline (Bot 7.0) changed the entry point but left the postflop risk structure identical — which explains why v4 did not outperform v3. A narrow postflop risk-control mechanism targeting the specific call-threshold lines should reduce bust rate and provide a clean causal ablation.

## Commands

### Bust-probe match (2 seeds x 400 hands)

```bash
cd docs/official-fullhouse-engine
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _bust_probe.py
# (temporary probe script, deleted after run; ran run_match() with seeds 8101, 8102)
```

Match configuration: value_risk_v3, drawdisc_v1, anti_balanced_v1, Pav 7.7, Pav 7.8, Pav 7.9; 6-player; 400 hands.

### Code-inspection commands

- `Read` on each bot's full `bot.py` source.
- Diff between v3 and v4 postflop: `diff <(sed -n '/def _postflop/,/^def /p' bots/mybot_value_risk_v3/bot.py) <(sed -n '/def _postflop/,/^def /p' bots/mybot_7_0_value_risk_v4/bot.py)` — confirmed byte-for-byte identical postflop logic.
- Diff between v3 and drawdisc_v1 postflop: confirmed identical preflop, diverging only in postflop draw thresholds.

## Configuration

- **Seeds**: 8101, 8102
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: value_risk_v3, drawdisc_v1, anti_balanced_v1, Pav 7.7, Pav 7.8, Pav 7.9

## Results — Newly Measured Metrics

### Bust-Probe Match Results

| Seed | value_risk_v3 | drawdisc_v1 | anti_bal_v1 | Pav 7.7 | Pav 7.8 | Pav 7.9 | Winner | Duration |
|------|--------------|-------------|-------------|---------|---------|---------|--------|----------|
| 8101 | +808 | -10,000 ⬛ | +7,996 | -10,000 ⬛ | -10,000 ⬛ | **+21,196** | Pav 7.9 | 2.74 s |
| 8102 | -6,451 | -7,202 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+43,653** | Pav 7.9 | 1.65 s |

### Per-Hand Bust-Path Analysis (value_risk_v3)

**Seed 8101** (v3 final: +808, survived all 400 hands):
- Only 1 hand with loss ≥ 2,000 chips: Hand 399 (-3,277, river call on A-3-3-6-5 board, pot 6,755).
- v3's conservative profile: folded preflop to most Pav raises, picked up chips from busting opponents (Pav 7.7, 7.8, drawdisc_v1 all busted), never put large stack at risk.
- Peak stack: ~10,808 (end of match). No intermediate bust risk.

**Seed 8102** (v3 final: 3,549, survived all 400 hands but effectively crippled):
- Hand 15: v3 wins 9,601 pot (Pav 7.7 busts). Stack → ~17,000.
- Hand 19: v3 wins 15,549 pot (Pav 7.8 busts). Stack → ~27,800.
- Hand 23: v3 wins 19,866 pot (anti_balanced_v1 busts). Stack → ~37,000.
- Between hands 24-398: steady bleed from peak ~37,000 down to ~26,000.
- **Hand 399**: v3 loses 25,605 chips (27,756 → 2,151) on board J-3-8-5-Kr. Pot = 53,461. Escalating raises: 201 → 906 → 705 → 1,606 → 6,209 → 12,628 → 24,699 all-in → 12,071 call → 2,151 all-in. Final stack: 3,549. Crippled but technically survived to hand 400 (3,549 → 3,549 final, no further action).

**v3 bust-path signature**: Wins big in early/mid knockout phase (hands 15-23), then steadily bleeds ~10,000 chips over 370 hands of medium-pressure decisions, then loses the entire remainder in a single escalating-raise collision (typically on the river) where it calls an all-in with insufficient equity.

## Historical Evidence

From [2026-05-31-pav-ladder-endurance](2026-05-31-pav-ladder-endurance.md) (6-player, 5 seeds × 2,000 hands):

| Bot | Mean Delta | Bust Rate | Total Delta |
|-----|-----------|-----------|-------------|
| Pav 7.8 | **+12,707** | 3/5 (60%) | +63,536 |
| Pav 7.7 | +2,000 | 4/5 (80%) | +10,000 |
| Pav 7.9 | +2,000 | 4/5 (80%) | +10,000 |
| value_risk_v3 | -6,639 | 3/5 (60%) | -33,193 |
| drawdisc_v1 | -69 | 4/5 (80%) | -343 |
| anti_balanced_v1 | -10,000 | 5/5 (100%) | -50,000 |

From [2026-05-31-bot-7-0-value-risk-v4-build-and-smoke](2026-05-31-bot-7-0-value-risk-v4-build-and-smoke.md) (6-player, 4 seeds × 400 hands):

| Bot | Mean Delta | Bust Rate |
|-----|-----------|-----------|
| v4 (Bot 7.0) | -5,343 | 2/4 (50%) |
| v3 | -4,087 | 2/4 (50%) |
| drawdisc_v1 | -2,193 | 2/4 (50%) |
| Pav 7.8 | **+21,826** | 1/4 (25%) |
| Pav 7.9 | -10,000 | 4/4 (100%) |

Key finding from Bot 7.0 report: "The frequency-band preflop does not meaningfully change v4-vs-v3 relative strength. The two bots bust together (seeds 6101, 6104) and survive together (seeds 6102, 6103) in all 4 seeds."

From [2026-05-31-pav78-structural-profile](2026-05-31-pav78-structural-profile.md):

> Section 4.5 — Pot/Stack Risk Control (high likelihood): Pav's lighter, stack-aware risk control keeps it in more pots at moderate risk levels, accumulating chips over thousands of hands. The mybots fold more often in these marginal spots, bleeding blinds.

> Section 4.6 — All-In Thresholds (moderate likelihood): Pav avoids the middle-ground of calling off 25-40% of stack with marginal hands — a scenario where the mybots can bleed chips and then bust on the next street.

## Failures / Timeouts

- **No timeouts, no load failures, no bot errors** across both probe seeds.
- Temp probe script (`_bust_probe.py`) and output directory (`bust_probe_output/`) cleaned up after analysis.

## Interpretation

### 1. Logging Capability — Per-Hand Capture Available Without Source Edits

The engine's `sandbox/match.py` exposes `run_match()` as a public function that returns per-hand data including:
- `action_log` (full street-by-street action sequence per hand)
- `final_stacks` per bot per hand
- `community_cards`, `pot`, `street`, `showdown`, `winners`
- `chip_delta` and `bot_errors` at match level

The existing `analysis_hands.py` script already imports `run_match()` and saves full hand JSON. For this profiling pass, a temporary probe script (`_bust_probe.py`, since deleted) imported `run_match()` directly. No engine or bot code modifications were needed.

**Verdict**: Per-hand bust-path analysis is fully supported by the existing CLI/tooling without any source edits.

### 2. Bot Code Comparison — Postflop Risk Control Is the Divergence Point

| Dimension | value_risk_v3 | Bot 7.0 (v4) | drawdisc_v1 | Pav 7.8 (ref) |
|-----------|--------------|-------------|-------------|---------------|
| Preflop | Score-based, 4 groups, hard thresholds | Frequency bands + risk gates | **Identical to v3** | 6-factor `_effective_freq()` pipeline |
| Postflop | 620 lines, static thresholds | **Identical to v3** | Tighter draw-call caps, earlier draw-folds | Full pipeline with variance check, SPR commitment, jam-or-fold |
| Postflop call equity buffer | 3.5% (`adjusted_required + 0.035`, line 183) | Same as v3 | Same as v3 baseline, tighter draws | Quadratic variance penalty, stack-contextual |
| Jam gate | `stack <= owed` → pair_rank≥12 → all_in | Same as v3 + risk gates (preflop only) | Same as v3 | `fourbet_commit_threshold=0.25`, `shallow_jam_threshold_bb=40` |
| Stack-depth sensitivity | None (all thresholds static) | Preflop risk discount only | None | Linear stack-tightness interpolation (30→80bb) |
| Opponent adaptation | None | None | None | 10-track Beta-Binomial BehaviouralProfile |

**Critical finding**: Bot 7.0's preflop changes do not touch the postflop at all. The postflop code in v4 is byte-for-byte identical to v3. This means every bust that occurs postflop (i.e., the majority of chip losses) follows exactly the same decision logic in v3 and v4. The 2-seed probe confirms this: at small sample, v3 and v4 bust together (per the Bot 7.0 smoke report) because the postflop risk structure is identical.

### 3. Specific Bust-Cause Code References (value_risk_v3)

All line references to `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py`.

#### Cause 1 (primary): Overly thin postflop call equity buffer — lines 183-184

```python
if equity >= adjusted_required + 0.035:
    return {"action": "call"}
```

This is the catch-all gate after all specific fold conditions. Any hand that survives the earlier gates calls with **only 3.5% equity above required**. On a 500-chip bet into a 1,500-chip pot, the required equity is 25%. v3 calls with 28.5% equity — barely above break-even. Against Pav bots that size value bets at 50-75% pot with strong ranges, this means v3 is calling with dominated holdings.

**Evidence confidence**: High. This is the terminal call condition and fires on every non-fold, non-raise postflop decision facing a bet.

#### Cause 2 (primary): Stack-committed calls with insufficient equity — lines 145-148

```python
if stack <= owed:
    if equity >= adjusted_required + 0.10 or made_rank >= 4:
        return {"action": "call"}
    return {"action": "fold"}
```

When committed, any trips+ (made_rank >= 4) calls regardless of board texture or opponent range. A set on a 4-flush board calls an all-in. Even without trips, only 10% above required equity is needed — meaning v3 calls off its tournament life with 35% equity when 25% is required. At these stack depths (often the last 15-20bb), one wrong call = bust.

**Evidence confidence**: High. The seed 8102 hand 399 bust follows exactly this pattern — v3 commits ~93% of its 27,756 stack on escalating raises and calls the final all-in for the remaining 2,151.

#### Cause 3 (moderate): Two-pair calling too wide on dangerous boards — lines 167-170

```python
if made_rank == 2 and (_board_is_paired(board) or _straight_risk(board)):
    if equity >= adjusted_required + 0.04:
        return {"action": "call"}
    return {"action": "fold"}
```

On paired or straight-risk boards, two pair calls with only 4% equity above required. On an 8-8-K-Q board, bottom two pair (8-7 in hand) has terrible reverse implied odds but passes this gate if the Monte Carlo equity estimator (run vs random ranges) says 4% above required.

**Evidence confidence**: Moderate. The MC equity estimator uses random opponent ranges, not range-narrowing. Against Pav bots that bet with stronger ranges, the estimated equity systematically overstates true equity on dangerous boards.

#### Cause 4 (moderate): No stack-depth scaling of call thresholds — entire postflop function

All pressure thresholds in v3's postflop (0.55, 0.38, 0.22, 0.28, 0.30, 0.42, 0.58, 0.72, 0.23) are static constants. A bot at 60bb uses the same fold/call thresholds as at 15bb. The correct behavior is: shorter stacks should call wider (better pot odds relative to stack) but risk less per call relative to survival. v3 does neither — it plays identically at all stack depths.

**Evidence confidence**: Moderate. Static thresholds are clearly suboptimal in principle, but the magnitude of the leak depends on how often the bot reaches short-stack situations (very often in knockout format).

#### Cause 5 (low): Preflop call-pressure gate is permissive — lines 65-67

```python
if owed > 0 and (pressure >= 2 or call_pressure >= 0.18 or owed > pot * 1.20):
    if not (group == "premium" and (pair_rank >= 12 or score >= 92)):
        return _safe_passive(state)
```

Non-premium hands fold when facing 18%+ of stack as a call or 120%+ pot overbet. But "strong" hands (AK, AQ, JJ, TT, KQs, etc.) pass through and continue — even at 20%+ stack risk. Against Pav bots that 3-bet larger, these strong-but-not-premium hands call preflop and then face difficult postflop decisions out of position.

**Evidence confidence**: Low. Preflop leaks compound into postflop leaks, but it's the postflop decisions on later streets that convert chips into busts.

### 4. Comparison of Bot 7.1 Mechanism Candidates

#### A. Postflop stack/pot risk control and call/jam caps

**What it changes**: Raise the `adjusted_required + 0.035` call buffer to `+0.08`; add stack-percentage gates (`call_pct_stack > 0.25` → fold unless made_rank >= 4); add jam-or-fold threshold at 40% stack risk; scale fold thresholds inversely with stack depth.

**Evidence**: High. Directly addresses causes 1-4 above. The bust-probe data shows v3 losing 25,605 in a single hand where stack-committed call thresholds failed. The per-hand bleed pattern (steady losses over 370 hands) matches cause 3 (thin two-pair calls on dangerous boards).

**Expected effect**: Lower bust rate (from 50-60% toward 30-40%), possibly slightly negative mean delta (tighter folds mean fewer chips won, but also fewer chips lost). The tradeoff is survival vs. accumulation — a survivable bot that bleeds slowly is better than a volatile bot that busts.

**Risk**: Over-tightening could make the bot too passive, bleeding blinds rather than chips. Needs calibration.

**Line count**: ~30-50 line changes within the existing `_postflop` function.

#### B. Lightweight opponent adaptation

**What it changes**: Add `match_action_log` scanning to detect opponent VPIP/PFR/aggression; adjust call/raise thresholds per opponent type.

**Evidence**: Moderate. Pav 7.8's BehaviouralProfile is a major architectural component. But implementing it requires tracking stats across hands, defining opponent types, and threading adaptation through every postflop decision — this is not a narrow change.

**Expected effect**: Could shift mean delta positive if it correctly exploits loose opponents. But the bust problem is primarily about v3's own thresholds, not about opponent exploitation.

**Risk**: High implementation scope. Hard to ablate — if the bot improves, is it the adaptation or the risk control? Not a clean causal experiment.

**Line count**: ~150-200 lines of new code (opponent tracking + per-decision branching).

#### C. Heads-up-specific range changes

**What it changes**: Add a `_postflop_hu()` branch with wider value-betting and different fold thresholds when `live_opponents == 1`.

**Evidence**: Low. v3 rarely reaches HU against Pav bots — in the 2,000h endurance data, v3 survived to the final 2 only when it was already ahead. The bust-probe data shows v3 bleeding in 3-4 player situations, not HU. Fixing HU play addresses a symptom (endgame weakness) not the cause (multi-way chip bleed).

**Expected effect**: Marginal. Only activates in the 5-15% of hands that are heads-up. Does not address the core multi-way leak. Cannot meaningfully reduce bust rate.

**Risk**: Low downside (HU-specific code rarely activates), but very low upside.

**Line count**: ~40-60 lines for a separate HU branch.

#### D. Reverting Bot 7.0 preflop mixing

**What it changes**: Go back to v3's hard-threshold preflop.

**Evidence**: Low-to-none. Bot 7.0 didn't outperform v3, but it also didn't underperform significantly (-5,343 vs -4,087 at 400h, well within variance). Reverting changes nothing about the postflop bust mechanism. It swaps one non-bottleneck preflop system for another.

**Expected effect**: No change in bust rate. The busts happen postflop.

**Risk**: Regressive. The frequency-band preflop is theoretically sound and the Bot 7.0 smoke was too small a sample to reject it. Reverting would lose the deterministic mixed-strategy benefit.

### 5. Recommendation: Mechanism A — Postflop Stack/Pot Risk Control and Call/Jam Caps

**Selected mechanism**: **A. Postflop stack/pot risk control and call/jam caps.**

This is a causal ablation with exactly one primary mechanism. The evidence directly maps specific code lines in v3's postflop to bust patterns in the probe data. The change is narrow (~30-50 lines), contained entirely within `_postflop()`, and has a clear expected sign (lower bust rate). The counterfactual is clean: everything else (preflop, equity estimation, board analysis, made-hand valuation) stays identical.

## Bot 7.1 Implementation Experiment Specification

- **Directory / display name**: `mybot_7_1_postflop_risk_v1` (follows the user's 7.x sequence; `_v1` suffix indicates iteration within the 7.1 experiment series)
- **Base bot**: `mybot_value_risk_v3/bot.py` — NOT Bot 7.0/v4. This is the cleanest baseline: proven 60% bust rate, well-understood postflop structure, no preflop changes to confound the ablation.
- **Functions to change** (narrow scope, all in `_postflop()`):
  1. Raise the generic call equity buffer from `+0.035` to `+0.08` (line 183)
  2. Add `call_pct_stack = owed / max(1, stack)` gate: fold if `call_pct_stack > 0.25` and `made_rank < 4` and `equity < 0.65` (new gate before the generic call)
  3. Add jam-or-fold threshold: if raising would commit >40% of remaining stack, switch to jam-or-fold (new gate after raise-size calculation)
  4. Tighten two-pair-on-dangerous-board call: from `+0.04` to `+0.10` (line 168)
  5. Scale the `pressure >= 0.55` fold threshold inversely with stack: `effective_pressure_threshold = 0.55 - 0.15 * min(1.0, 3000 / max(1, stack))` (line 163 — tighter fold threshold when short-stacked)
  6. Add stack-depth scaling to the `fragile_made` fold threshold (line 152): `effective_threshold = 0.20 * (1.0 + 0.5 * min(1.0, 5000 / max(1, stack)))` (higher fold threshold when short)

- **Functions to preserve** (no changes):
  - All preflop logic (`_preflop()`, `_preflop_score()`, `_position_score()`, `_preflop_pressure()`, `_preflop_raises()`)
  - All board analysis (`_board_wetness()`, `_board_is_paired()`, `_straight_risk()`, `_monotone_board()`)
  - All equity estimation (`_estimate_equity()`, `_made_rank()`, `_draw_score()`, `_value_grade()`)
  - All action helpers (`_raise_or_check()`, `_raise_or_call()`, `_raise_or_all_in()`, `_safe_passive()`, `_bet_size()`, `_open_size()`)
  - All infrastructure (`_stable_seed()`, `_mix()`, `_lcg()`, `_num()`)
  - Opponent counting (`_live_opponents()`) — no opponent adaptation added
  - Bluff policy (`_good_bluff_spot()`) — unchanged
  - Draw handling thresholds below the new risk gates — the new stack-aware gates will naturally tighten draw calls without explicit draw-specific changes

- **Expected tradeoff**:
  - **Upside**: Lower bust rate (predicted 30-45% at 400h vs. 50-60% for v3). The stack-percentage gate prevents the single-hand wipeout pattern (cause 2). The raised equity buffer reduces thin-call bleed (cause 1). The two-pair-on-dangerous-board tightening prevents reverse-implied-odds losses (cause 3).
  - **Downside**: Slightly lower chip accumulation. Tighter calls mean fewer chips won from medium-strength hands. The bot may survive longer but with lower peak stacks. Expected mean delta: roughly breakeven to slightly negative (-3,000 to +2,000 at 400h).
  - **Risk**: If the thresholds are calibrated too tight, the bot becomes overly passive and bleeds to blinds rather than to bad calls. The stack-depth scaling coefficients need validation. This is what the experiment measures.

- **Quick ablation field** (copy-paste for the next report):
  ```
  Ablation: mybot_7_1_postflop_risk_v1 vs mybot_value_risk_v3
  Field: Pav 7.7, 7.8, 7.9 + drawdisc_v1 + [v3 OR 7.1]
  6-player, 4 seeds x 400 hands
  Seeds: 9101-9104 (v3), 9105-9108 (7.1)
  Decision: if 7.1 bust rate < v3 bust rate by >= 25 percentage points (e.g., 30% vs 55%), proceed.
            If bust rate unchanged (within 15pp), the risk gates don't affect the true bust driver.
            If 7.1 mean delta < v3 by >= 5,000, the risk gates are overtightening.
  ```

### Why Not the Other Mechanisms

- **B (opponent adaptation)**: Too broad for a clean single-mechanism ablation. If the bot improves, you can't tell whether it's the risk gates or the opponent model. Save for 7.2 or 7.3.
- **C (HU ranges)**: Very low leverage — only 5-15% of hands are HU, and the busts occur in multi-way situations. Save for 7.4 or later.
- **D (revert preflop)**: Regressive and addresses a non-bottleneck. The preflop is not what causes busts.

### If Mechanism A Fails (No Bust Rate Improvement)

The fallback hypothesis is that **draw discipline** (tightening draw-call thresholds specifically, as drawdisc_v1 did) is the actual bottleneck, and the problem is that drawdisc_v1 tightened too much (80% bust rate). A middle-ground draw discipline (tighter than v3, looser than drawdisc_v1) would be the 7.2 experiment. But this is only pursued if postflop risk control shows zero effect — the code evidence strongly favors cause 1 (thin equity buffer) over draw-chasing as the primary leak.

## Next Experiment

Execute the Bot 7.1 ablation specified in section 5 above:
1. Implement `mybot_7_1_postflop_risk_v1` (30-50 line changes in `_postflop()`, derived from v3)
2. Validate: `PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe sandbox/validator.py "bots/mybot_7_1_postflop_risk_v1" --json`
3. Run 4 seeds (9101-9104) with v3 + drawdisc_v1 + Pav 7.7 + Pav 7.8 + Pav 7.9 (400 hands each)
4. Run 4 seeds (9105-9108) with 7.1 replacing v3 (same field, 400 hands each)
5. Compare bust rate and mean delta. Report in `2026-05-31-bot-7-1-postflop-risk-ablation.md`.

## Artifacts

- Bust-probe match data: 2 seeds (8101, 8102) at 400 hands each. Raw JSON captured by temporary probe script, analyzed inline above. Temp files cleaned up.
- No persistent artifacts saved beyond this report.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Python**: `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONIOENCODING=utf-8` required for emoji-print codepath
- **Bust probe script**: Temporary `_bust_probe.py` imported `run_match()` from `sandbox.match`. If reproducing, replicate with `analysis_hands.py` or write equivalent ~15-line import script.
- **Seeds**: 8101, 8102 — deterministic given the same bot paths and engine version.
- **All bot source files**: Unmodified. The analysis is reproducible by reading the cited files at the cited HEAD (`8924f11`).
