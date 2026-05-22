import eval7
import math
import random
from collections import defaultdict


RANKS = "23456789TJQKA"
SUITS = "shdc"
RANK_VALUE = {r: i + 2 for i, r in enumerate(RANKS)}
DECK_STRS = [r + s for r in RANKS for s in SUITS]
DECK = [eval7.Card(c) for c in DECK_STRS]
STREET_INDEX = {"preflop": 0, "flop": 1, "turn": 2, "river": 3}
HANDTYPE_STRENGTH = {
    "High Card": 0.10,
    "Pair": 0.34,
    "Two Pair": 0.55,
    "Trips": 0.66,
    "Straight": 0.78,
    "Flush": 0.84,
    "Full House": 0.93,
    "Quads": 0.98,
    "Straight Flush": 1.00,
}
INTENTS = ("fold", "call", "raise_small", "raise_big")


CONFIG = {
    "temperature": 0.62,
    "min_action_prob": 0.015,
    "max_bluff_prob": 0.08,
    "max_raise_prob": 0.34,
    "deterministic_seed_salt": 22001,
    "fold_w_risk": 1.45,
    "fold_w_pressure": 0.80,
    "fold_w_stack_risk": 0.95,
    "fold_w_board_risk": 0.28,
    "fold_w_hand_fragility": 0.55,
    "fold_w_missed_draw": 0.95,
    "fold_w_multiway": 0.35,
    "fold_w_equity": -1.55,
    "fold_w_hand_strength": -1.10,
    "fold_w_position": -0.20,
    "call_w_equity": 1.50,
    "call_w_pot_odds_value": 1.35,
    "call_w_showdown_value": 1.05,
    "call_w_draw_strength": 0.55,
    "call_w_risk": -0.65,
    "call_w_pressure": -0.70,
    "call_w_stack_risk": -0.55,
    "call_w_position": 0.18,
    "call_w_villain_aggression": 0.18,
    "raise_w_value_confidence": 1.75,
    "raise_w_nut_potential": 1.05,
    "raise_w_hand_strength": 0.85,
    "raise_w_fold_equity": 0.48,
    "raise_w_draw_strength": 0.34,
    "raise_w_board_risk": -0.52,
    "raise_w_multiway": -0.48,
    "raise_w_stack_risk": -0.64,
    "raise_w_position": 0.30,
    "raise_w_villain_tightness": 0.28,
    "raise_w_villain_station": -0.34,
    "pf_w_pair": 0.42,
    "pf_w_high_card": 0.34,
    "pf_w_suited": 0.08,
    "pf_w_connected": 0.08,
    "pf_w_gap_penalty": 0.11,
    "pf_w_position": 0.08,
    "pf_w_pressure_penalty": 0.19,
    "pf_w_stack_risk_penalty": 0.18,
    "safety_allin_buffer": 0.055,
    "safety_max_stack_risk_air": 0.22,
    "safety_max_stack_risk_marginal": 0.42,
    "safety_river_missed_draw_pressure": 0.30,
    "safety_min_equity_call_allin": 0.30,
    "safety_min_hand_strength_raise": 0.34,
    "safety_min_draw_strength_raise": 0.42,
    "safety_high_pressure_threshold": 0.55,
    "size_small": 0.38,
    "size_medium": 0.58,
    "size_large": 0.82,
    "size_value_multiplier": 1.18,
    "size_bluff_multiplier": 0.78,
    "size_wet_board_protection": 0.18,
    "size_station_value_boost": 0.12,
    "mc_sims_flop": 42,
    "mc_sims_turn": 54,
    "mc_sims_river": 66,
    "mc_sims_multiway_penalty": 0.32,
    "min_profile_actions": 8,
    "opp_aggression_raise_weight": 1.35,
    "opp_station_call_weight": 1.15,
    "opp_tight_fold_weight": 1.20,
}


def decide(game_state: dict) -> dict:
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        parsed = parse_state(game_state)
        features = extract_features(game_state, parsed, CONFIG)
        profile = build_opponent_profile(game_state, parsed, CONFIG)
        vector = build_decision_vector(features, profile, CONFIG)

        scores = score_actions(vector, features, profile, CONFIG)
        probs = softmax(scores, CONFIG["temperature"])
        raw_intent = sample_action_deterministically(probs, game_state, CONFIG)

        safe_intent = hard_safety_filter(raw_intent, vector, features, profile, CONFIG)
        sized_action = sizing_engine(safe_intent, vector, features, game_state, CONFIG)
        return legalize_action(sized_action, game_state)

    except Exception:
        return {"action": "check"} if game_state.get("can_check") else {"action": "fold"}


