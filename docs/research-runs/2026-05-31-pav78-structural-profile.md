# Pav 7.8 Structural Profile — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~16:00 UTC+1 (BST)
- **Objective**: Profile the structural implementation of Pav 7.8, compare against three active mybot candidates, assess the Pav code's competition/submission provenance, and recommend a narrowly scoped next development candidate.
- **Branch and HEAD**: `main` @ `e4150f0` (Record Pav ladder endurance results)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: N/A — this is a code-inspection-only research pass. No simulations were run.
- **Inspection commands**:
  - `git status --short` and `git diff --stat` to confirm clean state.
  - `Read` on each bot's `bot.py` (full source).
  - `Grep` for structural markers across the bots directory.
  - `Read` on `docs/research-source-docs/pav_bot_analysis.md`, `docs/external-bot-benchmark/external-vs-my-report.md`, `docs/official-fullhouse-engine/README.md`, `docs/official-fullhouse-engine/CONTRIBUTING.md`, `docs/official-fullhouse-engine/bots/mybot_5_0/analysis/pav_program_structure_analysis.md`.
- **Candidate paths inspected** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8/bot.py`
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py`
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py`
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1/bot.py`

## Hypothesis

Pav 7.8's endurance edge in the ladder test (mean +12,707, 2/5 seeds won, highest across Pav 7.x) is not from a single tactical innovation but from the cumulative effect of a systematic mixed-frequency preflop pipeline paired with postflop discipline. Understanding which specific mechanisms drive this edge will point to a narrow-scope mybot derivative that can be built and validated in a deadline-day experiment.

## Commands

No simulations run. This is a pure code-inspection and docs-review research pass. The inspection commands are listed in the Environment section above.

## Configuration

N/A — no match configuration.

## Results — Newly Measured Metrics

No new match metrics. The historical evidence from the Pav Ladder Endurance run is cited below.

## Historical Evidence

From [2026-05-31-pav-ladder-endurance](2026-05-31-pav-ladder-endurance.md) (6-player, 5 seeds × 2,000 hands):

| Bot | Mean Delta | Positive Rate | Bust Rate | Total Delta |
|-----|-----------|---------------|-----------|-------------|
| **Pav 7.8** | **+12,707** | 2/5 (40%) | 3/5 (60%) | +63,536 |
| Pav 7.7 | +2,000 | 1/5 (20%) | 4/5 (80%) | +10,000 |
| Pav 7.9 | +2,000 | 1/5 (20%) | 4/5 (80%) | +10,000 |
| value_risk_v3 | -6,639 | 1/5 (20%) | 3/5 (60%) | -33,193 |
| drawdisc_v1 | -69 | 1/5 (20%) | 4/5 (80%) | -343 |
| anti_balanced_v1 | -10,000 | 0/5 (0%) | 5/5 (100%) | -50,000 |

From [2026-05-31-hard-field-comparison](2026-05-31-hard-field-comparison.md) (6-player, 4 seeds × 400 hands):

| Bot | Mean Delta | Positive Rate | Bust Rate |
|-----|-----------|---------------|-----------|
| Pav 7.9 | +17,609 | 3/4 (75%) | 0/4 |
| value_risk_v3 | +6,737 | 1/4 (25%) | 0/4 |
| drawdisc_v1 | +1,624 | 1/4 (25%) | 1/4 |
| anti_balanced_v1 | -9,244 | 0/4 (0%) | 2/4 |
| Pav 8.1 | -10,000 | 0/4 (0%) | 4/4 |

From [external-bot-benchmark](docs/external-bot-benchmark/external-vs-my-report.md) (53-bot Swiss, 3 rounds):
- `external_pav_skantbot2` ranked #1 (+58,295).
- `external_pav_skantbot7` ranked #8 (+30,000).
- Pav `skantbot7.7` came from Pav commit `1e2db19ca1a3b83fc733f631dc88cd8116a4b039`, source `bots/skantbot7.7/bot.py`.
- Caveat: sandbox match loop only calls bots on `action_request` states, so Pav's `hand_complete` profiling logic may not fully activate.

## Failures / Timeouts

None — no simulations run.

## Interpretation

### 1. Competition/Submission Provenance of external_pav_skantbot7_8

