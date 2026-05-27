"""Test suit-aware behavior at combo level with card removal.

Verifies:
1. Combo weight semantics: each combo inherits class freq (matches equity)
2. Card removal: hero AA → opponent AA drops from 6 to 1 combo
3. Flush detection: eval7-based actual hand evaluation
4. Flush detection: 3+2 hearts = flush, 3+1 = draw, mismatched = no flush
5. Turn/river filtering: new board cards remove combos
6. River: no draws, only made hand classification
"""

import os
import sys
# Support running from repo root or from the bot directory
_bot_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _bot_dir not in sys.path:
    sys.path.insert(0, _bot_dir)

from models.range_current_hand import (
    _expand_to_combos,
    _class_to_combo_strings,
    _combo_board_category,
    _combo_to_class,
    _filter_combos,
    _combo_straight_draw,
)


def test_combo_weight_matches_equity_semantics():
    """AA:AKo = 1:1 in class range → 6:12 = 1:2 in combo probability.

    Each combo inherits the class weight directly (not divided).
    AA(6 combos) × 1.0 + AKo(12 combos) × 1.0 → total 18.
    After normalization: AA = 6/18 = 1/3, AKo = 12/18 = 2/3 = 1:2.
    """
    class_range = {"AA": 1.0, "AKo": 1.0}
    expanded = _expand_to_combos(class_range, set())

    aa_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "AA")
    ako_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "AKo")

    total = aa_weight + ako_weight
    aa_frac = aa_weight / total
    ako_frac = ako_weight / total

    assert abs(aa_frac - 1.0 / 3.0) < 0.01, f"AA should be 1/3, got {aa_frac:.4f}"
    assert abs(ako_frac - 2.0 / 3.0) < 0.01, f"AKo should be 2/3, got {ako_frac:.4f}"

    print("  PASS: combo weight matches equity semantics (AA:AKo = 1:2)")


def test_card_removal_reduces_aa():
    """Hero holds AsAh → opponent AA drops to 1 combo → ~1/5 probability."""
    unavailable = {"As", "Ah"}
    class_range = {"AA": 1.0, "AKo": 1.0}
    expanded = _expand_to_combos(class_range, unavailable)

    aa_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "AA")
    ako_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "AKo")

    total = aa_weight + ako_weight
    # AA: 1 combo = 1.0, AKo: ~4 combos = ~4.0 (12-8 blocked by As or Ah)
    # Ratio ≈ 1:4, so AA ≈ 0.2
    aa_frac = aa_weight / total

    assert aa_frac < 0.25, f"AA should be significantly reduced, got {aa_frac:.4f}"
    assert aa_frac > 0.10, f"AA should still exist, got {aa_frac:.4f}"
    assert ako_weight > aa_weight, f"AKo should dominate after AA card removal"

    print(f"  PASS: card removal reduces AA (frac={aa_frac:.3f})")


def test_card_removal_blocks_as_ks():
    """AsKsQs board removes AsKs combo from AKs."""
    unavailable = {"As", "Ks", "Qs"}
    combos = _class_to_combo_strings("AKs", unavailable)
    assert len(combos) == 3, f"Expected 3 combos, got {len(combos)}"
    assert "AsKs" not in combos
    assert "AhKh" in combos

    print("  PASS: card removal blocks AsKs")


def test_flush_3board_2hole():
    """3 hearts on board + 2 hearts in hand = made flush (eval7)."""
    board_3h = ["Qh", "Jh", "4h"]
    cat = _combo_board_category("7h2h", board_3h)
    assert cat == "flush", f"7h2h on 3h board should be flush, got {cat}"

    print("  PASS: 3-heart board + 2 hearts = flush")


def test_flush_4board_1hole():
    """4 hearts on board + 1 heart hole card = made flush."""
    board_4h = ["Kh", "Qh", "Jh", "4h"]  # P2 fix: no duplicate Ah
    cat = _combo_board_category("AhKd", board_4h)
    assert cat == "flush", f"AhKd on 4h board should be flush, got {cat}"

    print("  PASS: 4-heart board + 1 heart = flush")


def test_flush_draw_3board_1hole():
    """3 hearts on board + 1 heart in hand = flush draw, NOT flush."""
    board_3h = ["Qh", "Jh", "4h"]
    cat = _combo_board_category("AhKd", board_3h)
    assert cat != "flush", f"AhKd on 3h board should NOT be flush, got {cat}"
    assert cat in ("nut_flush_draw", "strong_draws"), f"Should be draw, got {cat}"

    print("  PASS: 3-heart board + 1 heart = flush draw")