def parse_state(state):
    street = str(state.get("street", "preflop") or "preflop").lower()
    street_index = STREET_INDEX.get(street, 0)
    seat = _to_int(state.get("seat_to_act"), 0)
    players = state.get("players") or []
    hero = {}
    for player in players:
        if _to_int(player.get("seat"), -1) == seat:
            hero = player
            break

    active_players = [p for p in players if _player_live(p)]
    opponents = [p for p in active_players if _to_int(p.get("seat"), -1) != seat]
    pot = max(0, _to_int(state.get("pot"), 0))
    owed = max(0, _to_int(state.get("amount_owed"), 0))
    stack = max(0, _to_int(state.get("your_stack"), 0))
    bet_this_street = max(0, _to_int(state.get("your_bet_this_street"), 0))
    current_bet = max(0, _to_int(state.get("current_bet"), 0))
    min_raise_to = max(0, _to_int(state.get("min_raise_to"), current_bet + 100))

    n_players = max(1, len(players))
    position_score = _clamp(seat / max(1, n_players - 1))
    max_total_bet = stack + bet_this_street

    return {
        "street": street,
        "street_index": street_index,
        "seat": seat,
        "hero": hero,
        "players": players,
        "active_players": active_players,
        "opponents": opponents,
        "hole_cards": list(state.get("your_cards") or []),
        "board": list(state.get("community_cards") or []),
        "pot": pot,
        "owed": owed,
        "stack": stack,
        "current_bet": current_bet,
        "min_raise_to": min_raise_to,
        "can_check": bool(state.get("can_check", owed == 0)),
        "bet_this_street": bet_this_street,
        "max_total_bet": max_total_bet,
        "can_raise": stack > 0 and max_total_bet >= min_raise_to,
        "position_score": position_score,
        "is_late_position": position_score >= 0.60,
        "action_log": list(state.get("action_log") or []),
        "match_action_log": list(state.get("match_action_log") or []),
        "hand_id": state.get("hand_id", ""),
    }


def extract_features(state, parsed, cfg):
    pot = parsed["pot"]
    owed = parsed["owed"]
    stack = parsed["stack"]
    street_index = parsed["street_index"]
    opponents = max(1, len(parsed["opponents"]))
    can_check = parsed["can_check"]
    stack_basis = max(1, stack + parsed["bet_this_street"])

    pot_odds = 0.0 if owed <= 0 else owed / max(1.0, pot + owed)
    stack_risk = _clamp(owed / stack_basis)
    pressure = _clamp((pot_odds * 0.72) + (stack_risk * 0.28))
    spr = stack / max(1.0, pot)
    allin_pressure = 1.0 if owed >= stack and owed > 0 else _clamp(stack_risk * 1.15)

    board = parsed["board"]
    hole_cards = parsed["hole_cards"]
    texture = board_texture(board)
    preflop_strength = preflop_strength_score(
        hole_cards, parsed["position_score"], pressure, stack_risk, cfg
    )

    if street_index == 0:
        made_strength = preflop_strength
        draw_strength = preflop_speculative_score(hole_cards)
        equity = preflop_strength
    else:
        made_strength = made_hand_strength(hole_cards, board)
        draw_strength = draw_strength_score(hole_cards, board)
        equity = estimate_equity(state, parsed, cfg, preflop_strength, made_strength)

    overcards_score = overcards_to_board(hole_cards, board)
    board_risk = texture["board_risk"]
    multiway_risk = _clamp((opponents - 1) / 4.0)
    street_risk = _clamp((street_index / 3.0) * (0.45 + 0.55 * board_risk))
    is_river = street_index == 3

    showdown_value = _clamp(0.50 * equity + 0.42 * made_strength + 0.08 * overcards_score)
    nut_potential = _clamp(
        0.48 * made_strength
        + 0.25 * draw_strength
        + 0.17 * equity
        + 0.10 * texture["high_card_score"]
    )
    value_confidence = _clamp(
        0.45 * made_strength
        + 0.34 * equity
        + 0.16 * nut_potential
        - 0.16 * board_risk
        - 0.10 * multiway_risk
    )

    hand_fragility = _clamp(
        0.38 * (1.0 - made_strength)
        + 0.30 * board_risk
        + 0.17 * multiway_risk
        + 0.15 * street_risk
        - 0.18 * nut_potential
    )
    missed_draw_risk = _clamp(
        (1.0 if is_river else 0.0)
        * (0.45 * (1.0 - made_strength) + 0.25 * board_risk + 0.30 * preflop_speculative_score(hole_cards))
        * (1.0 - showdown_value)
    )
    river_risk = _clamp((1.0 if is_river else 0.0) * (0.55 * pressure + 0.45 * board_risk))

    is_allin_facing = owed > 0 and (
        owed >= stack
        or any(
            p.get("is_all_in") and _to_int(p.get("bet_this_street"), 0) >= parsed["current_bet"]
            for p in parsed["opponents"]
        )
    )

    return {
        "street": parsed["street"],
        "street_index": street_index,
        "pot": pot,
        "owed": owed,
        "stack": stack,
        "current_bet": parsed["current_bet"],
        "min_raise_to": parsed["min_raise_to"],
        "can_check": can_check,
        "bet_this_street": parsed["bet_this_street"],
        "active_players": len(parsed["active_players"]),
        "opponents": opponents,
        "position_score": parsed["position_score"],
        "is_late_position": parsed["is_late_position"],
        "is_multiway": opponents > 1,
        "pressure": pressure,
        "pot_odds": _clamp(pot_odds),
        "stack_risk": stack_risk,
        "spr": spr,
        "allin_pressure": allin_pressure,
        "hole_cards": hole_cards,
        "board": board,
        "hand_key": hand_key(hole_cards),
        "preflop_strength": preflop_strength,
        "equity": equity,
        "made_strength": made_strength,
        "draw_strength": draw_strength,
        "showdown_value": showdown_value,
        "hand_fragility": hand_fragility,
        "nut_potential": nut_potential,
        "value_confidence": value_confidence,
        "overcards_score": overcards_score,
        "board_risk": board_risk,
        "flush_risk": texture["flush_risk"],
        "straight_risk": texture["straight_risk"],
        "paired_risk": texture["paired_risk"],
        "monotone_risk": texture["monotone_risk"],
        "high_card_score": texture["high_card_score"],
        "low_connected_score": texture["low_connected_score"],
        "street_risk": street_risk,
        "multiway_risk": multiway_risk,
        "missed_draw_risk": missed_draw_risk,
        "river_risk": river_risk,
        "is_preflop": street_index == 0,
        "is_river": is_river,
        "is_allin_facing": is_allin_facing,
        "can_raise": parsed["can_raise"],
        "has_showdown_value": showdown_value >= 0.38,
    }