**Confirmed facts:**
- `external_pav_skantbot7_8` is a local copy of a bot from Pav1602's fork of the fullhouse-engine repository (`https://github.com/Pav1602/fullhouse-engine`), imported as a benchmark bot into this repo's `docs/official-fullhouse-engine/bots/` directory.
- It is one of 16 Pav skantbot versions stored locally for benchmarking purposes.
- The bot passes the official local validator (4/4 tests, 0 errors, 0 warnings), confirmed in the Pav Ladder Endurance run.
- The bot's header comment states "SUBMISSION version of skantbot" and notes it does NOT import `os` because "the tournament validator forbids it."
- The Pav bot analysis doc (`docs/research-source-docs/pav_bot_analysis.md`) explicitly refers to Pav versions and their Optuna tuning, indicating this is an independently developed bot by a third-party competitor.
- The official competition rules (in `docs/official-fullhouse-engine/README.md`) state: "No reading another bot's code or hole cards", "No collusion", and require bots to "play independently."
- The official CONTRIBUTING.md states the engine is frozen and describes the rules subsystem, but does not address third-party bot copies.

**Inference (clearly separated from facts):**
- `external_pav_skantbot7_8` developed by Pav1602 is a third-party competitor's bot, not a local reference bot or official benchmark.
- **Submitting it directly**: Submitting Pav's exact code under a different name would almost certainly violate the competition's anti-collusion and independent-bot requirements. The validator checks AST-level imports but does not compare code similarity — however, the competition organizers could detect identical submissions at the binary/code level.
- **Copying it structurally**: Copying specific structural ideas (like the mixed-frequency preflop pipeline, the `_effective_freq()` function, the `BehaviouralProfile` class) into a new mybot derivative is a gray area. It is common practice in programming competitions to study opponents' approaches, but the boundaries of what constitutes "copying" vs. "studying" are not formally defined in the competition docs. The safest interpretation: implement the *idea* (stack-aware tightness, field-shrink widening, mixed-frequency preflop) from scratch, not by copy-pasting Pav's code.
- **Using it as benchmark-only**: Confirmed appropriate. Running match.py with Pav bots as opponents is standard evaluation methodology and does not violate any rule.

**Summary: `external_pav_skantbot7_8` is a benchmark-only asset. Submitting it directly is forbidden. Structurally copying it is unclear — implementing the ideas from scratch is the safest path.**

### 2. Structural Comparison of Four Bot Implementations

