# Qualification 1 Failure Analysis

## Metadata

- **Timestamp / timezone**: 2026-06-02 Europe/London
- **Objective**: Classify organizer-exported Qualification 1 failed records, correct completed-result aggregation, and define the evidence boundary for subsequent strategy research.
- **Branch and HEAD**: `main` @ `0b99b7c`
- **Pre-run git status**: clean except preserved local `.claude/settings.local.json`

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Runner entrypoint**: `scripts/analyze_round1_failures.py`
- **Candidate paths**: N/A; this is a read-only organizer-export audit.

## Hypothesis

The five downloaded `status=failed` JSON files should be isolated from strategy-result aggregates. Their export shapes may explain the apparent mismatch between the local `Yunfei_8` aggregate and the official portal row without requiring bot-level performance assumptions.

## Commands

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe .\scripts\analyze_round1_failures.py
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe .\scripts\analyze_round1_official_data.py
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m py_compile .\scripts\analyze_round1_official_data.py .\scripts\analyze_round1_failures.py
```

## Configuration

- **Seeds**: N/A; exported failed records omit seeds.
- **Hands per match**: N/A; all failed records have empty `hands` arrays.
- **Table size**: Export records contain 6 or 12 bot entries. The two 12-entry failed records reuse seat indexes and have undocumented aggregation semantics.
- **Opponents**: Organizer-exported field records only.

## Results - Newly Measured Metrics

| Metric | Value |
|---|---:|
| Downloaded JSON files | 27 |
| Unique match IDs after deduplication | 26 |
| Unique `status=failed` matches | 5 |
| Failed unscored placeholders | 3 |
| Failed partial-result records | 2 |
| Failed records with hand logs | 0 |
| Failed records with replay seed | 0 |
| Failed records with `started_at` | 0 |
| Failed records with `completed_at` | 2 |
| Failed records with reused seat indexes | 2 |
| Bot entries across failed records | 42 |
| Failed-record bot entries with numeric delta | 12 |
| Failed-record bot entries missing numeric delta | 30 |

### `Yunfei_8` Failed Exposure

| Metric | Value |
|---|---:|
| Failed-match exposures | 5 |
| Failed exposures with numeric delta | 1 |
| Failed exposures missing numeric delta | 4 |
| Exposures with `bot_errors` field | 5 |
| Exposures with non-empty `bot_errors` | 1 |
| Non-empty error values | `timeout`: 1 |

### Completed-Result Reconciliation

The previous aggregate treated any numeric `chip_delta` as a completed result. That was incorrect because one `status=failed` record contains a numeric `-10,000` delta.

| Scope | Matches | Aggregate delta | Average delta |
|---|---:|---:|---:|
| `Yunfei_8` local `status=complete` records | 12 | +122,516 | +10,209.67 |
| Portal official `Yunfei_8` row | 12 | +122,516 | +10,210 displayed |

The local completed-match records reconcile exactly with the official portal row after excluding failed records. The portal average is the rounded display of `122,516 / 12`.

## Historical Evidence

- [Qualification 1 Official Field Analysis](2026-06-02-round-1-official-field-analysis.md): official portal row `Yunfei_8` rank #31, `+122,516` over 12 matches, displayed average `+10,210`.
- The initial version of that report counted one failed-record numeric delta as completed. This run corrects the parser and the report.

## Failures / Timeouts

- One failed record, `aca2528c-2bf1-486c-892b-b454d394f9d5`, exposes `bot_errors: ["timeout"]` for `Yunfei_8`.
- All five failed records have empty hand logs and omit seeds, so action-level cause reconstruction is unavailable.
- Only `Yunfei_8` entries expose `bot_errors` fields. Missing opponent error fields are not evidence that opponents had no errors.
- Per user direction, this run does not perform timeout profiling or latency testing.
- DeepSeek-backed Claude Code repository analysis was not used because tenant policy blocks sending private workspace contents to that external endpoint.

## Interpretation

1. Failed records are a separate export-quality and scoring scope. They must not be included in strategy-result aggregates.
2. `Yunfei_8` official Qualification 1 performance is internally consistent: 12 completed records, `+122,516`, displayed as `+10,210` average.
3. Three failed records are unscored placeholders. Two contain partial numeric results and reused seat indexes. The export does not document their aggregation semantics, so no stronger inference is justified.
4. The failure evidence does not justify a strategy rewrite and does not change the current submission recommendation.

## Submission Recommendation

Keep `提交/drawdiscipline-v1-confirmed/bot.zip` as the repository primary unknown-field package and `提交/7.6-barrel-control-v1/bot.zip` as the Pav-heavy rollback. Do not change a submission package based on failed-record placeholders.

## Next Experiment

Run a read-only unopened-pot and steal-opportunity profile against the 12 available full hand logs. Require a narrow, measurable activation surface before implementing any exploit adjustment.

## Artifacts

- `scripts/analyze_round1_failures.py`
- `scripts/analyze_round1_official_data.py`
- `docs/research-runs/_artifacts/round-1-failure-analysis/failure_summary.json`
- `docs/research-runs/_artifacts/round-1-failure-analysis/failed_match_summary.jsonl`
- `docs/research-runs/_artifacts/round-1-failure-analysis/bot_failure_exposure.jsonl`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/bot_round1_summary.jsonl`

## Reproducibility Notes

- `round1data/` source files remain unchanged.
- Failure artifacts are deterministic JSON and JSONL sorted by source file and bot identity.
- Match IDs are deduplicated before classification.
- The official parser now aggregates only `status=complete` records as completed strategy results.