def build_decision_vector(features, profile, cfg):
    risk_score = _clamp(
        0.18 * features["pressure"]
        + 0.18 * features["stack_risk"]
        + 0.16 * features["board_risk"]
        + 0.14 * features["hand_fragility"]
        + 0.11 * features["multiway_risk"]
        + 0.10 * features["street_risk"]
        + 0.08 * features["missed_draw_risk"]
        + 0.05 * features["river_risk"]
        - 0.16 * features["equity"]
        - 0.12 * features["made_strength"]
    )
    pot_odds_value = max(0.0, features["equity"] - features["pot_odds"])
    spr_score = _clamp(1.0 - features["spr"] / 12.0)
    fold_equity_proxy = _clamp(
        0.34 * profile["villain_tightness"]
        + 0.22 * features["position_score"]
        + 0.14 * features["board_risk"]
        + 0.10 * features["street_risk"]
        - 0.25 * profile["villain_station"]
        - 0.22 * features["multiway_risk"]
    )

    return {
        "pot_odds": features["pot_odds"],
        "pressure": features["pressure"],
        "stack_risk": features["stack_risk"],
        "spr_score": spr_score,
        "equity": features["equity"],
        "hand_strength": features["made_strength"],
        "draw_strength": features["draw_strength"],
        "showdown_value": features["showdown_value"],
        "hand_fragility": features["hand_fragility"],
        "nut_potential": features["nut_potential"],
        "value_confidence": features["value_confidence"],
        "board_risk": features["board_risk"],
        "flush_risk": features["flush_risk"],
        "straight_risk": features["straight_risk"],
        "paired_risk": features["paired_risk"],
        "high_card_score": features["high_card_score"],
        "street_risk": features["street_risk"],
        "river_risk": features["river_risk"],
        "missed_draw_risk": features["missed_draw_risk"],
        "multiway_risk": features["multiway_risk"],
        "position_score": features["position_score"],
        "villain_aggression": profile["villain_aggression"],
        "villain_station": profile["villain_station"],
        "villain_tightness": profile["villain_tightness"],
        "risk_score": risk_score,
        "pot_odds_value": pot_odds_value,
        "fold_equity_proxy": fold_equity_proxy,
    }


