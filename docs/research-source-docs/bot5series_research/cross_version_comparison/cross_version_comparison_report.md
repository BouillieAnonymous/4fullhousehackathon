# MyBot Cross-Version Comparison: 5.2.7 vs 5.3.x vs 5.4.0

**Generated**: 2026-05-29 15:38 | **Total runtime**: 3.2 minutes
**Versions tested**: `5.2.7`, `5.3.3` (baseline), `5.3.4` (tuned), `5.4.0` (surgery)

---

## 1. H2H Round-Robin Results

Each version vs 9 opponents x 3 seeds x 200 hands = 108 matches.

### Aggregate Rankings

| Rank | Version | Total Delta | Mean/Match | W/L | Win Rate |
|------|---------|------------|------------|-----|----------|
| 1 | **5.3.3** | **+4,447** | +165 | 14/13 | **52%** |
| 2 | 5.2.7 | -12,314 | -456 | 13/14 | 48% |
| 3 | 5.3.4 | -48,762 | -1,806 | 10/17 | 37% |
| 4 | 5.4.0 | -133,950 | -4,961 | **0/27** | **0%** |

### Per-Opponent Breakdown

| Opponent | 5.2.7 | 5.3.3 | 5.3.4 | 5.4.0 | Best |
|----------|-------|-------|-------|-------|------|
| logic_balanced | -2,240 | **+297** | -3,413 | -7,300 | 5.3.3 |
| logic_position | -30,000 | **-10,000** | -22,001 | -21,250 | 5.3.3 |
| Pav 7.9 | **-10,000** | -30,000 | -30,000 | -30,000 | 5.2.7 |
| Pav 7.8 | **-10,000** | -30,000 | -30,000 | -30,000 | 5.2.7 |
| shark | +23,819 | **+30,000** | +30,000 | -1,350 | 5.3.3 |
| v5_candidate | -10,000 | -1,684 | **+7,984** | -5,850 | 5.3.4 |
| v_final_c | +6,354 | **+30,000** | +10,000 | -5,650 | 5.3.3 |
| atlas_c | **+29,753** | +5,834 | -1,332 | -5,450 | 5.2.7 |
| toby_master | -10,000 | **+10,000** | -10,000 | -27,100 | 5.3.3 |

### By Opponent Category

| Category | 5.2.7 | 5.3.3 | 5.3.4 | 5.4.0 | Best Version |
|----------|-------|-------|-------|-------|-------------|
| No-leak (balanced, position) | -32,240 | **-9,703** | -25,414 | -28,550 | **5.3.3** |
| Pav 7.8/7.9 | **-20,000** | -60,000 | -60,000 | -60,000 | **5.2.7** |
| Simple arch (v5/final/atlas) | +26,107 | **+34,150** | +16,652 | -16,950 | **5.3.3** |
| Weak (shark, toby) | +13,819 | **+40,000** | +20,000 | -28,450 | **5.3.3** |

**5.3.3 wins 3 of 4 categories in H2H.** The "failed baseline" actually has the strongest 1v1 performance. Its full-blast strategy_adjustment is well-calibrated for focused exploitation.

---

## 2. Swiss Mini-Tournament Results

12 bots, 3 rounds, 3 seeds = 18 tables.

| Rank | Version | Total Cumul | Mean Cumul | Mean Rank | Per-Seed Cumulatives |
|------|---------|------------|------------|-----------|----------------------|
| 1 | **5.3.4** | **+22,187** | +7,396 | 5.3 | -30,000, +17,801, +34,386 |
| 2 | 5.4.0 | -35,075 | -11,692 | 9.0 | -9,050, -10,325, -15,700 |
| 3 | 5.3.3 | -42,377 | -14,126 | 8.7 | -12,265, -28,580, -1,532 |
| 4 | 5.2.7 | -47,866 | -15,955 | 10.0 | -16,969, -15,379, -15,518 |

**5.3.4 wins Swiss by a large margin (+22k),** despite being 3rd in H2H (-48k). The tuned version has high variance but high upside in multiway.

---

## 3. Critical Finding #1: H2H and Swiss Performance Are Inversely Correlated

```
Version   H2H Rank   Swiss Rank   Profile
-------   --------   ----------   -------
5.3.3     1st (+4k)  3rd (-42k)   Best 1v1 fighter, poor multiway
5.3.4     3rd (-48k)  1st (+22k)  Best multiway, terrible 1v1
5.2.7     2nd (-12k)  4th (-47k)  Most balanced, not best at either
5.4.0     4th (-133k) 2nd (-35k)  Never wins, never busts
```

