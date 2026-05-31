# Bot 7.0 Submission Package — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~03:50 UTC+1 (BST)
- **Objective**: Package Bot 7.0 v4 (`mybot_7_0_value_risk_v4`) as the official submission candidate with byte-for-byte verification, zip payload construction, and official local validator confirmation.
- **Branch and HEAD**: `main` @ `5c6fe12` (Record qualifier-format bot confirmation matrix.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Validator**: `docs/official-fullhouse-engine/sandbox/validator.py` with `PYTHONUTF8=1 --json`
- **Zip tool**: system `zip` (Info-ZIP)
- **SHA-256**: `sha256sum` (GNU coreutils)

## Submission Recommendation

**Primary submission: Bot 7.0 v4 (`mybot_7_0_value_risk_v4`)**

From `docs/research-runs/2026-05-31-qualifier-format-confirmation-matrix.md`:
- Highest cross-field mean (+2,475), #1 in both tough fields (Field A Pav ladder +3,037, Field B mixed finalists +4,899)
- Only self-authored bot that consistently beats Pav opponents head-to-head in the qualifier format (6-player, 400 hands)
- Overall: 47% positive rate, 30% bust rate across 30 tables

## Source Path

- **Source**: `docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py`
- **Lines**: 763
- **Bytes**: 24,922
- **SHA-256**: `0f4dcae766a743cb7134989e5da6a501bc45b95741a491a56b09aa3f4dc89295`
- **Compliance**: Single `bot.py`, imports only `eval7`, single `decide(game_state)` entry point, no file/network/concurrency access

## Package Paths

- **Package directory**: `提交/7.0-value-risk-v4/`
- **Payload**: `提交/7.0-value-risk-v4/bot.py` — byte-for-byte copy of source
- **Zip bundle**: `提交/7.0-value-risk-v4/bot.zip` — single root-level `bot.py`

## Payload Rule

Single root-level `bot.py` in zip archive. No `data/` directory, no `__pycache__/`, no auxiliary files. The zip contains exactly one entry: `bot.py`.

## SHA-256 Verification

```
Source: 0f4dcae766a743cb7134989e5da6a501bc45b95741a491a56b09aa3f4dc89295  docs/official-fullhouse-engine/bots/mybot_7_0_value_risk_v4/bot.py
Copy:   0f4dcae766a743cb7134989e5da6a501bc45b95741a491a56b09aa3f4dc89295  提交/7.0-value-risk-v4/bot.py
Zip:    25838a14adf6f23f4ef4db32c068bc519c4d6ca54faf0ea85776e2b6533625f7  提交/7.0-value-risk-v4/bot.zip
```

Source and copy are byte-for-byte identical (SHA-256 matches).

## Zip Entries

```
  Length      Name
---------     ----
   24922      bot.py
---------     -------
   24922      1 file
```

- Uncompressed: 24,922 bytes
- Compressed: 6,434 bytes
- Deflation: 74.2%

## Validator Outcome

```
PYTHONUTF8=1 .venv310/Scripts/python.exe sandbox/validator.py \
  "../../提交/7.0-value-risk-v4/_validate_tmp/bot.py" --json
```

```json
{
  "passed": true,
  "errors": [],
  "warnings": [],
  "tests": [
    {"test": "preflop_call_or_fold", "passed": true, "action": {"action": "all_in"}},
    {"test": "postflop_can_check", "passed": true, "action": {"action": "check"}},
    {"test": "river_facing_large_bet", "passed": true, "action": {"action": "fold"}},
    {"test": "short_stack_all_in_decision", "passed": true, "action": {"action": "all_in"}}
  ]
}
```

**Result: PASS** — all 4 tests passed, 0 errors, 0 warnings. Validated against extracted payload from `bot.zip`.

## Qualifier Matrix Evidence

From `docs/research-runs/2026-05-31-qualifier-format-confirmation-matrix.md` (30 tables, 3 fields, 10 seeds each, 400 hands, 6-player):

| Field | Bot 7.0 v4 Rank | Mean Delta | Positive Rate |
|-------|-----------------|-----------|---------------|
| A — Pav ladder | #1 | +3,037 | 50% |
| B — Mixed finalists | #1 | +4,899 | 40% |
| C — Weak proxy | #4 | −512 | 50% |
| **Cross-field** | **#1** | **+2,475** | **47%** |

Bot 7.0 v4 is the recommended primary submission. v3 is the backup.

## Limitations

- Small sample (30 tables, 400 hands each). Bust rate (30%) is the primary risk.
- Qualifier field composition at submission time is unknown.
- Bot 7.0 v4 performance degrades in weaker fields (Field C #4) where consistent bots outperform.
- The zip contains only `bot.py` — if the submission platform expects a different payload format, the web upload may need adaptation.

## Manual Website Upload Note

The bot must be manually uploaded to the Fullhouse submission website. Directions:
1. Navigate to the submission portal.
2. Upload `提交/7.0-value-risk-v4/bot.zip`.
3. Verify the platform unpacked it as a single root-level `bot.py`.
4. Confirm the bot name is correct (`MYBOT_7_0_VALUE_RISK_V4` per BOT_NAME in source).

## External Pav Bots

External Pav bots (`external_pav_skantbot7_7` through `external_pav_skantbot7_9`) are benchmark-only and excluded from the submission package. They are not self-authored and not eligible.

## Reproducibility Notes

- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10)
- **Validator**: `PYTHONUTF8=1` required for GBK terminal compatibility
- **Working directory**: Repo root
- **Zip**: Created with `zip -j bot.zip bot.py` from within the package directory to ensure root-level only
- **Source**: 763 lines, 24,922 bytes, imports only `eval7`