def build_opponent_profile(state, parsed, cfg):
    default = {
        "action_count": 0,
        "villain_aggression": 0.30,
        "villain_station": 0.30,
        "villain_tightness": 0.30,
    }
    hero_id = parsed["hero"].get("bot_id")
    opponent_ids = set()
    opponent_seats = set()
    for player in parsed["opponents"]:
        if player.get("bot_id") is not None:
            opponent_ids.add(player.get("bot_id"))
        opponent_seats.add(_to_int(player.get("seat"), -1))

    logs = parsed["match_action_log"] or parsed["action_log"]
    if not logs:
        return default

    stats = defaultdict(lambda: {"actions": 0, "raise": 0, "call": 0, "fold": 0, "all_in": 0})
    for entry in logs[-200:]:
        bot_id = entry.get("bot_id")
        seat = _to_int(entry.get("seat"), -999)
        if bot_id == hero_id:
            continue
        if opponent_ids and bot_id not in opponent_ids and seat not in opponent_seats:
            continue
        key = bot_id if bot_id is not None else "seat_" + str(seat)
        action = str(entry.get("action", "") or "").lower()
        if action in ("small_blind", "big_blind", "check"):
            continue
        if action not in ("raise", "call", "fold", "all_in"):
            continue
        stats[key]["actions"] += 1
        stats[key][action] += 1

    total_actions = sum(v["actions"] for v in stats.values())
    if total_actions < cfg["min_profile_actions"]:
        return default

    aggression = 0.0
    station = 0.0
    tightness = 0.0
    weighted = 0
    for values in stats.values():
        count = values["actions"]
        if count <= 0:
            continue
        raise_rate = values["raise"] / count
        call_rate = values["call"] / count
        fold_rate = values["fold"] / count
        allin_rate = values["all_in"] / count
        aggression += count * _clamp(
            cfg["opp_aggression_raise_weight"] * raise_rate + 0.75 * allin_rate
        )
        station += count * _clamp(cfg["opp_station_call_weight"] * call_rate - 0.25 * fold_rate)
        tightness += count * _clamp(cfg["opp_tight_fold_weight"] * fold_rate + 0.15 * (1.0 - call_rate))
        weighted += count

    if weighted <= 0:
        return default
    return {
        "action_count": total_actions,
        "villain_aggression": _clamp(aggression / weighted),
        "villain_station": _clamp(station / weighted),
        "villain_tightness": _clamp(tightness / weighted),
    }


def score_actions(vector, features, profile, cfg):
    risk_score = vector["risk_score"]
    fold_score = (
        cfg["fold_w_risk"] * risk_score
        + cfg["fold_w_pressure"] * vector["pressure"]
        + cfg["fold_w_stack_risk"] * vector["stack_risk"]
        + cfg["fold_w_board_risk"] * vector["board_risk"]
        + cfg["fold_w_hand_fragility"] * vector["hand_fragility"]
        + cfg["fold_w_missed_draw"] * vector["missed_draw_risk"]
        + cfg["fold_w_multiway"] * vector["multiway_risk"]
        + cfg["fold_w_equity"] * vector["equity"]
        + cfg["fold_w_hand_strength"] * vector["hand_strength"]
        + cfg["fold_w_position"] * vector["position_score"]
    )
    call_score = (
        cfg["call_w_equity"] * vector["equity"]
        + cfg["call_w_pot_odds_value"] * vector["pot_odds_value"]
        + cfg["call_w_showdown_value"] * vector["showdown_value"]
        + cfg["call_w_draw_strength"] * vector["draw_strength"]
        + cfg["call_w_risk"] * risk_score
        + cfg["call_w_pressure"] * vector["pressure"]
        + cfg["call_w_stack_risk"] * vector["stack_risk"]
        + cfg["call_w_position"] * vector["position_score"]
        + cfg["call_w_villain_aggression"] * vector["villain_aggression"]
    )
    raise_base = (
        cfg["raise_w_value_confidence"] * vector["value_confidence"]
        + cfg["raise_w_nut_potential"] * vector["nut_potential"]
        + cfg["raise_w_hand_strength"] * vector["hand_strength"]
        + cfg["raise_w_fold_equity"] * vector["fold_equity_proxy"]
        + cfg["raise_w_draw_strength"] * vector["draw_strength"]
        + cfg["raise_w_board_risk"] * vector["board_risk"]
        + cfg["raise_w_multiway"] * vector["multiway_risk"]
        + cfg["raise_w_stack_risk"] * vector["stack_risk"]
        + cfg["raise_w_position"] * vector["position_score"]
        + cfg["raise_w_villain_tightness"] * vector["villain_tightness"]
        + cfg["raise_w_villain_station"] * vector["villain_station"]
    )

    if features["can_check"]:
        fold_score -= 2.75
        call_score += 0.35
    if not features["can_raise"]:
        raise_base -= 3.0
    if vector["value_confidence"] < 0.42 and vector["draw_strength"] < 0.40:
        raise_base -= 0.85 * (1.0 - cfg["max_bluff_prob"])

    raise_small_score = raise_base + 0.15 * vector["fold_equity_proxy"] - 0.10 * vector["risk_score"]
    raise_big_score = (
        raise_base
        + 0.42 * vector["value_confidence"]
        + 0.28 * vector["nut_potential"]
        - 0.34 * vector["board_risk"]
        - 0.24 * vector["multiway_risk"]
        - 0.20 * vector["stack_risk"]
    )

    return {
        "fold": fold_score,
        "call": call_score,
        "raise_small": raise_small_score,
        "raise_big": raise_big_score,
    }


