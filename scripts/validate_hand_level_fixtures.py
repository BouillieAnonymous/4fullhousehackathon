"""Validate hand-level regression fixtures."""
import json, sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
FIXTURES_PATH = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_3_0" / "regression" / "hand_level_fixtures" / "fixtures.json"

REQUIRED_FIELDS = ["fixture_id", "source_phase", "line", "pool", "hand_delta", "pot", "showdown",
                   "street_ended", "hero_actions", "tags", "responsibility", "expected_guard_behavior",
                   "must_not_regress", "data_quality", "negative"]


def main():
    if not FIXTURES_PATH.exists():
        print(f"ERROR: {FIXTURES_PATH} not found. Run build_hand_level_fixtures.py first.")
        return 1

    fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    print(f"Validating {len(fixtures)} fixtures...")
    errors = []

    # 1. Valid JSON — already parsed

    # 2. Unique IDs
    ids = [f["fixture_id"] for f in fixtures]
    dupes = [i for i, count in Counter(ids).items() if count > 1]
    if dupes:
        errors.append(f"Duplicate fixture IDs: {dupes}")

    # 3. Required fields
    for f in fixtures:
        missing = [rf for rf in REQUIRED_FIELDS if rf not in f]
        if missing:
            errors.append(f"{f.get('fixture_id','?')}: missing fields {missing}")

    # 4. Tags not empty
    for f in fixtures:
        if not f.get("tags"):
            errors.append(f"{f['fixture_id']}: empty tags")

    # 5. Responsibility not empty
    for f in fixtures:
        if not f.get("responsibility"):
            errors.append(f"{f['fixture_id']}: empty responsibility")

    # 6. data_quality
    for f in fixtures:
        dq = f.get("data_quality", {})
        if "state_level_replayable" not in dq:
            errors.append(f"{f['fixture_id']}: missing data_quality.state_level_replayable")

    # 7. Negative fixtures have negative delta
    for f in fixtures:
        if f.get("negative") and f["hand_delta"] >= 0:
            errors.append(f"{f['fixture_id']}: negative fixture has non-negative delta {f['hand_delta']}")

    # 8. Positive controls have positive delta
    for f in fixtures:
        if not f.get("negative") and f["hand_delta"] <= 0:
            errors.append(f"{f['fixture_id']}: positive fixture has non-positive delta {f['hand_delta']}")

    # 9. No false state_level_replayable claims
    for f in fixtures:
        dq = f.get("data_quality", {})
        if dq.get("state_level_replayable") and not dq.get("has_cards"):
            errors.append(f"{f['fixture_id']}: claims state_level_replayable but has_cards=False")

    # 10. Lines A/B/C all covered
    negs = [f for f in fixtures if f.get("negative")]
    lines_covered = set(f["line"] for f in negs)
    for ln in ["A", "B", "C"]:
        if ln not in lines_covered:
            errors.append(f"Line {ln} not covered by any negative fixture")

    # 10.5 data_quality consistency
    for f in fixtures:
        dq = f.get("data_quality", {})
        has_act = bool(f.get("hero_actions") or f.get("action_chain"))
        if dq.get("has_action_chain") and not has_act:
            errors.append(f"{f['fixture_id']}: has_action_chain=true but hero_actions/action_chain empty")
        if dq.get("has_cards") and not (f.get("hero_cards") or f.get("your_cards")):
            errors.append(f"{f['fixture_id']}: has_cards=true but no hero_cards/your_cards")
        if dq.get("has_board") and not (f.get("board_cards") or f.get("community_cards")):
            errors.append(f"{f['fixture_id']}: has_board=true but no board_cards/community_cards")
        if dq.get("state_level_replayable"):
            if not (dq.get("has_cards") and dq.get("has_board") and has_act):
                errors.append(f"{f['fixture_id']}: state_level_replayable=true but missing cards/board/actions")

    # 11. README exists
    readme = FIXTURES_PATH.parent / "README.md"
    if not readme.exists():
        errors.append("README.md missing")
    else:
        content = readme.read_text(encoding="utf-8")
        if "ledger-level" not in content.lower():
            errors.append("README.md does not mention ledger-level limitation")

    if errors:
        print(f"\n{len(errors)} ERRORS:")
        for e in errors:
            print(f"  - {e}")
        return 1

    # Summary
    negs = [f for f in fixtures if f.get("negative")]
    pos = [f for f in fixtures if not f.get("negative")]
    patterns = Counter()
    for f in negs:
        for t in f["tags"]:
            patterns[t] += 1

    print(f"\nPASS: {len(negs)} negative + {len(pos)} positive = {len(fixtures)} total")
    print(f"Lines: {sorted(set(f['line'] for f in negs))}")
    print(f"Pools: {sorted(set(f['pool'] for f in negs))}")
    print(f"Patterns: {dict(patterns.most_common(5))}")
    print(f"Ledger-level: YES (no state-level replay)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
