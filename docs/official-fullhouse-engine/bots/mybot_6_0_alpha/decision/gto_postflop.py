"""GTO Postflop Decision Engine.

Formula-driven, no EV calculation, no range modeling.
Direct port of anti_balanced_v1's exact decision logic (#1 at +155k).
"""

from config import Config
import models.equity as _equity
import models.hand as _hand

BIG_BLIND = 100


def decide(ctx, cfg: Config):
    """GTO postflop decision. Returns action dict."""
    equity = _equity.estimate(ctx.state, cfg)
    made = _hand.made_rank(ctx.cards, ctx.board)
    draw = _hand.draw_score(ctx.cards, ctx.board)
    value = _hand.value_grade(ctx.cards, ctx.board, made)
    wetness = _hand.board_wetness(ctx.board)
    pos = _hand.position_score(ctx.state)
    opps = _hand.live_opponents(ctx.state)
    has_pair = _hand.has_private_pair(ctx.cards, ctx.board)
    street = ctx.street

    action = _decide_internal(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street)
    # Attach equity for exploit overlay
    action["_equity"] = equity
    return action


def _decide_internal(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street):
    owed = ctx.owed
    pot = ctx.pot
    stack = ctx.stack

    if owed > 0:
        return _facing_bet(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street)
    else:
        return _initiating(ctx, equity, made, draw, value, wetness, pos, opps, street)


def _facing_bet(ctx, equity, made, draw, value, wetness, pos, opps, has_pair, street):
    """Decision when facing a bet (owed > 0)."""
    owed = ctx.owed
    pot = ctx.pot
    stack = ctx.stack

    required = owed / max(1, pot + owed)
    pressure = owed / max(1, pot)
    aggression_tax = 0.04 * max(0, opps - 1) + 0.035 * wetness
    if street == "turn":
        aggression_tax += 0.02
    if street == "river":
        aggression_tax += 0.06
    adjusted_required = required + aggression_tax

    # All-in decision
    if stack <= owed:
        if equity >= adjusted_required + 0.10 or made >= 4:
            return {"action": "call"}
        return {"action": "fold"}

    # Thin showdown: no pair, no draw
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

    # High pressure fold
    if pressure >= 0.55 and made < 3 and draw < 3:
        if equity >= adjusted_required + 0.09 and pressure <= 0.72:
            return {"action": "call"}
        return {"action": "fold"}

    # Two pair on dangerous board
    if made == 2 and (_hand.board_is_paired(ctx.board) or _hand.has_straight_risk(ctx.board)):
        if equity >= adjusted_required + 0.04:
            return {"action": "call"}
        return {"action": "fold"}

    # Value raises
    if (made >= 5 or (made >= 3 and equity >= 0.78)) and pressure < 0.9:
        return _raise_or_call(ctx, _bet_size(ctx, 0.78 + 0.09 * wetness))

    if (made >= 3 or value >= 2 or (made == 2 and not _hand.has_straight_risk(ctx.board))) and equity >= adjusted_required + 0.12 and pressure < 0.58:
        return _raise_or_call(ctx, _bet_size(ctx, 0.58 + 0.08 * wetness))

    # Thin value call
    if value >= 1 and opps <= 2 and wetness <= 1 and equity >= adjusted_required + 0.07:
        cap = 0.22 if street == "river" else 0.30
        if pressure <= cap:
            return {"action": "call"}

    # Standard call
    if equity >= adjusted_required + 0.035:
        return {"action": "call"}

    # Draw calls
    if street in ("flop", "turn") and draw >= 2 and equity >= required - 0.025 and pressure <= 0.42:
        return {"action": "call"}

    # Strong draw semi-bluff call
    if street in ("flop", "turn") and draw >= 3 and opps <= 2 and pressure <= 0.28:
        if equity >= adjusted_required + 0.04:
            return {"action": "call"}

    # River thin call
    if street == "river" and made >= 2 and pressure <= 0.23:
        return {"action": "call"}

    return {"action": "fold"}


def _initiating(ctx, equity, made, draw, value, wetness, pos, opps, street):
    """Decision when we can check or bet (owed == 0)."""
    if not ctx.can_check:
        return {"action": "fold"}
    if ctx.stack <= 0:
        return {"action": "check"}

    # Strong value bet
    if made >= 5 or equity >= 0.75:
        return _raise_or_check(ctx, _bet_size(ctx, 0.74 + 0.10 * wetness))

    # Medium value bet
    if made >= 3 or value >= 2 or equity >= 0.65:
        if opps <= 2 or (wetness >= 2 and made >= 4):
            return _raise_or_check(ctx, _bet_size(ctx, 0.56 + 0.09 * wetness))
        return {"action": "check"}

    # Thin value bet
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

    # Pure bluff
    if _hand.bluff_spot(ctx.state, equity, wetness, opps, pos):
        return _raise_or_check(ctx, _bet_size(ctx, 0.32))

    return {"action": "check"}


# ── Helpers ──

def _bet_size(ctx, fraction):
    pot = max(1, ctx.pot)
    raw = ctx.current_bet + int(pot * fraction)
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
    stack = ctx.stack
    already = ctx.bet_this_street
    return stack > 0 and (stack + already) > ctx.min_raise_to


def _rng_pass(state, pct):
    seed = hash(str(state.get("hand_id", "")) + str(state.get("seat_to_act", 0))) & 0x7fffffff
    return (seed % 100) < pct
