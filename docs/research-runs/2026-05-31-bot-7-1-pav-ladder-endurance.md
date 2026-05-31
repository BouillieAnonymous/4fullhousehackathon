# Bot 7.1 Pav Ladder Endurance — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~20:00 UTC+1 (BST)
- **Objective**: Confirm Bot 7.1's 400-hand smoke signal (+458.5, 3/4 positive) holds at 2,000-hand endurance against the Pav 7.x ladder, and compare with v3 and v4 baselines.
- **Branch and HEAD**: `main` @ `3b21e5a` (Add experimental Bot 7.1 postflop risk control.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1` — Bot 7.1 (experimental, postflop risk control)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3` — v3 baseline (self-authored)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4` — v4 baseline (self-authored, frequency-band preflop)
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_7` — external Pav 7.7
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8` — external Pav 7.8
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_9` — external Pav 7.9

## Hypothesis

Bot 7.1's 400-hand smoke showed a positive mean (+458.5) with 3/4 positive seeds and 1 bust. At 2,000 hands (5x the observation window), we test whether the risk-control mechanisms (higher call equity buffer, stack-depth call gating, jam-or-fold near-commitment, tightened two-pair calls, survival scaling) genuinely reduce bust frequency and preserve positive aggregate delta, or whether the smoke result was small-sample variance. v3 and v4 provide baselines; the 6-bot knockout format exposes survival-time differences that 400-hand fixed-stop matches obscure.

## Commands

### Validator (Bot 7.1)

```bash
cd docs/official-fullhouse-engine
set PYTHONUTF8=1 && .venv310/Scripts/python.exe sandbox/validator.py "bots/mybot_7_1_postflop_risk_v1" --json
```

### Match (5 seeds x 2,000 hands)

```bash
cd "REPO_ROOT"
PYTHONUTF8=1 docs/official-fullhouse-engine/.venv310/Scripts/python.exe \
  docs/official-fullhouse-engine/sandbox/match.py \
  "docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1" \
  "docs/official-fullhouse-engine/bots/mybot_value_risk_v3" \
  "docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_7" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_8" \
  "docs/official-fullhouse-engine/bots/external_pav_skantbot7_9" \
  --hands 2000 --seed <SEED> --json
```

Seeds: 7201, 7202, 7203, 7204, 7205

## Configuration

- **Seeds**: 7201, 7202, 7203, 7204, 7205
- **Hands per match**: 2,000
- **Table size**: 6
- **Opponents**: All 6 bots are candidates; no filler bots

## Results — Newly Measured Metrics

### Validator Outcome

| Candidate | Passed | Errors | Notes |
|-----------|--------|--------|-------|
| `mybot_7_1_postflop_risk_v1` | PASS | 0 | All 4 tests: preflop_call_or_fold (raise 600), postflop_can_check (check), river_facing_large_bet (fold), short_stack_all_in_decision (all_in) |

All other bots were validated in prior reports. No substitutions needed.

### Match Results (chip deltas from 10,000 starting stack)

Format: knockout (last-bot-standing). When one bot acquires all 60,000 chips, the match terminates early. Seeds 7201 (778h), 7202 (1,239h), 7204 (1,170h), and 7205 (798h) terminated early; only seed 7203 ran the full 2,000 hands.

| Seed | n_hands | 7.1 | v3 | v4 | Pav 7.7 | Pav 7.8 | Pav 7.9 | Winner | Duration |
|------|---------|-----|----|----|---------|---------|---------|--------|----------|
| 7201 | 778 | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | v4 | 3.34 s |
| 7202 | 1,239 | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | v4 | 3.58 s |
| 7203 | 2,000 | +10,141 | -10,000 ⬛ | **+29,859** | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | v4 | 3.34 s |
| 7204 | 1,170 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | Pav 7.9 | 4.55 s |
| 7205 | 798 | -10,000 ⬛ | -10,000 ⬛ | -10,000 ⬛ | **+50,000** | -10,000 ⬛ | -10,000 ⬛ | Pav 7.7 | 4.79 s |

⬛ = bust (final stack = 0). Winners in **bold**.

**Summary (mean ± range, n=5):**

| Bot | Mean Delta | Range | Positive Rate | Bust Rate | Total Delta | Bot Errors |
|-----|-----------|-------|---------------|-----------|-------------|------------|
| **v4** | **+21,971.8** | [-10,000, +50,000] | **3/5 (60%)** | **2/5 (40%)** | +109,859 | 0 |
| Pav 7.9 | +2,000 | [-10,000, +50,000] | 1/5 (20%) | 4/5 (80%) | +10,000 | 0 |
| Pav 7.7 | +2,000 | [-10,000, +50,000] | 1/5 (20%) | 4/5 (80%) | +10,000 | 0 |
| 7.1 | -5,971.8 | [-10,000, +10,141] | 1/5 (20%) | 4/5 (80%) | -29,859 | 0 |
| **v3** | **-10,000.0** | [-10,000, -10,000] | 0/5 (0%) | **5/5 (100%)** | -50,000 | 0 |
| Pav 7.8 | -10,000.0 | [-10,000, -10,000] | 0/5 (0%) | 5/5 (100%) | -50,000 | 0 |

- **Mean duration**: 3.92 s (range 3.34–4.79 s)
- **Total table time**: 19.60 s
- **Total hands across all seeds**: 778 + 1,239 + 2,000 + 1,170 + 798 = 5,985
- **Zero bot errors across all 5 matches** — all busts are from lost chips in normal play, not crashes
- **v4 won 3/5 seeds** (7201 wipe, 7202 wipe, 7203 survival); Pav 7.9 won 1/5 (7204); Pav 7.7 won 1/5 (7205)
- **v4 eliminated all 5 opponents in seeds 7201 and 7202** — complete table wipes at 778 and 1,239 hands
- **Bot 7.1 survived seed 7203** (+10,141, the only full-length 2,000h match) along with v4 (+29,859)

## Historical Evidence

### Bot 7.1 400-hand smoke (from [2026-05-31-bot-7-1-postflop-risk-build-and-smoke](2026-05-31-bot-7-1-postflop-risk-build-and-smoke.md))

Same field composition (7.1, v3, v4, Pav 7.7, Pav 7.8, Pav 7.9), 4 seeds x 400 hands:

| Bot | Mean Delta | Range | Positive Rate | Bust Rate |
|-----|-----------|-------|---------------|-----------|
| **7.1** | **+458.5** | [-10,000, +9,377] | 3/4 (75%) | 1/4 (25%) |
| v3 | -2,744.5 | [-10,000, +9,835] | 1/4 (25%) | 2/4 (50%) |
| v4 | -7,631.0 | [-10,000, -3,881] | 0/4 (0%) | 2/4 (50%) |
| Pav 7.7 | +6,732.5 | [-10,000, +28,851] | 2/4 (50%) | 2/4 (50%) |
| Pav 7.8 | +13,184.5 | [-10,000, +38,937] | 3/4 (75%) | 1/4 (25%) |
| Pav 7.9 | -10,000.0 | [-10,000, -10,000] | 0/4 (0%) | 4/4 (100%) |

Key context: "Bot 7.1 is the only mybot with a positive mean in this smoke. The directional signal (improved survival, positive surviving stacks) is more informative than the point estimate."

### Prior v3 Pav ladder endurance (from [2026-05-31-pav-ladder-endurance](2026-05-31-pav-ladder-endurance.md))

Different field (v3, drawdisc_v1, anti_balanced_v1 vs Pav 7.7, 7.8, 7.9), 5 seeds x 2,000 hands:

| Bot | Mean Delta | Bust Rate |
|-----|-----------|-----------|
| Pav 7.8 | +12,707 | 3/5 (60%) |
| Pav 7.7 | +2,000 | 4/5 (80%) |
| Pav 7.9 | +2,000 | 4/5 (80%) |
| v3 | -6,639 | 3/5 (60%) |

Key context: "Pav 7.8 is the standout (mean +12,707, 2/5 wins). value_risk_v3 is the least-bad mybot but still negative."

## Failures / Timeouts

- **No timeouts, no load failures, no bot errors** for any bot across 5 matches (5,985 total hands).
- **v3 busts 5/5 (100%)**. Consistent with the prior endurance where v3 busted 3/5 at 2,000h — the degradation from 2/4 busts at 400h (50%) to 5/5 here (100%) is extreme. The remaining 2/5 survival seeds from the prior endurance were erased by the different field composition (v4 present, no drawdisc/anti_balanced).
- **Bot 7.1 busts 4/5 (80%)**. Survived only seed 7203 (+10,141), the sole full-length 2,000h match. The risk-control mechanisms did not prevent bust in the 4 other seeds.
- **Pav 7.8 busts 5/5 (100%)**. This is a dramatic reversal from the prior endurance where Pav 7.8 was the dominant bot (mean +12,707, 2/5 wins). v4's presence in this field appears to disrupt Pav 7.8's survival strategy.
- **Four of five matches terminated early** (778h, 1,239h, 1,170h, 798h) — the knockout format produced aggressive table wipes in both directions (v4 wipes in 7201/7202, Pav wipes in 7204/7205).

## Interpretation

1. **Bot 7.1 fails endurance. The 400-hand smoke signal was variance, not skill.** Bot 7.1's smoke result (+458.5 mean, 3/4 positive, 1 bust) reverses completely at 2,000 hands (-5,971.8 mean, 1/5 positive, 4 busts). The risk-control mechanisms improve survival marginally over v3 (7.1 busts 4/5 vs. v3 5/5) but do not produce a winning bot. The single non-bust seed (7203, +10,141) shows 7.1 can survive when the field doesn't produce early knockouts, but surviving is not winning — v4 tripled 7.1's chip count in the same seed.

2. **Bot 7.1 improves survival but still loses.** Distinguishing this outcome: 7.1's 80% bust rate is better than v3's 100%, and 7.1 was the only mybot besides v4 to survive any seed. The postflop risk controls do reduce bust frequency relative to the unprotected v3 baseline. However, survival alone is insufficient — 7.1's aggregate delta (-29,859) is deeply negative because its surviving stacks are too small when Pav/v4 bots run away with the table.

3. **v4 (Bot 7.0 value_risk_v4) is the dominant bot in this field.** This is the single most important finding. v4 was the WORST bot in the 400-hand smoke (mean -7,631, 0/4 positive). At 2,000-hand endurance, it is the UNCONTESTED BEST (mean +21,971.8, 3/5 positive, 2/5 busts, 2 outright table wipes). This is a complete reversal. The v4 frequency-band preflop strategy, which looked weak in short samples, systematically accumulates chips and eliminates opponents at 2,000-hand scale.

4. **v4's knockout power is extraordinary.** In seeds 7201 (778h) and 7202 (1,239h), v4 eliminated ALL FIVE opponents — including three Pav bots — before the 2,000-hand ceiling. In seed 7203 (the only full-length match), v4 held +29,859 while 7.1 held +10,141 and all four other bots busted. v4's strategy appears to convert chip leads into table wipes efficiently, a critical property in knockout format.

5. **Pav 7.8's prior dominance was field-composition-dependent.** In the prior endurance (v3/drawdisc/anti_balanced field), Pav 7.8 was the standout (mean +12,707, 2/5 wins). In this field (7.1/v3/v4 opponents), Pav 7.8 busts 5/5 with -10,000 mean. v4's presence fundamentally changes the table dynamics — Pav 7.8 cannot survive against v4's frequency-band preflop aggression.

6. **Pav 7.9's 100% bust streak ends.** After 8 consecutive busts across two prior runs (4/4 in v4 smoke, 4/4 in 7.1 smoke), Pav 7.9 finally wins a seed (7204, +50,000 table wipe). This suggests Pav 7.9 is not structurally incapable of winning but requires specific field conditions that aligned in seed 7204.

7. **The 400-hand smoke format is misleading for bot evaluation.** The ranking reversal between 400h and 2,000h is near-total: the #1 mybot at 400h (7.1) becomes #3, and the #3 mybot at 400h (v4) becomes #1 by a massive margin. Fixed-stop 400-hand matches obscure survival-time and knockout-power differences. Endurance runs at 2,000 hands with knockout format are essential for meaningful bot comparison.

8. **Seed-to-seed variance at 2,000 hands remains high.** v4's results span from -10,000 (2 seeds) to +50,000 (2 seeds). Even at 5x the sample, individual seeds produce binary outcomes (bust or wipe). The aggregate mean (+21,971.8) is heavily driven by the two table-wipe seeds. More seeds or a continuous-EV metric (e.g., chips/hand, survival time) would improve confidence.

## Submission Recommendation

**Current best self-authored submission bot: v4 (mybot_7_0_value_risk_v4).**

- v4 is the unambiguous best bot in this endurance field: mean +21,971.8, 3/5 positive, only 40% bust rate, two outright table wipes eliminating all 5 opponents including 3 Pav bots each.
- v4's 400-hand smoke was misleadingly negative (-7,631 mean, 0/4 positive). The frequency-band preflop strategy requires longer hand counts to manifest its edge. At endurance scale, v4's strategy is dominant.

**Backup: Bot 7.1 (mybot_7_1_postflop_risk_v1).**

- 7.1 is the only other mybot to survive any seed (7203, +10,141). Its postflop risk controls do provide a survival edge over v3. But with 80% bust rate and -5,972 mean, 7.1 is not submission-grade. It would serve as a backup only if v4 is disqualified or fails a different field test.

**Bots to avoid:**

- **v3 (mybot_value_risk_v3)**: 100% bust rate (5/5 here, 3/5 in prior endurance). Consistent across two endurance runs with different field compositions. v3 cannot survive knockout format at 2,000 hands. DO NOT submit.
- **Pav 7.8**: 100% bust rate in this field. Previously dominant against v3/drawdisc/anti_balanced but collapses when v4 is present.

**Evidence limitations:**

- n=5 seeds. The two v4 table wipes could be seed-dependent. A third endurance run (different seeds) would improve confidence.
- Only one full-length 2,000h match (7203). The other 4 ended early due to knockouts. More full-length data would help assess non-knockout dynamics.
- The v4 dominance has not been replicated in a second independent endurance run. This is a single 5-seed measurement.
- No heads-up or Swiss data to cross-validate v4's edge.
- Bot 7.1 has only been tested in this one field composition. A different opponent mix could produce different survival characteristics.

## Next Experiment

**Single next development direction: Profile v4's frequency-band preflop strategy to understand why it scales to endurance while looking weak at 400 hands.**

Concrete next steps:
1. Code-inspection comparison of v4 preflop vs v3 preflop to identify the frequency-band mechanism.
2. Hand-category profiling of v4 at 2,000h (e.g., VPIP/PFR by position, showdown frequency, aggression factor) to understand the structural edge.
3. Component ablation: isolate v4's preflop changes in a v3-derived bot to confirm the edge is preflop-driven (not postflop or interaction effects).
4. Re-run endurance with different seeds (7301–7305) to replicate the v4 dominance signal.

## Artifacts

Match JSON output captured inline. The 5 seeds' complete chip deltas, bust states, durations, and error counts are fully captured in the Results table. No separate artifact files saved.

## Reproducibility Notes

- **Working directory**: repo root (`REPO_ROOT`)
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Match engine path**: `docs/official-fullhouse-engine/sandbox/match.py`
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7 installed via Cython<3 workaround)
- **Encoding**: `PYTHONUTF8=1` for the process environment; `--json` flag avoids emoji-print codepath issues on GBK terminals
- **Seeds**: 7201–7205 produce deterministic but distinct card sequences per the engine's LCG-based shuffle
- **All 6 bots validated clean** before the run; zero errors during matches
