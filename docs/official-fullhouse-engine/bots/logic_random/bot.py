"""Uniform random legal-action bot for baseline comparisons."""

import random

BOT_NAME = "LogicRandom"

_RNG = random.Random(20260517)


def decide(state: dict) -> dict:
    """Choose uniformly from simple legal action types, with random raise sizing."""
    try:
        if state.get("type") == "warmup":
            return {"action": "check"}

        actions = [{"action": "fold"}, {"action": "call"}, {"action": "all_in"}]
        if state.get("can_check", False):
            actions.append({"action": "check"})

        stack = _num(state, "your_stack")
        already = _num(state, "your_bet_this_street")
        min_raise_to = _num(state, "min_raise_to")
        max_total = stack + already
        if stack > 0 and max_total > min_raise_to:
            amount = _RNG.randint(max(1, min_raise_to), max_total)
            actions.append({"action": "raise", "amount": amount})

        choice = _RNG.choice(actions)
        if choice.get("action") == "raise":
            return {"action": "raise", "amount": int(choice["amount"])}
        return dict(choice)
    except Exception:
        return {"action": "check"} if state.get("can_check") else {"action": "fold"}


def _num(state, key):
    try:
        return int(state.get(key, 0) or 0)
    except Exception:
        return 0
