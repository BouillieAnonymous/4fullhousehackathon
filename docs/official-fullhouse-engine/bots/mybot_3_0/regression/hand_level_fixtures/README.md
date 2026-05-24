# Hand-Level Regression Fixtures (Ledger-Level)

These fixtures are extracted from Phase 4.3 and 4.4 hand-level forensics.
They capture the worst hands from A/B/C baseline and hybrid candidates.

**IMPORTANT: These are ledger-level fixtures.** They contain action chains and deltas
but do NOT contain board cards, hero cards, or full game state. They cannot be used
for deterministic state-level replay.

## Files
- `fixtures.json` — all fixtures (negative + positive)
- `negative_fixtures.json` — negative fixtures only (hand_delta < 0)
- `positive_controls.json` — positive controls (hand_delta > 0, must allow)
- `manifest.json` — coverage summary
- `fixture_report.md` — full report

## Usage
Future pot-escalation guard design should:
1. Pass all negative fixtures (i.e., same action patterns should NOT recur)
2. Pass all positive controls (i.e., profitable raises should NOT be blocked)
3. Be validated at ledger-level (same seeds/pools, compare hand deltas)