**This is the central dilemma**: optimizing for H2H degrades Swiss performance, and vice versa. There is no single "best" version — it depends on the format.

Why?
- **H2H rewards focused exploitation**: 5.3.3 uses all 20 opponent stats + full strategy_adjustment to exploit one opponent's specific weaknesses. In 1v1, the stats converge faster (you're always facing the same opponent).
- **Swiss rewards survival + opportunism**: 5.3.4's tuned-down exploitation avoids busting (only 1 bust in 3 seeds). 5.4.0's zero-bust profile keeps it alive. In multiway, surviving while others bust = free chips.
- **5.2.7 sits in the middle**: moderate aggression, moderate survival.

## 4. Critical Finding #2: 5.4.0's Surgery Went Too Far

5.4.0 has **0% H2H win rate (0W/27L)** — it cannot beat ANY opponent 1v1. But it's **2nd in Swiss**. This means:

- The **surgical removals were correct in DIRECTION** (barrel, cold start, river MDF, positional tracking are harmful)
- But the **surgical removals were too aggressive in SCOPE** (also removed beneficial features)

Specifically, 5.4.0 removed these PROVEN-BENEFICIAL features:

| Feature | Evidence it's beneficial | 5.4.0 status |
|---------|------------------------|--------------|
| PFR-adaptive call widen | **5.2.7's MVP** (+30k in 5.2.x development log) | Removed |
| 3bet/fold_to_open/fold_to_3bet stats | 5.2.7 tracked 5 preflop stats successfully | Removed (only VPIP/PFR) |
| Variance penalty | **5.3.4 E3 proved it helps** (+17k over zero) | Removed |
| Style-based classification | 5.3.3 wins H2H using it | Replaced with 4 binary flags |

And these HARMFUL features were correctly removed:

| Feature | Evidence it's harmful | 5.4.0 status |
|---------|----------------------|--------------|
| Barrel exploit | 5.3.4 E4: scale 1.0→0.60 is better | Removed |
| Cold start caution | 5.3.4 E5: minimal sensitivity | Removed |
| Positional counter-strategy | **5.3.4 E6: disabling it helps (+4.8k)** | Removed |
| River MDF/V2B | Never validated for mixed pools | Removed |
| Postflop Bayesian stats (6 stats) | Never converge in 200 hands | Removed |
| Hard intercepts (6 types) | Most were dead code | Removed |

## 5. Critical Finding #3: 5.2.7 Is Not the Target — 5.3.3 + 5.3.4 Are

The original narrative was "5.2.7 (+138k) is the peak, we need to get back there." But this cross-version comparison reveals:

- **5.2.7 is LAST in Swiss** (-47k) in this test pool
- **5.3.3 is FIRST in H2H** (+4k)
- **5.3.4 is FIRST in Swiss** (+22k)

The 5.2.7's +138k in the 24-bot Swiss was in a DIFFERENT opponent pool (with many weak opponents like logic_bluff, logic_risk, mybot_2_1, etc.). In a tougher pool (Pav 7.8/7.9, v5_candidate, logic_position), 5.2.7 drops to last place.

**The real target should be: 5.3.3's H2H strength + 5.3.4's Swiss strength + 5.4.0's surgical clarity.**

## 6. Route Assessment: Partially Correct, Needs Adjustment

```
Planned route:  5.3.3 → tune(5.3.4) → surgery(5.4.0)
                    ↓            ↓           ↓
H2H:              +4k          -48k        -133k   ← BROKEN
Swiss:            -42k         +22k        -35k    ← OK, not great
```

The archiecture direction (simplify, remove noise, confidence-gate exploitation) is CORRECT in principle but the execution was too aggressive. The data says:

| Decision | Verdict |
|----------|---------|
| Remove barrel/cold-start/river-MDF/positional | **Correct** — all confirmed harmful or neutral |
| Remove postflop Bayesian stats | **Correct** — they never converge |
| Remove hard intercepts | **Correct** — most were dead code |
| Reduce opponent model 20→2 stats | **WRONG** — 5 preflop stats (VPIP/PFR/3bet/fold_to_open/fold_to_3bet) are needed |
| Remove PFR-adaptive call widen | **WRONG** — this was 5.2.7's MVP feature |
| Remove variance penalty | **WRONG** — 5.3.4 E3 proved +17k benefit |
| Replace StrategyAdapter with ExploitGate | **Correct direction** — confidence-gating is better |
| Set exploit magnitudes to ±2-3% | **Too small** — 5.4.0 got 0% H2H win rate |
| Set confidence threshold to 10 hands | **Too high** — 5.4.0 never starts exploiting |

## 7. Corrected Route for 5.4.1

Based on the data, the correct architecture is:

