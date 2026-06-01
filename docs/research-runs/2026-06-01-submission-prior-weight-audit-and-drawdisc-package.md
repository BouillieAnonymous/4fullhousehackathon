# Submission Prior-Weight Audit & drawdisc Package — 2026-06-01

## Metadata

- **Timestamp / timezone**: 2026-06-01 ~23:00 UTC+1 (BST)
- **Objective**: Audit the submission-decision-synthesis recommendation under the prior-weight assumption. The synthesis recommended Bot 7.6 under "conservative field-uncertainty" (implicitly Pav-heavy prior). This audit computes the exact Pav-heavy weight at which Bot 7.6 overtakes drawdisc_v1 and corrects the primary recommendation for genuinely unknown field prior. Package drawdisc_v1 as confirmed primary submission.
- **Branch and HEAD**: `main` @ `ec3d5ea` (Synthesize submission bot decision)
- **Pre-run git status**: clean
- **Method**: Analytical re-derivation of weighted-scoring crossover from the 96-table synthesis data. No new matches run.

## Decision Correction

### Original Synthesis Recommendation

The synthesis (`2026-06-01-submission-decision-synthesis.md`) recommended **Bot 7.6** as primary under "conservative field-uncertainty" with drawdisc_v1 as conditional alternative for Pav-light fields.

### Correction

**The synthesis implicitly used a Pav-heavy prior.** When the field prior is genuinely unknown (equal 1/3 probability per field type), the data unambiguously favors drawdisc_v1.

**Corrected recommendation:**

| Scenario | Primary | Backup |
|----------|---------|--------|
| **Unknown field prior (default)** | **drawdisc_v1** | v3 (minimax) |
| Pav-heavy (>64.5% weight) | Bot 7.6 | drawdisc_v1 |
| Pav-light | drawdisc_v1 | v3 |
| Mixed-dominated | v3 | drawdisc_v1 |

### Rationale

The synthesis's own data shows drawdisc_v1 leads on every composite metric:

| Metric | drawdisc_v1 | v3 | Bot 7.6 |
|--------|-------------|-----|---------|
| Overall mean (96 tables) | +3,295 | +2,973 | +1,774 |
| Positive rate | 58.3% | 55.2% | 43.8% |
| Bust rate | 24.0% | 24.0% | 42.7% |
| Mean rank | 2.14 | 2.45 | 2.77 |
| Bootstrap 95% CI lower | +1,031 | +740 | −890 |
| Weighted score (equal fields) | 1.000 | 0.858 | 0.000 |
| Weighted score (Pav-heavy 60%) | 1.000 | 0.830 | 0.000 |
| Weighted score (minimax) | 1.000 | 0.894 | 0.000 |

Bot 7.6's sole advantage is Pav-heavy mean leadership. This advantage only flips the overall ranking when Pav-heavy weight exceeds the breakeven threshold.

## Pav-Heavy Weight Breakeven Analysis

### Model

Given per-field composite means (N=32 each) from the 96-table synthesis:

| Candidate | Pav-Heavy | Mixed | Reference |
|-----------|-----------|-------|-----------|
| Bot 7.6 | +4,293.72 | +468.09 | +560.81 |
| drawdisc_v1 | +2,565.38 | +85.19 | +7,235.78 |
| v3 | +979.34 | +3,329.22 | +4,611.81 |

With field weights w_pav + w_mix + w_ref = 1 and equal mixed/reference split (w_mix = w_ref = (1−w_pav)/2):

```
Bot7.6 composite  = 514.45 + 3,779.27 × w_pav
drawdisc composite = 3,660.49 − 1,095.11 × w_pav
```

### Breakeven

Setting Bot7.6 = drawdisc:

```
514.45 + 3,779.27 × w_pav = 3,660.49 − 1,095.11 × w_pav
4,874.38 × w_pav = 3,146.04
w_pav = 0.6454
```

**Bot 7.6 overtakes drawdisc_v1 on per-field weighted mean at w_pav = 64.54%.**

At equal field weights (w_pav = 33.3%): drawdisc leads by +1,521 mean.
At 60% Pav (synthesis regime): drawdisc leads by +221 mean.
At 64.54% Pav: dead tie.
At 70% Pav: Bot 7.6 leads by +266 mean.

### Interpretation

- The original synthesis recommendation (Bot 7.6 primary) is only correct if the qualifier field prior is **strongly Pav-heavy** (w_pav > 64.5%).
- For **genuinely unknown field prior** (equal 1/3), drawdisc_v1 is unambiguously the best choice.
- The synthesis's "conservative field-uncertainty" framing conflated "uncertainty" with "Pav-heavy prior." True uncertainty implies equal priors, which implies drawdisc_v1.
- Bot 7.6's 42.7% bust rate remains a structural risk regardless of prior weight.

## Bot 7.6 Status: Pav-Heavy Rollback

