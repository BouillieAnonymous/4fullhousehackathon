"""GTO Preflop Decision Engine.

Chart-driven mixed-frequency preflop with PFR-adaptive call widen.
Ported from 5.2.7 — the one proven-valuable module from the 5.x series.

Ported from 5.2.7 — the one proven-valuable module from the 5.x series.
"""

from config import Config
import core.actions as _act


def decide(ctx, opponent, cfg: Config):
    """GTO preflop decision. Returns action dict."""
    hand = ctx.hand_key
    pos = ctx.position
    scenario = ctx.scenario
    stack_bb = ctx.stack_bb
    n_active = ctx.active_opponents + 1
    hand_id = ctx.state.get("hand_id", "")
    rng_val = _act._preflop_rng(hand_id, ctx.hero_seat)

    is_short = stack_bb < 15

    # ── Step 5: Adaptive preflop tightness ──
    # Weak opponents → widen (tightness > 1.0). No data → GTO (1.0).
    tightness = _adaptive_tightness(opponent)

    # ── HU Branch ──
    if n_active == 2 and cfg.enable_hu_specialized_ranges:
        return _hu_decide(ctx, hand, pos, stack_bb, cfg, hand_id, rng_val, is_short, opponent)

    # ── SCENARIO: Open ──
    if scenario == "open":
        base_freq = _act._lookup(_act.RFI_FREQS.get(pos, {}), hand)
        eff_freq = _act._effective_freq(base_freq, pos, "open", stack_bb, n_active, cfg)
        eff_freq = min(1.0, eff_freq * tightness)  # Step 5: adaptive widen

        if is_short:
            if base_freq > 0:
                return _act.action_all_in()
        elif eff_freq > 0 and rng_val < eff_freq:
            return _act.action_raise_to(ctx, int(cfg.big_blind * cfg.open_size_bb))
        return _act.fold_or_check(ctx)

    # ── SCENARIO: Face Open ──
    if scenario == "face_open":
        agg_pos = _opponent_position(ctx)
        call_chart = _act.CALL_VS_OPEN.get((pos, agg_pos), {})
        threebet_chart = _act.THREEBET_FREQS.get((pos, agg_pos), {})

        call_freq = _act._lookup(call_chart, hand)
        call_freq *= cfg.call_chart_widen_factor if hasattr(cfg, 'call_chart_widen_factor') else 1.0

        # PFR-adaptive call widen (5.2.7 MVP)
        if opponent is not None and opponent.pfr_opps > 0:
            pfr = opponent.pfr
            if pfr > 0.25:
                widen = min(cfg.exploit_pfr_call_widen_max, 1.0 + (pfr - 0.25) * 2.0)
                call_freq = min(1.0, call_freq * widen)
            elif pfr < 0.12:
                tighten = max(cfg.exploit_pfr_call_widen_min, 0.70)
                call_freq *= tighten

        threebet_freq = _act._lookup(threebet_chart, hand)
        eff_call = _act._effective_freq(call_freq, pos, "call", stack_bb, n_active, cfg)
        eff_3bet = _act._effective_freq(threebet_freq, pos, "threebet", stack_bb, n_active, cfg)

        if is_short:
            if threebet_freq > 0:
                return _act.action_all_in()
            if call_freq > 0:
                return _act.action_call()
        else:
            if eff_3bet > 0 and rng_val < eff_3bet:
                ip = pos in ("CO", "BTN")
                mult = cfg.threebet_size_ip if ip else cfg.threebet_size_oop
                return _act.action_raise_to(ctx, int(ctx.current_bet * mult))
            if eff_call > 0 and rng_val < eff_call:
                return _act.action_call()
        return _act.fold_or_check(ctx)

    # ── SCENARIO: Face 3bet / 4bet+ ──
    if scenario in ("face_3bet", "face_4bet_plus"):
        risk_pct = ctx.bet_this_street / max(1, ctx.stack + ctx.bet_this_street)
        ip = pos in ("CO", "BTN")
        mult = 2.3 if ip else 2.5
        proposed_4bet = int(ctx.current_bet * mult)
        chips_to_4bet = proposed_4bet - ctx.bet_this_street
        fourbet_risk = chips_to_4bet / max(ctx.stack + ctx.bet_this_street, 1)

        if fourbet_risk >= cfg.fourbet_commit_threshold:
            if _act._lookup(_act.FIVEBET_JAM, hand) > 0 or hand in _act.TIGHT_MONSTERS:
                return _act.action_all_in()
            return _act.action_fold()

        if stack_bb < cfg.jam_stack_threshold_bb:
            if _act._lookup(_act.FIVEBET_JAM, hand) > 0 or hand in _act.TIGHT_MONSTERS:
                return _act.action_all_in()
            return _act.action_fold()

        value_freq = _act._lookup(_act.FOURBET_VALUE, hand)
        eff_4bet = _act._effective_freq(value_freq, pos, "fourbet", stack_bb, n_active, cfg)
        if eff_4bet > 0 and rng_val < eff_4bet:
            return _act.action_raise_to(ctx, proposed_4bet)

        if ip and scenario == "face_3bet":
            bluff_freq = _act._lookup(_act.FOURBET_BLUFF, hand)
            if bluff_freq > 0 and rng_val < cfg.fourbet_bluff_freq:
                return _act.action_raise_to(ctx, proposed_4bet)

        return _act.action_fold()

    # Fallback
    return _act.fold_or_check(ctx)