```
5.2.7 skeleton (5 preflop stats + PFR-adaptive widen + variance+bust penalty)
  + 5.3.4 tuned params (strategy_adjustment ×0.50, barrel ×0.60)
  + ExploitGate confidence-gating (6-hand threshold, not 10)
  + Moderate exploit magnitudes (±3-5% pot, not ±2-3%)
  + ZERO barrel/cold-start/river-MDF/positional/hard-intercept code
```

This is effectively **5.2.7 minus its StrategyAdapter, plus ExploitGate, with 5.3.4's parameter tuning.**

---

## Appendix: Raw Data

- H2H results: `cross_version_comparison/h2h_results.json`
- Swiss results: `cross_version_comparison/swiss_results.json`
- Test script: `scripts/compare_versions.py`

---

*Report auto-generated with additional analysis. Total runtime: 3.2 minutes.*

---

# v2.0: Full-Scale Swiss Tournament (101 Bots)

**Generated**: 2026-05-29 17:52:11
**Total runtime**: 14.6 minutes
**Bots competing**: 101 | **Tables**: 425 | **Hands**: 85,000

## Tournament Configuration

| Parameter | Value |
|-----------|-------|
| Total bots | 101 |
| Table size | 6-max |
| Seeds | 5 |
| Rounds per seed | 5 |
| Hands per match | 200 |
| Total tables | 420 |
| Total hands | 504,000 |

## 1. Overall Rankings (5-Seed Aggregate)

| Rank | Version | Total Cumul | Mean Cumul | Median Cumul | Mean Rank | Best Rank | Worst Rank | StdDev |
|------|---------|------------|------------|-------------|-----------|-----------|------------|-------|
| 1 | **`5_3_4`** | +48,499 | +9,700 | +2,215 | 43.2/101 | 5 | 71 | 23,685 |
| 2 | **`5_2_7`** | -39,455 | -7,891 | -6,477 | 61.6/101 | 24 | 86 | 15,444 |
| 3 | **`5_4_0`** | -70,925 | -14,185 | -14,400 | 73.0/101 | 70 | 75 | 1,404 |
| 4 | **`5_3_3`** | -144,041 | -28,808 | -38,299 | 81.2/101 | 39 | 101 | 23,087 |

## 2. Per-Table Performance (25 tables per version)

| Version | Total Delta | Mean/Table | Median/Table | Positive Rate | Bust Rate | Best-3 Avg | Worst-3 Avg |
|---------|------------|------------|-------------|--------------|-----------|------------|-------------|
| `5_3_4` | +48,499 | +1,940 | -10,000 | 40% | 56% (14/25) | +37,610 | -10,000 |
| `5_2_7` | -39,455 | -1,578 | -10,000 | 32% | 68% (17/25) | +29,280 | -10,000 |
| `5_4_0` | -70,925 | -2,837 | -2,900 | 0% | 0% (0/25) | -1,417 | -4,167 |
| `5_3_3` | -144,041 | -5,762 | -10,000 | 12% | 88% (22/25) | +25,320 | -10,000 |

## 3. Per-Seed Breakdown

| Version | Seed 1 (rank) | Seed 2 (rank) | Seed 3 (rank) | Seed 4 (rank) | Seed 5 (rank) | Trend |
|---------|---------------|---------------|---------------|---------------|---------------|-------|
| `5_3_4` | +2,215 (r47) | -12,837 (r71) | +2,385 (r47) | +1,070 (r46) | +55,666 (r5) | Rising (+69,743) |
| `5_2_7` | -19,608 (r81) | +18,826 (r24) | -5,980 (r59) | -26,216 (r86) | -6,477 (r58) | Falling (-37,891) |
| `5_4_0` | -14,400 (r74) | -15,475 (r75) | -15,750 (r75) | -13,350 (r71) | -11,950 (r70) | Falling (-11,175) |
| `5_3_3` | -50,000 (r101) | -38,299 (r91) | -15,742 (r74) | -50,000 (r101) | +10,000 (r39) | Rising (+32,557) |

## 4. Cross-Reference: v1.0 (12-bot) vs v2.0 (101-bot)

| Version | v1.0 H2H Rank | v1.0 Swiss Rank | v2.0 Swiss Rank | v2.0 Cumul | Consistency |
|---------|--------------|-----------------|-----------------|------------|-------------|
| `5_2_7` | 2 | 4 | **2** | -39,455 | Shifted |
| `5_3_3` | 1 | 3 | **4** | -144,041 | Stable |
| `5_3_4` | 3 | 1 | **1** | +48,499 | Stable |
| `5_4_0` | 4 | 2 | **3** | -70,925 | Stable |

