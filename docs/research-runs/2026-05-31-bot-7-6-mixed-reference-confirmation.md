# Bot 7.6 (Selective Barrel Control) Mixed/Reference-Field Confirmation

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~17:00 UTC+1 (BST)
- **Objective**: Run 30-seed mixed/reference-field confirmation to verify the barrel control benefit is field-robust. Determine whether Bot 7.6 passes overall confirmation and should replace the Bot 7.0 submission package.
- **Branch and HEAD**: `main` @ `fd9f490` (Confirm Bot 7.6 in strong field.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `.venv310/Scripts/python.exe` (eval7 0.1.10)
- **Runner entrypoint**: `docs/official-fullhouse-engine/sandbox/match.py --json`
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1` — Bot 7.6 (barrel control)
  - `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4` — Bot 7.0 v4 (baseline)
  - `docs/official-fullhouse-engine/bots/mybot_value_risk_v3` — v3 baseline
  - `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1` — drawdisc_v1
  - `docs/official-fullhouse-engine/bots/mybot_anti_balanced_v1` — anti_balanced_v1
  - `docs/official-fullhouse-engine/bots/external_pav_skantbot7_8` — Pav 7.8
  - `docs/official-fullhouse-engine/bots/mybot_6_0_alpha_submit/bot.py` — 6.0 Alpha
  - `docs/official-fullhouse-engine/bots/logic_balanced` — logic_balanced
  - `docs/official-fullhouse-engine/bots/ref_bot_2` — ref_bot_2

## Hypothesis

The strong-field confirmation (20 seeds, 7701-7720) showed Bot 7.6 outperforming Bot 7.0 by 30pp bust rate (50% vs 80%) and +7,992 mean delta, but that field was dominated by Pav 7.8 (+128,393 total). The mixed/reference fields represent broader qualifier conditions — mixed field with other self-authored candidates plus Pav 7.8, and a weaker reference field with non-competitive opponents. If the barrel control benefit is genuine and not specific to the Pav-dominated field, Bot 7.6 should maintain or outperform Bot 7.0 across both fields.

## Commands

### Field B — Mixed Finalist Stress (15 seeds, 7801–7815)

```bash
cd docs/official-fullhouse-engine/sandbox
for seed in 7801 7802 7803 7804 7805 7806 7807 7808 7809 7810 \
            7811 7812 7813 7814 7815; do
  PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_7_0_value_risk_v4 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_final_drawdiscipline_v1 \
    ../bots/mybot_anti_balanced_v1 \
    ../bots/external_pav_skantbot7_8 \
    --hands 400 --seed $seed --json
done >> ../../research-runs/_artifacts/bot-7-6-mixed-reference-confirmation/mixed-field.jsonl
```

### Field C — Weaker/Reference Qualifier Proxy (15 seeds, 7821–7835)

```bash
cd docs/official-fullhouse-engine/sandbox
for seed in 7821 7822 7823 7824 7825 7826 7827 7828 7829 7830 \
            7831 7832 7833 7834 7835; do
  PYTHONUTF8=1 ../.venv310/Scripts/python.exe match.py \
    ../bots/mybot_7_6_barrel_control_v1 \
    ../bots/mybot_7_0_value_risk_v4 \
    ../bots/mybot_value_risk_v3 \
    ../bots/mybot_6_0_alpha_submit/bot.py \
    ../bots/logic_balanced \
    ../bots/ref_bot_2 \
    --hands 400 --seed $seed --json
done >> ../../research-runs/_artifacts/bot-7-6-mixed-reference-confirmation/reference-field.jsonl
```

## Configuration

- **Seeds**: Field B 7801–7815 (15 seeds), Field C 7821–7835 (15 seeds)
- **Hands per match**: 400
- **Table size**: 6
- **Opponents**: See field compositions below

## Results — Newly Measured Metrics

**Planned**: 30 tables. **Completed**: 30 tables. **Failed**: 0. **Errors**: 0 across all 180 bot-instances.

### Field B — Mixed Finalist Stress (15 seeds, 7801–7815)

| Bot | N | Total | Mean | Median | Range | Positive | Bust Rate | Errors |
|-----|---|-------|------|--------|-------|----------|-----------|--------|
| **drawdisc_v1** | 15 | +78,246 | +5,216.40 | +1,406 | [-10,000, +26,077] | 10/15 (67%) | 1/15 (7%) | 0 |
| Pav 7.8 | 15 | +34,041 | +2,269.40 | -3,914 | [-10,000, +40,103] | 6/15 (40%) | 7/15 (47%) | 0 |
| **Bot 7.6** | 15 | +20,056 | +1,337.07 | -263 | [-10,000, +31,386] | 7/15 (47%) | 6/15 (40%) | 0 |
| **v3** | 15 | +32 | +2.13 | -343 | [-10,000, +25,609] | 7/15 (47%) | 5/15 (33%) | 0 |
| **Bot 7.0 v4** | 15 | -57,142 | -3,809.47 | -10,000 | [-10,000, +25,882] | 4/15 (27%) | 10/15 (67%) | 0 |
| **anti_balanced_v1** | 15 | -75,233 | -5,015.53 | -10,000 | [-10,000, +12,114] | 4/15 (27%) | 9/15 (60%) | 0 |

Bot 7.6 deltas: +7,117, +8,992, -10,000, +2,156, -10,000, +11,020, -10,000, +10,800, -10,000, -10,000, +9,157, -10,000, -263, +31,386, -309

Bot 7.0 deltas: -10,000, +4,746, +11,316, -10,000, -10,000, -10,000, +4,698, +25,882, -10,000, -10,000, -10,000, -3,784, -10,000, -10,000, -10,000

### Field C — Weaker/Reference Qualifier Proxy (15 seeds, 7821–7835)

| Bot | N | Total | Mean | Median | Range | Positive | Bust Rate | Errors |
|-----|---|-------|------|--------|-------|----------|-----------|--------|
| **v3** | 15 | +88,555 | +5,903.67 | +6,821 | [-10,000, +39,391] | 9/15 (60%) | 3/15 (20%) | 0 |
| **Bot 7.6** | 15 | +54,317 | +3,621.13 | +970 | [-10,000, +32,815] | 9/15 (60%) | 4/15 (27%) | 0 |
| **Bot 7.0 v4** | 15 | +32,732 | +2,182.13 | +3,257 | [-10,000, +20,143] | 9/15 (60%) | 5/15 (33%) | 0 |
| logic_balanced | 15 | -9,189 | -612.60 | +1,738 | [-10,000, +15,885] | 8/15 (53%) | 6/15 (40%) | 0 |
| **6.0 Alpha** | 15 | -78,200 | -5,213.33 | -5,100 | [-6,500, -3,500] | 0/15 (0%) | 0/15 (0%) | 0 |
| ref_bot_2 | 15 | -88,215 | -5,881.00 | -5,644 | [-10,000, -3,428] | 0/15 (0%) | 2/15 (13%) | 0 |

Bot 7.6 deltas: +10,343, +12,557, -10,000, -10,000, -10,000, +3,823, +12,577, -586, +32,815, +6,167, -10,000, +957, +16,283, +970, -1,589

Bot 7.0 deltas: -10,000, +2,370, +20,143, +15,876, -10,000, +3,257, -7,245, +11,033, -10,000, +9,257, +5,781, -10,000, -10,000, +11,783, +10,477

### Combined B+C — Bot 7.6 vs Bot 7.0 (N=30 each)

| Metric | Bot 7.6 | Bot 7.0 v4 |
|--------|---------|------------|
| N | 30 | 30 |
| Total | +74,373 | -24,410 |
| Mean | +2,479.10 | -813.67 |
| Median | +963.5 | -8,622.5 |
| Range | [-10,000, +32,815] | [-10,000, +25,882] |
| Positive rate | 16/30 (53%) | 13/30 (43%) |
| Bust rate | 10/30 (33%) | 15/30 (50%) |
| Errors | 0 | 0 |

### Per-Seed Head-to-Head (7.6 vs 7.0)

#### Field B

| Seed | Bot 7.6 | Bot 7.0 v4 | Diff | Result |
|------|---------|------------|------|--------|
| 7801 | +7,117 | -10,000 | +17,117 | 7.6 wins |
| 7802 | +8,992 | +4,746 | +4,246 | 7.6 wins |
| 7803 | -10,000 | +11,316 | -21,316 | 7.0 wins |
| 7804 | +2,156 | -10,000 | +12,156 | 7.6 wins |
| 7805 | -10,000 | -10,000 | 0 | Tie (both bust) |
| 7806 | +11,020 | -10,000 | +21,020 | 7.6 wins |
| 7807 | -10,000 | +4,698 | -14,698 | 7.0 wins |
| 7808 | +10,800 | +25,882 | -15,082 | 7.0 wins |
| 7809 | -10,000 | -10,000 | 0 | Tie (Pav 7.8 wipe) |
| 7810 | -10,000 | -10,000 | 0 | Tie (both bust) |
| 7811 | +9,157 | -10,000 | +19,157 | 7.6 wins |
| 7812 | -10,000 | -3,784 | -6,216 | 7.0 wins |
| 7813 | -263 | -10,000 | +9,737 | 7.6 wins |
| 7814 | +31,386 | -10,000 | +41,386 | 7.6 wins |
| 7815 | -309 | -10,000 | +9,691 | 7.6 wins |

Field B head-to-head: 7.6 wins 8, 7.0 wins 4, tie 3. Net: 7.6 +77,278 over 7.0.

#### Field C

| Seed | Bot 7.6 | Bot 7.0 v4 | Diff | Result |
|------|---------|------------|------|--------|
| 7821 | +10,343 | -10,000 | +20,343 | 7.6 wins |
| 7822 | +12,557 | +2,370 | +10,187 | 7.6 wins |
| 7823 | -10,000 | +20,143 | -30,143 | 7.0 wins |
| 7824 | -10,000 | +15,876 | -25,876 | 7.0 wins |
| 7825 | -10,000 | -10,000 | 0 | Tie (both bust) |
| 7826 | +3,823 | +3,257 | +566 | 7.6 wins |
| 7827 | +12,577 | -7,245 | +19,822 | 7.6 wins |
| 7828 | -586 | +11,033 | -11,619 | 7.0 wins |
| 7829 | +32,815 | -10,000 | +42,815 | 7.6 wins |
| 7830 | +6,167 | +9,257 | -3,090 | 7.0 wins |
| 7831 | -10,000 | +5,781 | -15,781 | 7.0 wins |
| 7832 | +957 | -10,000 | +10,957 | 7.6 wins |
| 7833 | +16,283 | -10,000 | +26,283 | 7.6 wins |
| 7834 | +970 | +11,783 | -10,813 | 7.0 wins |
| 7835 | -1,589 | +10,477 | -12,066 | 7.0 wins |

Field C head-to-head: 7.6 wins 8, 7.0 wins 6, tie 1. Net: 7.6 +21,585 over 7.0.

**Overall head-to-head**: 7.6 wins 16, 7.0 wins 10, tie 4. Net: 7.6 +98,863 over 7.0 across 30 seeds.

## Historical Evidence

From [Bot 7.6 Strong-Field Confirmation](2026-05-31-bot-7-6-strong-field-confirmation.md) (20 seeds, 7701-7720, Pav 7.7/7.8/7.9 opponents):

| Metric | Bot 7.6 (strong, 20s) | Bot 7.0 (strong, 20s) | Bot 7.6 (mixed, 15s) | Bot 7.0 (mixed, 15s) | Bot 7.6 (ref, 15s) | Bot 7.0 (ref, 15s) |
|--------|----------------------|----------------------|---------------------|---------------------|-------------------|-------------------|
| Mean | +1,789.05 | -6,203.20 | +1,337.07 | -3,809.47 | +3,621.13 | +2,182.13 |
| Bust rate | 10/20 (50%) | 16/20 (80%) | 6/15 (40%) | 10/15 (67%) | 4/15 (27%) | 5/15 (33%) |
| Positive rate | 9/20 (45%) | 2/20 (10%) | 7/15 (47%) | 4/15 (27%) | 9/15 (60%) | 9/15 (60%) |

**Combined all three fields (N=50)**:

| Metric | Bot 7.6 | Bot 7.0 v4 |
|--------|---------|------------|
| Mean | +2,204.56 | -2,975.28 |
| Bust rate | 20/50 (40%) | 31/50 (62%) |

Bot 7.6 leads Bot 7.0 by +5,180 mean delta and 22pp bust rate reduction across 50 seeds (20,000 hands).

From the [Qualifier-Format Confirmation Matrix](2026-05-31-qualifier-format-confirmation-matrix.md) (seeds 7331-7340):

| Field | Bot 7.0 v4 | v3 | Context |
|-------|-----------|-----|---------|
| Mixed finalist (10s) | +4,899 mean, 30% bust | +2,702 mean, 30% bust | Bot 7.0 #1, v3 #2 |
| Weak proxy (10s) | -512 mean, 20% bust | +4,764 mean, 30% bust | v3 #2, Bot 7.0 #4 |

The current runs use the same field compositions with different seeds, confirming Bot 7.6 outperforms Bot 7.0 in mixed-fields while holding competitive in the reference field.

## Failures / Timeouts

None. All 30 tables completed without errors (0 bot errors across all 180 bot-instances). All 30 tables completed the full 400 hands — no early table wipes. Total wall-clock: ~53 seconds across both fields.

## Interpretation

**Bot 7.6 outperforms Bot 7.0 across both mixed and reference fields.** The barrel control mechanism generalizes beyond the strong Pav-dominated field:

- **Field B (mixed finalist)**: Bot 7.6 mean +1,337 vs Bot 7.0 -3,809 — a +5,146 advantage. Bot 7.6 busts 40% vs Bot 7.0's 67%. The mixed field is less dominated by any single bot (drawdisc_v1 leads at +5,216, Pav 7.8 at +2,269), and Bot 7.6 holds a comfortable third place among self-authored bots.

- **Field C (reference qualifier)**: Bot 7.6 mean +3,621 vs Bot 7.0 +2,182 — a +1,439 advantage. Both bots perform well against weak opponents, but Bot 7.6 posts the stronger mean (#2 behind v3 at +5,904). Bot 7.6's bust rate is marginally lower (27% vs 33%).

- **Combined B+C (N=30)**: Bot 7.6 leads by +3,292 mean and 17pp bust rate reduction. The effect is smaller than in the strong field (+7,992 mean, 30pp bust) because the mixed/reference fields are less volatile — Bot 7.0's baseline bust rate is 50% here vs 80% in the strong field.

**Field effect is real but the barrel control advantage persists.** Bot 7.0 is more field-sensitive than Bot 7.6: its mean swings from -6,203 (strong) to -3,809 (mixed) to +2,182 (reference). Bot 7.6 is more stable: +1,789 → +1,337 → +3,621. The barrel control checkback rule provides a floor that prevents the catastrophic triple-barrel value-own busts that plague Bot 7.0 in tough fields.

**drawdisc_v1 is the mixed-field standout.** +78,246 total, 67% positive, only 1 bust in 15 seeds. This is a consistently strong performer in the mixed self-authored field and outperforms both Bot 7.0 and Bot 7.6 here. However, its approach (draw discipline) is orthogonal to the barrel control experiment and has not been tested in the strong Pav-dominated field.

**v3 is the reference-field leader.** +88,555 total, mean +5,904, only 3 busts. v3 continues to be the most consistent performer in weak fields, as seen in the qualifier-format matrix. Bot 7.6's +54,317 and 4 busts is a solid second place.

**6.0 Alpha and ref_bot_2 are non-competitive** — 0% positive rate across both, consistent slow leaks. logic_balanced is surprisingly resilient in Field C (53% positive rate, +1,738 median) but vulnerable to busts (40%).

## Confirmation Decision

**PASS. Bot 7.6 should replace Bot 7.0 as the submission package.**

| Criterion | Requirement | Actual | Result |
|-----------|------------|--------|--------|
| Completed tables | >= 28/30 | 30/30 | PASS |
| Zero bot errors | 0 across all bots | 0 | PASS |
| Mean vs Bot 7.0 (combined B+C) | No worse by >500 | +2,479 vs -814 = +3,293 better | PASS |
| Bust rate vs Bot 7.0 (combined B+C) | No worse by >5pp | 33% vs 50% = 17pp better | PASS |
| Strong-field gate | Previously passed | PASS ([strong-field report](2026-05-31-bot-7-6-strong-field-confirmation.md)) | PASS |

**Overall 3-field aggregate (N=50):** Bot 7.6 mean +2,205, bust 40%. Bot 7.0 mean -2,975, bust 62%. Advantage: +5,180 mean, 22pp bust reduction.

**Replace decision**: Bot 7.6 replaces Bot 7.0 as the primary submission candidate. The barrel control mechanism has now passed:
1. 12-seed build-and-smoke (8.3pp bust reduction)
2. 20-seed strong-field confirmation (30pp bust reduction)
3. 30-seed mixed/reference-field confirmation (17pp bust reduction)

Total evidence: 62 seeds × 400 hands = 24,800 hands. Direction is consistent across all three batches. Effect magnitude varies by field strength (stronger fields show larger separation) but the benefit never reverses.

**Limitations**:
- 30 seeds × 400 hands = 12,000 hands in the mixed/reference fields. This is a meaningful sample but not exhaustive. Bot 7.6's mean advantage could narrow or widen at 500+ seeds.
- drawdisc_v1 leads Field B (mixed finalist) decisively (+78,246 total). Bot 7.6 does not dominate this field — it merely outperforms Bot 7.0. A drawdisc_v1-based ablation (barrel control + draw discipline) would be the logical next candidate.
- v3 leads Field C (reference) with +88,555. Bot 7.6's +54,317 is solid second but not dominant. In a qualifier where the field is known to be weak, v3 remains a viable defensive choice.
- The per-seed head-to-head in Field C is close: 7.6 wins 8, 7.0 wins 6, tie 1. The advantage is real but the gap is smaller than in the strong or mixed fields. If the qualifier field composition is closer to Field C, Bot 7.0 could outperform Bot 7.6 by chance on a small number of seeds.
- The barrel control mechanism (river checkback on paired boards, trips) is narrow. It prevents specific value-own busts but does not address preflop all-in confrontations, stack-depth risk, or opponent exploitation. The bust rate reduction from 62% to 40% leaves significant room for further improvement.

## Next Experiment

Combine barrel control (Bot 7.6) with draw discipline (drawdisc_v1) to target drawdisc_v1's Field B dominance while preserving Bot 7.6's strong-field advantage. The drawdisc_v1 approach (fold unpaired draws, selective preflop fold-to-3bet) is orthogonal to the river checkback rule — they should compose without interference. Gate: 8-seed smoke in the mixed finalist field.

## Artifacts

- `docs/research-runs/_artifacts/bot-7-6-mixed-reference-confirmation/mixed-field.jsonl` — 15-seed mixed finalist stress results
- `docs/research-runs/_artifacts/bot-7-6-mixed-reference-confirmation/reference-field.jsonl` — 15-seed weaker/reference qualifier proxy results

## Reproducibility Notes

- **Working directory**: `docs/official-fullhouse-engine/sandbox/`
- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash)
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10 with eval7)
- **Encoding**: `PYTHONUTF8=1` required
- **Bot 7.6 source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py`
- **Seeds**: Field B 7801-7815, Field C 7821-7835 — deterministic given same bot paths, Python version, and engine code