def softmax(scores, temperature):
    temp = max(0.05, float(temperature or 1.0))
    values = {k: float(scores.get(k, -99.0)) / temp for k in INTENTS}
    max_value = max(values.values())
    exps = {k: math.exp(max(-60.0, min(60.0, v - max_value))) for k, v in values.items()}
    total = max(1e-12, sum(exps.values()))
    probs = {k: exps[k] / total for k in INTENTS}
    probs = _apply_min_probability(probs, CONFIG["min_action_prob"])
    probs = _cap_probability_group(probs, ("raise_small", "raise_big"), CONFIG["max_raise_prob"])
    return _renormalize(probs)


def sample_action_deterministically(probs, state, cfg):
    seed = stable_seed(state, cfg, "action")
    rng = random.Random(seed)
    roll = rng.random()
    cumulative = 0.0
    for intent in INTENTS:
        cumulative += probs.get(intent, 0.0)
        if roll <= cumulative:
            return intent
    return "call"


def hard_safety_filter(raw_intent, vector, features, profile, cfg):
    intent = raw_intent if raw_intent in INTENTS else "call"

    if intent == "fold" and features["can_check"]:
        return "call"

    if intent.startswith("raise") and not features["can_raise"]:
        return fallback_non_raise(vector, features)

    if features["is_allin_facing"]:
        required = features["pot_odds"] + cfg["safety_allin_buffer"]
        equity_floor = max(required, cfg["safety_min_equity_call_allin"])
        if vector["equity"] < equity_floor and vector["hand_strength"] < 0.72:
            return "call" if features["can_check"] else "fold"

    if (
        features["is_river"]
        and vector["missed_draw_risk"] > 0.48
        and vector["showdown_value"] < 0.30
        and vector["pressure"] > cfg["safety_river_missed_draw_pressure"]
    ):
        return "call" if features["can_check"] else "fold"

    air = vector["hand_strength"] < 0.22 and vector["draw_strength"] < 0.28
    marginal = vector["showdown_value"] < 0.42 and vector["hand_strength"] < 0.45
    if air and vector["stack_risk"] > cfg["safety_max_stack_risk_air"]:
        return "call" if features["can_check"] else "fold"
    if marginal and vector["stack_risk"] > cfg["safety_max_stack_risk_marginal"]:
        return "call" if features["can_check"] else "fold"

    if intent.startswith("raise"):
        low_raise_quality = (
            vector["hand_strength"] < cfg["safety_min_hand_strength_raise"]
            and vector["draw_strength"] < cfg["safety_min_draw_strength_raise"]
        )
        if low_raise_quality:
            return fallback_non_raise(vector, features)
        if (
            intent == "raise_big"
            and vector["value_confidence"] < 0.58
            and vector["nut_potential"] < 0.58
        ):
            return "raise_small"
        if (
            vector["multiway_risk"] > 0.25
            and vector["board_risk"] > 0.62
            and vector["value_confidence"] < 0.54
        ):
            return fallback_non_raise(vector, features)
        if vector["pressure"] > cfg["safety_high_pressure_threshold"] and vector["equity"] < features["pot_odds"]:
            return fallback_non_raise(vector, features)

    return intent


def sizing_engine(intent, vector, features, state, cfg):
    if intent == "fold":
        return {"action": "check"} if features["can_check"] else {"action": "fold"}
    if intent == "call":
        return {"action": "check"} if features["can_check"] else {"action": "call"}
    if not intent.startswith("raise") or not features["can_raise"]:
        return {"action": "check"} if features["can_check"] else {"action": "call"}

    pot = max(1, features["pot"])
    owed = max(0, features["owed"])
    current_bet = max(0, features["current_bet"])
    min_raise_to = max(0, features["min_raise_to"])
    stack = max(0, features["stack"])
    already = max(0, features["bet_this_street"])
    max_total = stack + already
    if stack <= 0 or max_total < min_raise_to:
        return {"action": "check"} if features["can_check"] else {"action": "call"}

    if intent == "raise_small":
        frac = cfg["size_small"] + (cfg["size_medium"] - cfg["size_small"]) * vector["value_confidence"]
    else:
        frac = cfg["size_large"]

    value_line = vector["value_confidence"] >= 0.55 or vector["hand_strength"] >= 0.58
    bluff_line = not value_line and vector["fold_equity_proxy"] > 0.34
    if value_line:
        frac *= 1.0 + (cfg["size_value_multiplier"] - 1.0) * vector["value_confidence"]
        frac += cfg["size_wet_board_protection"] * vector["board_risk"]
        frac += cfg["size_station_value_boost"] * vector["villain_station"]
    elif bluff_line:
        frac *= cfg["size_bluff_multiplier"]

    effective_pot = pot + owed
    target = current_bet + int(effective_pot * max(0.20, frac))
    target = max(min_raise_to, target)
    if target >= max_total or (target - already) >= stack:
        return {"action": "all_in"}
    return {"action": "raise", "amount": int(target)}