def _hu_decide(ctx, hand, pos, stack_bb, cfg, hand_id, rng_val, is_short, opponent):
    """Heads-up preflop branch."""
    scenario = ctx.scenario
    n_active = 2

    if scenario == "open":
        base_freq = _act._lookup(_act.HU_BTN_OPEN, hand)
        eff_freq = _act._effective_freq(base_freq, pos, "open", stack_bb, n_active, cfg)
        if is_short:
            if base_freq > 0:
                return _act.action_all_in()
        elif eff_freq > 0 and rng_val < eff_freq:
            return _act.action_raise_to(ctx, int(cfg.big_blind * cfg.open_size_bb))
        return _act.fold_or_check(ctx)

    if scenario == "face_open":
        call_freq = _act._lookup(_act.HU_BB_CALL_VS_BTN, hand)
        call_freq *= cfg.call_chart_widen_factor if hasattr(cfg, 'call_chart_widen_factor') else 1.0

        if opponent is not None and opponent.pfr_opps > 0:
            pfr = opponent.pfr
            if pfr > 0.25:
                widen = min(cfg.exploit_pfr_call_widen_max, 1.0 + (pfr - 0.25) * 2.0)
                call_freq = min(1.0, call_freq * widen)
            elif pfr < 0.12:
                call_freq *= max(cfg.exploit_pfr_call_widen_min, 0.70)

        threebet_freq = _act._lookup(_act.HU_BB_3BET, hand)
        eff_call = _act._effective_freq(call_freq, pos, "call", stack_bb, n_active, cfg)
        eff_3bet = _act._effective_freq(threebet_freq, pos, "threebet", stack_bb, n_active, cfg)

        if is_short:
            if threebet_freq > 0:
                return _act.action_all_in()
            if call_freq > 0:
                return _act.action_call()
        else:
            if eff_3bet > 0 and rng_val < eff_3bet:
                mult = cfg.threebet_size_ip if pos in ("CO", "BTN") else cfg.threebet_size_oop
                return _act.action_raise_to(ctx, int(ctx.current_bet * mult))
            if eff_call > 0 and rng_val < eff_call:
                return _act.action_call()
        return _act.fold_or_check(ctx)

    if scenario in ("face_3bet", "face_4bet_plus"):
        if _act._lookup(_act.HU_BB_5BET, hand) > 0 or hand in _act.PURE_MONSTERS:
            return _act.action_all_in()
        if _act._lookup(_act.HU_BTN_4BET, hand) > 0:
            return _act.action_raise_to(ctx, int(ctx.current_bet * 2.3))
        return _act.action_fold()

    return _act.fold_or_check(ctx)


def _opponent_position(ctx):
    """Derive opponent position from last aggressor seat."""
    if ctx.last_aggressor_seat is None:
        return "LJ"
    # Use the same position label logic as context.py (inlined for bundling)
    players = ctx.players
    action_log = ctx.action_log
    seat = ctx.last_aggressor_seat
    n = max(2, len(players))
    sb = bb = None
    for a in action_log[:4]:
        act = a.get("action")
        if act == "small_blind":
            sb = int(a.get("seat", 0))
        elif act == "big_blind":
            bb = int(a.get("seat", 0))
        if sb is not None and bb is not None:
            break
    big_blind = bb
    if big_blind is None:
        return "LJ"
    button = (big_blind - 2) % n
    offset = (seat - button) % n
    labels = {
        6: {0: "BTN", 1: "SB", 2: "BB", 3: "LJ", 4: "HJ", 5: "CO"},
        5: {0: "BTN", 1: "SB", 2: "BB", 3: "HJ", 4: "CO"},
        4: {0: "BTN", 1: "SB", 2: "BB", 3: "CO"},
        3: {0: "BTN", 1: "SB", 2: "BB"},
    }
    return labels.get(min(n, 6), {}).get(offset, "LJ")


def _adaptive_tightness(opponent) -> float:
    """Step 5: Widen preflop ranges against weak opponents.

    Returns tightness multiplier: >1.0 = wider than GTO, 1.0 = GTO.
    Only activates when opponent shows clear weakness signals.
    """
    if opponent is None or opponent.total < 8:
        return 1.0       # No data → strict GTO
    if opponent.is_calling_station:
        return 1.30      # Station calls too wide → steal more blinds
    if opponent.is_passive:
        return 1.25      # Passive folds too much → open wider
    if opponent.is_overfolder:
        return 1.20      # Overfolder → open wider, they'll fold
    if opponent.is_loose_aggro:
        return 1.0       # LAG → stay GTO, they'll 3bet
    return 1.0           # Unknown/regular → GTO