| Dimension | Pav 7.8 (1,766 lines) | value_risk_v3 (620 lines) | drawdisc_v1 (632 lines) | anti_bal_v1 (702 lines) |
|-----------|----------------------|---------------------------|-------------------------|------------------------|
| **Architecture** | Single-file procedural, strict 11-section spec | Single-file procedural | Single-file procedural | Single-file procedural |
| **Config system** | `@dataclass Config` with 60+ Optuna-tuned params | Hardcoded magic numbers throughout | Hardcoded magic numbers throughout | Hardcoded magic numbers, inline `_exploit_profile()` |
| **Preflop** | GTO chart lookup → 6-factor frequency pipeline (`_effective_freq()`) → randomized mixed-strategy decision | Hand-score → `premium/strong/playable/weak` groups → position-adjusted thresholds | Identical to value_risk_v3 (same `_preflop_score`, same groups, same thresholds) | `_preflop_score` + `_exploit_profile()` for dynamic threshold shifts |
| **Preflop range source** | PokerCoaching Implementable GTO charts (15 position-pair charts + 5 HU charts) | Hardcoded score function (ranks-weighted heuristic) | Same score function as value_risk_v3 | Same score function as value_risk_v3 |
| **Opponent modeling** | `BehaviouralProfile` class — 10-track Beta-Binomial + showdown strength + aggression factor + bet sizing history | None | None | `_exploit_profile()` — match_action_log scanning for loose_aggro/passive/station/overfold flags |
| **Postflop equity** | eval7 MC vs random or vs aggressor's likely range (with `aggressor_likely_range()` narrowing) | eval7 MC vs random, LCG-seeded | Same as value_risk_v3 | Same as value_risk_v3 |
| **Bluff policy** | Explicit bluff frequencies: `bluff_freq_ip=0.056`, `bluff_freq_oop=0.101`. Multi-barrel bluff vs folders. River MDF + V2B with blocker adjustment | `_good_bluff_spot()` — position+opponent+wetness gate, 18% mix chance | Same `_good_bluff_spot()` as value_risk_v3 | `_good_bluff_spot()` gated by exploit profile (overfold bonus, station suppression) |
| **Risk control** | `passes_variance_check()` (quadratic penalty), `stack_risked_pct()` thresholds (high/medium), SPR commitment model, jam-or-fold thresholds | Inline pressure/call_pressure checks (e.g., `pressure >= 0.55 and made_rank < 3`) | Explicit draw-fold gate at turn/river high pressure. Tighter draw-call caps | Lighter aggression_tax (0.03 vs 0.04), exploit-aware call_margin_delta |
| **Draw handling** | No explicit draw category — draws handled implicitly via equity thresholds | `_draw_score()`: 2 for flush draw, 2 for straight draw, 1 for overcards | **Stricter**: turn draws fold at pressure ≥0.28 or opponents≥3; river draws always fold if unimproved | Same basic draw scoring as value_risk_v3, exploit-gated bluffing with draws |
| **Heads-up** | Separate HU branch with 5 dedicated HU range charts (`HU_BTN_OPEN_FREQS`, `HU_BB_3BET_FREQS`, etc.) | No HU branch — uses same 6-max logic | Same as value_risk_v3 — no HU branch | Same as value_risk_v3 — no HU branch |
| **All-in thresholds** | `fourbet_commit_threshold=0.25`, `shallow_jam_threshold_bb=40.0`, explicit `TIGHT_MONSTERS`/`PURE_MONSTERS` sets | `stack <= owed` → pair_rank≥12 → all_in only | Same as value_risk_v3 | Same as value_risk_v3 |
| **Deterministic RNG** | `zlib.crc32(hand_id + seat)` — CRN-compatible | FNV-1a hash of hand_id + pot + action_log length | Same FNV-1a seed | Same FNV-1a seed |
| **C-bet sophistication** | Board-texture-adjusted (paired/monotone/connected/high_card coefficients), multiway-penalty exponent, opponent fold-to-cbet sensitive | Not present — c-bet is not a separate concept in the postflop logic | Not present | Not present |

**Key structural differences between the three mybots:**

- `value_risk_v3` and `drawdisc_v1` are **near-identical siblings** (same preflop scorer, same equity estimator, same board analysis functions, same helper infrastructure). They differ ONLY in postflop thresholds:
  - `drawdisc_v1` tightens draw-call caps (pressure ≤0.32 vs ≤0.42, river draws always fold if draw_score>0 and made_rank<2), tightens river value-bet equity floors (0.48 vs 0.46), and adds explicit turn draw-fold gates.
  - In practice, `drawdisc_v1` is `value_risk_v3` with stricter draw discipline.
- `anti_balanced_v1` shares the same base skeleton as value_risk_v3/drawdisc_v1 but adds the `_exploit_profile()` inline opponent classification system and uses dynamic threshold shifts (`call_margin_delta`, `value_bonus`).

### 3. Existing Mybot Variants with Pav-Like Structural Features

**6.0 Alpha** (`docs/official-fullhouse-engine/bots/mybot_6_0_alpha/`):
- GTO chart-driven preflop (from 5.2.7), formula-driven postflop (from anti_balanced_v1).
- Zero risk penalties, discrete opponent flags (loose_aggro/passive/station/overfold).
- Explicitly removed EV calculation, range modeling, risk penalties, cold-start caution, river MDF — adopting Pav's "calibration > complexity" philosophy.
- Hard-field comparison result: **mean -6,725, 0/4 positive, 0/4 busts** at 400h (consistently losing but survivable).

**6.0 Beta** (`docs/official-fullhouse-engine/bots/mybot_6_0_beta/`):
- GTO chart-driven preflop with Pav-like `_effective_freq()` pipeline, config dataclass with `stack_full_threshold_bb`, `field_shrink_widening`, `variance_c` penalty.
- Result from Pav bot analysis: **Swiss -23,950 weak field, -41,000 strong field, 0% bust rate**.

