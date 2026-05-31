# Research Run Template

Copy this file, name it `YYYY-MM-DD-<slug>.md`, fill every field, and link from [README.md](README.md).

---

## Metadata

- **Timestamp / timezone**: `YYYY-MM-DD HH:MM ±TZ`
- **Objective**: (one sentence)
- **Branch and HEAD**: `branch` @ `commit-hash`
- **Pre-run git status**: (clean / dirty; if dirty, what was modified)

## Environment

- **Engine / runtime**: (e.g. Python 3.10 via `.venv310`, Docker sandbox, etc.)
- **Runner entrypoint**: (e.g. `sandbox/match.py`, `scripts/run_swiss_qualifier.py`)
- **Candidate paths** (relative to repo root):
  - `docs/official-fullhouse-engine/bots/<name>/bot.py`
  - (list every bot used)

## Hypothesis

(What do you expect, and why? One paragraph.)

## Commands

Exact commands as typed, including all flags and seeds:

```bash
python sandbox/match.py bots/A bots/B --hands 400 --seed 3101 --json
```

## Configuration

- **Seeds**: (list)
- **Hands per match**: (N)
- **Table size**: (6 or 9)
- **Opponents**: (list bot IDs)

## Results — Newly Measured Metrics

(Table or structured list of per-seed chip deltas, duration, errors, busts.)

## Historical Evidence

(Prior results this run is being compared against. Link to previous dated reports. Quote key numbers, never paraphrase. Clearly separate from new data above.)

## Failures / Timeouts

(Any bot load failures, timeouts, crashes, or unexpected outcomes. If none, write "None.")

## Interpretation

(What do the new numbers mean? Compare to historical evidence. Note anything surprising.)

## Submission Recommendation

(If applicable: which candidate to submit, with rationale.)

## Next Experiment

(What to test next, with concrete parameters.)

## Artifacts

(Paths to raw JSON output, hand logs, or other persistent artifacts. N/A if none saved.)

## Reproducibility Notes

(Anything another researcher needs to know to reproduce exactly: OS quirks, encoding issues, dependency versions, working directory, etc.)
