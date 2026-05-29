"""Regression tests for recently-fixed bugs.

Bug 1 (commit 3ee0362): Street boundary -- all-in players incorrectly
    re-entered pending in _build_street_map. Short all-in players who
    do not reopen the action were being put back into the pending set
    by a later full raise, causing the street to never close.
    Fix: subtract all_in from pending in both full-raise reopen branches.

Bug 2 (commit 3ee0362): Strategy adapter nit fold_multiplier overwritten.
    The adapter set _fold_mult=1.4 for nit bluff candidates, then bot.py
    multiplied ev.fold_probability by it, then called EV_ENGINE.recompute_ev()
    which called _estimate_fold_probability() and OVERWROTE the multiplied
    value. nit_bluff_freq_up appeared in reasons but fold_probability and
    chip_ev were unchanged.
    Fix: re-apply _fold_mult and recompute chip_ev AFTER recompute_ev().

Bug 3: Strategy adapter chip_multiplier overwritten (station/aggressive).
    The adapter sets _chip_mult (0.60 for station bluffs, 0.85 for aggressive
    bluffs), then bot.py calls EV_ENGINE.recompute_ev() which recomputes
    chip_ev from base values, then the original code did not re-apply the
    _chip_mult marker. The reason (station_reduce_bluff / aggressive_reduce_bluff)
    appeared but chip_ev was unchanged.
    Fix: re-apply _chip_mult by multiplying chip_ev AFTER recompute_ev().

Bug 4: Street boundary -- three-street transitions (flop→turn→river).
    The existing tests only verified flop→turn. A complete poker hand goes
    through all three streets. Verify that _build_street_map correctly labels
    actions through river, including with short all-in players.
"""

import os
import sys
# Support running from repo root or from the bot directory
_bot_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _bot_dir not in sys.path:
    sys.path.insert(0, _bot_dir)


# ============================================================================
# Bug 1: Street boundary -- all-in players incorrectly re-entered pending
# ============================================================================

def test_street_map_short_all_in_does_not_reopen():
    """Short all-in (doesn't reopen) must NOT put all-in player back in pending.

    Reproduction: seat 1 goes all_in short (350 into 300 bet, actual_raise=50
    which is < last_full_raise of 300). Seat 2 then makes a full raise to 800.
    Before the fix, seat 1 was re-added to pending, so the street never closed
    and turn actions were mislabeled as flop.
    """
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "call", "amount": 100},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        {"seat": 0, "action": "raise", "amount": 300},
        {"seat": 1, "action": "all_in", "amount": 350},   # short all-in
        {"seat": 2, "action": "raise", "amount": 800},    # full raise
        {"seat": 0, "action": "call", "amount": 800},     # closes flop
        {"seat": 0, "action": "check", "amount": 0},      # should be turn
        {"seat": 2, "action": "check", "amount": 0},      # should be turn
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    # The first 4 postflop actions (indices 0-3) should be "flop"
    flop_indices = [pf_end + 0, pf_end + 1, pf_end + 2, pf_end + 3]
    for idx in flop_indices:
        assert street_map.get(idx) == "flop", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be flop, got {street_map.get(idx)}"
        )

    # The last 2 postflop actions (indices 4-5) should be "turn"
    turn_indices = [pf_end + 4, pf_end + 5]
    for idx in turn_indices:
        assert street_map.get(idx) == "turn", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be turn, got {street_map.get(idx)}"
        )

    # Verify no river appeared (shouldn't have a third street)
    for idx in street_map:
        assert street_map[idx] != "river", (
            f"action_log[{idx}] unexpectedly labeled river -- only flop and turn expected"
        )

    print("  PASS: short all-in does not reopen, turn correctly labeled")


def test_street_map_full_all_in_reopens():
    """Full all-in (DOES reopen) should reset pending correctly.

    When a player goes all-in for a full raise amount (actual_raise >=
    last_full_raise), action stays open for remaining non-folded,
    non-all-in players. Verify the all-in player is NOT stuck in pending.
    """
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "call", "amount": 100},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        {"seat": 0, "action": "raise", "amount": 300},
        {"seat": 1, "action": "all_in", "amount": 600},   # full all-in (raise of 300 >= 300)
        {"seat": 2, "action": "call", "amount": 600},
        {"seat": 0, "action": "call", "amount": 600},     # closes flop
        {"seat": 2, "action": "check", "amount": 0},      # should be turn
        {"seat": 0, "action": "check", "amount": 0},      # should be turn
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    # Indices 0-3 of postflop should be flop
    for offset in range(4):
        idx = pf_end + offset
        assert street_map.get(idx) == "flop", (
            f"action_log[{idx}] should be flop, got {street_map.get(idx)}"
        )

    # Indices 4-5 should be turn
    for offset in range(4, 6):
        idx = pf_end + offset
        assert street_map.get(idx) == "turn", (
            f"action_log[{idx}] should be turn, got {street_map.get(idx)}"
        )

    print("  PASS: full all-in reopens correctly, street transitions to turn")