def test_no_flush_on_mismatched_board():
    """AhKh on 3-spade board → no flush."""
    board_3s = ["As", "Ks", "Qs"]
    cat = _combo_board_category("AhKh", board_3s)
    assert cat != "flush", f"AhKh on 3s board should NOT be flush, got {cat}"
    assert cat != "nut_flush_draw", f"Mismatched suits should not be flush draw, got {cat}"

    print("  PASS: mismatched suit → no flush")


def test_made_straight_detected():
    """9s8d on 7c6h5d board = made straight."""
    board = ["7c", "6h", "5d", "Kc", "2s"]
    cat = _combo_board_category("9s8d", board)
    # Straight (rank 4) → should be "premium"
    assert cat in ("premium", "made_hands"), f"9s8d on 765 board should be straight, got {cat}"

    print(f"  PASS: 9s8d on 765 = {cat} (made straight)")


def test_river_no_draws():
    """AhKd on river with flush draw → NOT nut_flush_draw (no draws on river)."""
    river_board = ["Qh", "Jh", "4h", "2c", "9d"]
    cat = _combo_board_category("AhKd", river_board)
    # On river, AhKd is just A-high (no pair, no flush) → "air"
    assert cat not in ("nut_flush_draw", "strong_draws"), (
        f"River should not have draws, got {cat}"
    )

    print(f"  PASS: river correctly classifies AhKd as {cat}")


def test_filter_combos_removes_on_new_board():
    """Turn card should remove combos containing that card."""
    flop_range = {"AsKs": 0.3, "AhKh": 0.4, "AdKd": 0.3}
    unavailable = {"As", "Ad"}
    filtered = _filter_combos(flop_range, unavailable)

    assert "AsKs" not in filtered
    assert "AdKd" not in filtered
    assert "AhKh" in filtered

    print("  PASS: turn filtering removes impossible combos")


def test_pair_is_one_pair_not_draw():
    """AsKd on A72 rainbow should be 'one_pair' (granular category), not a draw."""
    board = ["Ac", "7d", "2s", "4c", "Jh"]
    cat = _combo_board_category("AsKd", board)
    assert cat == "one_pair", f"AsKd on A72 river should be one_pair, got {cat}"

    board_flop = ["Ac", "7d", "2s"]
    cat_flop = _combo_board_category("AsKd", board_flop)
    assert cat_flop == "one_pair", f"AsKd on A72 flop should be one_pair, got {cat_flop}"

    print("  PASS: top pair is one_pair, not a draw")


def test_trips_vs_pair_on_paired_board():
    """On AcAd2s: AsKd (trips, hole contributes) vs 7h6h (board-only pair → air)."""
    board = ["Ac", "Ad", "2s"]
    cat_trips = _combo_board_category("AsKd", board)
    cat_air = _combo_board_category("7h6h", board)

    # AsKd makes trips (hole card Ace contributes)
    assert cat_trips == "strong_made", f"AsKd on paired board should be strong_made, got {cat_trips}"
    # 7h6h: pair is from board only, hole cards contribute nothing → air
    assert cat_air == "air", f"7h6h on AA2 should be air (board-only pair), got {cat_air}"
    assert cat_trips != cat_air, f"Trips and board-only air should differ"

    print(f"  PASS: trips={cat_trips}, board-only air={cat_air} on paired board")


def test_pair_plus_flush_draw():
    """Ah7h on 7c Qh 2h: pair + nut flush draw → nut_flush_draw (not just one_pair)."""
    board = ["7c", "Qh", "2h"]
    cat = _combo_board_category("Ah7h", board)
    # pair of 7s + nut flush draw → should preserve draw info
    assert cat in ("nut_flush_draw", "strong_draws"), (
        f"Ah7h on 7cQh2h should have flush draw, got {cat}"
    )

    print(f"  PASS: pair + flush draw = {cat}")


def test_straight_draw_oesd():
    """8s7d on 6c5hKd: open-ended straight draw → detected."""
    board = ["6c", "5h", "Kd"]
    result = _combo_straight_draw("8s7d", board)
    assert result is True, f"8s7d on 65K should be OESD"

    # Same board, no draw
    result_no = _combo_straight_draw("8s2d", board)
    assert result_no is False, f"8s2d on 65K should NOT be a straight draw"

    print("  PASS: OESD detected, non-draw not detected")