def legalize_action(action, state):
    act = str((action or {}).get("action", "fold") or "fold").lower()
    owed = max(0, _to_int(state.get("amount_owed"), 0))
    can_check = bool(state.get("can_check", owed == 0))
    stack = max(0, _to_int(state.get("your_stack"), 0))
    already = max(0, _to_int(state.get("your_bet_this_street"), 0))
    min_raise_to = max(0, _to_int(state.get("min_raise_to"), 0))
    max_total = stack + already

    if act == "fold":
        return {"action": "check"} if can_check else {"action": "fold"}
    if act == "check":
        return {"action": "check"} if can_check else {"action": "call"}
    if act == "call":
        return {"action": "check"} if can_check else {"action": "call"}
    if act == "all_in":
        if stack <= 0:
            return {"action": "check"} if can_check else {"action": "call"}
        return {"action": "all_in"}
    if act == "raise":
        amount = _to_int(action.get("amount"), 0)
        if stack <= 0 or max_total < min_raise_to:
            return {"action": "check"} if can_check else {"action": "call"}
        amount = max(min_raise_to, amount)
        if amount >= max_total or amount - already >= stack:
            return {"action": "all_in"}
        return {"action": "raise", "amount": int(amount)}
    return {"action": "check"} if can_check else {"action": "fold"}


def estimate_equity(state, parsed, cfg, preflop_strength, made_strength):
    hole = parsed["hole_cards"]
    board = parsed["board"]
    if len(hole) != 2:
        return _clamp(made_strength or preflop_strength)
    if len(board) < 3:
        return preflop_strength

    hero_cards = card_objects(hole)
    board_cards = card_objects(board)
    if len(hero_cards) != 2 or len(board_cards) != len(board):
        return _clamp(0.55 * made_strength + 0.45 * preflop_strength)

    known = set(hole + board)
    deck = [card for name, card in zip(DECK_STRS, DECK) if name not in known]
    opponents = max(1, len(parsed["opponents"]))
    need = opponents * 2 + max(0, 5 - len(board_cards))
    if len(deck) < need:
        return _clamp(made_strength)

    if len(board_cards) == 3:
        sims = cfg["mc_sims_flop"]
    elif len(board_cards) == 4:
        sims = cfg["mc_sims_turn"]
    else:
        sims = cfg["mc_sims_river"]
    sims = max(12, int(sims / (1.0 + cfg["mc_sims_multiway_penalty"] * max(0, opponents - 1))))

    rng = random.Random(stable_seed(state, cfg, "equity"))
    total = 0.0
    for _ in range(sims):
        available = list(deck)
        opp_hands = []
        for _opp in range(opponents):
            hand = []
            for _card in range(2):
                idx = rng.randrange(len(available))
                hand.append(available.pop(idx))
            opp_hands.append(hand)
        runout = list(board_cards)
        while len(runout) < 5:
            idx = rng.randrange(len(available))
            runout.append(available.pop(idx))

        hero_score = eval7.evaluate(hero_cards + runout)
        opp_scores = [eval7.evaluate(hand + runout) for hand in opp_hands]
        best_opp = max(opp_scores)
        if hero_score > best_opp:
            total += 1.0
        elif hero_score == best_opp:
            ties = 1 + sum(1 for score in opp_scores if score == hero_score)
            total += 1.0 / ties

    return _clamp(total / max(1, sims))


def preflop_strength_score(cards, position_score, pressure, stack_risk, cfg):
    if len(cards) != 2:
        return 0.0
    a = rank_value(cards[0])
    b = rank_value(cards[1])
    if a <= 0 or b <= 0:
        return 0.0
    hi = max(a, b)
    lo = min(a, b)
    pair = 1.0 if hi == lo else 0.0
    pair_strength = pair * (0.45 + 0.55 * ((hi - 2) / 12.0))
    high_card = ((hi - 2) / 12.0) * 0.68 + ((lo - 2) / 12.0) * 0.32
    suited = 1.0 if len(cards[0]) > 1 and len(cards[1]) > 1 and cards[0][1] == cards[1][1] else 0.0
    gap = max(0, hi - lo - 1)
    connected = _clamp(1.0 - gap / 4.0)
    wheel_bonus = 0.04 if hi == 14 and lo <= 5 else 0.0

    score = (
        cfg["pf_w_pair"] * pair_strength
        + cfg["pf_w_high_card"] * high_card
        + cfg["pf_w_suited"] * suited
        + cfg["pf_w_connected"] * connected
        + cfg["pf_w_position"] * position_score
        + wheel_bonus
        - cfg["pf_w_gap_penalty"] * min(1.0, gap / 5.0)
        - cfg["pf_w_pressure_penalty"] * pressure
        - cfg["pf_w_stack_risk_penalty"] * stack_risk
    )
    return _clamp(0.16 + score)