**6.0 Gamma** (`docs/official-fullhouse-engine/bots/mybot_6_0_gamma/`):
- Development plan explicitly targets: anti_balanced_v1 base + Pav 8-series preflop frequency pipeline + solver-calibrated postflop thresholds.
- Step 1 (GTO chart selection) completed — found that preflop charts are not the bottleneck; postflop exploitation depth is.
- **Status**: under development, no benchmark metrics yet.

**5.4.1** (`docs/official-fullhouse-engine/bots/mybot_5_4_1/`):
- Has `range_preflop.py` with stack-aware tightness and field-shrink widening from the 5.x Pav-inspired pipeline.
- Comparison report at `docs/research-source-docs/bot5series_research/cross_version_comparison/cross_version_comparison_report.md`.

**Finding**: No existing mybot variant has fully implemented Pav 7.8's specific winning combination: (a) mixed-frequency GTO preflop pipeline with 6-factor adjustment, (b) BehaviouralProfile with 10-track Beta-Binomial priors, (c) aggressor_likely_range() narrowing, (d) river-specific MDF+V2B logic, AND (e) board-texture-adjusted c-bet with multiway penalty. The 6.0 Beta and 5.4.1 series adopted subsets of these features but never combined the full set in a validated module.

### 4. Likely Causes of Pav 7.8's Endurance Edge

Analysis is based on code-structure comparison, not counterfactual ablation. Where a mechanism maps to a documented Pav-bot weakness in the mybot codebase, that relationship is cited.

#### 4.1 Preflop Discipline (high likelihood)
- **Pav 7.8** (`bot.py:1161-1189`): `_effective_freq()` applies 6 factors: position aggression × stack tightness (linear interpolation 0.80–1.00 across 30–80bb) × field widening × scenario tightness (rfi=1.44, threebet=0.97, fourbet=1.31) × match-standing modifier. Each hand's raise frequency is a tuned continuous value, not binary.
- **mybots**: The score-based system (e.g., `_preflop_score()` → premium/strong/playable/weak) has no stack-depth curve, no field-size adjustment, and uses hardcoded binary thresholds rather than continuous mixed frequencies.
- **Mechanism**: In knockout format, Pav 7.8's stack-aware tightness means shorter stacks play tighter, avoiding marginal spots that lead to busts. The mybots play the same preflop ranges at 10bb as at 100bb.

#### 4.2 Postflop Value Extraction (moderate likelihood)
- **Pav 7.8** (`bot.py:1599-1607`): Value-bet sizing scales with opponent VPIP (`cfg.k_value_size_vs_station`), extracting more from calling stations. Thin value IP threshold at 0.51 equity. Thin value OOP vs passive opponents at 0.49 equity.
- **mybots**: Value betting uses fixed fractions (e.g., `0.74 + 0.10 * wetness`) with no opponent-specific sizing. Station exploitation is absent from value_risk_v3 and drawdisc_v1 entirely; anti_balanced_v1 adds only `value_bonus` of +0.07 for calling stations.
- **Mechanism**: Pav extracts more chips per made hand from weak opponents, widening its chip lead.

#### 4.3 Bluff Policy (low likelihood)
- Both Pav and mybots use conservative bluff frequencies. Pav's `bluff_freq_ip=0.056`, `bluff_freq_oop=0.101` — very low. The mybots' `_good_bluff_spot()` fires at 18% mix, but only in narrow conditions (≤2 opponents, wetness<2, equity<0.24, good position).
- **Verdict**: Unlikely to explain the gap. Both families bluff rarely and selectively.

#### 4.4 Draw Handling (moderate likelihood)
- **Pav 7.8**: No explicit draw categorization. Draws are handled through equity thresholds — if equity exceeds the call/raise threshold, action proceeds regardless of draw status. This avoids the mybot pattern of folding strong combo draws (flush+straight) at high pressure.
- **drawdisc_v1**: Explicitly folds turn draws at pressure≥0.28 or opponents≥3 (line 191-193), and folds all river draws unimproved (line 195-196). This is over-folding equity in spots where Pav would call with a 12-out+ draw.
- **Mechanism**: drawdisc_v1's draw discipline is counterproductively strict. At 2,000h endurance, folding medium-strength draws at turn/river leaks equity that Pav 7.8's equity-based approach captures.

