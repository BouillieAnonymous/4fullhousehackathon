"""Phase 3 v0 Narrow Safety Veto for Hybrid MyBot 3.0.
Only two veto types: raise_fold_disaster + catastrophic_loss.
Uses only raw game_state dict — no dependency on baseline-specific features.
Telemetry: set MYBOT30_VETO_LOG=/path/to/file.jsonl to log veto events.
"""

import os as _os
import json as _json

_VETO_TELEMETRY = []


def _log_veto(entry):
    log_path = _os.environ.get("MYBOT30_VETO_LOG", "")
    if log_path:
        try:
            with open(log_path, "a", encoding="utf-8") as _f:
                _f.write(_json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        except Exception:
            pass
    _VETO_TELEMETRY.append(entry)


def reset_telemetry():
    global _VETO_TELEMETRY
    _VETO_TELEMETRY = []


def get_telemetry():
    return list(_VETO_TELEMETRY)


def _gs(state, key, default=0):
    """Safe getter for game_state values."""
    v = state.get(key, default)
    if v is None:
        return default
    return v


def _num(state, key):
    return int(_gs(state, key, 0) or 0)


def _stack(state):
    return _num(state, "your_stack")


def _owed(state):
    return _num(state, "amount_owed")


def _pot(state):
    return max(1, _num(state, "pot"))


def _street(state):
    return _gs(state, "street", "preflop")


def _can_check(state):
    return bool(_gs(state, "can_check", False))


def _opponents(state):
    return max(1, _num(state, "opponents_at_table") - 1)


def _position(state):
    dealer = _num(state, "dealer_seat")
    your_seat = _num(state, "your_seat")
    n = _num(state, "opponents_at_table")
    if n <= 2:
        return 0
    rel = (your_seat - dealer) % n
    if rel == 0:
        return 0  # dealer
    if rel >= n - 2:
        return 2  # late
    if rel <= 1:
        return -2  # early
    return -1  # mid


def _facing_bet(state):
    return _owed(state) > 0


def _bet_pct_pot(state):
    owed = _owed(state)
    pot = _pot(state)
    if pot <= 0:
        return 0.0
    return min(1.0, owed / pot)


def _is_reraise_spot(state):
    """We already bet and now facing another raise."""
    n_raises = _num(state, "n_raises_this_street")
    your_bet = _num(state, "your_bet_this_street")
    owed = _owed(state)
    return owed > 0 and your_bet > 0 and n_raises >= 1


def _stack_risk(state, proposed_action):
    """What fraction of stack would we commit with this action."""
    if proposed_action.get("action") == "all_in":
        return 1.0
    amount = _num(proposed_action, "amount")
    stack = max(1, _stack(state))
    return min(1.0, amount / stack)


def _your_cards_str(state):
    cards = state.get("your_cards", [])
    if not cards:
        return ""
    try:
        return "".join(str(c) for c in cards)
    except Exception:
        try:
            return "".join(c.rank + c.suit for c in cards if hasattr(c, 'rank'))
        except Exception:
            return "unknown"


def _paired_board(state):
    community = state.get("community_cards", []) or []
    ranks = set()
    for c in community:
        try:
            ranks.add(str(c.rank) if hasattr(c, 'rank') else str(c)[0])
        except Exception:
            pass
    return len(ranks) < len(community) if community else False


def safety_veto_v0(game_state, baseline_action):
    """Narrow safety veto for MyBot 3.0 Phase 3 v0.

    Only two veto types:
    1. raise_fold_disaster: demote raise → call when re-raise risk is high
    2. catastrophic_loss: demote to fold/check when proportional loss risk is high

    Returns: (action, veto_triggered, veto_reason)
    """
    global _VETO_TELEMETRY
    action_type = baseline_action.get("action", "fold")

    # Only intercept raise / all_in / call — never modify fold/check
    if action_type in ("check", "fold"):
        return baseline_action, False, ""

    stack = _stack(game_state)
    owed = _owed(game_state)
    pot = _pot(game_state)
    street = _street(game_state)
    stack_risk = _stack_risk(game_state, baseline_action)
    reraise = _is_reraise_spot(game_state)
    bet_pct = _bet_pct_pot(game_state)
    can_check = _can_check(game_state)
    opponents = _opponents(game_state)
    paired = _paired_board(game_state)
    position = _position(game_state)

    # Telemetry context (common to all vetoes in this decision)
    _ctx = {
        "hand_id": _gs(game_state, "hand_id", ""),
        "hand_num": _gs(game_state, "hand_num", -1),
        "street": street,
        "pot": pot,
        "owed": owed,
        "stack": stack,
        "stack_risk": round(stack_risk, 2),
        "bet_pct_pot": round(bet_pct, 2),
        "reraise": reraise,
        "opponents": opponents,
        "paired_board": paired,
        "position": position,
        "can_check": can_check,
        "baseline_action": action_type,
        "baseline_amount": _gs(baseline_action, "amount", 0),
    }

    # ── Veto 1: raise_fold_disaster ──
    # Intercept raise/all_in when we face a likely re-raise that would force us off the hand
    if action_type in ("raise", "all_in"):
        disaster_score = 0.0

        # High bet relative to pot → more risk if re-raised
        if bet_pct > 0.35:
            disaster_score += 0.25
        if bet_pct > 0.60:
            disaster_score += 0.20

        # Reraise spot — we already bet and someone raised us
        if reraise:
            disaster_score += 0.35

        # Late street with already-significant pot → folding after raise costs more
        if street in ("turn", "river"):
            disaster_score += 0.15
        if street == "river":
            disaster_score += 0.10

        # High stack risk — committing large fraction
        if stack_risk > 0.30:
            disaster_score += 0.20
        if stack_risk > 0.50:
            disaster_score += 0.15

        # Multi-way increases re-raise probability
        if opponents >= 3:
            disaster_score += 0.10

        # OOP (out of position) is more dangerous for raises
        if position < 0:
            disaster_score += 0.10

        # Require reraise for raise_fold_disaster to trigger (Phase 4.2 telemetry finding)
        rf_threshold = 0.70 if reraise else 0.85
        if disaster_score >= rf_threshold:
            # Demote raise to call only in extreme conditions
            if owed > 0 and owed <= pot * 0.8 and stack >= owed * 2:
                _log_veto({**_ctx, "veto": "raise_fold_disaster", "original": action_type, "fallback": "call", "score": round(disaster_score, 2), "threshold": rf_threshold})
                return {"action": "call"}, True, f"raise_fold_disaster(score={disaster_score:.2f})"
            # Only fold as last resort when stack risk is enormous
            if stack_risk > 0.60 and street == "river" and reraise:
                fb = "check" if can_check else "fold"
                _log_veto({**_ctx, "veto": "raise_fold_disaster", "original": action_type, "fallback": fb, "score": round(disaster_score, 2), "threshold": rf_threshold})
                if can_check:
                    return {"action": "check"}, True, f"raise_fold_disaster(score={disaster_score:.2f}, fallback=check)"
                return {"action": "fold"}, True, f"raise_fold_disaster(score={disaster_score:.2f}, fallback=fold)"

    # ── Veto 2: catastrophic_loss ──
    # Intercept large calls or raises when proportional loss risk is extreme
    if action_type in ("call", "raise", "all_in"):
        cata_score = 0.0

        # High call cost relative to stack
        call_cost = owed if action_type == "call" else (_num(baseline_action, "amount") or owed)
        if stack > 0:
            call_pct = call_cost / stack
            if call_pct > 0.25:
                cata_score += 0.30
            if call_pct > 0.40:
                cata_score += 0.25

        # Big bet facing us (polarized / strong)
        if bet_pct > 0.50:
            cata_score += 0.20
        if bet_pct > 0.80:
            cata_score += 0.15

        # Reraise spot in late street — opponent is very strong
        if reraise and street in ("turn", "river"):
            cata_score += 0.25

        # Paired board + facing bet → hidden full house risk
        if paired and _facing_bet(game_state):
            cata_score += 0.10

        # Multi-way + bet → more likely someone has it
        if opponents >= 3 and _facing_bet(game_state):
            cata_score += 0.10

        # High stack risk with investment already in pot
        already_invested = _num(game_state, "your_bet_this_street") + _num(game_state, "your_bet_total")
        if already_invested > pot * 0.3 and _facing_bet(game_state):
            cata_score += 0.10

        if cata_score >= 0.80 and action_type in ("call", "raise"):
            # Only block calls/raises in extreme proportion scenarios
            if owed > 0 and street in ("turn", "river") and reraise:
                if can_check and owed == 0:
                    _log_veto({**_ctx, "veto": "catastrophic_loss", "original": action_type, "fallback": "check", "score": round(cata_score, 2)})
                    return {"action": "check"}, True, f"catastrophic_loss(score={cata_score:.2f}, fallback=check)"
                if stack > owed * 2:
                    _log_veto({**_ctx, "veto": "catastrophic_loss", "original": action_type, "fallback": "fold", "score": round(cata_score, 2)})
                    return {"action": "fold"}, True, f"catastrophic_loss(score={cata_score:.2f}, fallback=fold)"

        if cata_score >= 0.80 and action_type == "all_in":
            fb = "check" if can_check else "fold"
            _log_veto({**_ctx, "veto": "catastrophic_loss", "original": "all_in", "fallback": fb, "score": round(cata_score, 2), "street": street})
            # Block all-in unless we're very short stacked
            if stack > 15 * (_num(game_state, "big_blind") or 10):
                if can_check:
                    return {"action": "check"}, True, f"catastrophic_loss(score={cata_score:.2f}, all_in_blocked)"
                return {"action": "fold"}, True, f"catastrophic_loss(score={cata_score:.2f}, all_in_blocked)"

    return baseline_action, False, ""