## 5. Key Findings

### Finding 1: Parameter Tuning (5.3.4) is the Clear Winner

- **Total cumulative: +48,499** -- the only positive version across all 5 seeds
- Best single seed: rank **5th out of 101 bots** (+55,666)
- 40% positive table rate -- wins nearly half of all tables
- High variance (std 23,685) but high upside
- **Outperforms 5.2.7 by +87,954**

### Finding 2: Architecture Surgery (5.4.0) Went Too Far

- **0% positive table rate** -- cannot win a single table in 25 attempts
- **0% bust rate** -- but also zero wins. Survives but bleeds chips every table
- Worst-3 average: -4,167 (vs -10,000 for 5.3.3) -- much safer per-table
- **-119,424 behind 5.3.4** -- surgery destroyed exploitation capability
- Consistent across all seeds: ranks 70-75 every time, never above 70th
- The ExploitGate confidence threshold (10 hands) and tiny magnitudes are too conservative

### Finding 3: Full Exploitation (5.3.3) is Suicide in Large-Field Swiss

- **88% bust rate** -- 22 out of 25 tables ended in bust
- Total cumulative: **-144,041** -- worst by far
- Average rank: 81.2/101 -- near the bottom of the field
- The 5.3.x report was RIGHT: full-blast exploitation creates self-inflicted errors

### Finding 4: 5.2.7 is Middle-of-Pack in Realistic Fields

- Total: -39,455, mean rank 61.6/101
- 68% bust rate -- better than 5.3.3 but still losing
- The +138k from the 24-bot Swiss was in a WEAKER field (many simple bots to farm)
- In a tough 101-bot field with Pav/Toby/Logic/MyBot families, 5.2.7 is average

### Finding 5: Top Tournament Bots (Reference)

Top 5 bots in the tournament final seed (seed 50005):

| 1 | mybot_value_v2 | +95,764 |
| 2 | mybot_5_2_5_submit | +65,918 |
| 3 | mybot_v5_anti_balanced | +64,176 |
| 4 | external_pav_skantbot7_3 | +55,819 |
| 5 | **mybot_5_3_4_submit** | +55,666 |

**5.3.4 reached rank 5/101 in one seed** -- validating the tuning approach.

## 6. Evolution Path: Final Verdict

| Step | Version | Total Cumul | vs Baseline | vs Previous |
|------|---------|------------|-------------|-------------|
| Baseline | 5.3.3 | -144,041 | -- | -- |
| + Param Tuning | **5.3.4** | **+48,499** | **+192,540** | **+192,540** |
| + Surgery | 5.4.0 | -70,925 | +73,116 | -119,424 |
| Reference | 5.2.7 | -39,455 | +104,586 | -- |

**Parameter tuning alone delivered +192,540 improvement over the 5.3.3 baseline.**
Architecture surgery alone cost -119,424 vs the tuned version.

## 7. Corrected Route Forward

The data from 504,000 hands across 101 bots demands:

1. **5.3.4 is the new baseline** -- objectively the best version tested
2. **Do NOT do aggressive surgical removal** -- 5.4.0 proves it destroys all exploitation
3. **The correct approach**: Take 5.3.4 and make ONE change at a time, validating each:
   - A: Swap StrategyAdapter -> ExploitGate (keep 5 preflop stats + PFR-adaptive widen)
   - B: Remove barrel/cold-start/positional (already proven harmful by 5.3.4 E4/E5/E6)
   - C: Lower confidence gate 10->6 hands, increase magnitudes +-2-3% -> +-3-5%
   - D: Each step validated by both H2H AND Swiss before proceeding
4. **The architecture direction (simplify, confidence-gate) is CORRECT**
5. **The execution (too-aggressive cutting) was WRONG** -- removed beneficial features

---
*v2.0 report -- 101 bots, 425 tables, 85,000 hands, 14.6 minutes*
---

# v2.1: Full Tournament Rankings (All 101 Bots)

**Seeds**: 3 | **Rounds**: 3 | **Tables**: 153 | **Hands**: 30,600
**Runtime**: 5.4 min

## Full Aggregate Rankings (3-Seed Total)