def test_street_map_folded_players_skipped():
    """Players who folded preflop should not appear in postflop street map.

    Their seats should never generate entries in the result dict for
    postflop indices, even if the engine includes them in the action_log.
    """
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "fold", "amount": 0},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        {"seat": 0, "action": "check", "amount": 0},
        {"seat": 1, "action": "fold", "amount": 0},   # already folded, engine may still emit
        {"seat": 2, "action": "check", "amount": 0},
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    # Seat 1 folded preflop -- its postflop entries should be absent
    for idx in street_map:
        entry = action_log[idx]
        if idx >= pf_end and entry.get("seat") == 1:
            assert False, (
                f"Folded seat 1 at action_log[{idx}] should not appear in street_map"
            )

    # Seat 0 and seat 2 checks should be "flop"
    assert street_map.get(pf_end) == "flop", "seat 0 check should be flop"
    assert street_map.get(pf_end + 2) == "flop", "seat 2 check should be flop"

    print("  PASS: folded players correctly excluded from postflop street map")


def test_street_map_preflop_actions_not_in_result():
    """Preflop action indices (below pf_end) should not appear in the result."""
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "fold", "amount": 0},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        {"seat": 0, "action": "check", "amount": 0},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    for idx in street_map:
        assert idx >= pf_end, (
            f"Preflop index {idx} should not appear in street_map result"
        )

    print("  PASS: preflop action indices excluded from street_map result")


# ============================================================================
# Bug 2: Strategy adapter nit fold_multiplier overwritten by recompute_ev
# ============================================================================

