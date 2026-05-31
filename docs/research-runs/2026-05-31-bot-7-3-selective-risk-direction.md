# Bot 7.3 Direction — Selective Risk Mechanism from Bot 7.0 Bust Paths

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~12:30 UTC+1 (BST)
- **Objective**: Identify ONE selective postflop risk rule for Bot 7.3 by profiling actual Bot 7.0 v4 bust paths against the Pav ladder field, then recommend the narrowest mechanism supported by observed evidence.
- **Branch and HEAD**: `main` @ `f193b97` (Record failed Bot 7.2 stack throttle experiment.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoints**:
  - Match (summary): `docs/official-fullhouse-engine/sandbox/match.py --json`
  - Match (per-hand probe): `docs/official-fullhouse-engine/_probe_73.py` (temporary, imports `run_match()` from `sandbox.match`)
- **Candidate paths inspected** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` — Bot 7.0 v4 (764 lines, frequency-band preflop + v3-identical postflop)
  - `docs/official-fullhouse-engine/bots/mybot_7_1_postflop_risk_v1/bot.py` — Bot 7.1 (postflop risk control, not used for bust analysis)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3/bot.py` — v3 baseline (postflop byte-identical to v4)
- **Opponent bots in probe matches**: Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9

## Hypothesis

Bot 7.0 v4's 40% bust rate in Field A (Pav ladder, 400 hands) is driven by a specific postflop pattern: escalating commitment across streets in individual hands where each decision passes the equity threshold in isolation, but the cumulative investment becomes catastrophic. A single selective rule capping turn/river commitment after prior-street investment should address the directly observed terminal bust path without the broad collateral damage of a global survival buffer. The v4 postflop is byte-for-byte identical to v3 (confirmed in Bot 7.1 direction report), so bust patterns observed in v4 apply identically to v3's postflop logic.

## Commands

### Evidence source: qualifier-format confirmation matrix (30 tables, seeds 7331–7340)

Field A (Pav ladder: v4, Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9) at 400 hands × 10 seeds produced v4 bust rate 40% (4/10). Bust seeds: 7332, 7335, 7336, 7337.

Full command per seed:
```bash
cd docs/official-fullhouse-engine/sandbox
PYTHONUTF8=1 python match.py \
  ../bots/mybot_7_0_value_risk_v4 \
  ../bots/mybot_7_1_postflop_risk_v1 \
  ../bots/mybot_value_risk_v3 \
  ../bots/external_pav_skantbot7_7 \
  ../bots/external_pav_skantbot7_8 \
  ../bots/external_pav_skantbot7_9 \
  --hands 400 --seed <SEED> --json
```

### Per-hand probe reruns (2 seeds, full action_log capture)

Temporary probe script `docs/official-fullhouse-engine/_probe_73.py` imported `run_match()` from `sandbox.match` and saved per-hand JSON with `action_log`, `community_cards`, `final_stacks`, `winners` for every hand.

```bash
cd docs/official-fullhouse-engine
PYTHONIOENCODING=utf-8 .venv310/Scripts/python.exe _probe_73.py
```

Seeds: 7335, 7336 (both confirmed v4 busts in the qualifier matrix; Field A composition). Bots: v4, Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9.

## Configuration

- **Evidence seeds (qualifier matrix)**: 7331–7340 (Field A). v4 busts at 7332, 7335, 7336, 7337.
- **Probe rerun seeds**: 7335, 7336 — chosen because they are deterministic v4 busts in Field A and are representative of the Pav ladder stress scenario.
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9

## Results — Measured Bust-Path Evidence

### Seed 7335 (v4 final: 0, bust)

| Hand | Stack Before | Stack After | Loss | Street | Board | Pot | Winner |
|------|-------------|-------------|------|--------|-------|-----|--------|
| 129 | 12,366 | 1,495 | **10,871** | river | 4d 2h Ad 5s Qd | 21,842 | Pav 7.8 |
| 143 | 857 | 0 | **857** | river | Ts 8h 6d 9d 5h | 3,670 | Pav 7.7 |

**Hand 129 — Detailed Action Sequence** (v4 = seat 0, Pav 7.8 = seat 4):

Preflop: v4 (SB) 3-bets to 527, Pav 7.8 calls 326. (HU pot)
Flop (4d 2h Ad): v4 bets 853, Pav 7.8 calls 853.
Turn (5s): v4 bets 2,116, Pav 7.8 calls 2,116.
River (Qd): v4 bets 7,375, Pav 7.8 calls 7,375.

v4 committed 527 + 853 + 2,116 + 7,375 = 10,871 (87.9% of pre-hand stack 12,366). v4 was the aggressor on every street — triple-barrel value-own against Pav 7.8's better hand. The unopened-pot betting path (`_raise_or_check`) fired on each street because v4's made_rank/equity stayed above the bet threshold. No mechanism capped the escalating commitment.

**Hand 143 — Terminal Bust** (v4 = seat 0, crippled to 857 chips):

Preflop: Pav 7.7 raises 201, v4 (BB) calls 101. Three players to flop.
Flop (Ts 8h 6d): Pav 7.8 bets 241, v4 calls 241, Pav 7.7 calls 241.
Turn (9d): all check.
River (5h): Pav 7.7 bets 1,191, v4 calls remaining ~415 (all-in). Board completes 5-6-8-9-T straight.

v4 called off its last chips on a straight-completing river with made_rank ≤ 1 (no pair on this board). The stack-committed path (line 284) or the terminal thin-call buffer (+0.035 at line 322) fired.

### Seed 7336 (v4 final: 0, bust)

| Hand | Stack Before | Stack After | Loss | Street | Board | Pot | Winner |
|------|-------------|-------------|------|--------|-------|-----|--------|
| 16 | 9,056 | 6,273 | **2,783** | preflop | — | 9,585 | Pav 7.9 |
| 174 | 9,711 | 7,961 | **1,750** | river | Jh 2s 6d Qh 5c | 16,808 | Bot 7.1 |
| 233 | 7,649 | 6,148 | **1,501** | river | 2c Kh 8s Ks 7c | 4,653 | Pav 7.8 |
| 289 | 6,955 | 0 | **6,955** | river | 9h 4d Qs 9d 6d | 24,900 | Bot 7.1 |

**Hand 16 — Preflop 3-bet/Fold** (v4 = seat 0, BB):

Pav 7.7 raises 201, Pav 7.8 calls 201, Pav 7.9 (SB) 3-bets to 898, v4 (BB) 4-bets to 2,783, Pav 7.9 5-bets to 6,400, v4 folds. v4 lost 2,783 (27.8 BB) unilaterally. The frequency-band raise gate triggered (group likely "strong" or "premium"), then `_call_gate_ok` blocked calling the 5-bet (call_pct ≈ 58% > 28% strong cap). This is a preflop structural leak but NOT the primary postflop bust driver.

**Hand 174 — Multi-way Flop Call / Turn Fold** (v4 = seat 0, SB):

Preflop: v4 calls 151 from SB, Bot 7.1 (BB) calls. Four to flop.
Flop (Jh 2s 6d): v4 checks, Bot 7.1 checks, Pav 7.7 bets 439, v4 calls 439, Bot 7.1 raises to 1,549, Pav 7.7 calls 1,110, v4 calls 1,110.
Turn (Qh): v4 checks, Bot 7.1 bets 5,123, Pav 7.7 calls 5,123, v4 folds.

v4 lost 1,750 (50+151+439+1,110) without seeing showdown. The thin-call buffer (+0.035 at line 322) kept v4 in on the flop facing the 3-bet, but the turn bet revealed the hand was behind.

**Hand 233 — Paired Board 3-bet / Flop Call / River Fold** (v4 = seat 0, BB):

Preflop: Pav 7.8 (SB) raises 301, v4 3-bets to 812, Pav 7.8 calls.
Flop (2c Kh 8s): Pav 7.8 bets 689, v4 calls 689.
Turn (Ks): both check.
River (7c): Pav 7.8 bets 1,551, v4 folds.

v4 lost 1,501 (100+712+689). v4 3-bet preflop, called one street, then surrendered when the board paired again.

**Hand 289 — TERMINAL BUST: Escalating Turn War** (v4 = seat 0, SB, HU vs Bot 7.1 = seat 1, BB):

Preflop: v4 completes SB (100 total), Bot 7.1 checks. HU pot.
Flop (9h 4d Qs): v4 bets 130, Bot 7.1 calls 130.
Turn (9d): v4 bets 386, Bot 7.1 raises to 1,122, v4 3-bets to 2,834, Bot 7.1 4-bets to 6,675, v4 **calls 3,841**.
River (6d): v4 checks, Bot 7.1 all-in 11,040, v4 calls remaining 50.

Total v4 commitment: 50 + 50 + 130 + 386 + 2,448 (3-bet increment) + 3,841 (4-bet call) + 50 (river) = 6,955 (99.3% of pre-hand stack 6,955). On a paired board (9h 4d Qs 9d) with diamond flush draw, v4 escalated with a strong made hand (likely trips, made_rank=3). The raise gate at line 314 fired (made_rank >= 3 triggers raise). The 4-bet call at line 284-286 (stack ≤ owed path) fired because the call amount nearly equaled remaining stack, and `equity >= adjusted_required + 0.10` passed due to Monte Carlo equity overestimation against random opponent ranges.

## Historical Evidence

From [qualifier-format-confirmation-matrix](2026-05-31-qualifier-format-confirmation-matrix.md) (Field A, 400h × 10 seeds):
- v4 bust rate: 40% (4/10). Bust seeds: 7332, 7335, 7336, 7337.
- v4 mean: +3,037 (#1 in Field A). Bimodal: win big or bust.

From [bot-7-1-direction-bust-profile](2026-05-31-bot-7-1-direction-bust-profile.md) (v3 bust-probe, seeds 8101–8102):
- v3 bust signature confirmed: "steady bleed over hundreds of hands, then single escalating-raise collision (typically on the river) where it calls an all-in with insufficient equity."
- v3 Hand 399 (seed 8102): lost 25,605 on escalating raises, J-3-8-5-Kr board. Same escalating-commitment pattern.
- Postflop code is byte-for-byte identical between v3 and v4 — the bust mechanism is shared.

From [bot-7-2-v4-stack-throttle-build-and-smoke](2026-05-31-bot-7-2-v4-stack-throttle-build-and-smoke.md):
- Bot 7.2 used a global stack-depth survival buffer. Failed catastrophically: 7/8 bust rate.
- Lesson: global buffers that raise all thresholds uniformly cause excessive folding and chip bleed. A selective rule is needed.

## Interpretation

### 1. The primary bust mechanism is escalating commitment on turn/river

Across both probe seeds (7335, 7336), the terminal or near-terminal bust follows a consistent pattern:

1. v4 enters the turn with a strong-but-not-nutted made hand (trips, two pair, overpair).
2. v4 bets or raises on the turn (unopened-pot path or raise gate fires).
3. Opponent raises back, showing extreme strength.
4. v4 calls the re-raise because the individual decision passes the equity threshold — Monte Carlo equity against random ranges overestimates true equity against the opponent's now-narrowed strong range.
5. On the river, v4 is either already committed (Hand 289: 50 chips left) or bets the rest (Hand 129: bets 7,375).

Each individual decision (bet, call, raise) passes its gate. No mechanism checks cumulative commitment across streets.

### 2. The Monte Carlo equity estimator is the root vulnerability

`_estimate_equity()` (lines 404-461) samples random opponent hands from the remaining deck. It does NOT narrow opponent ranges based on their betting actions. When an opponent raises, then 4-bets on the turn, their range is massively stronger than "any two random cards." But v4's equity estimate treats the 4-bet the same as a first-in bet. This systematic overestimation on later streets is why v4 calls turn/river re-raises with insufficient true equity.

### 3. The raise gate (line 314) is a secondary contributor

```python
if (made_rank >= 3 or value_grade >= 2 or (made_rank == 2 and not _straight_risk(board))) and equity >= adjusted_required + 0.12 and pressure < 0.58:
    return _raise_or_call(state, _bet_size(state, 0.58 + 0.08 * wetness))
```

Trips (made_rank=3) always triggers this gate if pressure < 0.58. In Hand 289, v4 had trips on a paired board. The gate said "raise." Bot 7.1 re-raised. The gate said "call" (because `_raise_or_call` calls when it can't raise). v4 called. Bot 7.1 4-bet. v4 called again (stack-committed path). The raise gate turned a medium-strength hand into a stack-destroying escalation.

### 4. Comparison of four candidate mechanisms

#### A. Selective river bluff-catch cap only when facing large pressure

**What it does**: On the river, when facing a bet >50% pot, fold unless equity exceeds a higher threshold.

**Evidence**: Hand 143 (crippled-stack river call-off on straight-completing board) would benefit. But the primary busts (Hand 129 triple-barrel, Hand 289 escalating turn war) are NOT river bluff-catch scenarios. Hand 129: v4 was the bettor, not the caller. Hand 289: the critical decision was on the TURN, not the river — by the river, v4 had 50 chips left.

**Verdict**: Does not address either primary bust path. Too narrow.

#### B. Dangerous-board two-pair continuation cap only when commitment is large

**What it does**: On paired/straight-risk/flush boards, when holding exactly two pair, cap additional investment at a threshold of pre-hand stack.

**Evidence**: This only triggers when made_rank == 2 (two pair). In Hand 289, v4 likely held trips (made_rank=3), so this cap would not fire. In Hand 129, v4's holding is unknown but the board (4d 2h Ad 5s Qd) has 3 diamonds — two pair here would be capped, but we cannot confirm v4 had two pair. In Hand 174 (Jh 2s 6d Qh 5c), v4 folded turn anyway.

**Verdict**: Too narrow. Misses trips/overpair busts which are the dominant pattern. Only helps in the specific (and unconfirmed) case of two pair.

#### C. Turn/river escalating-call cap after prior-street investment

**What it does**: On turn or river, when facing a bet, if calling would push the total-hand-investment above a threshold of pre-hand stack, fold unless holding a nutted hand (flush+). This checks cumulative commitment, not just the current decision.

**Evidence**:
- Hand 289 (terminal bust): At the 4-bet call decision point, v4 has already invested 3,064 chips (100 preflop + 130 flop + 2,834 turn). The call is 3,841 more. Total would be 6,905 / 6,955 = 99.3%. A threshold of 35% pre-hand stack would trigger a fold, saving 3,841 chips and keeping v4 alive with ~3,891.
- Hand 129 (crippling): v4 was the bettor (unopened pot), not the caller. The escalating-call cap would NOT directly prevent this, but if v4 checks the river instead of betting 7,375 (an unopened-pot restraint could be considered separately), the chip loss is limited. However, there is a path: if v4 checks river, Pav 7.8 bets, and v4 now faces a call decision — the cap would then fire and save chips.
- Hand 174 (bleed): v4 called flop, called flop 3-bet, then folded turn. The escalating-call cap would fire on the flop 3-bet call (prior investment: 201 preflop + 439 flop = 640; call of 1,110 more = 1,750 total / 9,711 = 18%). Below 35% threshold — correctly allows the call. v4 still folded turn. The cap doesn't change the outcome but also doesn't incorrectly fold.
- Hand 233 (bleed): v4 3-bet pre, called flop, folded river. Cap wouldn't trigger (only turn/river, not flop).

**Verdict**: Directly addresses the terminal bust (Hand 289). Narrowest mechanism that matches the observed evidence. Does not solve Hand 129 (unopened-pot escalation), but that was a crippling, not a terminal bust — v4 survived to hand 143 after Hand 129.

#### D. Heads-up-specific all-in threshold

**What it does**: When heads-up (1 opponent), raise the all-in threshold or cap the percentage of stack that can be committed.

**Evidence**: Both Hand 129 and Hand 289 occurred in HU situations. However, this mechanism is broad — it changes all HU behavior, not just the escalating-commitment pattern. v4 performs well in many HU spots; a blanket HU threshold would sacrifice those wins. The issue is not "HU" — it's "escalating commitment on turn/river."

**Verdict**: Addresses the venue (HU) but not the mechanism (escalating commitment). Overly broad collateral effect.

### 5. Recommendation: Mechanism C — Turn/River Escalating-Call Cap After Prior-Street Investment

**Selected mechanism**: **C. Turn/river escalating-call cap after prior-street investment.**

This is the narrowest single mechanism directly supported by directly observed bust evidence. It is NOT a global buffer — it only fires on turn/river when prior-street investment exceeds a threshold, and only when facing a bet (call decision), not when initiating action. It preserves all v4 aggression in unopened pots and on the flop, and allows normal play on turn/river when prior investment is low.

## Bot 7.3 Implementation Specification

- **Directory / display name**: `mybot_7_3_escalation_cap_v1`
- **Base bot**: `mybot_7_0_value_risk_v4/bot.py` — v4's frequency-band preflop is proven in strong fields (#1 Fields A+B in qualifier matrix). Keep it.
- **Functions to change** (narrow scope):
  1. **Add `_hand_investment(state)` helper** (~15 lines): sum v4's monetary contributions from `action_log` across all streets. Iterates `state["action_log"]`, identifies entries where `seat == seat_to_act`, accumulates `amount` for actions: small_blind, big_blind, call, and the INCREMENTAL amount for raise/all_in (total minus prior street total).
  2. **Add escalating-call cap gate in `_postflop()`** (~12 lines): Insert immediately after the `stack <= owed` gate (after line 287) and BEFORE the raise/call gates (line 290+). Logic:
     ```python
     # Escalation cap: on turn/river, fold if calling would commit too much of pre-hand stack
     if street in ("turn", "river") and owed > 0:
         invested = _hand_investment(state)
         pre_hand = stack + invested
         if invested + owed > pre_hand * 0.35 and made_rank < 5:
             return {"action": "fold"}
     ```
     This gate says: if calling would push total-hand-investment past 35% of the pre-hand stack, and you don't have a flush or better, fold.
- **Functions to preserve** (no changes, byte-identical):
  - All preflop logic (`_preflop()`, `_PF_BAND`, `_risk_discount()`, `_jam_gate_ok()`, `_call_gate_ok()`, `_pf_rnd()`, etc.)
  - All board/equity helpers (`_estimate_equity()`, `_made_rank()`, `_draw_score()`, `_board_wetness()`, `_board_is_paired()`, `_straight_risk()`, `_value_grade()`, `_fragile_made_hand()`, etc.)
  - All action helpers (`_raise_or_check()`, `_raise_or_call()`, `_raise_or_all_in()`, `_safe_passive()`, `_bet_size()`, `_open_size()`)
  - All unopened-pot logic in `_postflop()` (lines 333-359)
  - All facing-bet logic BEFORE the new gate (lines 274-287: pressured folds, stack-committed path)
  - All facing-bet logic AFTER the new gate (lines 290-331: raise gates, value call, thin call, draw call, river call)
  - Infrastructure (`_stable_seed()`, `_mix()`, `_lcg()`, `_num()`, `_pair_rank_value()`, etc.)
- **Expected tradeoff**:
  - **Upside**: Prevents the Hand 289 pattern (terminal bust from escalating turn war). Predicted bust rate reduction: from 40% toward 25-30% in Field A. The cap is narrow — it only fires on turn/river calls with >35% prior investment and made_rank < 5. Most hands are unaffected.
  - **Downside**: Folds some turn/river spots where calling would be +EV. A strong two-pair or trips facing a large bet on turn/river with prior investment >35% would fold. Expected mean delta impact: -500 to -1,500 at 400 hands.
  - **Risk**: If the 35% threshold is too tight, v4 becomes overly passive in exactly the spots where it currently wins big (trips vs. weaker hands). The threshold may need calibration upward (e.g., 45%) if the bust rate drops but mean delta collapses.
  - **Does NOT address**: Hand 129 triple-barrel value-own (unopened-pot escalation). That requires a separate mechanism (river bet cap) which is excluded from this single-mechanism experiment to keep the ablation clean.
- **Promotion gate** (Phase A, 8 seeds × 400 hands, Field A composition):
  ```
  Compare: mybot_7_3_escalation_cap_v1 vs mybot_7_0_value_risk_v4
  Field: Bot 7.1, v3, Pav 7.7, Pav 7.8, Pav 7.9
  6-player, 8 seeds, 400 hands each
  Seeds: 7501–7508
  Gate: If 7.3 bust rate <= v4 bust rate - 5pp (e.g., <=35% vs 40%)
        AND 7.3 mean delta >= +1,000 → PROMOTE to Phase B endurance.
        If 7.3 bust rate >= v4 bust rate → mechanism wrong, revert.
        If 7.3 mean delta < -2,000 → threshold too tight, recalibrate (try 25%).
  ```

### Why Not the Other Mechanisms

- **A (river bluff-catch cap)**: Neither primary bust (Hand 129, Hand 289) is a river bluff-catch scenario. Hand 129: v4 was the bettor. Hand 289: decision was on turn. Only helps the secondary crippled-stack call-off (Hand 143).
- **B (two-pair dangerous-board cap)**: Too narrow. Only triggers with exactly two pair. Hand 289 evidence suggests trips was the holding. Hand 129 holding is unknown. Would miss the dominant bust pattern.
- **D (HU all-in threshold)**: The venue is correct (both primary busts are HU) but the mechanism is wrong — it applies a blanket HU change rather than targeting the escalating-commitment decision chain. Would sacrifice v4's HU wins.

### If Mechanism C Fails (No Bust Rate Improvement)

The fallback hypothesis is that **Monte Carlo equity overestimation on later streets** is the root cause, and the escalating-call cap is a symptom-level fix. If bust rate is unchanged, the 7.4 experiment should narrow opponent ranges in `_estimate_equity()` based on their prior-street actions (e.g., after a turn raise, remove bottom 50% of hands from opponent ranges). This is a deeper change but directly addresses the equity-overestimation vulnerability. Keep the ablation clean: one mechanism at a time.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7335_full.json` (321 KB) — 400-hand per-hand match data with full action_log, seed 7335
- `docs/research-runs/_artifacts/bot-7-3-direction/fieldA_seed7336_full.json` (364 KB) — 400-hand per-hand match data with full action_log, seed 7336
- Temporary probe script: `docs/official-fullhouse-engine/_probe_73.py` (to be cleaned up after this task)

Artifacts retained because (a) they enable hand-level reproducibility of the bust-path analysis, (b) 685 KB total is negligible, (c) without them, another researcher would need to re-run 2 seeds × ~3 seconds to reproduce the evidence.

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONIOENCODING=utf-8` required for emoji-print codepath
- **Probe script**: `_probe_73.py` imports `run_match()` from `sandbox.match` and saves full per-hand JSON with action_log
- **Seeds**: 7335, 7336 — deterministic given the same bot paths, Python version, and engine code
- **Bot 7.0 v4 source**: `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py` (764 lines)
- **Evidence limitation**: Only 2 of 4 bust seeds were probed (7335, 7336). Seeds 7332 and 7337 may exhibit different bust patterns not captured here. The probe sample is sufficient to identify the dominant mechanism but may miss secondary patterns.
- **Hand annotation caveat**: v4's exact hole cards are not visible in the engine's `action_log` output (only revealed at showdown when applicable). Made-rank inferences are based on the observed action sequence and board texture, not confirmed holdings.