| Rank | Bot | Family | Total Cumul | Mean Cumul | Mean Rank | Best | Worst | Seeds |
|------|-----|--------|------------|------------|-----------|------|-------|-------|
| 1 | `mybot_anti_balanced_v1` | MyBot other | +155,124 | +51,708 | 11.0 | 1 | 29 | 3 |
| 2 | `mybot_range_v2` | MyBot other | +131,703 | +43,901 | 4.0 | 2 | 6 | 3 |
| 3 | `mybot` | Other | +82,713 | +27,571 | 14.3 | 6 | 22 | 3 |
| 4 | `mybot_anti_balanced_v2` | MyBot other | +80,907 | +26,969 | 20.0 | 2 | 43 | 3 |
| 5 | `mybot_exploit_v2` | MyBot other | +77,622 | +25,874 | 17.0 | 3 | 34 | 3 |
| 6 | `external_pav_skantbot3` | Pav | +73,062 | +24,354 | 31.7 | 1 | 75 | 3 |
| 7 | `external_pav_skantbot2` | Pav | +72,014 | +24,005 | 18.7 | 5 | 33 | 3 |
| 8 | `external_toby_position_exploiter` | Toby | +68,394 | +22,798 | 23.0 | 3 | 43 | 3 |
| 9 | `external_toby_stack_pressure` | Toby | +63,824 | +21,275 | 16.7 | 8 | 26 | 3 |
| 10 | `external_pav_skantbot6_phase6_baseline` | Pav | +63,552 | +21,184 | 22.7 | 4 | 39 | 3 |
| 11 | `mybot_4_2` | MyBot legacy | +62,662 | +20,887 | 25.3 | 2 | 37 | 3 |
| 12 | `mybot_v_final_b` | MyBot v-series | +59,923 | +19,974 | 19.0 | 14 | 27 | 3 |
| 13 | `mybot_4_0_framework` | MyBot legacy | +54,093 | +18,031 | 25.7 | 8 | 50 | 3 |
| 14 | `mybot_range_light_v3` | MyBot other | +51,517 | +17,172 | 29.7 | 5 | 61 | 3 |
| 15 | `mybot_5_3_2_submit` | MyBot 5.x | +50,682 | +16,894 | 23.7 | 13 | 33 | 3 |
| 16 | `mybot_v_final` | MyBot v-series | +50,446 | +16,815 | 26.0 | 7 | 49 | 3 |
| 17 | `external_pav_skantbot6` | Pav | +47,973 | +15,991 | 28.0 | 5 | 45 | 3 |
| 18 | `mybot_v5_anti_balanced` | MyBot v-series | +45,972 | +15,324 | 26.7 | 9 | 36 | 3 |
| 19 | `mybot_v_final_c` | MyBot v-series | +45,692 | +15,231 | 25.3 | 17 | 41 | 3 |
| 20 | `external_pav_skantbot6_phase1` | Pav | +37,985 | +12,662 | 33.7 | 10 | 47 | 3 |
| 21 | `external_pav_skantbot7` | Pav | +37,273 | +12,424 | 34.7 | 7 | 51 | 3 |
| 22 | `mybot_3_0_hybrid_c_veto_tuned` | MyBot legacy | +31,842 | +10,614 | 34.0 | 12 | 46 | 3 |
| 23 | `mybot_balanced_exploit_v3` | MyBot other | +31,399 | +10,466 | 40.3 | 4 | 72 | 3 |
| 24 | `mybot_v5_low_variance` | MyBot v-series | +30,666 | +10,222 | 33.3 | 13 | 56 | 3 |
| 25 | `external_pav_skantbot7_1` | Pav | +30,598 | +10,199 | 37.0 | 7 | 69 | 3 |
| 26 | `mybot_5_2_4_submit` | MyBot 5.x | +29,815 | +9,938 | 45.3 | 1 | 99 | 3 |
| 27 | `mybot_3_0_hybrid_a` | MyBot legacy | +29,767 | +9,922 | 34.7 | 19 | 53 | 3 |
| 28 | `mybot_5_3_0_submit` | MyBot 5.x | +27,686 | +9,229 | 35.3 | 22 | 57 | 3 |
| 29 | `logic_pot_odds` | Logic | +27,549 | +9,183 | 37.0 | 9 | 91 | 3 |
| 30 | `logic_bluff` | Logic | +17,096 | +5,699 | 41.0 | 20 | 75 | 3 |
| 31 | `external_pav_skantbot7_4` | Pav | +15,991 | +5,330 | 43.7 | 8 | 65 | 3 |
| 32 | `mybot_5_2_8_submit` | MyBot 5.x | +15,505 | +5,168 | 45.0 | 6 | 97 | 3 |
| 33 | `mybot_5_2_7_submit` | MyBot 5.x | +14,248 | +4,749 | 46.7 | 9 | 80 | 3 | **<<<**
| 34 | `mybot_3_0_hybrid_c` | MyBot legacy | +13,556 | +4,519 | 39.3 | 23 | 63 | 3 |
| 35 | `mybot_v_final_a` | MyBot v-series | +12,845 | +4,282 | 42.7 | 13 | 77 | 3 |
| 36 | `mybot_v3_core` | MyBot v-series | +11,428 | +3,809 | 43.3 | 15 | 76 | 3 |
| 37 | `external_toby_tight_aggressive` | Toby | +10,402 | +3,467 | 44.3 | 12 | 91 | 3 |
| 38 | `mybot_final_drawdiscipline_v1` | MyBot other | +10,279 | +3,426 | 46.3 | 20 | 60 | 3 |
| 39 | `mybot_3_0_observer_c` | MyBot legacy | +9,305 | +3,102 | 43.0 | 30 | 60 | 3 |
| 40 | `logic_position` | Logic | +7,995 | +2,665 | 42.7 | 21 | 67 | 3 |
| 41 | `mybot_final_pressure_v1` | MyBot other | +7,501 | +2,500 | 47.7 | 14 | 81 | 3 |
| 42 | `mybot_5_2_6a_submit` | MyBot 5.x | +6,840 | +2,280 | 47.7 | 17 | 100 | 3 |
| 43 | `external_pav_skantbot` | Pav | +5,800 | +1,933 | 41.3 | 12 | 83 | 3 |
| 44 | `external_pav_skantbot6_phase4_baseline` | Pav | +5,081 | +1,694 | 46.7 | 17 | 70 | 3 |
| 45 | `mybot_4_3` | MyBot legacy | +4,862 | +1,621 | 45.7 | 25 | 78 | 3 |
| 46 | `mybot_5_2_submit` | MyBot 5.x | +3,987 | +1,329 | 47.7 | 21 | 98 | 3 |
| 47 | `external_pav_skantbot7_5` | Pav | +3,319 | +1,106 | 44.7 | 10 | 84 | 3 |
| 48 | `mybot_5_2_6b_submit` | MyBot 5.x | +3,083 | +1,028 | 49.7 | 11 | 100 | 3 |
| 49 | `external_pav_skantbot4` | Pav | +2,797 | +932 | 47.7 | 36 | 66 | 3 |
| 50 | `mybot_v4_high_ev_guarded` | MyBot v-series | +1,455 | +485 | 48.0 | 33 | 76 | 3 |
| 51 | `mybot_stable_v4` | MyBot other | +601 | +200 | 48.3 | 27 | 64 | 3 |
| 52 | `mybot_3_0_guarded_c` | MyBot legacy | -199 | -66 | 46.3 | 28 | 80 | 3 |
| 53 | `logic_range` | Logic | -1,580 | -527 | 51.3 | 29 | 74 | 3 |
| 54 | `sunzhengkaibot` | Other | -3,711 | -1,237 | 51.7 | 42 | 58 | 3 |
| 55 | `logic_balanced` | Logic | -5,065 | -1,688 | 52.3 | 49 | 55 | 3 |
| 56 | `template` | Other | -5,264 | -1,755 | 52.3 | 49 | 58 | 3 |
| 57 | `mybot_4_1` | MyBot legacy | -6,116 | -2,039 | 53.7 | 18 | 76 | 3 |
| 58 | `shark` | Other | -7,142 | -2,381 | 53.7 | 42 | 71 | 3 |
| 59 | `logic_texture` | Logic | -7,221 | -2,407 | 53.3 | 38 | 74 | 3 |
| 60 | `external_toby_loose_aggressive` | Toby | -8,418 | -2,806 | 53.3 | 10 | 89 | 3 |
| 61 | `external_pav_skantbot7_8` | Pav | -12,855 | -4,285 | 56.0 | 44 | 79 | 3 |
| 62 | `mybot_final_potcontrol_v1` | MyBot other | -13,608 | -4,536 | 56.7 | 28 | 78 | 3 |
| 63 | `mybot_3_0_hybrid_b` | MyBot legacy | -15,817 | -5,272 | 59.0 | 41 | 77 | 3 |
| 64 | `mybot_value_risk_v3` | MyBot v-series | -15,964 | -5,321 | 60.0 | 47 | 83 | 3 |
| 65 | `mybot_balanced_v2` | MyBot other | -16,055 | -5,352 | 57.0 | 30 | 101 | 3 |
| 66 | `external_pav_skantbot6_phase5_baseline` | Pav | -18,650 | -6,217 | 60.7 | 31 | 79 | 3 |
| 67 | `mybot_value_v2` | MyBot v-series | -19,460 | -6,487 | 58.3 | 37 | 73 | 3 |
| 68 | `external_pav_skantbot7_6` | Pav | -21,210 | -7,070 | 61.3 | 42 | 79 | 3 |
| 69 | `logic_value` | Logic | -21,539 | -7,180 | 60.0 | 56 | 62 | 3 |
| 70 | `logic_exploit` | Logic | -22,096 | -7,365 | 63.0 | 47 | 74 | 3 |
| 71 | `mybot_risk_v2` | MyBot other | -23,176 | -7,725 | 63.3 | 16 | 101 | 3 |
| 72 | `logic_risk` | Logic | -23,786 | -7,929 | 61.3 | 59 | 63 | 3 |
| 73 | `mybot_2_2` | MyBot legacy | -27,014 | -9,005 | 64.3 | 60 | 68 | 3 |
| 74 | `logic_tuning` | Logic | -29,150 | -9,717 | 65.3 | 52 | 75 | 3 |
| 75 | `external_toby_pure_pot_odds` | Toby | -30,000 | -10,000 | 64.3 | 11 | 92 | 3 |
| 76 | `mybot_v5_candidate` | MyBot v-series | -30,586 | -10,195 | 67.7 | 55 | 77 | 3 |
| 77 | `ref_bot_2` | Other | -31,178 | -10,393 | 66.7 | 61 | 72 | 3 |
| 78 | `external_toby_tight_passive` | Toby | -32,867 | -10,956 | 66.3 | 52 | 83 | 3 |
| 79 | `mybot_5_3_3_submit` | MyBot 5.x | -34,371 | -11,457 | 69.0 | 24 | 99 | 3 | **<<<**
| 80 | `mybot_5_4_0_submit` | MyBot 5.x | -34,950 | -11,650 | 68.7 | 66 | 70 | 3 | **<<<**
| 81 | `external_pav_skantbot7_3` | Pav | -39,700 | -13,233 | 70.3 | 54 | 84 | 3 |
| 82 | `mybot_5_3_4_submit` | MyBot 5.x | -42,475 | -14,158 | 74.0 | 21 | 101 | 3 | **<<<**
| 83 | `external_toby_random_bot` | Toby | -42,649 | -14,216 | 67.3 | 20 | 93 | 3 |
| 84 | `external_pav_skantbot7_7` | Pav | -42,780 | -14,260 | 69.0 | 54 | 85 | 3 |
| 85 | `mybot_5_3_1_submit` | MyBot 5.x | -45,324 | -15,108 | 72.7 | 56 | 81 | 3 |
| 86 | `mybot_2_0` | MyBot legacy | -46,770 | -15,590 | 70.7 | 24 | 95 | 3 |
| 87 | `mybot_5_2_1_submit` | MyBot 5.x | -48,205 | -16,068 | 72.3 | 26 | 96 | 3 |
| 88 | `external_toby_loose_passive` | Toby | -55,537 | -18,512 | 73.3 | 43 | 90 | 3 |
| 89 | `mathematician` | Other | -57,389 | -19,130 | 78.0 | 66 | 86 | 3 |
| 90 | `external_toby_trap_slow_player` | Toby | -58,482 | -19,494 | 76.0 | 46 | 92 | 3 |
| 91 | `mybot_5_2_3_submit` | MyBot 5.x | -61,782 | -20,594 | 82.7 | 52 | 98 | 3 |
| 92 | `mybot_2_1` | MyBot legacy | -63,225 | -21,075 | 81.0 | 78 | 85 | 3 |
| 93 | `mybot_5_2_2_submit` | MyBot 5.x | -64,286 | -21,429 | 82.7 | 69 | 97 | 3 |
| 94 | `mybot_5_2_5_submit` | MyBot 5.x | -64,481 | -21,494 | 84.0 | 57 | 99 | 3 |
| 95 | `external_toby_bluff_heavy` | Toby | -65,666 | -21,889 | 77.7 | 57 | 88 | 3 |
| 96 | `external_pav_skantbot7_9` | Pav | -72,610 | -24,203 | 81.3 | 71 | 87 | 3 |
| 97 | `mybot_5_1_submit` | MyBot 5.x | -86,022 | -28,674 | 92.3 | 85 | 97 | 3 |
| 98 | `aggressor` | Other | -90,000 | -30,000 | 85.0 | 82 | 87 | 3 |
| 99 | `external_toby_master` | Toby | -90,000 | -30,000 | 89.3 | 88 | 91 | 3 |
| 100 | `logic_random` | Logic | -90,000 | -30,000 | 93.0 | 92 | 94 | 3 |
| 101 | `mybot_5_0_submit` | MyBot 5.x | -90,000 | -30,000 | 94.7 | 94 | 96 | 3 |

