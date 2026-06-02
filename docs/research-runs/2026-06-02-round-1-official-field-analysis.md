# Qualification 1 Official Field Analysis

## Metadata

- **Timestamp / timezone**: 2026-06-02 Europe/London
- **Objective**: Analyze organizer-provided Qualification 1 portal exports, establish the official leaderboard position and Top 64 headroom, characterize the locally downloaded match subset, and identify the safest preparation priorities for Qualification 2.
- **Branch and HEAD**: `main` @ `d12278f`
- **Pre-run git status**: clean except preserved local `.claude/settings.local.json`

## Competition Context

The user reports that this folder contains **Qualification 1** data, that a later **Qualification 2** will also run, and that the two preliminary results will be combined to determine the Top 64. The saved portal leaderboard page itself says `Qualifier complete · patch window open` and `Top 64 advance to finals`. Because the portal snapshot and user-provided schedule context are not sufficient to reconstruct the final organizer aggregation formula, this report treats the saved page as the **Qualification 1 observed snapshot** and models Qualification 2 only with explicit static-cutoff assumptions.

The `round` values inside downloaded match JSON files (`1`, `2`, and `3`) are internal match/tournament labels in the export. They must not be conflated with the future organizer-level `Qualification 2`.

## Environment

- **Runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Parser**: `scripts/analyze_round1_official_data.py`
- **Source directory**: `round1data/`
- **Source files**:
  - 27 downloaded `match-*.json` files
  - `round1data/Fullhouse Portal.mhtml`: leaderboard snapshot
  - `round1data/Fullhouse Portal_1.mhtml`: personal match-history snapshot

