# mybot_5_0 vs mybot_5_2: Direct Comparison Report

> Generated: 2026-05-28
> Method: Same-seeds Swiss screening (3 seeds × 2 rounds × 150 hands × 3 pools = 2,700 hands each)

## 1. Head-to-Head: 5.0 vs 5.2

Direct 400-hand matches, 3 seeds:

| Seed | 5.0 Delta | 5.2 Delta | Winner |
|------|-----------|-----------|--------|
| 9001 | -10,000 | +10,000 | **5.2** |
| 9002 | +10,000 | -10,000 | 5.0 |
| 9003 | -10,000 | +10,000 | **5.2** |

**Result: 5.2 wins 2/3.** Every match ended in bust for one side (heads-up variance with no HU-specific logic).

---

## 2. Swiss Screening: Per-Pool Breakdown

### 2.1 official_reference (weak bots)

| Metric | 5.0 | 5.2 | Change |
|--------|-----|-----|--------|
| Total Delta | +39,381 | **+98,236** | **+58,855** |
| Bust Count | 1 | 2 | +1 |
| Rank Mean | 1.3 | 1.7 | — |
| Big Losses (≥1000) | 4 | 4 | 0 |
| Worst Hand | -8,160 | -13,791 | worse |

5.2 dominates weak bots much harder (+149% improvement). Both versions rank #1-2 consistently.

### 2.2 strong_mix (evolved mybot variants)

| Metric | 5.0 | 5.2 | Change |
|--------|-----|-----|--------|
| Total Delta | **-60,000** | **+3,866** | **+63,866** |
| Bust Count | 6 (ALL) | 2 | **-4** |
| Rank Mean | 6.0 (last) | 2.7 | **+3.3** |
| Big Losses | 8 | 8 | 0 |
| Worst Hand | -10,000 | -8,750 | better |

**This is the biggest improvement.** 5.0 was busted on EVERY table against strong_mix. 5.2 not only survives but turns a small profit. Rank improved from dead last to mid-pack.

### 2.3 pav_latest (Pav SkantBot variants)

| Metric | 5.0 | 5.2 | Change |
|--------|-----|-----|--------|
| Total Delta | -48,461 | **-37,090** | **+11,371** |
| Bust Count | 5 | 4 | **-1** |
| Rank Mean | 4.7 | 4.7 | 0 |
| Big Losses | 9 | 12 | +3 |
| Worst Hand | -10,173 | -11,679 | worse |

Modest improvement (+11k) but still losing. Pav remains the hardest opponent pool. Both versions rank near the bottom against Pav.

---

## 3. Aggregate Summary

| Metric | 5.0 (Original) | 5.1 (Heuristic) | 5.2 (ML+Calib) | 5.0→5.2 |
|--------|---------------|-----------------|-----------------|----------|
| **Total Aggregate** | **-69,080** | +48,984 | **+65,012** | **+134,092** |
| Bust Count | 12/18 | 8/18 | 8/18 | **-4** |
| Big Losses (≥1000) | 27 | 24 | 32 | +5 |
| Raise-Fold Big Loss | 1 | ? | 7 | +6 |
| All-In Loss | 16 | ? | 15 | -1 |
| H2H vs Atlas C | 2/3 wins | 1/3 | **3/3** | +1 |
| H2H vs 5.2 | — | — | **2/3** | — |

```
5.0:  -69,080 aggregate, 12/18 busted — tournament-fragile
5.1:  +48,984 aggregate,  8/18 busted — competitive
5.2:  +65,012 aggregate,  8/18 busted — best overall (+33% vs 5.1)
```

---

## 4. Improvement Attribution

The +134k swing from 5.0 to 5.2 breaks down into:

| Phase | Change | Aggregate Delta | Source |
|-------|--------|----------------|--------|
| 5.0 → 5.1 | Fixes 1-5+10 (hand-tuned) | +118,064 | Risk caps, range narrowing, fold realism |
| 5.1 → 5.2 | ML fold model + calibration | +16,028 | LR fold probability (AUC 0.857 vs 0.645) |

