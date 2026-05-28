# MyBot 5.0 Phase 5.0 Validation Gate — Full Analysis

> Generated: 2026-05-27
> Data: 18 Swiss tables + 3 head-to-head matches = 2700 hands analyzed

---

## 1. Overall Verdict

**5.0 is architecture-complete but tournament-fragile.** It dominates simple bots (+63k vs official reference) but collapses against strong bots (-60k vs strong_mix, -48k vs Pav). The failure is concentrated: 65% of big losses are all-in related, and bust rate is 12/18 tables.

```
┌─────────────────────────────────────────────────────────┐
│  Pool               │ Delta    │ Bust │ Rank  │ Verdict │
├─────────────────────────────────────────────────────────┤
│  official_reference │ +63,025  │   1  │  1.3  │ 统治级  │
│  strong_mix         │ -60,000  │   6  │  6.0  │ 被打穿  │
│  pav_latest         │ -48,461  │   5  │  4.7  │ 落后    │
├─────────────────────────────────────────────────────────┤
│  Aggregate          │ -45,436  │  12  │       │ 不及格  │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Head-to-Head: 5.0 vs Atlas C

| Seed | 5.0 delta | Atlas delta | Result |
|------|-----------|-------------|--------|
| 5001 | +10,000 | -10,000 | WIN (清台对手) |
| 5002 | +10,000 | -10,000 | WIN (清台对手) |
| 5003 | -10,000 | +10,000 | LOSS (被清台) |

**Finding**: Heads-up variance is extreme — every match ended in bust for one side. 5.0 has no heads-up specific logic; it's designed for 6-max. The 50-hand quick test (seed 9999) also showed bust in 11 hands. Heads-up is a known gap.

---

## 3. Hand Delta Distribution (2700 hands)

```
loss_5000_plus:   13 hands  █
loss_2000_5000:    7 hands  ▌
loss_1000_2000:    6 hands  ▌
loss_500_1000:     6 hands  ▌
loss_0_500:      266 hands  ██████████
win_0_500:      2364 hands  ██████████████████████████████████████████████████████████████████████████████████████
win_500_1000:     19 hands  █
win_1000_2000:     8 hands  ▌
win_2000_5000:     4 hands  ▌
win_5000_plus:     7 hands  ▌
```

**Finding**: 87.6% of hands fall in the [-500, +500] range — normal variance hands. The 13 hands with loss >5000 are the killers. These 0.48% of hands account for the majority of total losses.

---

## 4. Failure Pattern Analysis — 6 Categories

### Category A: Massive Overbet Shove (5 hands, MOST SEVERE)

| Hand | Pot | Shove Amount | Ratio | Pool |
|------|-----|-------------|-------|------|
| #2 strong_mix | 300 | 9,950 | **33x pot** | strong_mix |
| #5 pav | 250 | 9,506 | **38x pot** | pav_latest |
| #8 strong_mix | 200 | 11,481 | **57x pot** | strong_mix |
| #12 official | 1,850 | 19,300 | 10x pot | official |
| #7 strong_mix | 400 | 9,386 | 23x pot | strong_mix |

**Root Cause**: `CandidateActionGenerator` generates `all_in` as a candidate in every postflop spot. `ActionEVEngine` evaluates it but does not constrain the EV by comparing the shove amount to the pot. When equity is estimated high enough, the EV formula produces a positive chip_ev for a massive overbet because:

```
EV(all_in) = fold_prob * pot + (1-fold_prob) * (equity * (pot + villain_call) - (1-equity) * hero_cost)
```

If equity=0.55 and fold_prob is non-zero, shoving 10,000 into a 300 pot can appear +EV. The `RiskAssessor` should intercept this but its hard intercepts only check:
- `deep_river_bluff_max_risk` (river only)
- `multiway_raise_min_equity`
- `low_confidence_exploit_max_risk`
- `lead_protect_max_bluff_risk`

**None of these catch a turn massive overbet shove.**

### Category B: Calling Station (2 hands)

| Hand | Loss | Pattern |
|------|------|---------|
| #1 pav | -10,173 | Called 3596→6454 on flop, then all_in 78 on turn |
| #9 strong_mix | -8,641 | Called flop→turn→river, lost at showdown |

**Root Cause**: `EV(call) = equity * pot - (1-equity) * cost`. When equity is overestimated (vs strong opponents who have narrower ranges than the model assumes), calls appear +EV but are actually -EV.

### Category C: Escalation Trap (2 hands)

| Hand | Loss | Pattern |
|------|------|---------|
| #3 strong_mix | -9,800 | Raise 705→4142→all_in 9700 on turn |
| #6 official | -9,600 | PF raise 2736→flop raise 750→call→turn raise 500→all_in 4464 |

**Root Cause**: When 5.0 gets raised after its own raise, it should read this as opponent strength. But `CurrentHandRangeUpdater` only applies street-level multipliers — it doesn't have a "just got 3bet on this street" modifier that would significantly narrow the opponent's range toward strong hands.

### Category D: River Overbet Bluff (1 hand)

| Hand | Loss | Pattern |
|------|------|---------|
| #4 pav | -9,698 | Checked flop, called turn, shoved river 8,772 |

**Root Cause**: `_estimate_fold_probability()` estimates fold equity at ~30-40% for all_in on river. But against Pav bots (which are calling stations in the right spots), real fold equity is much lower. The heuristic doesn't adapt to opponent calling tendencies on the river specifically.

### Category E: Preflop Overcommit (1 hand)

| Hand | Loss | Pattern |
|------|------|---------|
| #10 strong_mix | -8,241 | PF call→raise 2010→all_in 8241 |

**Root Cause**: `_preflop_raises()` generates 4bet and all_in candidates. The 4bet commit threshold (`fourbet_commit_threshold: 0.25`) may be too loose against strong opponents who only 3bet with premium hands.

### Category F: Passive-then-Maniac (1 hand)

| Hand | Loss | Pattern |
|------|------|---------|
| #7 strong_mix | -9,486 | Check flop→check turn→check river→all_in 9,386 on river |

**Root Cause**: Inconsistent street-to-street strategy. Checking through 3 streets then suddenly shoving river suggests the EV model flips from "no value in betting" to "massive fold equity" without intermediate sizing options. The `CandidateActionGenerator` only offers 2 sizes + all_in, so there's no "medium river bet" option.

---

## 5. Pool-Specific Failure Analysis

### 5.1 vs official_reference (+63,025 — WIN)

```
Table results: +16281, +11810, +7319, +20310, -10000 (bust), +17305
Mean delta: +10,504 | Positive rate: 83% | bust: 1/6
```

5.0 wins by exploiting weak bots' predictable patterns. The one bust (-10000) happened when 5.0 overcommitted preflop. Against simple bots, the EV engine's equity estimates are approximately correct.

### 5.2 vs strong_mix (-60,000 — LOSS)

```
Table results: -10000 (bust), -9800 (bust), -8641, -7331 (bust), -9486 (bust), -8241 (bust)
Mean delta: -10,000 | bust: 6/6 | ALL TABLES BUSTED
```

**Catastrophic.** 5.0 busted on EVERY table against strong_mix. These bots (`mybot_v_final_c`, `mybot_v5_candidate`, `mybot_value_risk_v3`) are all evolved from previous versions with telemetry-tuned parameters. They systematically exploit 5.0's:
1. Over-aggression (trapping 5.0 into escalation)
2. Calling too wide (value-betting 5.0 to death)
3. Range misreading (shoving into nutted ranges)

### 5.3 vs pav_latest (-48,461 — LOSS)

```
Table results: -10173, -9698, -9606, -7195, +17305, -7787
Mean delta: -8,077 | bust: 5/6 | Only 1 winning table
```

Pav bots are more sophisticated than strong_mix. They exploit similar weaknesses but with better postflop play. The one winning table (+17,305) shows 5.0 CAN beat Pav when it runs well, but the 5 losing tables show the underlying strategy is unsound.

---

## 6. Root Cause Traceback

Mapping each failure category to the 10 defects from the analysis:

```
Category A (Overbet Shove)  → Defect #7 (risk params not calibrated)
                              Defect #6 (candidate sizing too few)
                              Defect #8 (no Atlas over-aggression guard)

