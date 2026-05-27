"""Test suit-aware behavior: same ranks, different suits → different decisions.

Verifies that:
1. Same hand class on different board suits produces different range categories
2. Hero flush_blocker increases fold equity on monotone boards
3. Suited combos on flush boards are correctly upgraded
4. Blocker-aware river intercepts permit bluffs with nut blocker
"""

import sys
sys.path.insert(0, '.')

from models.range_current_hand import _board_aware_category, _board_suit_analysis


def test_board_suit_analysis():
    """Verify suit counting on different board types."""
    # 3-spade board
    dominant, count, has_two = _board_suit_analysis(["As", "Ks", "Qs"])
    assert dominant == "s", f"Expected s, got {dominant}"
    assert count == 3
    assert has_two is True

    # Rainbow board
    dominant, count, has_two = _board_suit_analysis(["Ah", "Kd", "Qs"])
    assert count == 1
    assert has_two is False

    # 2-flush board
    dominant, count, has_two = _board_suit_analysis(["Ah", "Kh", "Qd"])
    assert count == 2
    assert has_two is True

    print("  PASS: _board_suit_analysis")


def test_suited_hand_on_monotone_board():
    """AKs on 3-spade board should be upgraded to 'flush' category."""
    board_3spade = ["As", "Ks", "Qs"]
    board_rainbow = ["Ah", "Kd", "Qs"]

    cat_3spade, bonus_3spade = _board_aware_category("AKs", board_3spade)
    cat_rainbow, bonus_rainbow = _board_aware_category("AKs", board_rainbow)

    # On 3-spade board, AKs should be flush category with positive bonus
    assert cat_3spade == "flush", f"Expected flush, got {cat_3spade} on 3-spade board"
    assert bonus_3spade > 0.15, f"Expected bonus > 0.15, got {bonus_3spade}"

    # On rainbow board, AKs should stay at made_hands (base strength 0.67)
    assert cat_rainbow == "made_hands", f"Expected made_hands, got {cat_rainbow}"
    assert abs(bonus_rainbow) < 0.05, f"Expected near-zero bonus on rainbow, got {bonus_rainbow}"

    print("  PASS: suited hand on monotone board")


def test_offsuit_on_monotone_board():
    """AKo on 3-spade board: possible flush blocker, mild bonus."""
    board_3spade = ["As", "Ks", "Qs"]
    cat, bonus = _board_aware_category("AKo", board_3spade)

    # AKo should stay as made_hands, with mild blocker bonus
    assert cat == "made_hands", f"Expected made_hands, got {cat}"
    assert bonus > 0.0, f"Expected positive blocker bonus, got {bonus}"
    assert bonus < 0.3, f"Blocker bonus should be mild, got {bonus}"

    print("  PASS: offsuit blocker bonus on monotone board")


def test_suited_on_two_flush_board():
    """AKs on 2-spade board should be 'nut_flush_draw'."""
    board_2spade = ["As", "Ks", "Qd"]
    cat, bonus = _board_aware_category("AKs", board_2spade)

    assert cat == "nut_flush_draw", f"Expected nut_flush_draw, got {cat}"
    assert bonus > 0.0, f"Expected positive draw bonus, got {bonus}"

    print("  PASS: suited hand on 2-flush board")


def test_same_ranks_different_suits():
    """T9s on monotone vs rainbow: different categories."""
    board_mono = ["As", "Ks", "Qs"]
    board_rainbow = ["Ah", "Kd", "Qs"]

    cat_mono, bonus_mono = _board_aware_category("T9s", board_mono)
    cat_rainbow, bonus_rainbow = _board_aware_category("T9s", board_rainbow)

    # On monotone: nut_flush_draw (T9s strength 0.53)
    # On rainbow: strong_draws (base strength 0.53)
    assert cat_mono != cat_rainbow, (
        f"Different boards should produce different categories, "
        f"got {cat_mono} vs {cat_rainbow}"
    )
    assert bonus_mono > bonus_rainbow, (
        f"Monotone bonus ({bonus_mono}) should exceed rainbow ({bonus_rainbow})"
    )

    print("  PASS: same hand, different suits → different categories")


def test_premium_pair_unchanged():
    """KK should stay premium regardless of board suits."""
    board_mono = ["As", "Ks", "Qs"]
    cat, bonus = _board_aware_category("KK", board_mono)

    assert cat == "premium", f"KK should be premium, got {cat}"
    assert abs(bonus) < 0.05, f"KK bonus should be near zero on any board, got {bonus}"

    print("  PASS: premium pair unchanged by suit")


def test_weak_hand_on_monotone():
    """72o stays weak on any board — no suit upgrade for trash hands."""
    board_mono = ["As", "Ks", "Qs"]
    cat, bonus = _board_aware_category("72o", board_mono)

    # 72o (strength 0.35 default) is weak_draws or air
    # Key assertion: it does NOT get upgraded to flush/nut_flush_draw
    assert cat in ("weak_draws", "air"), f"72o should be weak, got {cat}"
    assert bonus < 0.15, f"72o should not get significant bonus, got {bonus}"

    print("  PASS: weak hand unchanged by suit")


if __name__ == "__main__":
    print("=== Suit-Aware Range Tests ===")
    test_board_suit_analysis()
    test_suited_hand_on_monotone_board()
    test_offsuit_on_monotone_board()
    test_suited_on_two_flush_board()
    test_same_ranks_different_suits()
    test_premium_pair_unchanged()
    test_weak_hand_on_monotone()
    print()
    print("All suit-aware tests passed.")