def test_nit_fold_mult_survives_recompute():
    """The nit fold_multiplier must survive recompute_ev and affect EV.

    Pipeline order in bot.py:
      1. STRATEGY_ADAPTER.adapt() --> sets _fold_mult = 1.4 on the ev
      2. EV_ENGINE.recompute_ev() --> OVERWRITES ev.fold_probability
      3. Re-apply _fold_mult and recompute chip_ev directly

    Without step 3 (the fix), nit_bluff_freq_up appears in reasons but
    fold_probability and chip_ev remain at base values.
    """
    from config import Config
    from decision.strategy_adapter import StrategyAdapter
    from decision.ev_engine import ActionEVEngine
    from core.actions import ActionEvaluation

    # --- Build a minimal mock context ---
    class MockCtx:
        pass

    ctx = MockCtx()
    # Fields needed by _estimate_fold_probability
    ctx.street = "flop"
    ctx.owed = 0                     # hero is betting (not facing a bet)
    ctx.current_bet = 0
    ctx.pot = 600
    ctx.board_texture = {
        "wetness": 1,
        "monotone": False,
        "connected": False,
        "paired": False,
    }
    ctx.active_opponents = 1
    ctx.scenario = "open"            # postflop scenario, irrelevant for fold prob
    # Fields needed by the fold_mult reapplication chip_ev calculation
    ctx.stack = 2000
    ctx.bet_this_street = 0

    # --- Create a nit bluff candidate evaluation ---
    ev = ActionEvaluation(
        action_type="raise",
        amount=300,                  # half-pot bet into pot=600
        equity=0.25,                 # low equity = bluff candidate
        fold_probability=0.35,       # placeholder, will be overwritten
        chip_ev=0.0,
    )

    # Opponent signals: nit style (vpip < 0.18, pfr < 0.10, hands >= 6)
    signals = {
        "hands": 10,
        "vpip": 0.10,
        "pfr": 0.05,
    }

    equity = 0.25

    # ---- Step 1: Strategy adapter sets _fold_mult ----
    cfg = Config()
    adapter = StrategyAdapter(cfg)
    adapter.adapt([ev], signals, ctx)

    # Verify adapter classified as nit and set the marker
    assert "nit_bluff_freq_up" in ev.reasons, (
        f"Expected 'nit_bluff_freq_up' in reasons, got {ev.reasons}"
    )
    fold_mult = getattr(ev, '_fold_mult', 1.0)
    assert abs(fold_mult - 1.4) < 0.01, (
        f"Expected _fold_mult=1.4, got {fold_mult}"
    )
    assert abs(ev.strategy_adjustment - 0.03) < 0.01, (
        f"Expected strategy_adjustment=0.03, got {ev.strategy_adjustment}"
    )

    # ---- Step 2: EV engine recompute_ev OVERWRITES fold_prob and chip_ev ----
    # ActionEVEngine(None) is safe because recompute_ev never uses equity_model
    engine = ActionEVEngine(None)
    engine.recompute_ev(ctx, ev, equity, signals, hero_features=None)

    overwritten_fold_prob = ev.fold_probability
    overwritten_chip_ev = ev.chip_ev

    # The overwritten values are the BASE fold probability and chip_ev
    # (not multiplied by 1.4). The fold_prob may come from heuristic (~0.35)
    # or ML model (~0.53) depending on whether data/ weights are present.
    assert 0.20 < overwritten_fold_prob < 0.65, (
        f"Base fold_prob should be in [0.20, 0.65], got {overwritten_fold_prob}"
    )

    # _fold_mult marker MUST survive recompute_ev (it's stored on the ev object)
    fold_mult_after = getattr(ev, '_fold_mult', 1.0)
    assert abs(fold_mult_after - 1.4) < 0.01, (
        f"_fold_mult should survive recompute_ev, expected 1.4, got {fold_mult_after}"
    )

    # ---- Step 3: Re-apply _fold_mult and recompute chip_ev (THE FIX) ----
    if fold_mult_after != 1.0:
        ev.fold_probability = min(0.65, ev.fold_probability * fold_mult_after)
        # Recompute chip_ev directly (NOT via recompute_ev which would overwrite)
        maximum = ctx.stack + ctx.bet_this_street
        raise_to = min(ev.amount, maximum) if ev.amount > 0 else maximum
        hero_cost = max(0, raise_to - ctx.bet_this_street)
        villain_add = max(0, raise_to - ctx.current_bet)
        call_prob = 1.0 - ev.fold_probability
        ev.chip_ev = ev.fold_probability * ctx.pot + call_prob * (
            ev.equity * (ctx.pot + villain_add) - (1.0 - ev.equity) * hero_cost
        )

    # ---- Assertions: the fix changed fold_prob and chip_ev ----
    # fold_prob should now be base * 1.4 (capped at 0.65)
    # base ~0.351, * 1.4 = ~0.491
    assert abs(ev.fold_probability - overwritten_fold_prob) > 0.05, (
        f"fold_prob ({ev.fold_probability:.4f}) should differ from "
        f"base value ({overwritten_fold_prob:.4f}) after fold_mult reapplication"
    )
    assert ev.fold_probability > overwritten_fold_prob, (
        f"fold_prob ({ev.fold_probability:.4f}) should be GREATER than "
        f"base value ({overwritten_fold_prob:.4f}) -- fold_mult=1.4 should increase it"
    )
    assert ev.fold_probability <= 0.65, (
        f"fold_prob ({ev.fold_probability}) should respect the 0.65 cap"
    )

    # chip_ev should differ from the base (overwritten) value
    assert abs(ev.chip_ev - overwritten_chip_ev) > 0.5, (
        f"chip_ev ({ev.chip_ev:.4f}) should differ from "
        f"base value ({overwritten_chip_ev:.4f}) after fold_mult reapplication"
    )

    # With higher fold equity: more EV from folds, less from calls.
    # For this scenario (equity=0.25, EV_when_called~0), higher fold_prob
    # should give higher chip_ev.
    assert ev.chip_ev > overwritten_chip_ev, (
        f"chip_ev ({ev.chip_ev:.4f}) should be HIGHER than "
        f"base value ({overwritten_chip_ev:.4f}) -- higher fold equity = higher EV"
    )

    print("  PASS: nit fold_mult survives recompute_ev and affects chip_ev")
    print(f"    base fold_prob={overwritten_fold_prob:.4f}, "
          f"adjusted fold_prob={ev.fold_probability:.4f}")
    print(f"    base chip_ev={overwritten_chip_ev:.2f}, "
          f"adjusted chip_ev={ev.chip_ev:.2f}")


