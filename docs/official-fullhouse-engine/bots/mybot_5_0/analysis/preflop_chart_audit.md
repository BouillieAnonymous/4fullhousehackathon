# Preflop Chart Audit: mybot_5_0 vs Pav SkantBot 7.9

> Generated: 2026-05-28 | Revised: 2026-05-28 (v2)
> Source: `external_pav_skantbot7_9/bot.py` and `mybot_5_0/models/range_preflop.py`
>
> **v2 Revisions (per code review):**
> - Added GTO chart source caution (Section 0)
> - Added Risk De-Conservatism context (Section 5)
> - Downgraded "we are better" claims from factual to theoretical (Section 4)
> - Added postflop stat reliability caveat (Section 3.4)
> - Reordered priorities: mixed preflop + risk ablation first (Section 6)
> - Added 3.0 atlas_c_v3 direct comparison requirement (Section 7)

## 0. GTO Chart Source Caution

Pav's code header references PokerCoaching.com "Implementable GTO" charts. Regardless of provenance, the development rule is:

> **Do NOT copy paid/subscription chart data verbatim into this public repository.**
> The mechanism to adopt is: mixed-frequency chart **structure** (position × scenario × frequency dict), not a specific chart's contents.

The actionable insight is the **data structure and frequency pipeline**, not the raw hand lists. We can populate our own charts from:
- Open-source solver approximations
- Self-play / equilibrium finding
- Parameterized abstractions (e.g. "BTN opens top X% of hands")

---

## Key Finding: Base Charts Are Identical

Pav's raw range charts and our raw range charts are **character-for-character identical** — both derived from the same source (PokerCoaching "Implementable GTO" charts, 100bb cash, no rake).

| Chart | Pav | mybot_5_0 | Match? |
|-------|-----|-----------|--------|
| RFI (5 positions) | `RFI_FREQS` | `RFI_FREQS` | ✅ identical |
| 3bet (14 combos) | `THREEBET_FREQS` | `THREEBET_FREQS` | ✅ identical |
| Call vs Open (7 combos) | `THREEBET_CALL_FREQS` | `CALL_VS_OPEN` | ✅ identical |
| 4bet value | `FOURBET_VALUE_FREQS` | `FOURBET_VALUE` | ✅ identical |
| 4bet bluff | `FOURBET_BLUFF_FREQS` | `FOURBET_BLUFF` | ✅ identical |
| 5bet jam | `FIVEBET_FREQS` | `FIVEBET_JAM` | ✅ identical |
| HU BTN Open | `HU_BTN_OPEN_FREQS` | `HU_BTN_OPEN` | ✅ identical |
| HU BB 3bet | `HU_BB_3BET_FREQS` | `HU_BB_3BET` | ✅ identical |
| HU BB Call | `HU_BB_CALL_FREQS` | `HU_BB_CALL_VS_BTN` | ✅ identical |
| HU BTN 4bet | `HU_BTN_4BET_FREQS` | `HU_BTN_4BET` | ✅ identical |
| HU BB 5bet | `HU_BB_5BET_FREQS` | `HU_BB_5BET` | ✅ identical |

**The difference is not in WHAT ranges, but HOW they are used.**

---

## 1. Pav's Chart Inventory

### 1.1 Chart-by-Chart Breakdown

#### RFI (Raise First In) — `RFI_FREQS`

| Position | Cards in Chart | Sample Hands |
|----------|---------------|--------------|
| LJ | ~84 combos (14 pairs + 11s + 5o) | 66+, A3s+, K8s+, Q9s+, J9s+, T9s, ATo+, KJo+, QJo |
| HJ | ~138 combos | 55+, A2s+, K6s+, Q9s+, J9s+, T9s, 98s, 87s, 76s, ATo+, KTo+, QTo+ |
| CO | ~200 combos | 33+, A2s+, K3s+, Q6s+, J8s+, T7s+, 97s+, 87s, 76s, A8o+, KTo+, QTo+, JTo |
| BTN | ~280 combos | 22+, A2s+, K2s+, Q3s+, J4s+, T6s+, 96s+, 85s+, 75s+, 64s+, 53s+, A4o+, K8o+, Q9o+, J9o+, T8o+, 98o |
| SB | ~310 combos | 22+, A2s+, K2s+, Q4s+, J6s+, T7s+, 96s+, 85s+, 75s+, 64s+, 54s, A2o+, K7o+, Q8o+, J8o+, T8o+, 98o |