def test_wheel_draw():
    """A2 on 345 board → wheel draw detected."""
    board = ["3s", "4h", "5d"]
    result = _combo_straight_draw("As2h", board)
    assert result is True, f"A2 on 345 should be wheel draw"

    # P1 fix: A2 on 34K → gutshot wheel draw (A234)
    board_gut = ["3s", "4h", "Kd"]
    result_gut = _combo_straight_draw("As2h", board_gut)
    assert result_gut is True, f"A2 on 34K should be gutshot wheel draw"

    print("  PASS: wheel draw A2 detected")


def test_straight_draw_no_false_positive():
    """Paired cards should not fake a straight draw."""
    # 8s8d on 6c5hKd: pocket pair, no straight draw
    board = ["6c", "5h", "Kd"]
    result = _combo_straight_draw("8s8d", board)
    assert result is False, f"8s8d on 65K should NOT be a straight draw (duplicate rank)"

    # 8s7d on 6c6hKd: paired board, no straight draw
    board_paired = ["6c", "6h", "Kd"]
    result2 = _combo_straight_draw("8s7d", board_paired)
    assert result2 is False, f"8s7d on paired 66K should NOT be a straight draw"

    print("  PASS: no false positives from duplicate ranks")


def test_board_only_pair_is_air():
    """7h6h on AcAd2s: pair comes entirely from board → air, not one_pair."""
    board = ["Ac", "Ad", "2s"]
    cat = _combo_board_category("7h6h", board)
    assert cat == "air", f"7h6h on AA2 should be air (board-only pair), got {cat}"

    board_river = ["Ac", "Ad", "2s", "4c", "Jh"]
    cat_river = _combo_board_category("7h6h", board_river)
    assert cat_river == "air", f"7h6h on AA2 river should be air, got {cat_river}"

    print("  PASS: board-only pair is air")


def test_board_only_two_pair_is_air():
    """7h6h on AcAd2s2h: two pair from board only → air."""
    board = ["Ac", "Ad", "2s", "2h", "Jh"]
    cat = _combo_board_category("7h6h", board)
    assert cat == "air", f"7h6h on AA22J should be air, got {cat}"

    print("  PASS: board-only two pair is air")


def test_board_only_trips_is_air():
    """7h6h on AcAdAh2sJh: trips from board only → air."""
    board = ["Ac", "Ad", "Ah", "2s", "Jh"]
    cat = _combo_board_category("7h6h", board)
    assert cat == "air", f"7h6h on AAA should be air (board-only trips), got {cat}"

    # Flop board trips: 7h6h on AcAdAh → also air
    board_flop = ["Ac", "Ad", "Ah"]
    cat_flop = _combo_board_category("7h6h", board_flop)
    assert cat_flop == "air", f"7h6h on AAA flop should be air, got {cat_flop}"

    print("  PASS: board-only trips is air (river + flop)")


def test_nut_flush_draw_not_downgraded():
    """AhKd on QhJh4h → nut_flush_draw (NOT weak_draws)."""
    board = ["Qh", "Jh", "4h"]
    cat = _combo_board_category("AhKd", board)
    assert cat == "nut_flush_draw", f"AhKd on QhJh4h should be nut_flush_draw, got {cat}"

    print("  PASS: nut flush draw preserved")


def test_kicker_improvement_on_river():
    """KsKd on AcAd2s2hJh: KK improves two pair → NOT air."""
    board = ["Ac", "Ad", "2s", "2h", "Jh"]
    cat = _combo_board_category("KsKd", board)
    # KsKd gives AAKKJ vs board-only AA22J → genuine improvement
    assert cat != "air", f"KsKd on AA22J should improve two pair, got {cat}"
    assert cat in ("strong_made", "premium", "made_hands"), f"KK should be strong, got {cat}"

    print(f"  PASS: KK on AA22J improves to {cat}")


if __name__ == "__main__":
    print("=== Combo-Level Tests (eval7-based) ===")
    test_combo_weight_matches_equity_semantics()
    test_card_removal_reduces_aa()
    test_card_removal_blocks_as_ks()
    test_flush_3board_2hole()
    test_flush_4board_1hole()
    test_flush_draw_3board_1hole()
    test_no_flush_on_mismatched_board()
    test_made_straight_detected()
    test_river_no_draws()
    test_pair_is_one_pair_not_draw()
    test_trips_vs_pair_on_paired_board()
    test_pair_plus_flush_draw()
    test_straight_draw_oesd()
    test_wheel_draw()
    test_straight_draw_no_false_positive()
    test_board_only_pair_is_air()
    test_board_only_two_pair_is_air()
    test_board_only_trips_is_air()
    test_nut_flush_draw_not_downgraded()
    test_kicker_improvement_on_river()
    test_filter_combos_removes_on_new_board()
    print()
    print("All combo-level tests passed.")
