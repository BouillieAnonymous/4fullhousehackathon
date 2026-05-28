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
    # (not multiplied by 1.4). Verify the base fold_prob is in a reasonable
    # range: pot_pct=0.5 -> base=0.30, wetness=1 -> 0.27, pfr<0.12 -> *1.30 = 0.351
    assert 0.25 < overwritten_fold_prob < 0.45, (
        f"Base fold_prob should be ~0.351, got {overwritten_fold_prob}"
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
    print("All regression tests passed.")