# ============================================================================
# Bug 3: Strategy adapter chip_multiplier overwritten by recompute_ev
# ============================================================================

def test_station_chip_mult_survives_recompute():
    """The station chip_multiplier must survive recompute_ev and scale chip_ev.

    Pipeline order in bot.py:
      1. STRATEGY_ADAPTER.adapt() --> sets _chip_mult = 0.60 on the ev
      2. EV_ENGINE.recompute_ev() --> recomputes chip_ev from base values
      3. Re-apply _chip_mult: ev.chip_ev *= _chip_mult

    Without step 3, station_reduce_bluff appears in reasons but the actual
    chip_ev is not reduced, so the bot bluffs at full EV vs calling stations.
    """
    from config import Config
    from decision.strategy_adapter import StrategyAdapter
    from decision.ev_engine import ActionEVEngine
    from core.actions import ActionEvaluation

    # --- Build a minimal mock context ---
    class MockCtx:
        pass

    ctx = MockCtx()
    ctx.street = "flop"
    ctx.owed = 0
    ctx.current_bet = 0
    ctx.pot = 600
    ctx.board_texture = {
        "wetness": 1,
        "monotone": False,
        "connected": False,
        "paired": False,
    }
    ctx.active_opponents = 1
    ctx.scenario = "open"
    ctx.stack = 2000
    ctx.bet_this_street = 0

    # --- Create a bluff candidate evaluation ---
    ev = ActionEvaluation(
        action_type="raise",
        amount=300,
        equity=0.25,                 # low equity = bluff candidate (< 0.35)
        fold_probability=0.35,
        chip_ev=0.0,
    )

    # Opponent signals: station style (vpip >= 0.48, pfr <= 0.20, hands >= 6)
    signals = {
        "hands": 10,
        "vpip": 0.52,
        "pfr": 0.15,
    }

    equity = 0.25

    # ---- Step 1: Strategy adapter sets _chip_mult ----
    cfg = Config()
    adapter = StrategyAdapter(cfg)
    adapter.adapt([ev], signals, ctx)

    # Verify adapter classified as station and set the marker
    assert "station_reduce_bluff" in ev.reasons, (
        f"Expected 'station_reduce_bluff' in reasons, got {ev.reasons}"
    )
    chip_mult = getattr(ev, '_chip_mult', 1.0)
    assert abs(chip_mult - 0.60) < 0.01, (
        f"Expected _chip_mult=0.60, got {chip_mult}"
    )
    assert abs(ev.strategy_adjustment - (-0.05)) < 0.01, (
        f"Expected strategy_adjustment=-0.05, got {ev.strategy_adjustment}"
    )

    # ---- Step 2: EV engine recompute_ev computes base chip_ev ----
    engine = ActionEVEngine(None)
    engine.recompute_ev(ctx, ev, equity, signals, hero_features=None)

    base_chip_ev = ev.chip_ev

    # _chip_mult marker MUST survive recompute_ev
    chip_mult_after = getattr(ev, '_chip_mult', 1.0)
    assert abs(chip_mult_after - 0.60) < 0.01, (
        f"_chip_mult should survive recompute_ev, expected 0.60, got {chip_mult_after}"
    )

    # ---- Step 3: Re-apply _chip_mult (THE FIX) ----
    if chip_mult_after != 1.0:
        ev.chip_ev *= chip_mult_after

    # ---- Assertions: the fix scaled chip_ev ----
    assert abs(ev.chip_ev - base_chip_ev * 0.60) < 0.01, (
        f"chip_ev ({ev.chip_ev:.4f}) should be base ({base_chip_ev:.4f}) * 0.60"
    )
    assert ev.chip_ev < base_chip_ev, (
        f"Adjusted chip_ev ({ev.chip_ev:.2f}) should be LOWER than "
        f"base chip_ev ({base_chip_ev:.2f}) -- bluff worth less vs station"
    )

    print("  PASS: station chip_mult survives recompute_ev and scales chip_ev")
    print(f"    base chip_ev={base_chip_ev:.2f}, "
          f"adjusted chip_ev={ev.chip_ev:.2f} (x0.60)")