## Commands

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe .\scripts\analyze_round1_official_data.py
```

Artifact parse validation:

```powershell
$env:PYTHONUTF8='1'
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -c "import json; from pathlib import Path; d=Path('docs/research-runs/_artifacts/round-1-official-field-analysis'); [json.load(p.open(encoding='utf-8')) for p in sorted(d.glob('*.json'))]; [[json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()] for p in sorted(d.glob('*.jsonl'))]"
```

The parser was run twice consecutively. SHA-256 hashes for all six generated artifacts were unchanged.

## Source Scope

These sources expose three different evidence scopes. They must remain separate:

| Scope | Evidence | Safe use |
|---|---|---|
| Official portal leaderboard snapshot | 100 visible ranked rows from `Fullhouse Portal.mhtml` | Official Qualification 1 rank, displayed average delta, displayed total delta, displayed matches, displayed win rate, visible Top 64 cutoff |
| Local downloaded match subset | 27 JSON files, 26 unique match IDs after deduplication | Inspect locally available results, failed placeholders, identities, tournament labels, and source completeness |
| Full-hand behavior subset | 12 unique JSON files with hand logs, 5,276 hands | Measure only action-log-supported field tendencies; do not claim full-field coverage |

## Source Inventory

| Metric | Count |
|---|---:|
| Downloaded JSON files | 27 |
| Unique match IDs | 26 |
| Unique content hashes | 26 |
| Exact duplicate groups | 1 |
| Full-hand-log JSON files | 12 |
| Compact-result JSON files | 15 raw / 14 after match-ID deduplication |
| Unique complete matches | 21 |
| Unique failed matches | 5 |
| Portal MHTML snapshots | 2 |

Exact duplicate:

```text
match-8bce00a3-90f2-4b30-915e-9265459c6726.json
match-8bce00a3-90f2-4b30-915e-9265459c6726 (1).json
SHA-256: 0e62adc4f52e51074d35e810deabfe293ad544b8f0724ef35c5c6bcec5fc48a9
```

The local JSON subset contains multiple `tournament` identifiers and internal `round` labels:

| Internal round label | Raw JSON files |
|---:|---:|
| 1 | 15 |
| 2 | 8 |
| 3 | 4 |

## Official Qualification 1 Snapshot

The leaderboard snapshot states that bots are ranked by **average chip delta per match**, with at least 5 matches required to rank.

### Yunfei_8

| Rank | Bot | Player | Avg delta / match | Total delta | Matches | Win rate |
|---:|---|---|---:|---:|---:|---:|
| **31** | `Yunfei_8` | `Yunfei_8` | **+10,210** | **+122,516** | **12** | **41.7%** |

### Visible Top 64 Cutoff

| Rank | Bot | Avg delta / match | Total delta | Matches | Win rate |
|---:|---|---:|---:|---:|---:|
| 63 | `TheUnknown` | +5,975 | +89,618 | 15 | 26.7% |
| **64** | `NegativeEV` | **+5,884** | **+76,489** | **13** | **61.5%** |
| 65 | `PotBot` | +5,881 | +76,451 | 13 | 46.2% |

`Yunfei_8` leads the visible Qualification 1 Top 64 cutoff by **+4,326 average chips per match**. The boundary itself is dense: rank 64 exceeds rank 65 by only **+3 average chips per match**.

## Qualification 2 Static-Cutoff Scenarios

These scenarios use an explicit simplifying assumption: final combined ranking remains average chip delta per match, and the final cutoff stays equal to the Qualification 1 visible cutoff of `+5,884`. The actual Qualification 2 field, number of matches, and final cutoff may change.

Required Qualification 2 average for `Yunfei_8` to remain above the static Qualification 1 cutoff:

| Qualification 2 matches | Required Qualification 2 average |
|---:|---:|
| 12 | +1,558.33 |
| 13 | +1,891.08 |
| 15 | +2,423.47 |

If Qualification 2 also contains 12 matches:

| Qualification 2 average | Combined average | Margin vs static Qualification 1 cutoff |
|---:|---:|---:|
| -10,000 | +104.83 | -5,779.17 |
| 0 | +5,104.83 | -779.17 |
| +2,000 | +6,104.83 | +220.83 |
| +5,000 | +7,604.83 | +1,720.83 |
| +10,000 | +10,104.83 | +4,220.83 |

Interpretation: rank 31 provides useful headroom, but it does not justify a high-variance rewrite. A near-zero Qualification 2 average can still fall below the current visible cutoff under this static model.

## Local Downloaded Match Subset

Completed-match results in the local downloaded subset reconcile exactly with the portal row for `Yunfei_8`. Failed records remain a separate evidence scope and must not be mixed into strategy-result aggregates:

| Bot | Locally seen appearances | `status=complete` results | Failed-match exposures | Complete-match aggregate delta | Complete-match average delta | Complete-match busts |
|---|---:|---:|---:|---:|---:|---:|
| `Yunfei_8` | 17 | 12 | 5 | +122,516 | +10,209.67 | 6 |
| `Yunfei5_3_0` | 9 | 9 | 0 | -47,867 | -5,318.56 | 4 |

The portal row for `Yunfei_8` shows 12 matches and `+122,516`. The 12 locally downloaded `status=complete` records sum to exactly `+122,516`, with an unrounded average of `+10,209.67`; the portal displays the rounded value `+10,210`. One additional `status=failed` record contains a numeric `-10,000` delta. That failed-record delta is excluded from the official row and must not be counted as a completed strategy result.

The match-history page visibly lists 12 personal bot-name entries, representing 9 unique names after deduplication. This includes historical variants such as `Yunfei_8`, `Yunfei_7_6`, `Yunfei_7_0`, `Yunfei_anti_balanced_v1`, and `Yunfei5_3_0`.

### Failed-Record Evidence

Five downloaded records with `status=failed` include `Yunfei_8`. One records:

```text
match_id: aca2528c-2bf1-486c-892b-b454d394f9d5
status: failed
bot_errors: ["timeout"]
```

The five failed records have empty hand logs and omit replay seeds. A separate [Qualification 1 Failure Analysis](2026-06-02-round-1-failure-analysis.md) classifies their export shapes. This report does not pursue timeout profiling.

## Full-Hand Behavior Subset

Action-level metrics use only the 12 downloaded unique full logs:

| Metric | Value |
|---|---:|
| Logged hands | 5,276 |
| Hands ending preflop | 4,110 (77.90%) |
| Hands ending flop | 448 (8.49%) |
| Hands ending turn | 232 (4.40%) |
| Hands ending river | 486 (9.21%) |
| Median pot | 150 |
| Mean pot | 1,004.65 |
| Maximum pot | 60,000 |
| Pots >= 5,000 | 191 (3.62%) |
| Pots >= 10,000 | 103 |
| Hands with any raise | 2,509 (47.55%) |
| Hands with any all-in | 90 (1.71%) |
| Hands exposing revealed cards | 346 (6.56%) |

The export action logs contain **0 street-labeled actions** across 31,044 actions and do not include street-boundary events. Therefore, reliable preflop-versus-postflop aggression splits cannot be reconstructed from these files. The safe aggression metric is all-street action rate:

| Scope | Decision actions | Raise + all-in actions | All-street aggression action rate |
|---|---:|---:|---:|
| Logged field subset | 20,492 | 4,074 | 19.88% |
| `Yunfei_8` in logged subset | 4,327 | 668 | 15.44% |

The field subset is preflop-heavy and usually resolves small: median pot is exactly the blind-only `150`, and 77.90% of hands end preflop. `Yunfei_8` is less aggressive than the logged field subset on the only defensible all-street metric. This is useful direction evidence for a future unopened-pot or steal-opportunity profile, but it does **not** justify a production aggression increase by itself.

## Historical Evidence

- [Submission Prior-Weight Audit and drawdisc Package](2026-06-01-submission-prior-weight-audit-and-drawdisc-package.md): repository primary unknown-field package is `提交/drawdiscipline-v1-confirmed/bot.zip`; Bot 7.6 is the Pav-heavy rollback.
- [Bot 12.1 Small-Multiway Exploit Direction](2026-06-01-bot-12-1-small-multiway-exploit-direction.md): do not widen risky multiway calls merely to force exploit activation.
- [Bot 10.0 Residual-Loss Direction](2026-05-31-bot-10-0-residual-loss-direction.md): multiway pots account for 98% of losses above 500 chips in that local residual-loss study.

## Failures / Timeouts

- Claude Code was invoked twice with a fixed stable prefix and a dedicated Round 1 session ID. Both attempts failed with `API Error: Unable to connect to API (ConnectionRefused)` before useful work completed. The parser and report were completed directly.
- Five organizer-exported records have `status=failed`; one records a `Yunfei_8` timeout, as described above.
- Four leaderboard rows expose numeric rank metrics but omit visible bot/player names in the saved MHTML. The parser preserves these rows with null names so rank positions and cutoff remain intact.

## Interpretation

1. `Yunfei_8` had a strong Qualification 1 result: rank 31, with a +4,326 average-delta buffer over the visible Top 64 cutoff.
2. The Top 64 boundary is tight and Qualification 2 still matters. A second-round collapse can consume the buffer.
3. Failed-record deltas must be excluded from strategy aggregates. With that correction, local completed `Yunfei_8` results reconcile exactly with the portal row.
4. The official field snapshot is materially more fold-heavy than a generic high-action mental model: 77.90% of logged hands end preflop and the median pot is 150.
5. The field tendency suggests a profiling direction around unopened-pot steals or low-risk initiative, not a broad call-widening or multiway aggression rewrite.
6. `Yunfei_8` must be mapped back to its exact repository source and submission SHA before any Qualification 2 upload recommendation is finalized.

## Submission Recommendation

**Do not change the repository submission package from this analysis alone.** Keep `提交/drawdiscipline-v1-confirmed/bot.zip` as the repository primary unknown-field package and `提交/7.6-barrel-control-v1/bot.zip` as the Pav-heavy rollback until the official `Yunfei_8` upload is mapped to a repository artifact.

For Qualification 2, prioritize:

1. Map `Yunfei_8` to exact source, package path, and SHA-256.
2. Preserve Qualification 1 headroom with a low-variance package decision.
3. Profile unopened-pot and steal-opportunity surfaces before considering any narrow aggression adjustment.
4. Re-run this parser when Qualification 2 exports arrive and recompute the actual combined cutoff.

## Next Experiment

Run a read-only unopened-pot and steal-opportunity profile against the Qualification 1 hand logs:

1. Identify unopened-pot opportunities from the available action logs.
2. Compare observed action surfaces for `Yunfei_8` and the logged field subset.
3. Keep the study read-only until a narrow, measurable override surface is demonstrated.

## Artifacts

- `scripts/analyze_round1_official_data.py`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/source_manifest.json`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/standings_round1.json`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/unique_match_summary.jsonl`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/bot_round1_summary.jsonl`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/behavior_profile.json`
- `docs/research-runs/_artifacts/round-1-official-field-analysis/qualification2_static_cutoff_scenarios.json`

## Reproducibility Notes

- `round1data/` source files remain unchanged.
- Generated artifacts are deterministic: a consecutive rerun produced identical SHA-256 hashes for all six output files.
- MHTML leaderboard extraction preserves unnamed numeric rows rather than dropping rank positions.
- Official leaderboard metrics come from the portal snapshot; local JSON summaries are explicitly labeled as a downloaded subset.
- No production bot or submission package changed.