#### 4.5 Pot/Stack Risk Control (high likelihood)
- **Pav 7.8** (`bot.py:1192-1211`): `passes_variance_check()` applies a quadratic penalty `variance_c * (risk_pct ** 2)` where `variance_c=0.018` — a very light penalty. Stack preservation thresholds trigger only at 15% and 30% risk.
- **mybots**: Multiple hardcoded pressure thresholds (e.g., `pressure >= 0.55 and made_rank < 3` → fold, `pressure >= 0.38` for thin showdown → fold). These are static and don't scale with stack depth.
- **Mechanism**: Pav's lighter, stack-aware risk control keeps it in more pots at moderate risk levels, accumulating chips over thousands of hands. The mybots fold more often in these marginal spots, bleeding blinds.

#### 4.6 All-In Thresholds (moderate likelihood)
- **Pav 7.8** (`bot.py:135-139`): `fourbet_commit_threshold=0.25` — if 4-betting would commit >25% of stack, switch to jam-or-fold. `shallow_jam_threshold_bb=40.0` — below 40bb facing a 3-bet, jam-or-fold. `TIGHT_MONSTERS = {"AA", "KK", "QQ", "AKs"}` — only these hands auto-jam.
- **mybots**: `stack <= owed` → pair_rank≥12 → all_in. No intermediate jam-or-fold logic for medium stacks. No shallow stack heuristics.
- **Mechanism**: Pav avoids the middle-ground of calling off 25-40% of stack with marginal hands — a scenario where the mybots can bleed chips and then bust on the next street.

#### 4.7 Heads-Up Behavior (moderate likelihood)
- **Pav 7.8** (`bot.py:1396-1469`): Separate `decide_preflop_hu()` function with 5 dedicated HU range charts. HU BTN open is 137 hands (very wide). HU BB 3-bet range is tight value.
- **mybots**: No HU-specific logic. The same 6-max preflop ranges apply regardless of player count (though `_position_score` adapts).
- **Mechanism**: In knockout format, tables shrink to 2-3 players as opponents bust. Pav's HU-optimized ranges give it an edge in these high-leverage endgame spots. The mybots are playing HU with 6-max ranges, missing the opportunity to widen profitably.

#### 4.8 Opponent Adaptation (moderate likelihood)
- **Pav 7.8** (`bot.py:513-758`): `BehaviouralProfile` with 10 tracked stats, Beta-Binomial priors (strength=15), continuous feature estimation. Three opponent types: maniac, station, unknown. Every equity threshold + c-bet decision + bluff frequency is opponent-adjusted.
- **mybots**: value_risk_v3 and drawdisc_v1 have **zero opponent adaptation**. anti_balanced_v1 has `_exploit_profile()` with 4 discrete flags from `match_action_log` scanning, but no Bayesian smoothing.
- **Mechanism**: Pav adjusts to individual opponents within each match. The mybots treat all opponents identically. In a field with varied opponent types, Pav extracts more EV from exploitable opponents while the mybots leave it on the table.

#### 4.9 Simplicity Advantage (low likelihood as standalone, high as amplifier)
- Pav 7.8 is 1,766 lines of single-file procedural code with exactly 2 dataclasses and zero abstraction layers. The mybots range from 620-702 lines with no abstraction layers either — but they are *under-engineered* rather than *simple*. Pav's additional 1,100 lines encode functional opponent modeling and preflop mixed strategies, not architectural overhead.
- **Verdict**: Simplicity is an amplifier, not a root cause. Pav's code is correctly calibrated across its feature set; the mybots are simple but uncalibrated. Adding features to mybots without calibration is the path that produced 5.2's 5,379-line loss.

### 5. Recommended Next Development Candidate

**Candidate**: `mybot_value_risk_v4` — a derivative of `mybot_value_risk_v3` with a transplanted Pav-style preflop frequency pipeline.

**Base bot**: `mybot_value_risk_v3` (the least-bad mybot at 2,000h: -6,639 mean, 60% bust rate, 2/5 full-length survival).

**Exact mechanisms to import (from scratch, not copy-paste):**