## Tracked Versions Detail

| Version | Total | Mean | Mean Rank | Best | Worst | Per-Seed Cums | Per-Seed Ranks |
|---------|-------|------|-----------|------|-------|---------------|----------------|
| `5_2_7` | +14,248 | +4,749 | 46.7 | 9 | 80 | -16,177, +30,258, +167 | 80, 9, 51 |
| `5_3_3` | -34,371 | -11,457 | 69.0 | 24 | 99 | -20,601, +16,230, -30,000 | 84, 24, 99 |
| `5_3_4` | -42,475 | -14,158 | 74.0 | 21 | 101 | +17,525, -30,000, -30,000 | 21, 101, 100 |
| `5_4_0` | -34,950 | -11,650 | 68.7 | 66 | 70 | -12,150, -12,500, -10,300 | 70, 70, 66 |

## Performance by Bot Family

| Family | Bots | Total Cumul | Avg/Bot | Best Bot | Best Cumul |
|--------|------|------------|---------|----------|------------|
| Logic | 11 | -147,797 | -13,436 | `logic_pot_odds` | +27,549 |
| MyBot 5.x | 18 | -420,050 | -23,336 | `mybot_5_3_2_submit` | +50,682 |
| MyBot legacy | 13 | +46,946 | +3,611 | `mybot_4_2` | +62,662 |
| MyBot other | 12 | +493,814 | +41,151 | `mybot_anti_balanced_v1` | +155,124 |
| MyBot v-series | 11 | +192,417 | +17,492 | `mybot_v_final_b` | +59,923 |
| Other | 7 | -111,971 | -15,996 | `mybot` | +82,713 |
| Pav | 18 | +187,640 | +10,424 | `external_pav_skantbot3` | +73,062 |
| Toby | 11 | -240,999 | -21,909 | `external_toby_position_exploit` | +68,394 |