**Format:** All values = `1.0` (pure frequency). Mixed strategies applied at runtime by `_effective_freq()`.

#### 3bet — `THREEBET_FREQS` (14 combos)

Indexed by `(hero_position, raiser_position)`. In-position and out-of-position have separate entries.

| Hero | Villain | Key Hands |
|------|---------|-----------|
| HJ | LJ | TT+, AKs, AQs, AJs, A5s, KQs, KJs, KTs, AKo, AQo |
| CO | LJ | TT+, AKs, AQs, AJs, A5s, A4s, KQs, KJs, KTs, AKo, AQo |
| CO | HJ | +AJo |
| BTN | LJ | JJ+, AKs, AQs, AJs, A5s, A4s, KQs, AKo, AQo |
| BTN | HJ | QQ+, +KJs |
| BTN | CO | TT+, +KJs, +AJo |
| SB | LJ | TT+, AKs, AQs, AJs, A5s, KQs, AKo, AQo |
| SB | HJ | +A4s, +AJo |
| SB | CO | 99+, +ATs, +KJs |
| SB | BTN | 88+, A9s+, A5s, A4s, KTs+, QTs+, JTs, AKo, AQo, AJo, KQo |
| BB | LJ | QQ+, AKs, A5s, AKo, AQs |
| BB | HJ | JJ+, +AQs, +A4s, +KQs |
| BB | CO | TT+, +AJs |
| BB | BTN | 99+, +ATs, +A3s, +KJs, +AJo, +KQo |

**Pattern:** Ranges get wider as villain position gets later (BTN steals more → we 3bet wider). BB has the tightest 3bet ranges because it can close action by calling.

#### Call vs Open — `THREEBET_CALL_FREQS` (7 combos)

| Hero | Villain | Sample Size |
|------|---------|-------------|
| BTN | LJ | ~15 hand classes |
| BTN | HJ | ~13 |
| BTN | CO | ~12 |
| BB | LJ | ~36 |
| BB | HJ | ~43 |
| BB | CO | ~57 |
| BB | BTN | ~88 (very wide - BB gets a discount) |

BB ranges are much wider because BB already invested 1bb and closes the action.

#### 4bet / 5bet

| Chart | Hands | Format |
|-------|-------|--------|
| 4bet Value | QQ+, AKs, AKo | `FOURBET_VALUE_FREQS` |
| 4bet Bluff | A5s, A4s | `FOURBET_BLUFF_FREQS` |
| 5bet Jam | KK+, AKs | `FIVEBET_FREQS` |

#### Heads-Up Charts (5 separate charts)

| Chart | Role | Size |
|-------|------|------|
| `HU_BTN_OPEN_FREQS` | BTN opens (dealer) | ~290 combos (very wide) |
| `HU_BB_3BET_FREQS` | BB 3bets vs BTN | ~22 combos |
| `HU_BB_CALL_FREQS` | BB calls vs BTN | ~90 combos |
| `HU_BTN_4BET_FREQS` | BTN 4bets | KK+, AKs, AKo |
| `HU_BB_5BET_FREQS` | BB 5bets | KK+, AKs |

### 1.2 Mixed Frequency Support

All base charts use frequency = 1.0 (pure). Mixed strategies come from the **runtime frequency pipeline**:

```
eff_freq = base_freq * pos_mult * stack_mult * field_mult * scenario_mult * standing_mult
```

Then: `if rng.random() < eff_freq: raise()`

This means **every hand in every chart is a mixed strategy at runtime** — the effective frequency can range from 0.0 to 1.0 based on 6 adjustment factors. The Optuna-tuned parameters determine the exact frequencies.

### 1.3 Pav's Frequency Adjustment Pipeline