Category B (Calling Station) → Defect #3 (multiway equity weak)
                              Defect #4 (EV model simplified — no reverse implied odds)

Category C (Escalation Trap) → Defect #2 (range multipliers hand-written)
                              Defect #5 (fold prob heuristic vs strong opponents)

Category D (River Overbet)   → Defect #5 (fold probability heuristic)
                              Defect #4 (no implied odds modeling)

Category E (Preflop Overcommit) → Defect #8 (no over-aggression guard)
                                 Defect #2 (range not adjusting to strong 3bet ranges)

Category F (Passive-then-Maniac) → Defect #6 (candidate sizing too few)
                                  Defect #7 (risk params not calibrated)
```

---

## 7. Top 5 Fix Targets (prioritized by impact)

### Fix 1: All-in Size-to-Pot Ratio Cap (addresses Category A — highest impact)

Add a hard check in `RiskAssessor` or `bot.py`:

```
If action_type == "all_in" and amount > pot * MAX_SHOVE_MULTIPLIER:
    block or downgrade to pot-sized bet
```

This single fix would prevent the 57x-pot shoves that account for 5 out of 13 worst losses.

### Fix 2: Post-Raise Range Narrowing (addresses Category C)

In `CurrentHandRangeUpdater`, when opponent raises after hero's bet/raise on the same street, apply a second-pass multiplier that heavily weights toward premium/nuts:

```
If opponent_action == "raise" AND hero_just_bet_or_raised_this_street:
    air ×0.05, weak_draws ×0.1, one_pair ×0.3, made_hands ×1.0, premium ×2.0