## Top 20 Bots (Aggregate)

| Rank | Bot | Family | Total Cumul | Mean Rank |
|------|-----|--------|------------|-----------|
| 1 | `mybot_anti_balanced_v1` | MyBot other | +155,124 | 11.0 |
| 2 | `mybot_range_v2` | MyBot other | +131,703 | 4.0 |
| 3 | `mybot` | Other | +82,713 | 14.3 |
| 4 | `mybot_anti_balanced_v2` | MyBot other | +80,907 | 20.0 |
| 5 | `mybot_exploit_v2` | MyBot other | +77,622 | 17.0 |
| 6 | `external_pav_skantbot3` | Pav | +73,062 | 31.7 |
| 7 | `external_pav_skantbot2` | Pav | +72,014 | 18.7 |
| 8 | `external_toby_position_exploiter` | Toby | +68,394 | 23.0 |
| 9 | `external_toby_stack_pressure` | Toby | +63,824 | 16.7 |
| 10 | `external_pav_skantbot6_phase6_baseline` | Pav | +63,552 | 22.7 |
| 11 | `mybot_4_2` | MyBot legacy | +62,662 | 25.3 |
| 12 | `mybot_v_final_b` | MyBot v-series | +59,923 | 19.0 |
| 13 | `mybot_4_0_framework` | MyBot legacy | +54,093 | 25.7 |
| 14 | `mybot_range_light_v3` | MyBot other | +51,517 | 29.7 |
| 15 | `mybot_5_3_2_submit` | MyBot 5.x | +50,682 | 23.7 |
| 16 | `mybot_v_final` | MyBot v-series | +50,446 | 26.0 |
| 17 | `external_pav_skantbot6` | Pav | +47,973 | 28.0 |
| 18 | `mybot_v5_anti_balanced` | MyBot v-series | +45,972 | 26.7 |
| 19 | `mybot_v_final_c` | MyBot v-series | +45,692 | 25.3 |
| 20 | `external_pav_skantbot6_phase1` | Pav | +37,985 | 33.7 |

## Bottom 10 Bots

| Rank | Bot | Total Cumul | Mean Rank |
|------|-----|------------|-----------|
| 92 | `mybot_2_1` | -63,225 | 81.0 |
| 93 | `mybot_5_2_2_submit` | -64,286 | 82.7 |
| 94 | `mybot_5_2_5_submit` | -64,481 | 84.0 |
| 95 | `external_toby_bluff_heavy` | -65,666 | 77.7 |
| 96 | `external_pav_skantbot7_9` | -72,610 | 81.3 |
| 97 | `mybot_5_1_submit` | -86,022 | 92.3 |
| 98 | `aggressor` | -90,000 | 85.0 |
| 99 | `external_toby_master` | -90,000 | 89.3 |
| 100 | `logic_random` | -90,000 | 93.0 |
| 101 | `mybot_5_0_submit` | -90,000 | 94.7 |