| Stage | Parameter | Pav's Value | Effect |
|-------|-----------|-------------|--------|
| 1. Position aggression | `pos_aggression_{pos}` | 1.0 (all) | Per-position multiplier |
| 2. Stack tightness | `stack_tightness()` | 0.70–1.00 | Smooth interpolation below 80bb |
| 3. Field widening | `field_widening()` | 1 + 0.071×(6−n) | Widen when < 6 players |
| 4. Scenario multiplier | `rfi_tightness` | **1.51** | RFI 51% wider than GTO chart! |
| | `threebet_tightness` | **0.73** | 3bet 27% tighter than GTO chart |
| | `fourbet_tightness` | **1.24** | 4bet 24% wider |
| 5. Match standing | `tanh(k × delta/stack)` | ±0.21 scaling | Tournament ICM adjustment |
| 6. Opponent exploit | Per-stat adjustments | Various | e.g. vs high 3bet% → tighter calls |

---

## 2. What mybot_5_0 Is Missing

### 2.1 Structural Gaps

| Feature | Pav | mybot_5_0 | Impact |
|---------|-----|-----------|--------|
| Mixed frequency at runtime | ✅ `_effective_freq()` pipeline | ❌ Binary (in/out of range) | High — no mixed strategy, predictable |
| Stack-aware tightness | ✅ Smooth curve [0.70, 1.0] | ❌ Only 3 bucket stack_regime | Medium — poor shallow-stack play |
| Field-size widening | ✅ `1 + 0.071 × (6−n)` | ❌ None | Medium — too tight 3-4 handed |
| Per-position aggression | ✅ `pos_aggression_{pos}` | ❌ One global `open_frequency` | Medium — can't tune per position |
| Scenario multipliers | ✅ rfi/3bet/4bet tightness | ❌ Binary frequency caps | High — no ability to deviate from GTO |
| Match standing | ✅ tanh ICM modifier | ❌ None (postflop risk only) | Medium — no tournament awareness preflop |
| Small-open detection | ✅ Boost 3bet/call vs small opens | ❌ None | Low-Medium |
| Maniac table adaptation | ✅ Tighten to premium vs maniac | ❌ None | Low (rare) |

## 5. Risk De-Conservatism: The Other Half of the Problem

The preflop gap explains part of why Pav beats us, but there is a second, equally important issue: **our RiskAssessor may be too conservative**, systematically converting +EV aggressive actions into calls or folds.

### 5.1 Evidence of Over-Conservatism

From the 5.0/5.1 development history:

- **Fixes 6-8 were rolled back** because they added MORE conservatism (absolute shove cap, stack-commit call discipline, tighter preflop all-in thresholds) and caused a **-84k aggregate regression** (from +96k to +12k).
- The lesson recorded in DEVELOPMENT_LOG.md: *"Blanket conservative rules kill more EV than they save."*
- Yet even the baseline Fix 1-5+10 state still has 5 risk penalty layers active:
  - `variance_penalty_factor = 0.08`
  - `bust_penalty_factor = 0.15`
  - `uncertainty_penalty_factor = 0.10`
  - `multiway_penalty_per_opponent = 0.04`
  - `lead_protection_penalty = 0.12`
- Plus 4 hard intercepts that can block actions entirely.

The result may be a bot that is **structurally too passive** — folding or calling in spots where Pav raises.

### 5.2 Required: Risk Ablation Study

Before or alongside the preflop mixed-frequency work, run a controlled ablation:

| Experiment | What to Change | Hypothesis |
|-----------|---------------|------------|
| A: Full risk (baseline) | Current RiskAssessor | Current state |
| B: Risk × 0.5 | All penalty factors halved | Less conservative |
| C: No uncertainty | `uncertainty_penalty_factor = 0` | Uncertainty drives passivity |
| D: No lead protection | `lead_protection_penalty = 0` | Lead protection is too aggressive |
| E: No hard intercepts | Disable 4 hard blocks | Hard blocks are too restrictive |
| F: Minimal risk | Only variance + bust at 0.25× | Near-raw ChipEV |

**Measure per pool** (official_reference, strong_mix, pav_latest) with same seeds as 5.1 baseline. This isolates whether the gap is:
- Preflop range quality (fixed by mixed frequency)
- Risk over-conservatism (fixed by tuning down RiskAssessor)
- Both

