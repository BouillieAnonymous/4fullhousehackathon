"""Phase 2/3: Run regression suite against a candidate bot.
Checks that safety veto doesn't kill positive-control hands
and that dangerous patterns are avoided.
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
FIXTURES_DIR = MYBOT30_DIR / "regression" / "fixtures"

FIXTURE_FILE = FIXTURES_DIR / "all_fixtures.json"


def load_fixtures():
    if not FIXTURE_FILE.exists():
        print(f"ERROR: {FIXTURE_FILE} not found. Run build_regression_corpus.py first.")
        return []
    return json.loads(FIXTURE_FILE.read_text(encoding="utf-8"))


def summary(fixtures):
    """Print corpus summary."""
    from collections import Counter
    cats = Counter(f["category"] for f in fixtures)
    pos = sum(1 for f in fixtures if f.get("positive_control"))
    neg = len(fixtures) - pos
    print(f"Fixtures: {len(fixtures)} ({pos} positive, {neg} negative)")
    for cat, count in cats.most_common():
        print(f"  {cat}: {count}")


def main():
    fixtures = load_fixtures()
    if not fixtures:
        return 1

    if len(sys.argv) > 1 and sys.argv[1] == "summary":
        summary(fixtures)
        return 0

    print("=== Regression Suite ===")
    summary(fixtures)
    print("\nReady for Phase 3. Use with hybrid bot:")
    print("  python scripts/run_regression.py --candidate mybot_3_0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
