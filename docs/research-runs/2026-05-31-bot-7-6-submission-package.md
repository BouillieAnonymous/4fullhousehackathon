# Bot 7.6 Submission Package — 2026-05-31

## Metadata

- **Timestamp / timezone**: 2026-05-31 ~17:07 UTC+1 (BST)
- **Objective**: Package Bot 7.6 v1 (`mybot_7_6_barrel_control_v1`) as the official submission candidate, replacing Bot 7.0 as the upload recommendation. Byte-for-byte verification, zip payload construction, and official local validator confirmation.
- **Branch and HEAD**: `main` @ `6711733` (Confirm Bot 7.6 across mixed fields.)
- **Pre-run git status**: clean

## Environment

- **Engine / runtime**: Python 3.10 via `docs/official-fullhouse-engine/.venv310/Scripts/python.exe`
- **Validator**: `docs/official-fullhouse-engine/sandbox/validator.py` with `PYTHONUTF8=1 --json`
- **Zip tool**: system `zip` (Info-ZIP)
- **SHA-256**: `sha256sum` (GNU coreutils)

## Submission Recommendation

**Primary submission: Bot 7.6 v1 (`mybot_7_6_barrel_control_v1`)**

Bot 7.6 replaces Bot 7.0 as the recommended upload candidate. Bot 7.0 package remains as rollback at `提交/7.0-value-risk-v4/`.

### Strong Field (20 seeds, seeds 7701-7720)
From `docs/research-runs/2026-05-31-bot-7-6-strong-field-confirmation.md`:
- Bot 7.6 mean +1,789.05 (bust 50%) vs Bot 7.0 mean -6,203.20 (bust 80%)
- 30pp bust reduction, +7,992 mean advantage
- Pav 7.8 dominates field (+128,393)

### Mixed/Reference Fields (30 seeds: Field B 7801-7815, Field C 7821-7835)
From `docs/research-runs/2026-05-31-bot-7-6-mixed-reference-confirmation.md`:
- Combined B+C: Bot 7.6 mean +2,479.10 (bust 33%) vs Bot 7.0 mean -813.67 (bust 50%)

### 3-Field Aggregate (N=50 seeds)
- Bot 7.6 mean +2,205 (bust 40%) vs Bot 7.0 mean -2,975 (bust 62%)
- +5,180 mean advantage, 22pp bust reduction across all three fields

## Source Path

- **Source**: `docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py`
- **Bytes**: 25,097
- **SHA-256**: `dc03a6fadb83c2b21bac4018450871b05cdd11bd9013f7f3fe874ef7ef9b5678`
- **Compliance**: Single `bot.py`, imports only `eval7`, single `decide(game_state)` entry point, no file/network/concurrency access

## Package Paths

- **Package directory**: `提交/7.6-barrel-control-v1/`
- **Payload**: `提交/7.6-barrel-control-v1/bot.py` — byte-for-byte copy of source
- **Zip bundle**: `提交/7.6-barrel-control-v1/bot.zip` — single root-level `bot.py`

## Payload Rule

Single root-level `bot.py` in zip archive. No `data/` directory, no `__pycache__/`, no auxiliary files. The zip contains exactly one entry: `bot.py`. Same convention as the validated Bot 7.0 package.

## SHA-256 Verification

```
Source: dc03a6fadb83c2b21bac4018450871b05cdd11bd9013f7f3fe874ef7ef9b5678  docs/official-fullhouse-engine/bots/mybot_7_6_barrel_control_v1/bot.py
Copy:   dc03a6fadb83c2b21bac4018450871b05cdd11bd9013f7f3fe874ef7ef9b5678  提交/7.6-barrel-control-v1/bot.py
Zip:    9ae31fee6e99de497af7c95527eeca52dd3525aba035346b65627ea0508603e3  提交/7.6-barrel-control-v1/bot.zip
```

Source and copy are byte-for-byte identical (SHA-256 matches).

## Zip Entries

```
  Length      Name
---------     ----
   25097      bot.py
---------     -------
   25097      1 file
```

- Uncompressed: 25,097 bytes
- Compressed: ~6,022 bytes
- Deflation: ~76%

## Validator Outcome

```
PYTHONUTF8=1 .venv310/Scripts/python.exe sandbox/validator.py \
  "../../提交/7.6-barrel-control-v1/_validate_tmp/bot.py" --json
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

## Bot 7.0 Rollback Confirmation

```
Bot 7.0 bot.py SHA-256: 0f4dcae766a743cb7134989e5da6a501bc45b95741a491a56b09aa3f4dc89295
Bot 7.0 bot.zip SHA-256: 25838a14adf6f23f4ef4db32c068bc519c4d6ca54faf0ea85776e2b6533625f7
```

Both files remain unchanged. Bot 7.0 package at `提交/7.0-value-risk-v4/` is preserved as rollback.

## External Pav Bots

External Pav bots (`external_pav_skantbot7_7` through `external_pav_skantbot7_9`) are benchmark-only and excluded from the submission package. They are not self-authored and not eligible.

## Manual Website Upload Note

The bot must be manually uploaded to the Fullhouse submission website. Directions:
1. Navigate to the submission portal.
2. Upload `提交/7.6-barrel-control-v1/bot.zip`.
3. Verify the platform unpacked it as a single root-level `bot.py`.
4. Confirm the bot name is correct per `BOT_NAME` in source.

## Reproducibility Notes

- **Platform**: Windows 11 Home China 10.0.26200, bash (Git Bash), GBK terminal encoding
- **Python**: `.venv310/Scripts/python.exe` (Python 3.10)
- **Validator**: `PYTHONUTF8=1` required for GBK terminal compatibility
- **Working directory**: Repo root
- **Zip**: Created with `zip -j bot.zip bot.py` from within the package directory to ensure root-level only
- **Source**: 25,097 bytes, imports only `eval7`