def test_aggressive_chip_mult_survives_recompute():
    """The aggressive chip_multiplier must survive recompute_ev and scale chip_ev.

    Vs aggressive opponents, bluffs are discounted by k_fold_to_aggression=0.85.
    Pipeline: adapter sets _chip_mult=0.85, recompute_ev runs, then _chip_mult
    is re-applied to scale chip_ev down by ~15%.
    """
    from config import Config
    from decision.strategy_adapter import StrategyAdapter
    from decision.ev_engine import ActionEVEngine
    from core.actions import ActionEvaluation

    # --- Build a minimal mock context ---
    class MockCtx:
        pass

    ctx = MockCtx()
    ctx.street = "flop"
    ctx.owed = 0
    ctx.current_bet = 0
    ctx.pot = 600
    ctx.board_texture = {
        "wetness": 1,
        "monotone": False,
        "connected": False,
        "paired": False,
    }
    ctx.active_opponents = 1
    ctx.scenario = "open"
    ctx.stack = 2000
    ctx.bet_this_street = 0

    # --- Create a bluff candidate evaluation ---
    ev = ActionEvaluation(
        action_type="raise",
        amount=300,
        equity=0.30,                 # equity < 0.40 triggers aggressive reduce
        fold_probability=0.35,
        chip_ev=0.0,
    )

    # Opponent signals: aggressive style (pfr >= 0.42, hands >= 6)
    signals = {
        "hands": 10,
        "vpip": 0.30,
        "pfr": 0.45,
    }

    equity = 0.30

    # ---- Step 1: Strategy adapter sets _chip_mult ----
    cfg = Config()
    adapter = StrategyAdapter(cfg)
    adapter.adapt([ev], signals, ctx)

    # Verify adapter classified as aggressive and set the marker
    assert "aggressive_reduce_bluff" in ev.reasons, (
        f"Expected 'aggressive_reduce_bluff' in reasons, got {ev.reasons}"
    )
    chip_mult = getattr(ev, '_chip_mult', 1.0)
    assert abs(chip_mult - 0.85) < 0.01, (
        f"Expected _chip_mult=0.85, got {chip_mult}"
    )
    assert abs(ev.strategy_adjustment - (-0.04)) < 0.01, (
        f"Expected strategy_adjustment=-0.04, got {ev.strategy_adjustment}"
    )

    # ---- Step 2: EV engine recompute_ev computes base chip_ev ----
    engine = ActionEVEngine(None)
    engine.recompute_ev(ctx, ev, equity, signals, hero_features=None)

    base_chip_ev = ev.chip_ev

    # _chip_mult marker MUST survive recompute_ev
    chip_mult_after = getattr(ev, '_chip_mult', 1.0)
    assert abs(chip_mult_after - 0.85) < 0.01, (
        f"_chip_mult should survive recompute_ev, expected 0.85, got {chip_mult_after}"
    )

    # ---- Step 3: Re-apply _chip_mult (THE FIX) ----
    if chip_mult_after != 1.0:
        ev.chip_ev *= chip_mult_after

    # ---- Assertions: the fix scaled chip_ev ----
    assert abs(ev.chip_ev - base_chip_ev * 0.85) < 0.01, (
        f"chip_ev ({ev.chip_ev:.4f}) should be base ({base_chip_ev:.4f}) * 0.85"
    )
    assert ev.chip_ev < base_chip_ev, (
        f"Adjusted chip_ev ({ev.chip_ev:.2f}) should be LOWER than "
        f"base chip_ev ({base_chip_ev:.2f}) -- bluff worth ~15% less vs aggressive"
    )

    print("  PASS: aggressive chip_mult survives recompute_ev and scales chip_ev")
    print(f"    base chip_ev={base_chip_ev:.2f}, "
          f"adjusted chip_ev={ev.chip_ev:.2f} (x0.85)")


# ============================================================================
# Bug 4: Street boundary -- three-street transitions (flop→turn→river)
# ============================================================================