def preflop_speculative_score(cards):
    if len(cards) != 2:
        return 0.0
    a = rank_value(cards[0])
    b = rank_value(cards[1])
    if a <= 0 or b <= 0:
        return 0.0
    hi = max(a, b)
    lo = min(a, b)
    suited = 1.0 if cards[0][1] == cards[1][1] else 0.0
    gap = max(0, hi - lo - 1)
    connected = _clamp(1.0 - gap / 4.0)
    pair = 0.25 if hi == lo else 0.0
    return _clamp(0.42 * suited + 0.38 * connected + 0.20 * pair)


def made_hand_strength(hole, board):
    cards = card_objects(list(hole) + list(board))
    if len(cards) < 5:
        return 0.0
    try:
        score = eval7.evaluate(cards)
        handtype = str(eval7.handtype(score))
        base = HANDTYPE_STRENGTH.get(handtype, 0.0)
    except Exception:
        return 0.0
    ranks = sorted([rank_value(c) for c in list(hole) + list(board) if rank_value(c) > 0], reverse=True)
    kicker = (sum(ranks[:2]) / 28.0) if ranks else 0.0
    return _clamp(base + 0.05 * kicker)


def draw_strength_score(hole, board):
    if len(board) >= 5 or len(hole) != 2:
        return 0.0
    cards = list(hole) + list(board)
    suits = defaultdict(int)
    hero_suits = set()
    for card in hole:
        if len(card) > 1:
            hero_suits.add(card[1])
    for card in cards:
        if len(card) > 1:
            suits[card[1]] += 1
    flush_draw = 0.0
    for suit, count in suits.items():
        if suit in hero_suits:
            if count >= 4:
                flush_draw = max(flush_draw, 0.70)
            elif count == 3:
                flush_draw = max(flush_draw, 0.28)

    ranks = [rank_value(c) for c in cards if rank_value(c) > 0]
    straight_draw = straight_draw_value(ranks)
    overcards = overcards_to_board(hole, board)
    return _clamp(0.52 * flush_draw + 0.38 * straight_draw + 0.10 * overcards)


def board_texture(board):
    if not board:
        return {
            "board_risk": 0.0,
            "flush_risk": 0.0,
            "straight_risk": 0.0,
            "paired_risk": 0.0,
            "monotone_risk": 0.0,
            "high_card_score": 0.0,
            "low_connected_score": 0.0,
        }

    ranks = [rank_value(c) for c in board if rank_value(c) > 0]
    suits = defaultdict(int)
    for card in board:
        if len(card) > 1:
            suits[card[1]] += 1
    max_suit = max(suits.values()) if suits else 0
    flush_risk = 0.0
    if len(board) >= 3:
        flush_risk = {3: 0.72, 4: 0.92, 5: 1.0}.get(max_suit, 0.35 if max_suit == 2 else 0.0)
    monotone_risk = 1.0 if len(board) >= 3 and max_suit >= len(board) else (0.70 if max_suit >= 4 else 0.0)
    straight_risk = board_straight_risk(ranks)
    paired_risk = paired_board_risk(ranks)
    high_card_score = _clamp((max(ranks) - 2) / 12.0) if ranks else 0.0
    low_connected_score = _clamp((1.0 - high_card_score) * straight_risk)
    board_risk = _clamp(
        0.34 * flush_risk
        + 0.32 * straight_risk
        + 0.18 * paired_risk
        + 0.10 * monotone_risk
        + 0.06 * low_connected_score
    )
    return {
        "board_risk": board_risk,
        "flush_risk": flush_risk,
        "straight_risk": straight_risk,
        "paired_risk": paired_risk,
        "monotone_risk": monotone_risk,
        "high_card_score": high_card_score,
        "low_connected_score": low_connected_score,
    }


def straight_draw_value(ranks):
    unique = set(ranks)
    if 14 in unique:
        unique.add(1)
    best = 0.0
    for start in range(1, 11):
        window = set(range(start, start + 5))
        count = len(window & unique)
        if count >= 5:
            best = max(best, 0.18)
        elif count == 4:
            best = max(best, 0.75)
        elif count == 3:
            best = max(best, 0.32)
    return _clamp(best)


