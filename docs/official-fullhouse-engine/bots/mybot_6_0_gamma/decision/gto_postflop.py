"""GTO Postflop Decision Engine (6.0 Beta v2).

Formula-driven + inline exploitation (anti_balanced_v1 exact logic).
Critical fix: call_margin_delta is ADDED to aggression_tax (NOT subtracted from required).
anti_balanced_v1: aggression_tax += call_margin_delta → positive = harder to call.
"""

from config import Config
import models.equity as _equity
import models.hand as _hand

BIG_BLIND = 100


def decide(ctx, opponent, cfg: Config):
    """GTO postflop with inline exploitation (anti_balanced_v1 exact style)."""
    equity = _equity.estimate(ctx.state, cfg)
    made = _hand.made_rank(ctx.cards, ctx.board)
    draw = _hand.draw_score(ctx.cards, ctx.board)
    value = _hand.value_grade(ctx.cards, ctx.board, made)
    wetness = _hand.board_wetness(ctx.board)
    pos = _hand.position_score(ctx.state)
    opps = _hand.live_opponents(ctx.state)
    has_pair = _hand.has_private_pair(ctx.cards, ctx.board)
    street = ctx.street

    exploit = _compute_exploit(opponent, cfg)
    action = _decide_internal(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street, exploit)
    action["_equity"] = equity
    return action


def _compute_exploit(opponent, cfg):
    """anti_balanced_v1 exact exploit profile.

    Returns dict with:
      call_margin_delta: added to aggression_tax (pos=harder to call). Range [-0.02, 0.08]
      value_bonus: added to bet size fraction. Range [0.0, 0.10]
      disable_bluff: if True, skip bluff spots entirely
    """
    e = {"call_margin_delta": 0.0, "value_bonus": 0.0, "disable_bluff": False}

    if opponent is None:
        return e

    # ── anti_balanced_v1 exact logic ──
    # _loose_aggro: aggression >= 0.42 or allin_rate >= 0.08
    if opponent.is_loose_aggro:
        e["call_margin_delta"] += 0.045
        e["disable_bluff"] = True  # anti_balanced_v1 disables bluff vs loose_aggro

    # _passive: aggression <= 0.15
    if opponent.is_passive:
        e["call_margin_delta"] += 0.035  # harder to call — they only bet strong

    # _calling_station: call_rate >= 0.38 and fold_rate <= 0.24
    if opponent.is_calling_station:
        e["value_bonus"] += 0.07
        e["disable_bluff"] = True  # anti_balanced_v1 disables bluff vs calling_station

    # _overfold: fold_rate >= 0.42 and call_rate <= 0.30
    if opponent.is_overfolder:
        e["value_bonus"] += 0.04
        e["call_margin_delta"] -= 0.015  # easier to call vs overfolder

    # Clamp to anti_balanced_v1 ranges
    e["call_margin_delta"] = max(-0.02, min(0.08, e["call_margin_delta"]))
    e["value_bonus"] = min(0.10, e["value_bonus"])

    return e


def _decide_internal(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street, exploit):
    owed = ctx.owed
    if owed > 0:
        return _facing_bet(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street, exploit)
    else:
        return _initiating(ctx, equity, made, draw, value, wetness, pos, opps, street, exploit)


def _facing_bet(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street, exploit):
    owed = ctx.owed
    pot = ctx.pot
    stack = ctx.stack

    required = owed / max(1, pot + owed)
    pressure = owed / max(1, pot)
    # anti_balanced_v1: aggression_tax INCLUDES call_margin_delta
    aggression_tax = 0.04 * max(0, opps - 1) + 0.035 * wetness + exploit["call_margin_delta"]
    if street == "turn":
        aggression_tax += 0.02
    if street == "river":
        aggression_tax += 0.06
    adjusted_required = required + aggression_tax

    # All-in
    if stack <= owed:
        if equity >= adjusted_required + 0.10 or made >= 4:
            return {"action": "call"}
        return {"action": "fold"}

    thin_sd = _hand.is_thin_showdown(made, draw, has_pair)
    fragile = _hand.is_fragile_made(made, ctx.board)

    # Defensive folds
    if fragile and pressure >= 0.20 and (opps >= 3 or wetness >= 2 or street in ("turn", "river")):
        return {"action": "fold"}
    if thin_sd and pressure >= 0.38:
        return {"action": "fold"}
    if thin_sd and street in ("turn", "river") and pressure >= 0.22:
        return {"action": "fold"}
    if _hand.board_is_paired(ctx.board) and made <= 1 and draw == 0 and pressure >= 0.28:
        return {"action": "fold"}
    if _hand.is_underpair_to_board(ctx.cards, ctx.board) and pressure >= 0.30:
        return {"action": "fold"}
    if _hand.board_is_paired(ctx.board) and made == 2 and pressure >= 0.42 and equity < 0.68:
        return {"action": "fold"}

    if pressure >= 0.55 and made < 3 and draw < 3:
        if equity >= adjusted_required + 0.09 and pressure <= 0.72:
            return {"action": "call"}
        return {"action": "fold"}

    if made == 2 and (_hand.board_is_paired(ctx.board) or _hand.has_straight_risk(ctx.board)):
        if equity >= adjusted_required + 0.04:
            return {"action": "call"}
        return {"action": "fold"}

    # Value raises — anti_balanced_v1: value_bonus on strong/medium only
    val_bonus = exploit["value_bonus"]
    if (made >= 5 or (made >= 3 and equity >= 0.78)) and pressure < 0.9:
        return _raise_or_call(ctx, _bet_size(ctx, 0.78 + 0.09 * wetness + val_bonus))

    if (made >= 3 or value >= 2 or (made == 2 and not _hand.has_straight_risk(ctx.board))) and equity >= adjusted_required + 0.12 and pressure < 0.58:
        return _raise_or_call(ctx, _bet_size(ctx, 0.58 + 0.08 * wetness + val_bonus))

    if value >= 1 and opps <= 2 and wetness <= 1 and equity >= adjusted_required + 0.07:
        cap = 0.22 if street == "river" else 0.30
        if pressure <= cap:
            return {"action": "call"}

    if equity >= adjusted_required + 0.035:
        return {"action": "call"}

    if street in ("flop", "turn") and draw >= 2 and equity >= required - 0.025 and pressure <= 0.42:
        return {"action": "call"}

    if street in ("flop", "turn") and draw >= 3 and opps <= 2 and pressure <= 0.28:
        if equity >= adjusted_required + 0.04:
            return {"action": "call"}

    if street == "river" and made >= 2 and pressure <= 0.23:
        return {"action": "call"}

    return {"action": "fold"}