### 2.2 Usage Differences (Same Charts, Different Application)

Our `RangePreflopModel` uses these charts for **opponent range estimation** (reading opponent's hand). Pav uses them for **hero decision-making** (our own actions).

We don't use the GTO charts for our OWN preflop decisions at all! Our preflop decision logic is in `core/actions.py:CandidateActionGenerator._preflop_raises()` which uses simple multipliers (`open_size_bb * BB`, `current_bet * 3.35`, etc.) without consulting the GTO range charts.

Pav's approach:
1. Look up hand in GTO chart → get `base_freq`
2. Apply 6 adjustment factors → get `eff_freq`
3. Randomize: `rng.random() < eff_freq` → raise

Our approach:
1. Check scenario (open/face_open/face_3bet)
2. Apply fixed frequency: `open_frequency = 0.93`
3. Generate a fixed-size raise candidate
4. No GTO chart lookup for hero's own hand

### 2.3 Postflop Opponent Stats: Reliability Caveat

Pav's `BehaviouralProfile` tracks 10 stats including postflop ones:
- `fold_to_cbet` (dry/wet), `fold_to_2nd_barrel`, `fold_to_3rd_barrel`
- `donk`, `check_raise`, `aggression_factor`, `showdown_strength`

**However**, mybot_5_0's design log explicitly notes that the engine's `match_action_log` does NOT provide reliable postflop street markers. The 5.0 architecture deliberately avoids using unverifiable postflop stats — fields like `fold_to_cbet` and `fold_to_barrel` are set to neutral defaults (0.50).

**Before expanding opponent modeling with postflop stats**, we must verify:
1. Does Pav's stat-tracking code actually receive correct street-labeled data from the current runner?
2. Or does Pav's code itself reconstruct street information (like our `_build_street_map`)?
3. Are the postflop stats actually moving away from their Beta priors in practice?

Until verified, **prioritize preflop stats** (VPIP, PFR, 3bet, fold_to_3bet) which are reliably trackable from the match_action_log.

### 2.4 Config Parameters We Lack

| Pav Config | Our Equivalent | Missing |
|------------|---------------|---------|
| `rfi_tightness` (1.51) | `open_frequency` (0.93) | Scenario multiplier vs frequency cap |
| `threebet_tightness` (0.73) | `threebet_frequency` (0.82) | Different concept |
| `fourbet_tightness` (1.24) | `fourbet_frequency` (0.90) | Different concept |
| `stack_short_tightness` (0.70) | None | Smooth stack curve |
| `shrink_widening_factor` (0.071) | `field_widen_per_missing_player` (0.055) | Similar concept but we apply differently |
| `pos_aggression_{pos}` (×5) | None | Per-position tuning |
| `small_open_threshold_bb` | `small_open_threshold_bb` (2.35) | We have this but don't use for freq adjustment |
| `standing_alpha/beta` | None | Tournament ICM preflop |
| `cold_start_caution` | None | Unknown opponent caution |

---

## 3. How to Convert to `data/preflop_ranges.json`

Pav's chart data structures can be exported as a single JSON with this schema:

```json
{
  "version": "1.0",
  "source": "PokerCoaching Implementable GTO, 100bb cash",
  "rfi": {
    "LJ": {"66": 1.0, "77": 1.0, ..., "AKo": 1.0},
    "HJ": {...}, "CO": {...}, "BTN": {...}, "SB": {...}
  },
  "threebet": {
    "HJ,LJ": {"TT": 1.0, "AKs": 1.0, ...},
    "CO,LJ": {...}, ...
  },
  "call_vs_open": {
    "BTN,LJ": {...}, ...
  },
  "fourbet_value": {"QQ": 1.0, "KK": 1.0, "AA": 1.0, "AKs": 1.0, "AKo": 1.0},
  "fourbet_bluff": {"A5s": 1.0, "A4s": 1.0},
  "fivebet_jam": {"KK": 1.0, "AA": 1.0, "AKs": 1.0},
  "heads_up": {
    "btn_open": {...},
    "bb_3bet": {...},
    "bb_call": {...},
    "btn_4bet": {...},
    "bb_5bet": {...}
  },
  "frequency_pipeline": {
    "rfi_tightness": 1.51,
    "threebet_tightness": 0.73,
    "fourbet_tightness": 1.24,
    "pos_aggression": {"LJ": 1.0, "HJ": 1.0, "CO": 1.0, "BTN": 1.0, "SB": 1.0, "BB": 1.0},
    "stack_curve": {"full_threshold_bb": 80.0, "short_threshold_bb": 30.0, "short_tightness": 0.70},
    "field_widening": 0.071,
    "standing_k": 0.214, "standing_alpha": 0.132, "standing_beta": 0.315
  }
}
```

**Conversion script** (pseudocode):

```python
import json

# Pav's charts are already Python dicts of {hand: 1.0}
# RFI_FREQS, THREEBET_FREQS, THREEBET_CALL_FREQS, etc.

output = {
    "rfi": {pos: dict(chart) for pos, chart in RFI_FREQS.items()},
    "threebet": {f"{h},{v}": dict(chart) for (h,v), chart in THREEBET_FREQS.items()},
    "call_vs_open": {f"{h},{v}": dict(chart) for (h,v), chart in THREEBET_CALL_FREQS.items()},
    "fourbet_value": dict(FOURBET_VALUE_FREQS),
    "fourbet_bluff": dict(FOURBET_BLUFF_FREQS),
    "fivebet_jam": dict(FIVEBET_FREQS),
    "heads_up": {
        "btn_open": dict(HU_BTN_OPEN_FREQS),
        "bb_3bet": dict(HU_BB_3BET_FREQS),
        "bb_call": dict(HU_BB_CALL_FREQS),
        "btn_4bet": dict(HU_BTN_4BET_FREQS),
        "bb_5bet": dict(HU_BB_5BET_FREQS),
    }
}

# Keys are tuples in Python — convert to string for JSON
# E.g. ("HJ","LJ") → "HJ,LJ"
```

The `_expand_to_freq_dict()` / `_expand_range()` function already exists in both codebases and handles the reverse direction (string → dict). The .json file stores the expanded dict form directly.

---

## 4. Claim Assessment: "We Are Better Than Pav At..."

These claims have structural merit but are **unverified in practice**:

| Claim | Structural Truth | Practical Caveat |
|-------|-----------------|------------------|
| Postflop range convergence | `CurrentHandRangeUpdater` does street-by-street update | Multipliers are hand-written magic numbers (air×0.2, nuts×1.6), not learned from data |
| EV framework | Complete ChipEV → RiskAdjustedEV pipeline | EV formulas are simplified (no reverse implied odds, no multiway equity model) |
| Blocker awareness | Tiered blocker system (nut/high/weak/straight) | Applied via ad-hoc bonus (+0.10 fold equity), not empirically calibrated |
| Risk assessment | 5-mode RiskAssessor with hard intercepts | Fix 6-8 regression (-84k) proves the risk layer can be actively harmful |

**Bottom line:** We have a more complete theoretical architecture. Whether any individual module is +EV in practice has NOT been isolated and verified. The complexity could be adding noise rather than signal.

## 6. Revised Implementation Priorities

Original report order was: preflop charts → opponent stats → Optuna → stack curve → field size.

Revised order based on analysis:

### Priority 1: Preflop Mixed Frequency Chart Structure

**What:** Replace binary "hand in range / not in range" with frequency dicts + `_effective_freq()` pipeline. This is the single biggest structural gap vs Pav.

**Scope:** Preflop only. Do not touch postflop, risk, or opponent model.

**Approach:**
1. Define frequency dict data structure: `Dict[str, Dict[str, float]]` (already exists in `range_preflop.py` — values are just all 1.0)
2. Add frequency pipeline: `eff_freq = base_freq × pos_aggression × stack_tightness × field_widening × scenario_tightness`
3. Replace fixed-frequency hero decisions in `CandidateActionGenerator._preflop_raises()` with chart lookup + frequency randomization
4. Add deterministic per-hand RNG (`zlib.crc32(hand_id + seat)`)
5. Keep opponent range estimation unchanged

**Validation:** Same-seeds Swiss benchmark vs 5.0 baseline. Must show improvement in at least 2/3 pools.

### Priority 2: Risk De-Conservatism Ablation

**What:** Test whether RiskAssessor penalties are too aggressive.

**Scope:** RiskAssessor only. Do not touch preflop.

**Approach:** Run 5 experiments (A-F from Section 5.2) with same seeds as 5.1 baseline. Measure per-pool delta and bust count.

**Success criteria:** Find which risk penalty (if any) can be reduced without increasing busts. If "Minimal risk" (F) outperforms baseline, the entire risk framework needs recalibration.

### Priority 3: Targeted Parameter Optimization (10-20 params)

**What:** Optuna/Nevergrad sweep on high-leverage parameters only — NOT all 115.

**Candidate parameters (exactly 15):**

```
Preflop (5):
  rfi_tightness, threebet_tightness, fourbet_tightness,
  field_widen_per_missing_player, stack_short_tightness

Postflop (5):
  cbet_frequency, value_bet_equity, call_buffer,
  bluff_frequency_ip, bluff_frequency_oop

Risk (5):
  variance_penalty_factor, bust_penalty_factor,
  uncertainty_penalty_factor, multiway_penalty_per_opponent,
  lead_protection_penalty
```

**Why not all 115:** 115-dim search will noise-explode and overfit. 15 high-leverage params with 200+ evals each is feasible (~3,000 Swiss matches ≈ 6-12 CPU-hours).

### Priority 4: Stack-Aware + Field-Size Awareness

**What:** Smooth stack tightness curve + linear field widening in preflop frequency pipeline.

**Scope:** `_effective_freq()` only. Depends on Priority 1 being done first.

### Priority 5: Opponent Model Extension (verified stats only)

**What:** Add opponent stats that are **reliably trackable** from the current engine's `match_action_log`.

**Only add if verified:**
- Preflop stats (already have): VPIP, PFR, 3bet, fold_to_open, fold_to_3bet
- Postflop stats (NEED VERIFICATION): check if street-labeled data reaches the bot reliably

**Do NOT add** until street-label reliability is confirmed for each stat.

## 7. Immediate Action: Preflop Mixed Frequency v0 (5.2.1)

Minimal, reversible change:

1. Create `mybot_5_2/data/preflop_ranges.json` from existing `range_preflop.py` charts
2. Add `_effective_freq()` to `range_preflop.py` with:
   - Position aggression (default 1.0)
   - Stack tightness curve
   - Field widening
   - Scenario tightness multipliers (rfi/3bet/4bet)
3. Add deterministic RNG helper
4. Modify `CandidateActionGenerator._preflop_raises()` to consult chart frequencies
5. Run same-seeds comparison:
   - mybot_5_0 (baseline)
   - mybot_5_0 + mixed preflop
   - mybot_3_0_atlas_c_v3
   - Pav 7.9

Goal: isolate whether preflop chart mechanism alone moves the needle, before stacking other changes.

## 8. Summary

| Dimension | Pav | mybot_5_0 |
|-----------|-----|-----------|
| Raw charts | GTO-derived (same as us) | GTO-derived (same as Pav) |
| Mixed frequencies | ✅ Runtime pipeline (6 factors × Optuna) | ❌ Binary |
| Stack awareness | ✅ Smooth curve [0.70, 1.0] | ❌ 3 buckets only |
| Field size | ✅ Linear widening | Partial |
| Hero uses charts | ✅ For own decisions | ❌ Only for opponent reading |
| Opponent reading | ✅ For opponent range | ✅ Core feature |
| Per-position tuning | ✅ 6 position multipliers | ❌ |
| Tournament ICM preflop | ✅ tanh standing modifier | ❌ |
| Parameter tuning | ✅ Optuna (60+ params) | ❌ Manual |
| **Risk calibration** | **Light (variance only)** | **Heavy (5 layers + 4 hard blocks)** |

**The two biggest gaps:**
1. Pav uses GTO charts for its OWN decisions with mixed frequencies, while we only use them for opponent range estimation.
2. Our RiskAssessor may be overly conservative — this needs ablation BEFORE we conclude that preflop alone is the issue.

**Next:** Preflop Mixed Frequency v0 + Risk Ablation, running in parallel on same seeds.