def board_straight_risk(ranks):
    unique = set(ranks)
    if 14 in unique:
        unique.add(1)
    best = 0.0
    for start in range(1, 11):
        window = set(range(start, start + 5))
        count = len(window & unique)
        if count >= 5:
            best = max(best, 1.0)
        elif count == 4:
            best = max(best, 0.82)
        elif count == 3:
            best = max(best, 0.42)
    return _clamp(best)


def paired_board_risk(ranks):
    counts = defaultdict(int)
    for rank in ranks:
        counts[rank] += 1
    if not counts:
        return 0.0
    max_count = max(counts.values())
    pairs = sum(1 for value in counts.values() if value >= 2)
    if max_count >= 4:
        return 1.0
    if max_count == 3:
        return 0.82
    if pairs >= 2:
        return 0.68
    if pairs == 1:
        return 0.45
    return 0.0


def overcards_to_board(hole, board):
    if not hole:
        return 0.0
    board_ranks = [rank_value(c) for c in board if rank_value(c) > 0]
    if not board_ranks:
        ranks = [rank_value(c) for c in hole if rank_value(c) > 0]
        return _clamp(sum((r - 2) / 12.0 for r in ranks) / max(1, len(ranks)))
    board_high = max(board_ranks)
    over = sum(1 for c in hole if rank_value(c) > board_high)
    return _clamp(over / 2.0)


def hand_key(cards):
    if len(cards) != 2:
        return ""
    a = rank_value(cards[0])
    b = rank_value(cards[1])
    if a <= 0 or b <= 0:
        return ""
    ranks = sorted([cards[0][0], cards[1][0]], key=lambda r: RANK_VALUE.get(r, 0), reverse=True)
    if ranks[0] == ranks[1]:
        return ranks[0] + ranks[1]
    suffix = "s" if len(cards[0]) > 1 and len(cards[1]) > 1 and cards[0][1] == cards[1][1] else "o"
    return ranks[0] + ranks[1] + suffix


def fallback_non_raise(vector, features):
    if features["can_check"]:
        return "call"
    if vector["pot_odds_value"] > 0.03 or vector["showdown_value"] > 0.45:
        return "call"
    return "fold"


def stable_seed(state, cfg, label):
    text = (
        str(cfg.get("deterministic_seed_salt", 0))
        + "|"
        + str(label)
        + "|"
        + str(state.get("hand_id", ""))
        + "|"
        + str(state.get("seat_to_act", ""))
        + "|"
        + str(state.get("street", ""))
        + "|"
        + str(len(state.get("action_log") or []))
        + "|"
        + "".join(state.get("your_cards") or [])
        + "|"
        + "".join(state.get("community_cards") or [])
    )
    value = 2166136261
    for ch in text:
        value = ((value ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return value & 0x7FFFFFFF


def card_objects(cards):
    out = []
    for card in cards:
        try:
            out.append(eval7.Card(card))
        except Exception:
            return []
    return out


def rank_value(card):
    if not card:
        return 0
    return RANK_VALUE.get(str(card)[0], 0)


def _apply_min_probability(probs, floor):
    floor = max(0.0, min(0.08, float(floor or 0.0)))
    raised = {k: max(floor, probs.get(k, 0.0)) for k in INTENTS}
    return _renormalize(raised)


def _cap_probability_group(probs, keys, cap):
    cap = _clamp(float(cap or 1.0))
    group_total = sum(probs.get(k, 0.0) for k in keys)
    if group_total <= cap or group_total <= 0:
        return probs
    scale = cap / group_total
    capped = dict(probs)
    removed = 0.0
    for key in keys:
        old = capped.get(key, 0.0)
        capped[key] = old * scale
        removed += old - capped[key]
    receivers = [k for k in INTENTS if k not in keys]
    receiver_total = sum(capped.get(k, 0.0) for k in receivers)
    if receiver_total <= 0:
        share = removed / max(1, len(receivers))
        for key in receivers:
            capped[key] = capped.get(key, 0.0) + share
    else:
        for key in receivers:
            capped[key] = capped.get(key, 0.0) + removed * (capped.get(key, 0.0) / receiver_total)
    return capped


def _renormalize(probs):
    total = sum(max(0.0, probs.get(k, 0.0)) for k in INTENTS)
    if total <= 0:
        return {"fold": 0.0, "call": 1.0, "raise_small": 0.0, "raise_big": 0.0}
    return {k: max(0.0, probs.get(k, 0.0)) / total for k in INTENTS}


def _player_live(player):
    state = str(player.get("state", "") or "").lower()
    return not player.get("is_folded", False) and state != "folded" and state != "busted"


def _to_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


def _clamp(value, low=0.0, high=1.0):
    try:
        value = float(value)
    except Exception:
        value = low
    if value < low:
        return low
    if value > high:
        return high
    return value
