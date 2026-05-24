# Phase 4.5 Patch Report — data_quality Consistency Fix

## Issue

20 Phase 4.3 C-line fixtures had `hero_actions = []` and `action_chain = ""` but `data_quality.has_action_chain = true`.

## Root Cause

Phase 4.3 script stored action data in `story.hero_actions` (nested dict), not in the top-level `hero_actions` field. The Phase 4.5 fixture builder read from the wrong location.

## Fix

- Recovered all 20 action chains from Phase 4.3 `worst_hands.json` → `story.hero_actions`
- Parsed `"street:action(amount)"` format back into structured `hero_actions` list
- Set `has_action_chain = true` where actions recovered, `false` where irrecoverable

## Results

| Metric | Before | After |
|---|---|---|
| Fixtures with action_chain | 40 | **60** |
| Fixtures missing action_chain | 20 | **0** |
| has_action_chain=true but empty | 20 | **0** |
| hand_delta changed | — | **NO** |
| Bot logic changed | — | **NO** |

## Validator Changes

Added data_quality consistency checks:
- `has_action_chain=true` → hero_actions or action_chain must be non-empty
- `has_cards=true` → hero_cards or your_cards must exist
- `has_board=true` → board_cards or community_cards must exist  
- `state_level_replayable=true` → must have cards + board + actions

## Validation

```
python scripts/validate_hand_level_fixtures.py
PASS: 40 negative + 20 positive = 60 total
```

All 60 fixtures valid. No hand_delta modified. No bot logic modified.

## Next

Phase 4.6 Pot-Escalation Guard Design