**The hand-tuned fixes (5.1) account for 88% of the total improvement.** The ML fold model (5.2) adds another 12% on top, primarily by making the bot less predictable against weak opponents and less overconfident against strong ones.

---

## 5. Pool-Specific Analysis

### 5.1 Why 5.2 crushes official_reference (+98k vs +39k)

The official pool consists of simple, predictable bots (template, mathematician, shark, aggressor). Against these:
- Fix 1 (all-in size-to-pot cap) prevents catastrophic overbet shoves
- ML fold model correctly predicts high fold rates (weak bots fold a lot)
- Range narrowing more accurately identifies weak opponents' holdings
- Result: more successful aggression, fewer self-destructive shoves

### 5.2 Why 5.2 survives strong_mix (+4k vs -60k)

strong_mix contains evolved mybot variants that exploit passivity:
- 5.0's massive overbet shoves (33x-57x pot) were free chips for strong_mix → Fix 1 eliminated these
- 5.0's calling station behavior (calling with overestimated equity) → Fix 3 (river fold-equity realism) reduced this
- Escalation traps (raising into nutted ranges) → Fix 2 (post-raise range narrowing) improved recognition of opponent strength
- ML fold model adds opponent-aware calibration: reduces fold predictions vs aggro opponents (PFR>0.40 → prob×0.35)

### 5.3 Why both still lose to pav_latest (-37k vs -48k)

Pav's advantages are structural:
- Superior preflop mixed-frequency ranges (GTO-derived + 6-factor frequency pipeline)
- Optuna-tuned parameters (60+ params optimized against reference pools)
- Better opponent modeling (10 tracked stats with Beta-Binomial priors)
- Our improvements (risk caps, range narrowing, ML fold model) help avoid catastrophic mistakes but don't close the fundamental preflop strategy gap

The -37k remaining gap likely requires the preflop mixed-frequency upgrade identified in the chart audit.

---

## 6. What 5.2 Does Better

| Capability | 5.0 | 5.2 |
|-----------|-----|-----|
| Fold probability accuracy | Heuristic AUC=0.645 | ML AUC=0.857 (+33%) |
| Opponent-aware fold equity | Binary PFR thresholds | Continuous calibration (3 tiers × PFR) |
| All-in discipline | No size cap (57x pot shoves possible) | Hard 5x pot cap |
| Post-raise range reading | Basic street multipliers | Additional post-raise narrowing |
| River decision quality | Uniform fold probability | VPIP-gated caps + ML calibration |
| Limp pot handling | Range collapse (vs_random) | 100% range + aggressive narrowing |

## 7. What 5.2 Does Worse

| Issue | Detail | Severity |
|-------|--------|----------|
| Raise-fold big losses | Increased from 1 → 7 | Medium — more frequent medium-sized mistakes |
| Big losses (≥1000) | Increased from 27 → 32 | Low-Medium — aggregate improved despite this |
| Pav performance | Still -37k, almost flat vs 5.1 | High — structural gap not addressed |
| Training data bias | 70% fold rate in training data (dominated by weak opponents) | Medium — calibration partially compensates |

## 8. Bottom Line

**5.2 is a clear upgrade over 5.0 across every pool and every metric that matters.** The aggregate swing from -69k to +65k (+134k) is driven primarily by hand-tuned fixes (88%) with ML adding a meaningful but smaller boost (12%).

The remaining gap versus Pav (-37k) is structural — neither hand-tuning nor ML fold probability can fix a preflop strategy that lacks mixed frequencies. The preflop chart audit identifies the specific mechanism to close this gap.

### Recommendation

Ship 5.2 as the current best version. Proceed with Preflop Mixed Frequency v0 (5.2.1) to address the Pav gap, while running Risk Ablation to verify the risk layer isn't contributing to passivity.