Bot 7.6 (`mybot_7_6_barrel_control_v1`, 767 lines) remains the **Pav-heavy rollback package**. Its barrel-control mechanism mechanically counters Pav aggression (Pav-heavy mean +4,294, 1.7× drawdisc, 4.4× v3). If the qualifier field is known or strongly suspected to be Pav-heavy, Bot 7.6 is the correct choice.

**Rollback package**: `提交/7.6-barrel-control-v1/bot.zip` — unchanged, ready for upload if Pav-heavy field is confirmed.

## v3 Status: Minimax Backup

v3 (`mybot_value_risk_v3`, 621 lines) is the safest choice under minimax uncertainty — best bust-rate consistency across fields (15.6%–34.4%), best position robustness (0.9pp bust range), and the only candidate profitable in Mixed (+3,329). If the field composition is maximally uncertain and risk-aversion dominates, v3 is preferred.

## Package Verification — drawdisc_v1 Primary

### `提交/drawdiscipline-v1-confirmed/bot.py`

| Check | Result |
|-------|--------|
| Source | `docs/official-fullhouse-engine/bots/mybot_final_drawdiscipline_v1/bot.py` |
| Source SHA-256 | `c191b2e734fafc72238068f213debe8445d7808a4ee17a9377f4d11eecc9d8e0` |
| Copy SHA-256 | `c191b2e734fafc72238068f213debe8445d7808a4ee17a9377f4d11eecc9d8e0` |
| Byte-identical | Confirmed (SHA-256 match) |
| Lines | 632 |
| Bytes | 20,680 |

### `提交/drawdiscipline-v1-confirmed/bot.zip`

| Check | Result |
|-------|--------|
| SHA-256 | `ecded03c7e0b66c518177c012f51fc72ba24114d7a119f325f533f543ee7ece2` |
| Root-level files | Exactly one: `bot.py` (20,680 bytes) |
| `__pycache__` in zip | None |

### Validator — Source

| Test | Result |
|------|--------|
| preflop_call_or_fold | PASS (raise 600) |
| postflop_can_check | PASS (check) |
| river_facing_large_bet | PASS (fold) |
| short_stack_all_in_decision | PASS (all_in) |

### Validator — Extracted Package

Clean extraction to temp directory, validator run on extracted `bot.py`:

| Test | Result |
|------|--------|
| preflop_call_or_fold | PASS (raise 600) |
| postflop_can_check | PASS (check) |
| river_facing_large_bet | PASS (fold) |
| short_stack_all_in_decision | PASS (all_in) |

### Extraction Integrity

| Check | Result |
|-------|--------|
| Extracted SHA-256 | `c191b2e734fafc72238068f213debe8445d7808a4ee17a9377f4d11eecc9d8e0` |
| Matches source | Confirmed |
| Temp extraction removed | Yes |
| `__pycache__` cleanup | N/A (none found) |

## Rollback Package Record

### `提交/7.6-barrel-control-v1/bot.zip`

| Check | Result |
|-------|--------|
| SHA-256 | `9ae31fee6e99de497af7c95527eeca52dd3525aba035346b65627ea0508603e3` |
| Root-level files | Exactly one: `bot.py` (25,097 bytes, 767 lines) |
| Status | **Unchanged** — Pav-heavy rollback |

## Summary Hashes

| Artifact | SHA-256 |
|----------|---------|
| drawdisc_v1 source bot.py | `c191b2e734fafc72238068f213debe8445d7808a4ee17a9377f4d11eecc9d8e0` |
| drawdisc_v1 confirmed copy bot.py | `c191b2e734fafc72238068f213debe8445d7808a4ee17a9377f4d11eecc9d8e0` |
| drawdisc_v1 confirmed bot.zip | `ecded03c7e0b66c518177c012f51fc72ba24114d7a119f325f533f543ee7ece2` |
| Bot 7.6 rollback bot.zip | `9ae31fee6e99de497af7c95527eeca52dd3525aba035346b65627ea0508603e3` |

## Artifacts

- `docs/research-runs/_artifacts/submission-prior-weight-audit-and-drawdisc-package/analysis.json` — compact JSON summary
- `提交/drawdiscipline-v1-confirmed/bot.py` — byte-for-byte copy of drawdisc_v1 source
- `提交/drawdiscipline-v1-confirmed/bot.zip` — confirmed primary submission package

## Reproducibility

- Per-field mean data sourced from `docs/research-runs/_artifacts/submission-decision-synthesis/analysis.json`
- Breakeven derived analytically from per-field means with equal mixed/reference split assumption
- Validator run via `PYTHONUTF8=1 .venv310/Scripts/python.exe sandbox/validator.py --json`
- SHA-256 via `sha256sum`
- Zip via `zip bot.zip bot.py` (single root-level file)
- Python 3.10, Windows 11, bash (Git Bash)