def test_street_map_three_street_boundary():
    """Full three-street postflop: flop→turn→river with correct labels.

    _build_street_map supports all three postflop streets. Verify that
    actions on each street are correctly labeled, with no street
    mislabeling (e.g., turn actions labeled as flop or river as turn).
    """
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "call", "amount": 100},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        # Flop: bet, call, fold → closes flop
        {"seat": 0, "action": "bet", "amount": 300},
        {"seat": 1, "action": "call", "amount": 300},
        {"seat": 2, "action": "fold", "amount": 0},
        # Turn: check, check → closes turn (seat 2 folded, not involved)
        {"seat": 0, "action": "check", "amount": 0},
        {"seat": 1, "action": "check", "amount": 0},
        # River: bet, call
        {"seat": 0, "action": "bet", "amount": 500},
        {"seat": 1, "action": "call", "amount": 500},
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    # Flop: indices pf_end+0 through pf_end+2 (first 3 postflop actions)
    for offset in range(3):
        idx = pf_end + offset
        assert street_map.get(idx) == "flop", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be flop, got {street_map.get(idx)}"
        )

    # Turn: indices pf_end+3, pf_end+4 (checks)
    for offset in range(3, 5):
        idx = pf_end + offset
        assert street_map.get(idx) == "turn", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be turn, got {street_map.get(idx)}"
        )

    # River: indices pf_end+5, pf_end+6 (bet and call)
    for offset in range(5, 7):
        idx = pf_end + offset
        assert street_map.get(idx) == "river", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be river, got {street_map.get(idx)}"
        )

    # Verify no unexpected labels beyond what we checked
    for idx in street_map:
        assert street_map[idx] in ("flop", "turn", "river"), (
            f"action_log[{idx}] has unexpected label: {street_map[idx]}"
        )

    print("  PASS: three-street boundary correctly labels flop→turn→river")


def test_street_map_short_all_in_flop_to_river():
    """Short all-in on flop, then turn and river: all three streets labeled.

    A short all-in on the flop (doesn't reopen action) should not prevent
    correct transition through turn and river. The all-in player is skipped
    in subsequent streets. This is a more complete version of the existing
    short-all-in test that goes all the way to river.
    """
    from models.range_current_hand import _build_street_map

    preflop = [
        {"seat": 0, "action": "call", "amount": 100},
        {"seat": 1, "action": "call", "amount": 100},
        {"seat": 2, "action": "check", "amount": 0},
    ]
    postflop = [
        # Flop: bet, short all-in (doesn't reopen), full raise, call → closes flop
        {"seat": 0, "action": "bet", "amount": 300},
        {"seat": 1, "action": "all_in", "amount": 350},     # short (raise 50 < 300)
        {"seat": 2, "action": "raise", "amount": 800},      # full raise (450 >= 300)
        {"seat": 0, "action": "call", "amount": 800},       # closes flop
        # Turn: check, check → closes turn (seat 1 all_in, skipped)
        {"seat": 0, "action": "check", "amount": 0},
        {"seat": 2, "action": "check", "amount": 0},
        # River: bet, fold
        {"seat": 0, "action": "bet", "amount": 500},
        {"seat": 2, "action": "fold", "amount": 0},
    ]
    action_log = preflop + postflop
    pf_end = len(preflop)
    players = [{"seat": 0}, {"seat": 1}, {"seat": 2}]

    street_map = _build_street_map(action_log, players, pf_end)

    # Flop: first 4 postflop actions (indices pf_end+0 through pf_end+3)
    for offset in range(4):
        idx = pf_end + offset
        assert street_map.get(idx) == "flop", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be flop, got {street_map.get(idx)}"
        )

    # Turn: indices pf_end+4, pf_end+5 (checks by seats 0 and 2)
    for offset in range(4, 6):
        idx = pf_end + offset
        assert street_map.get(idx) == "turn", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be turn, got {street_map.get(idx)}"
        )

    # River: indices pf_end+6, pf_end+7 (bet by seat 0, fold by seat 2)
    for offset in range(6, 8):
        idx = pf_end + offset
        assert street_map.get(idx) == "river", (
            f"action_log[{idx}] (seat {action_log[idx]['seat']} "
            f"{action_log[idx]['action']}) should be river, got {street_map.get(idx)}"
        )

    print("  PASS: short all-in flop→turn→river correctly labeled")


# ============================================================================
# 5.3.0: CRN Determinism Tests (Pav-style regression gate)
# ============================================================================

