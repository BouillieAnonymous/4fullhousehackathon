"""Test suit-aware behavior at combo level with card removal.

Verifies:
1. Card removal weight: blocked combos reduce total class weight
2. Combo expansion: AsKsQs board removes AsKs
3. Flush detection: 4-heart board + 1 heart hole card = flush
4. Flush detection: 3-heart board + 2 hearts = flush, 1 heart = draw
5. Turn/river filtering: new board cards remove combos
6. Combo-to-class conversion
"""

import sys
sys.path.insert(0, '.')

from models.range_current_hand import (
    _expand_to_combos,
    _class_to_combo_strings,
    _combo_board_category,
    _combo_to_class,
    _filter_combos,
    _class_total_combos,
)


def test_card_removal_reduces_total_weight():
    """Hero has AA → opponent's AA range should drop from 1.0 to 1/6."""
    unavailable = {"As", "Ah"}  # Hero holds AsAh
    class_range = {"AA": 1.0, "KK": 1.0}
    expanded = _expand_to_combos(class_range, unavailable)

    # AA: 6 total, but only 1 combo remains (AdAc). Each gets 1/6 weight.
    # AdAc: 1 combo × 1/6 = 0.1667
    aa_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "AA")
    assert abs(aa_weight - 1.0 / 6.0) < 0.01, (
        f"AA total weight should be 1/6 after card removal, got {aa_weight:.4f}"
    )

    # KK: 6 combos, none blocked → full 1.0
    kk_weight = sum(w for c, w in expanded.items() if _combo_to_class(c) == "KK")
    assert abs(kk_weight - 1.0) < 0.01, (
        f"KK total weight should be 1.0 (no card removal), got {kk_weight:.4f}"
    )

    print("  PASS: card removal reduces total class weight")


def test_card_removal_blocks_as_ks():
    """AsKsQs board removes AsKs combo from AKs."""
    unavailable = {"As", "Ks", "Qs"}
    combos = _class_to_combo_strings("AKs", unavailable)
    assert len(combos) == 3, f"Expected 3 combos, got {len(combos)}: {combos}"
    assert "AsKs" not in combos
    assert "AhKh" in combos

    print("  PASS: card removal blocks specific combos")


def test_class_total_combos():
    """Fixed combo counts per hand class."""
    assert _class_total_combos("AA") == 6
    assert _class_total_combos("22") == 6
    assert _class_total_combos("AKs") == 4
    assert _class_total_combos("72s") == 4
    assert _class_total_combos("AKo") == 12
    assert _class_total_combos("72o") == 12

    print("  PASS: class combo counts")


def test_flush_detection_4board_1hole():
    """4 hearts on board + 1 heart hole card = made flush."""
    board_4h = ["Ah", "Kh", "Qh", "Jh"]
    # AhKd: 1 heart hole card on 4-heart board → made flush
    cat = _combo_board_category("AhKd", board_4h)
    assert cat == "flush", f"AhKd on 4h board should be flush, got {cat}"

    print("  PASS: 4-heart board + 1 heart hole card = flush")


def test_flush_detection_3board_2hole():
    """3 hearts on board + 2 hearts in hand = made flush."""
    board_3h = ["Qh", "Jh", "4h"]
    # 7h2h: both hearts, 3 board hearts → made flush
    cat = _combo_board_category("7h2h", board_3h)
    assert cat == "flush", f"7h2h on 3h board should be flush, got {cat}"

    print("  PASS: 3-heart board + 2 hearts = flush")


def test_flush_detection_3board_1hole():
    """3 hearts on board + 1 heart in hand = flush draw, NOT flush."""
    board_3h = ["Qh", "Jh", "4h"]
    # AhKd: 1 heart on 3-heart board → flush draw
    cat = _combo_board_category("AhKd", board_3h)
    assert cat != "flush", f"AhKd on 3h board should NOT be flush, got {cat}"
    assert cat in ("nut_flush_draw", "strong_draws"), (
        f"AhKd on 3h board should be flush draw, got {cat}"
    )

    print("  PASS: 3-heart board + 1 heart = flush draw")


def test_no_flush_on_mismatched_board():
    """AhKh on 3-spade board → no flush."""
    board_3s = ["As", "Ks", "Qs"]
    cat = _combo_board_category("AhKh", board_3s)
    assert cat != "flush", f"AhKh on 3s board should NOT be flush, got {cat}"
    assert cat != "nut_flush_draw", (
        f"AhKh on 3s board should NOT be nut_flush_draw (hearts != spades), got {cat}"
    )

    print("  PASS: mismatched suit → no flush")


def test_filter_combos_removes_on_new_board():
    """Turn card should remove combos containing that card."""
    # Flop range has AsKs
    flop_range = {"AsKs": 0.3, "AhKh": 0.4, "AdKd": 0.3}
    # Turn brings As → AsKs is now impossible
    unavailable = {"As", "Ad"}
    filtered = _filter_combos(flop_range, unavailable)

    assert "AsKs" not in filtered, f"AsKs should be removed (As is on board)"
    assert "AdKd" not in filtered, f"AdKd should be removed (Ad is on board)"
    assert "AhKh" in filtered, f"AhKh should remain"

    print("  PASS: turn/river filtering removes impossible combos")


def test_combo_to_class():
    assert _combo_to_class("AsKs") == "AKs"
    assert _combo_to_class("KsAs") == "AKs"
    assert _combo_to_class("AsKh") == "AKo"
    assert _combo_to_class("KsKh") == "KK"
    assert _combo_to_class("7s2h") == "72o"
    assert _combo_to_class("7s2s") == "72s"

    print("  PASS: combo-to-class conversion")


if __name__ == "__main__":
    print("=== Suit-Aware Combo-Level Tests ===")
    test_card_removal_reduces_total_weight()
    test_card_removal_blocks_as_ks()
    test_class_total_combos()
    test_flush_detection_4board_1hole()
    test_flush_detection_3board_2hole()
    test_flush_detection_3board_1hole()
    test_no_flush_on_mismatched_board()
    test_filter_combos_removes_on_new_board()
    test_combo_to_class()
    print()
    print("All combo-level tests passed.")