1. **Mixed-frequency preflop**: Replace the `_preflop_score()` → premium/strong/playable/weak binary system with a chart-based frequency lookup that:
   - Uses the PokerCoaching GTO range charts already available in Pav 7.8's code (lines 290-365), but implemented via the existing `_stable_seed` RNG rather than `zlib.crc32`.
   - Applies a 3-factor pipeline: stack_tightness (linear 30→80bb), field_widening (n_active<6 multiplier), and scenario_tightness (separate multipliers for open/3bet/4bet).

2. **Preserve from value_risk_v3**:
   - The entire postflop equity estimation (`_estimate_equity`) — already working and validated.
   - The board texture analysis (`_board_wetness`, `_board_is_paired`, `_straight_risk`).
   - The made-hand valuation (`_made_rank`, `_value_grade`, `_draw_score`).
   - The shell infrastructure (`_raise_or_check`, `_safe_passive`, `_stable_seed`, `_mix`, `_lcg`, `_num`).

3. **Remove/don't carry over**:
   - The old `_preflop_score()` and `_preflop()` function — fully replaced by the chart pipeline.
   - The 18% mix-based `_good_bluff_spot()` — keep for now (this is a separate experiment).

4. **Do NOT add** (preserving narrow scope):
   - No BehaviouralProfile opponent model — this is a separate experiment. Use value_risk_v3's zero-adaptation postflop.
   - No river MDF/V2B module — out of scope.
   - No c-bet texture adjustments — keep value_risk_v3's postflop as-is.
   - No HU-specific branch — keep 6-max logic for all player counts.

**Expected tradeoffs:**
- **Upside**: If the preflop frequency pipeline is the dominant driver of Pav's edge (per the Pav program structure analysis, section 9.2: "The Preflop Frequency Pipeline Is the Single Biggest Gap"), then this single change could move value_risk_v3 from -6,639 toward breakeven or positive against the Pav ladder. The mybot_5_0 analysis explicitly recommends adopting `_effective_freq()` as "~30 lines of code and the highest-leverage change."
- **Downside**: Without opponent adaptation, the bot will still play identically against maniacs vs. nits. Without HU-specific ranges, it will leak in 2-3 player endgames. Expected ceiling is approximately Pav 7.7 level (the weakest Pav variant, +2,000 mean) rather than Pav 7.8 level.
- **Risk**: If Pav's edge is primarily from opponent adaptation and postflop equity-vs-range, not from the preflop pipeline, this derivative may show no improvement. This is exactly the question the experiment answers.

**Ablation/evaluation design:**

```
Phase A — Validate (5 min):
  python sandbox/validator.py bots/mybot_value_risk_v4 --json

Phase B — Ablation: mybot_value_risk_v3 baseline (2 seeds):
  python sandbox/match.py \
    bots/mybot_value_risk_v3 \
    bots/mybot_final_drawdiscipline_v1 \
    bots/mybot_anti_balanced_v1 \
    bots/external_pav_skantbot7_7 \
    bots/external_pav_skantbot7_8 \
    bots/external_pav_skantbot7_9 \
    --hands 2000 --seed 6101 --json
  (repeat with seed 6102)

Phase C — Ablation: mybot_value_risk_v4 (2 seeds):
  Same command, replacing value_risk_v3 with value_risk_v4, seeds 6103-6104.

Phase D — Decision rule:
  - If v4 mean delta > v3 mean delta by ≥ 5,000: proceed with v4 as submission candidate.
  - If v4 == v3 (within ±5,000): preflop pipeline is not the bottleneck; opponent adaptation or HU optimization is.
  - If v4 < v3 by ≥ 5,000: the chart pipeline is harmful without accompanying opponent model.
```

**Time budget**: ~30 min implementation + ~15 min validation + full match time. This is narrow enough for a rapid deadline-day experiment. The implementation is ~100 lines of new code (chart dicts + `_effective_freq()` + modified `_preflop()`).

## Next Experiment

Execute the Phase A-D experiment described in section 5 above, starting with `mybot_value_risk_v4` implementation. If Phase D shows no improvement, pivot to: head-to-head `mybot_anti_balanced_v1` vs `external_pav_skantbot7_8` with hand-log capture to identify which specific hand categories produce the largest EV gap.

## Artifacts

N/A — no simulations run. This report is the primary artifact.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **All bot files inspected**: See candidate paths in Environment section.
- **Docs consulted**: See inspection commands in Environment section.
- **No randomness involved**: this is a deterministic code-inspection pass.