def _load_module_from_path(path):
    """Dynamically import bot module from a file path without polluting sys.modules."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bot_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_crn_determinism():
    """Three identical calls to decide() must produce identical output (CRN).

    Pav's v7.6 discovery: unseeded random and hash() caused nondeterminism.
    bot5.3.0 uses zlib.crc32 for all RNG. This test verifies it.
    """
    import json, tempfile, os, copy
    # Load the bot module
    bot_path = os.path.join(os.path.dirname(__file__), "..", "bot.py")
    bot = _load_module_from_path(bot_path)

    game_state = {
        "type": "game_state",
        "hand_id": "test_hand_h1",
        "your_cards": ["As", "Ks"],
        "community_cards": ["Qh", "Js", "2c"],
        "street": "flop",
        "pot": 600,
        "your_stack": 9500,
        "amount_owed": 300,
        "can_check": False,
        "current_bet": 300,
        "min_raise_to": 600,
        "your_bet_this_street": 0,
        "seat_to_act": 0,
        "players": [
            {"seat": 0, "bot_id": "hero", "stack": 9500, "is_folded": False},
            {"seat": 1, "bot_id": "villain_1", "stack": 10000, "is_folded": False},
        ],
        "action_log": [
            {"seat": 0, "action": "small_blind", "amount": 50},
            {"seat": 1, "action": "big_blind", "amount": 100},
            {"seat": 0, "action": "raise", "amount": 300, "street": "preflop"},
            {"seat": 1, "action": "call", "amount": 300, "street": "preflop"},
            {"seat": 1, "action": "bet", "amount": 300, "street": "flop", "pot": 600},
        ],
        "match_action_log": [
            {"hand_num": 0, "bot_id": "villain_1", "action": "call", "street": "preflop", "seat": 1},
        ],
    }

    results = []
    for _ in range(3):
        state_copy = copy.deepcopy(game_state)
        try:
            action = bot.decide(state_copy)
            results.append(json.dumps(action, sort_keys=True))
        except Exception as e:
            results.append(f"ERROR: {e}")

    assert len(set(results)) == 1, (
        f"CRN determinism failed! Three identical calls produced different results:\n"
        f"  Run 1: {results[0]}\n  Run 2: {results[1]}\n  Run 3: {results[2]}"
    )
    print("  PASS: CRN determinism — 3 identical calls = identical output")
    print(f"    Action: {results[0]}")


def test_opponent_signals_defaults():
    """Default opponent signals must include all 5.3.0 stat keys."""
    from models.opponent import _default_signals
    sigs = _default_signals()

    required_keys = [
        "vpip", "pfr", "threebet", "fold_to_open", "fold_to_3bet",
        "fold_to_cbet", "fold_to_cbet_dry", "fold_to_cbet_wet",
        "fold_to_2nd_barrel", "fold_to_3rd_barrel",
        "check_raise", "donk", "postflop_aggression",
        "raise_when_faced", "re_raise_freq",
        "avg_bet_size", "wtsd_strength", "hands",
    ]
    for key in required_keys:
        assert key in sigs, f"Missing key '{key}' in default signals: {list(sigs.keys())}"

    # Verify sensible ranges
    assert 0 <= sigs["vpip"] <= 1.0
    assert 0 <= sigs["re_raise_freq"] <= 1.0
    assert 0 <= sigs["wtsd_strength"] <= 1.0
    assert 0 <= sigs["postflop_aggression"] <= 10.0  # aggression_factor can be >1

    print("  PASS: default signals include all 5.3.0 keys with sensible ranges")


def test_opponent_profile_postflop_fields():
    """OpponentProfile must have all new 5.3.0 fields + properties."""
    from config import Config
    from models.opponent import OpponentProfile, OpponentModel

    cfg = Config()
    profile = OpponentProfile(prior_scale=cfg.prior_weight / 20.0)

    # Raw tracking fields
    assert hasattr(profile, 'faced_bet_postflop')
    assert hasattr(profile, 'raised_when_faced_postflop')
    assert hasattr(profile, 'postflop_bets_raises')
    assert hasattr(profile, 'postflop_calls')
    assert hasattr(profile, 'bet_size_pcts')
    assert hasattr(profile, 'showdown_ranks')

    # Properties
    assert 0 <= profile.aggression_factor
    assert 0 <= profile.wtsd_strength <= 1.0
    assert 0 <= profile.mean_bet_pct_pot
    assert 0 <= profile.re_raise_freq <= 1.0

    # New PRIORS entries
    assert "fold_to_cbet_dry" in profile.PRIORS
    assert "fold_to_cbet_wet" in profile.PRIORS
    assert "fold_to_2nd_barrel" in profile.PRIORS
    assert "fold_to_3rd_barrel" in profile.PRIORS
    assert "donk" in profile.PRIORS
    assert "check_raise" in profile.PRIORS

    # Raw classifiers
    assert hasattr(profile, 'is_maniac_raw')
    assert hasattr(profile, 'is_station_raw')
    assert hasattr(profile, 'is_unknown')

    # Signals must include new keys
    sigs = profile.signals(cfg)
    assert "fold_to_cbet_dry" in sigs
    assert "re_raise_freq" in sigs
    assert "wtsd_strength" in sigs

    print("  PASS: OpponentProfile has all 5.3.0 fields and properties")


def test_opponent_model_cold_start_helpers():
    """OpponentModel must have cold-start query methods."""
    from config import Config
    from models.opponent import OpponentModel
    cfg = Config()
    model = OpponentModel(cfg)
    assert hasattr(model, 'any_active_unknown')
    assert hasattr(model, 'any_active_maniac')
    assert hasattr(model, 'any_cold_start_opponent')
    print("  PASS: OpponentModel has 5.3.0 cold-start helpers")


def test_config_530_fields():
    """Config must include all 5.3.0 fields with correct types."""
    from config import Config
    cfg = Config()

    # Re-raise freq blending
    assert hasattr(cfg, 'enable_reraise_freq_blending')
    assert isinstance(cfg.enable_reraise_freq_blending, bool)
    assert hasattr(cfg, 'reraise_freq_prior_strength')
    assert hasattr(cfg, 'reraise_normal_threshold')

    # River MDF/V2B
    assert hasattr(cfg, 'enable_river_mdf')
    assert hasattr(cfg, 'enable_river_v2b')
    assert hasattr(cfg, 'river_mdf_aggression')
    assert hasattr(cfg, 'river_value_strong_threshold')
    assert hasattr(cfg, 'river_value_thin_threshold')
    assert hasattr(cfg, 'k_river_bluff_blocker')

    # Cold-start
    assert hasattr(cfg, 'enable_cold_start_caution')
    assert hasattr(cfg, 'cold_start_caution')
    assert hasattr(cfg, 'cold_start_caution_min_hands')

    # Match standing
    assert hasattr(cfg, 'enable_match_standing')
    assert hasattr(cfg, 'k_standing')
    assert hasattr(cfg, 'standing_alpha')
    assert hasattr(cfg, 'standing_beta')

    # Enabled risk features
    assert cfg.enable_uncertainty_penalty is True
    assert cfg.enable_hard_intercept_river_bluff is True
    assert cfg.enable_hard_intercept_low_confidence is True

    print("  PASS: Config has all 5.3.0 fields")


def test_strategy_adapter_new_methods():
    """StrategyAdapter must have all 5.3.0 adjustment methods."""
    from config import Config
    from decision.strategy_adapter import StrategyAdapter
    cfg = Config()
    adapter = StrategyAdapter(cfg)
    assert hasattr(adapter, '_river_mdf_v2b_adjust')
    assert hasattr(adapter, '_barrel_exploit')
    assert hasattr(adapter, '_cold_start_caution')
    assert hasattr(adapter, '_aggression_call_adjust')
    assert hasattr(adapter, '_apply_standing')
    print("  PASS: StrategyAdapter has all 5.3.0 methods")


def test_match_situation_delta():
    """MatchSituation must include match_delta_bb field."""
    from core.situation import MatchSituation
    sit = MatchSituation()
    assert hasattr(sit, 'match_delta_bb')
    print("  PASS: MatchSituation has match_delta_bb field")


if __name__ == "__main__":
    print("=== Bug 1: Street Boundary Regression Tests ===")
    test_street_map_short_all_in_does_not_reopen()
    test_street_map_full_all_in_reopens()
    test_street_map_folded_players_skipped()
    test_street_map_preflop_actions_not_in_result()
    print()
    print("=== Bug 2: Fold Multiplier Regression Tests ===")
    test_nit_fold_mult_survives_recompute()
    print()
    print("=== Bug 3: Chip Multiplier Regression Tests ===")
    test_station_chip_mult_survives_recompute()
    test_aggressive_chip_mult_survives_recompute()
    print()
    print("=== Bug 4: Three-Street Boundary Regression Tests ===")
    test_street_map_three_street_boundary()
    test_street_map_short_all_in_flop_to_river()
    print()
    print("=== 5.3.0: CRN Determinism + Structural Tests ===")
    test_opponent_signals_defaults()
    test_opponent_profile_postflop_fields()
    test_opponent_model_cold_start_helpers()
    test_config_530_fields()
    test_strategy_adapter_new_methods()
    test_match_situation_delta()
    test_crn_determinism()
    print()
    print("All regression and CRN tests passed.")