def _initiating(ctx, equity, made, draw, value, wetness, pos, opps, street, exploit):
    if not ctx.can_check:
        return {"action": "fold"}
    if ctx.stack <= 0:
        return {"action": "check"}

    val_bonus = exploit["value_bonus"]
    disable_bluff = exploit["disable_bluff"]

    # ── Step 3: Solver-calibrated cbet gating ──
    # 13 scenarios calibrated: dry=20%, wet=34%, medium=15%, paired=17%, monotone=17%
    if street == "flop" and ctx.is_preflop_aggressor and not disable_bluff:
        if wetness <= 1:
            cbet_pct = 20   # dry: mostly check (solver: 80% check)
        elif wetness == 2:
            cbet_pct = 34   # wet: bet more for protection
        else:
            cbet_pct = 35
        if not _rng_pass(ctx.state, cbet_pct):
            return {"action": "check"}

    # ── Step 3: Solver-calibrated IP aggression ──
    # IP bets ~83% when OOP checks (range capping exploit)
    if street in ("flop", "turn") and pos > 0.50 and not disable_bluff and equity >= 0.28:
        if wetness <= 1 and _rng_pass(ctx.state, 45):
            return _raise_or_check(ctx, _bet_size(ctx, 0.33))

    # Strong value — anti_balanced_v1: value_bonus on strong/medium only
    if made >= 5 or equity >= 0.75:
        return _raise_or_check(ctx, _bet_size(ctx, 0.74 + 0.10 * wetness + val_bonus))

    # Medium value
    if made >= 3 or value >= 2 or equity >= 0.65:
        if opps <= 2 or (wetness >= 2 and made >= 4):
            return _raise_or_check(ctx, _bet_size(ctx, 0.56 + 0.09 * wetness + val_bonus))
        return {"action": "check"}

    # Thin value — anti_balanced_v1: NO value_bonus here
    if value >= 1 and opps <= 2 and wetness <= 1 and equity >= (0.48 if street == "river" else 0.53):
        frac = 0.30 if street == "river" else 0.40 + 0.04 * wetness
        return _raise_or_check(ctx, _bet_size(ctx, frac))

    # Draw semi-bluff
    if street in ("flop", "turn") and draw >= 2 and equity >= 0.36:
        if pos > 0.45 or wetness <= 1:
            return _raise_or_check(ctx, _bet_size(ctx, 0.36 + 0.08 * draw))
        return {"action": "check"}

    # Strong draw semi-bluff
    if street in ("flop", "turn") and draw >= 3 and equity >= 0.34 and opps <= 2 and pos > 0.55:
        if wetness <= 1 and _rng_pass(ctx.state, 18):
            return _raise_or_check(ctx, _bet_size(ctx, 0.36))
        return {"action": "check"}

    # Pure bluff — anti_balanced_v1: DISABLED vs calling_station and loose_aggro
    if not disable_bluff:
        if _hand.bluff_spot(ctx.state, equity, wetness, opps, pos):
            return _raise_or_check(ctx, _bet_size(ctx, 0.32))

    return {"action": "check"}


# ── Helpers ──

def _bet_size(ctx, fraction):
    pot = max(1, ctx.pot)
    raw = ctx.current_bet + int(pot * max(0.15, min(1.50, fraction)))
    return max(ctx.min_raise_to, raw)


def _raise_or_check(ctx, amount):
    if _can_raise(ctx):
        return _to_raise_or_all_in(ctx, amount)
    return {"action": "check"} if ctx.can_check else {"action": "fold"}


def _raise_or_call(ctx, amount):
    if _can_raise(ctx):
        return _to_raise_or_all_in(ctx, amount)
    if ctx.owed > 0:
        return {"action": "call"}
    return {"action": "check"} if ctx.can_check else {"action": "fold"}


def _to_raise_or_all_in(ctx, amount):
    stack = ctx.stack
    already = ctx.bet_this_street
    max_total = stack + already
    if stack <= 0:
        return {"action": "check"} if ctx.can_check else {"action": "fold"}
    target = max(ctx.min_raise_to, int(amount))
    if target >= max_total:
        return {"action": "all_in"}
    return {"action": "raise", "amount": target}


def _can_raise(ctx):
    return ctx.stack > 0 and (ctx.stack + ctx.bet_this_street) > ctx.min_raise_to


def _rng_pass(state, pct):
    seed = hash(str(state.get("hand_id", "")) + str(state.get("seat_to_act", 0))) & 0x7fffffff
    return (seed % 100) < pct