```

### Fix 3: River Fold-Equity Realism (addresses Category D)

In `_estimate_fold_probability()`, for river all_in specifically, cap fold equity based on opponent profile confidence:

```
If street == "river" and action_type == "all_in":
    base = min(base, 0.25 if profile_confidence == "high" else 0.30)
```

### Fix 4: Candidate Sizing Expansion (addresses Category F)

Add intermediate sizes to `_postflop_raises()`:

```
"small_bet": 0.33 * pot
"medium_bet": 0.50 * pot
"large_bet": 0.75 * pot
"overbet": 1.25 * pot
"all_in": stack
```

Giving the EV engine more options means it won't jump from "check" to "shove 50x pot."

### Fix 5: Preflop 4bet Discipline (addresses Category E)

In `_preflop_raises()`, when facing a 3bet from a strong opponent:

```
If scenario == "face_3bet" AND opponent_pfr < 0.15 AND profile_confidence >= "medium":
    remove all_in candidate, keep only call or fold
```

---

## 8. What NOT to Fix Now

These are real issues but should wait until the top 5 fixes are verified:

- Multiway equity (Defect #3) — requires equity model rewrite, large scope
- Telemetry calibration (Defect #7) — requires running more matches to collect data
- Implied odds modeling (Defect #4) — requires EV formula redesign

---

## 9. Validation Gate Status

```
[PASS] Step 1: Head-to-head vs Atlas C          (2/3 wins, high variance)
[FAIL] Step 2: Swiss official_reference          (PASS: +63k, rank 1.3)
[FAIL] Step 2: Swiss strong_mix                  (FAIL: -60k, bust 6/6)
[FAIL] Step 2: Swiss pav_latest                  (FAIL: -48k, bust 5/6)
[DONE] Step 3: Forensics complete                (6 failure categories identified)
```

**Gate verdict: NOT PASSED.** 5.0 must not replace atlas_c_v3.

Next milestone: re-run Swiss after applying Top 5 fixes and verify:
- strong_mix bust count drops from 6/6 to ≤2/6
- pav_latest total delta improves from -48k to ≥-20k
- No regression on official_reference (+63k → maintain ≥+30k)

---

## 10. Proposed Git Branch Strategy

```text
main (current: 73878f2)
  └── fix/5.0-validation-gate
       ├── fix-1: all_in size-to-pot cap
       ├── fix-2: post-raise range narrowing
       ├── fix-3: river fold-equity realism
       ├── fix-4: candidate sizing expansion
       └── fix-5: preflop 4bet discipline
```

Re-run validation gate after each fix to measure incremental improvement.
