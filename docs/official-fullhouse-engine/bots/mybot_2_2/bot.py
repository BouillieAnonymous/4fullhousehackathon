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
    "size_medium": 0.46,
    "size_large": 0.66,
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
    "pot_odds_buffer_normal": 0.08,
    "pot_odds_buffer_multiway": 0.05,
    "pot_odds_buffer_turn_river": 0.04,
    "variance_c": 0.025,
    "safety_large_call_risk": 0.25,
    "safety_large_call_min_margin": 0.03,
    "safety_large_call_min_showdown": 0.48,
    "safety_stack_preservation_high": 0.32,
    "safety_stack_preservation_medium": 0.20,
    "villain_range_raise_base": 0.58,
    "villain_range_allin_base": 0.92,
    "villain_range_turn_multiplier": 1.18,
    "villain_range_river_multiplier": 1.38,
    "villain_range_multiway_boost": 0.12,
    "villain_range_large_bet_boost": 0.18,
    "villain_range_unknown_caution": 0.08,
    "board_only_penalty": 0.45,
    "private_contribution_bonus": 0.35,
    "board_lock_threshold": 0.70,
    "fold_w_fold_pressure": 1.25,
    "fold_w_effective_call_risk": 1.15,
    "fold_w_stack_preservation": 1.05,
    "fold_w_villain_range": 0.95,
    "fold_w_multiway_board_pressure": 1.05,
    "fold_w_board_only": 0.75,
    "fold_w_equity_margin": -1.25,
    "call_w_confidence": 1.35,
    "call_w_equity_margin": 1.45,
    "call_w_effective_call_risk": -1.15,
    "call_w_villain_range": -0.85,
    "call_w_multiway_board_pressure": -0.85,
    "raise_w_confidence": 1.25,
    "raise_w_private_contribution": 0.85,
    "raise_w_board_lock": -0.90,
    "raise_w_multiway_board_pressure": -0.85,
    "raise_w_stack_preservation": -0.80,
    "safety_villain_range_narrow": 0.72,
    "safety_min_made_vs_strong_range": 0.62,
    "safety_multiway_board_pressure": 0.48,
    "safety_multiway_min_value": 0.56,
    "safety_board_only_strength": 0.72,
    "safety_private_contribution_min": 0.28,
    "safety_board_only_pressure": 0.30,
    "v21_bet_base_flop": 0.38,
    "v21_bet_base_turn": 0.48,
    "v21_bet_base_river": 0.58,
    "v21_raise_base": 0.68,
    "v21_threebet_base": 0.78,
    "v21_allin_base": 0.92,
    "v21_large_bet_threshold": 0.75,
    "v21_large_bet_boost": 0.10,
    "v21_halfpot_max_narrowness_flop": 0.65,
    "v21_halfpot_max_narrowness_turn": 0.78,
    "v21_halfpot_max_narrowness_river": 0.88,
    "v21_strong_hand_protection_weight": 0.58,
    "v21_strong_hand_fold_discount": 1.15,
    "v21_strong_hand_call_bonus": 0.85,
    "v21_strong_hand_min_value": 0.72,
    "v21_strong_hand_min_private": 0.70,
    "v21_strong_hand_min_made": 0.72,
    "v21_raise_cap_low_confidence": 0.05,
    "v21_raise_cap_board_only": 0.03,
    "v21_raise_big_cap_board_lock": 0.02,
    "v21_fold_cap_strong_value": 0.08,
    "v21_fold_cap_medium_value": 0.18,
    "v21_fold_w_strong_hand_protection": -1.25,
    "v21_call_w_strong_hand_protection": 0.95,
    "v21_raise_w_low_confidence_penalty": -0.85,
    "v21_raise_commitment_medium": 0.22,
    "v21_raise_commitment_high": 0.35,
    "v21_raise_commitment_extreme": 0.52,
    "v21_raise_cost_medium": 0.18,
    "v21_raise_cost_high": 0.30,
    "v21_raise_cost_extreme": 0.45,
    "v21_post_raise_spr_low": 1.2,
    "v21_post_raise_spr_medium": 2.2,
    "v21_min_value_for_high_commit_raise": 0.68,
    "v21_min_private_for_high_commit_raise": 0.62,
    "v21_min_nut_for_high_commit_raise": 0.55,
    "v21_min_equity_margin_for_high_commit_raise": 0.06,
    "v21_min_value_for_extreme_commit_raise": 0.78,
    "v21_min_private_for_extreme_commit_raise": 0.72,
    "v21_min_nut_for_extreme_commit_raise": 0.68,
    "v21_min_equity_margin_for_extreme_commit_raise": 0.10,
    "v21_reraise_commit_penalty": 1.25,
    "v21_preflop_pair_reraise_caution": 0.85,
    "v21_postflop_raise_fold_penalty": 1.10,
    "v21_raise_commitment_score_penalty": 1.15,
    "v21_raise_big_commitment_score_penalty": 1.45,
    "v21_raise_cap_high_commit": 0.08,
    "v21_raise_cap_extreme_commit": 0.03,
    "v21_raise_big_cap_high_commit": 0.02,
    "v21_non_allin_raise_max_commitment": 0.55,
    "v21_jam_or_fold_commitment": 0.70,
    "v21_min_raise_confidence_high_commit": 0.62,
    "v21_min_raise_confidence_extreme_commit": 0.76,
    "v22_catastrophic_loss_weight": 1.20,
    "v22_catastrophic_loss_fold_weight": 1.30,
    "v22_catastrophic_loss_call_penalty": 1.10,
    "v22_catastrophic_loss_raise_penalty": 1.35,
    "v22_catastrophic_loss_threshold": 0.68,
    "v22_catastrophic_loss_strong_hand_discount": 0.55,
    "v22_raise_fold_disaster_weight": 1.25,
    "v22_raise_fold_disaster_threshold": 0.58,
    "v22_raise_fold_disaster_big_threshold": 0.50,
    "v22_raise_fold_disaster_raise_penalty": 1.45,
    "v22_shared_board_trap_weight": 1.10,
    "v22_shared_board_trap_threshold": 0.55,
    "v22_shared_board_trap_raise_cap": 0.02,
    "v22_line_escalation_weight": 0.85,
    "v22_delayed_aggression_weight": 0.65,
    "v22_multiway_raise_strength_weight": 0.75,
    "v22_river_polarization_weight": 1.00,
    "v22_river_big_bet_threshold": 0.70,
    "v22_river_required_margin": 0.10,
    "v22_all_in_call_risk_weight": 1.20,
    "v22_all_in_required_margin": 0.14,
    "v22_all_in_min_strong_hand": 0.76,
    "v22_thin_value_overplay_weight": 0.90,
    "v22_thin_value_overplay_threshold": 0.58,
    "v22_thin_value_raise_cap": 0.04,
}


def decide(game_state: dict) -> dict:
    try:
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        parsed = parse_state(game_state)

        table_context = build_table_action_context_v21(game_state, parsed, CONFIG)
        price_context = build_price_context_v21(parsed, table_context, CONFIG)
        hand_features = build_hand_features_v21(game_state, parsed, table_context, price_context, CONFIG)
        board_features = build_board_features_v21(parsed, hand_features, table_context, CONFIG)
        profile = build_opponent_profile(game_state, parsed, CONFIG)
        villain_range = build_villain_range_context_v21(
            game_state, parsed, table_context, board_features, profile, CONFIG
        )
        raise_commitment = build_raise_commitment_context_v21(
            parsed,
            price_context,
            hand_features,
            board_features,
            table_context,
            villain_range,
            CONFIG,
        )
        line_escalation = build_line_escalation_context_v22(
            game_state, parsed, table_context, profile, CONFIG
        )
        disaster_risk = build_disaster_risk_context_v22(
            parsed,
            table_context,
            price_context,
            hand_features,
            board_features,
            villain_range,
            raise_commitment,
            line_escalation,
            CONFIG,
        )

        vector = build_decision_vector_v22(
            parsed=parsed,
            table_context=table_context,
            price_context=price_context,
            hand_features=hand_features,
            board_features=board_features,
            profile=profile,
            villain_range=villain_range,
            raise_commitment=raise_commitment,
            line_escalation=line_escalation,
            disaster_risk=disaster_risk,
            cfg=CONFIG,
        )

        scores = score_actions_v22(vector, CONFIG)
        probs = softmax(scores, CONFIG["temperature"])
        probs = apply_v22_probability_caps(probs, vector, CONFIG)
        raw_intent = sample_action_deterministically(probs, game_state, CONFIG)

        safe_intent = hard_safety_filter_v22(raw_intent, vector, parsed, CONFIG)
        sized_action = sizing_engine(safe_intent, vector, parsed, game_state, CONFIG)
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


def build_table_action_context_v21(state, parsed, cfg):
    actions = list(parsed.get("action_log") or state.get("action_log") or [])
    hero_seat = parsed["seat"]
    pot = max(1, parsed["pot"])
    owed = parsed["owed"]
    current_bet = parsed["current_bet"]
    street_index = parsed["street_index"]
    recent_actions = actions[-14:]
    street_actions = [a for a in actions if str(a.get("street", "")).lower() == parsed["street"]]
    if not street_actions:
        street_actions = [
            a for a in recent_actions
            if str(a.get("action", "")).lower() not in ("small_blind", "big_blind")
        ]

    num_bettors = 0
    num_callers = 0
    num_raisers = 0
    hand_aggressors = set()
    last_aggressor = None
    was_pf_aggressor = False
    hero_aggressive_preflop = False

    for entry in actions:
        act = str(entry.get("action", "") or "").lower()
        seat = _to_int(entry.get("seat"), -1)
        if act in ("raise", "bet", "all_in"):
            hand_aggressors.add(seat)
            if seat == hero_seat and parsed["street_index"] == 0:
                hero_aggressive_preflop = True

    for entry in street_actions:
        act = str(entry.get("action", "") or "").lower()
        seat = _to_int(entry.get("seat"), -1)
        if act in ("raise", "bet", "all_in"):
            num_bettors += 1
            if act in ("raise", "all_in"):
                num_raisers += 1
            if seat != hero_seat:
                last_aggressor = entry
        elif act == "call":
            num_callers += 1

    if parsed["street_index"] > 0:
        for entry in actions:
            act = str(entry.get("action", "") or "").lower()
            if act in ("raise", "bet", "all_in") and _to_int(entry.get("seat"), -1) == hero_seat:
                hero_aggressive_preflop = True
                break
    was_pf_aggressor = hero_aggressive_preflop

    last_action = ""
    last_amount = 0
    last_seat = None
    if last_aggressor:
        last_action = str(last_aggressor.get("action", "") or "").lower()
        last_amount = max(0, _to_int(last_aggressor.get("amount"), 0))
        last_seat = _to_int(last_aggressor.get("seat"), -1)

    facing_bet = owed > 0
    facing_raise = facing_bet and (num_raisers > 0 or current_bet > parsed["bet_this_street"])
    facing_3bet_or_more = facing_bet and num_raisers >= 2
    bet_pct_pot = _clamp(current_bet / pot)

    street_action_pressure = _clamp(
        (0.30 if facing_bet else 0.0)
        + 0.28 * bet_pct_pot
        + 0.16 * min(1.0, num_raisers / 2.0)
        + 0.12 * min(1.0, num_callers / 3.0)
        + 0.14 * (street_index / 3.0)
    )
    opponents = max(1, len(parsed["opponents"]))
    multiway_pressure_risk = _clamp(
        (0.28 if opponents > 1 else 0.0)
        + (0.24 if facing_bet else 0.0)
        + (0.18 if facing_raise else 0.0)
        + 0.15 * min(1.0, num_callers / 3.0)
        + 0.15 * min(1.0, num_raisers / 2.0)
    )

    return {
        "active_players": len(parsed["active_players"]),
        "opponents": opponents,
        "is_multiway": opponents > 1,
        "num_bettors_this_street": num_bettors,
        "num_callers_this_street": num_callers,
        "num_raisers_this_street": num_raisers,
        "num_aggressors_this_hand": len([s for s in hand_aggressors if s != hero_seat]),
        "was_pf_aggressor": was_pf_aggressor,
        "facing_bet": facing_bet,
        "facing_raise": facing_raise,
        "facing_3bet_or_more": facing_3bet_or_more,
        "last_aggressor_seat": last_seat,
        "last_aggressor_action": last_action,
        "last_aggressor_amount": last_amount,
        "last_aggressor_bet_pct_pot": bet_pct_pot if last_aggressor else 0.0,
        "street_action_pressure": street_action_pressure,
        "multiway_pressure_risk": multiway_pressure_risk,
    }


def build_price_context_v21(parsed, table_context, cfg):
    pot = parsed["pot"]
    owed = parsed["owed"]
    stack = parsed["stack"]
    can_check = parsed["can_check"] or owed <= 0
    if can_check:
        pot_odds = 0.0
        effective_call_risk = 0.0
        call_commitment = 0.0
        required_equity_base = 0.0
    else:
        pot_odds = _clamp(owed / max(1.0, pot + owed))
        effective_call_risk = _clamp(owed / max(1.0, stack))
        call_commitment = _clamp(owed / max(1.0, stack + pot))
        required_equity_base = pot_odds

    spr = stack / max(1.0, pot)
    spr_score = _clamp(1.0 - spr / 12.0)
    commitment_risk = _clamp(0.55 * effective_call_risk + 0.25 * call_commitment + 0.20 * spr_score)
    variance_penalty = cfg["variance_c"] * effective_call_risk * effective_call_risk
    multiway_buffer = cfg["pot_odds_buffer_multiway"] if table_context["is_multiway"] else 0.0
    late_buffer = cfg["pot_odds_buffer_turn_river"] if parsed["street_index"] >= 2 else 0.0
    required_equity = _clamp(
        required_equity_base
        + (0.0 if can_check else cfg["pot_odds_buffer_normal"])
        + multiway_buffer
        + late_buffer
        + variance_penalty
    )
    stack_preservation_pressure = _clamp(
        0.45 * effective_call_risk + 0.30 * commitment_risk + 0.25 * spr_score
    )
    raise_min_risk = _clamp(
        max(0, parsed["min_raise_to"] - parsed["bet_this_street"]) / max(1.0, stack)
    )
    raise_big_risk = _clamp(
        (parsed["current_bet"] + max(1, int((pot + owed) * cfg["size_large"])) - parsed["bet_this_street"])
        / max(1.0, stack)
    )
    return {
        "pot_odds": pot_odds,
        "required_equity_base": required_equity_base,
        "required_equity": required_equity,
        "call_amount": owed,
        "effective_call_risk": effective_call_risk,
        "call_commitment": call_commitment,
        "spr": spr,
        "spr_score": spr_score,
        "stack_preservation_pressure": stack_preservation_pressure,
        "commitment_risk": commitment_risk,
        "raise_min_risk": raise_min_risk,
        "raise_big_risk": raise_big_risk,
    }


def build_hand_features_v21(state, parsed, table_context, price_context, cfg):
    hole_cards = parsed["hole_cards"]
    board = parsed["board"]
    pressure = table_context["street_action_pressure"]
    preflop_strength = preflop_strength_score(
        hole_cards, parsed["position_score"], pressure, price_context["effective_call_risk"], cfg
    )
    if parsed["street_index"] == 0:
        raw_equity = preflop_strength
        made_strength = preflop_strength
        draw_strength = preflop_speculative_score(hole_cards)
        board_only_strength = 0.0
        private_score = preflop_strength
    else:
        made_strength = made_hand_strength(hole_cards, board)
        draw_strength = draw_strength_score(hole_cards, board)
        raw_equity = estimate_equity(state, parsed, cfg, preflop_strength, made_strength)
        board_only_strength = board_only_strength_score(board)
        private_score = private_contribution_score(
            hole_cards, board, made_strength, board_only_strength
        )

    overcards_score = overcards_to_board(hole_cards, board)
    nut_potential = _clamp(
        0.42 * made_strength
        + 0.24 * draw_strength
        + 0.20 * raw_equity
        + 0.14 * private_score
    )
    showdown_value_raw = _clamp(0.48 * raw_equity + 0.36 * made_strength + 0.16 * private_score)
    board_only_discount = cfg["board_only_penalty"] * board_only_strength * (1.0 - private_score)
    showdown_value = _clamp(
        0.42 * raw_equity
        + 0.30 * made_strength
        + 0.18 * private_score
        + 0.10 * nut_potential
        - board_only_discount
    )
    value_confidence = _clamp(
        0.36 * made_strength
        + 0.28 * raw_equity
        + 0.22 * private_score
        + 0.14 * nut_potential
    )
    hand_fragility = _clamp(
        0.42 * (1.0 - made_strength)
        + 0.22 * board_only_strength
        + 0.18 * table_context["multiway_pressure_risk"]
        + 0.18 * price_context["stack_preservation_pressure"]
        - 0.22 * private_score
    )
    return {
        "raw_equity": raw_equity,
        "effective_equity": raw_equity,
        "preflop_strength": preflop_strength,
        "made_strength": made_strength,
        "draw_strength": draw_strength,
        "nut_potential": nut_potential,
        "private_contribution_score": private_score,
        "board_only_strength": board_only_strength,
        "showdown_value_raw": showdown_value_raw,
        "showdown_value": showdown_value,
        "value_confidence": value_confidence,
        "hand_fragility": hand_fragility,
        "overcards_score": overcards_score,
    }


def build_board_features_v21(parsed, hand_features, table_context, cfg):
    texture = board_texture(parsed["board"])
    board_only = hand_features["board_only_strength"]
    private_score = hand_features["private_contribution_score"]
    street_multiplier = 0.55 + 0.15 * parsed["street_index"]
    board_lock_risk = _clamp(
        0.55 * board_only * (1.0 - private_score)
        + 0.18 * texture["monotone_risk"]
        + 0.15 * texture["straight_risk"]
        + 0.12 * texture["paired_risk"]
    )
    multiway_board_pressure = _clamp(
        texture["board_risk"] * table_context["multiway_pressure_risk"] * street_multiplier
    )
    river_completion_risk = _clamp(
        (1.0 if parsed["street_index"] == 3 else 0.35 * (parsed["street_index"] / 3.0))
        * (0.62 * texture["board_risk"] + 0.38 * board_only)
    )
    return {
        "board_risk": texture["board_risk"],
        "flush_risk": texture["flush_risk"],
        "straight_risk": texture["straight_risk"],
        "paired_risk": texture["paired_risk"],
        "monotone_risk": texture["monotone_risk"],
        "high_card_score": texture["high_card_score"],
        "low_connected_score": texture["low_connected_score"],
        "board_only_strength": board_only,
        "board_lock_risk": board_lock_risk,
        "multiway_board_pressure_risk": multiway_board_pressure,
        "river_completion_risk": river_completion_risk,
    }


def build_villain_range_context_v21(state, parsed, table_context, board_features, profile, cfg):
    facing_bet = table_context["facing_bet"]
    facing_raise = table_context["facing_raise"]
    facing_3bet = table_context["facing_3bet_or_more"]
    action = table_context["last_aggressor_action"]
    street_index = parsed["street_index"]
    bet_pct = table_context["last_aggressor_bet_pct_pot"]
    if not facing_bet or not action:
        base = 0.16
    elif action == "all_in":
        base = cfg["v21_allin_base"]
    elif facing_3bet:
        base = cfg["v21_threebet_base"]
    elif facing_raise:
        base = cfg["v21_raise_base"]
    else:
        if street_index == 1:
            base = cfg["v21_bet_base_flop"]
        elif street_index == 2:
            base = cfg["v21_bet_base_turn"]
        elif street_index == 3:
            base = cfg["v21_bet_base_river"]
        else:
            base = 0.35

    if facing_bet and action != "all_in":
        if bet_pct >= cfg["v21_large_bet_threshold"]:
            base += cfg["v21_large_bet_boost"]
        elif bet_pct >= 0.35:
            base += 0.04 + 0.04 * _clamp((bet_pct - 0.35) / 0.40)
    if table_context["is_multiway"] and facing_bet and (facing_raise or bet_pct > 0.65):
        base += 0.07

    unknown = 1.0 if profile.get("action_count", 0) < cfg["min_profile_actions"] else 0.0
    aggression = profile["villain_aggression"]
    station = profile["villain_station"]
    tightness = profile["villain_tightness"]
    villain_range_narrowness = _clamp(
        base
        + 0.10 * tightness
        + station * (0.06 if facing_raise else 0.02)
        + cfg["villain_range_unknown_caution"] * unknown
        - 0.10 * aggression
    )
    if action != "all_in" and not facing_3bet and bet_pct <= 0.50:
        if street_index <= 1:
            villain_range_narrowness = min(villain_range_narrowness, cfg["v21_halfpot_max_narrowness_flop"])
        elif street_index == 2:
            villain_range_narrowness = min(villain_range_narrowness, cfg["v21_halfpot_max_narrowness_turn"])
        else:
            villain_range_narrowness = min(villain_range_narrowness, cfg["v21_halfpot_max_narrowness_river"])
    villain_bluff_density = _clamp(
        0.12 + 0.42 * aggression - 0.22 * tightness - 0.16 * station - 0.10 * table_context["is_multiway"]
    )
    villain_value_density = _clamp(
        0.46 * villain_range_narrowness + 0.22 * tightness + 0.18 * station - 0.12 * villain_bluff_density
    )
    last_aggressor_strength = _clamp(0.58 * base + 0.42 * villain_range_narrowness)
    pressure_equity_penalty = _clamp(
        0.20 * villain_range_narrowness
        + 0.16 * last_aggressor_strength
        + 0.12 * board_features["board_risk"]
        + 0.08 * (street_index / 3.0)
    )
    effective_equity_multiplier = _clamp(1.0 - pressure_equity_penalty)
    range_adjusted_required_buffer = _clamp(
        villain_range_narrowness * 0.08 + cfg["villain_range_unknown_caution"] * unknown
    )
    return {
        "last_aggressor_strength": last_aggressor_strength,
        "villain_range_narrowness": villain_range_narrowness,
        "villain_value_density": villain_value_density,
        "villain_bluff_density": villain_bluff_density,
        "pressure_equity_penalty": pressure_equity_penalty,
        "effective_equity_multiplier": effective_equity_multiplier,
        "range_adjusted_required_buffer": range_adjusted_required_buffer,
    }


def build_raise_commitment_context_v21(
    parsed, price_context, hand_features, board_features, table_context, villain_range, cfg
):
    stack = max(0, parsed["stack"])
    already = max(0, parsed["bet_this_street"])
    pot = max(1, parsed["pot"])
    owed = max(0, parsed["owed"])
    current_bet = max(0, parsed["current_bet"])
    min_raise_to = max(0, parsed["min_raise_to"])
    max_total = max(0, parsed["max_total_bet"])
    can_raise = bool(parsed["can_raise"])

    raise_small_to = min_raise_to
    baseline_big_to = current_bet + int((pot + owed) * max(cfg.get("size_large", 0.66), 0.40))
    raise_big_to = max(min_raise_to, baseline_big_to)
    raise_small_to = min(max_total, max(raise_small_to, min_raise_to))
    raise_big_to = min(max_total, max(raise_big_to, min_raise_to))

    raise_small_cost = max(0, raise_small_to - already)
    raise_big_cost = max(0, raise_big_to - already)
    raise_small_cost_risk = raise_small_cost / max(1, stack)
    raise_big_cost_risk = raise_big_cost / max(1, stack)
    raise_small_commitment = raise_small_cost / max(1, stack + pot)
    raise_big_commitment = raise_big_cost / max(1, stack + pot)
    post_raise_small_stack = max(0, stack - raise_small_cost)
    post_raise_big_stack = max(0, stack - raise_big_cost)
    post_raise_small_spr = post_raise_small_stack / max(1, pot + raise_small_cost)
    post_raise_big_spr = post_raise_big_stack / max(1, pot + raise_big_cost)

    is_reraise_spot = bool(
        table_context["facing_raise"]
        or (table_context["num_raisers_this_street"] >= 1 and not parsed["can_check"])
        or (current_bet > 100 and owed > 100)
    )
    is_preflop_reraise_spot = parsed["street"] == "preflop" and is_reraise_spot
    is_postflop_reraise_spot = parsed["street"] != "preflop" and is_reraise_spot

    raise_small_escape_risk = _clamp(
        0.30 * raise_small_cost_risk
        + 0.28 * raise_small_commitment
        + 0.16 * (1.0 - _clamp(post_raise_small_spr / max(cfg["v21_post_raise_spr_medium"], 1e-9)))
        + 0.10 * table_context["street_action_pressure"]
        + 0.10 * villain_range["villain_range_narrowness"]
        + 0.06 * min(1.0, table_context["num_raisers_this_street"] / 2.0)
    )
    raise_big_escape_risk = _clamp(
        0.32 * raise_big_cost_risk
        + 0.30 * raise_big_commitment
        + 0.18 * (1.0 - _clamp(post_raise_big_spr / max(cfg["v21_post_raise_spr_medium"], 1e-9)))
        + 0.10 * table_context["street_action_pressure"]
        + 0.10 * villain_range["villain_range_narrowness"]
        + 0.10 * min(1.0, table_context["num_raisers_this_street"] / 2.0)
    )
    raise_commitment_pressure = _clamp(
        0.42 * raise_small_commitment
        + 0.24 * raise_small_cost_risk
        + 0.20 * raise_small_escape_risk
        + 0.14 * (1.0 if is_reraise_spot else 0.0)
    )
    raise_big_commitment_pressure = _clamp(
        0.44 * raise_big_commitment
        + 0.24 * raise_big_cost_risk
        + 0.20 * raise_big_escape_risk
        + 0.12 * (1.0 if is_reraise_spot else 0.0)
    )

    value_confidence = hand_features["value_confidence"]
    private_score = hand_features["private_contribution_score"]
    nut_potential = hand_features["nut_potential"]
    made_strength = hand_features["made_strength"]
    preflop_strength = hand_features["preflop_strength"]
    equity_margin_proxy = hand_features["raw_equity"] - price_context["required_equity"]
    notes = []

    meets_high = (
        value_confidence >= cfg["v21_min_value_for_high_commit_raise"]
        and private_score >= cfg["v21_min_private_for_high_commit_raise"]
        and (
            nut_potential >= cfg["v21_min_nut_for_high_commit_raise"]
            or equity_margin_proxy >= cfg["v21_min_equity_margin_for_high_commit_raise"]
        )
    )
    meets_extreme = (
        value_confidence >= cfg["v21_min_value_for_extreme_commit_raise"]
        and private_score >= cfg["v21_min_private_for_extreme_commit_raise"]
        and (
            nut_potential >= cfg["v21_min_nut_for_extreme_commit_raise"]
            or equity_margin_proxy >= cfg["v21_min_equity_margin_for_extreme_commit_raise"]
        )
    )
    raise_small_allowed = can_raise
    raise_big_allowed = can_raise
    if not can_raise:
        raise_small_allowed = False
        raise_big_allowed = False
        notes.append("cannot_raise")
    if raise_small_commitment > cfg["v21_raise_commitment_high"] and not meets_high:
        raise_small_allowed = False
        notes.append("small_high_commit_block")
    if raise_big_commitment > cfg["v21_raise_commitment_high"] and not meets_high:
        raise_big_allowed = False
        notes.append("big_high_commit_block")
    if raise_big_commitment > cfg["v21_raise_commitment_extreme"] and not meets_extreme:
        raise_big_allowed = False
        notes.append("big_extreme_commit_block")
    if is_postflop_reraise_spot and not (
        value_confidence >= cfg["v21_min_value_for_high_commit_raise"]
        or nut_potential >= cfg["v21_min_nut_for_high_commit_raise"]
    ):
        raise_big_allowed = False
        notes.append("postflop_reraise_block")
    if is_preflop_reraise_spot and 0.50 <= preflop_strength <= 0.75 and preflop_strength < 0.82:
        if raise_big_commitment > cfg["v21_raise_commitment_high"]:
            raise_big_allowed = False
            notes.append("preflop_medium_pair_caution")

    return {
        "raise_small_to": raise_small_to,
        "raise_big_to": raise_big_to,
        "raise_small_cost": raise_small_cost,
        "raise_big_cost": raise_big_cost,
        "raise_small_cost_risk": _clamp(raise_small_cost_risk),
        "raise_big_cost_risk": _clamp(raise_big_cost_risk),
        "raise_small_commitment": _clamp(raise_small_commitment),
        "raise_big_commitment": _clamp(raise_big_commitment),
        "post_raise_small_stack": post_raise_small_stack,
        "post_raise_big_stack": post_raise_big_stack,
        "post_raise_small_spr": max(0.0, post_raise_small_spr),
        "post_raise_big_spr": max(0.0, post_raise_big_spr),
        "raise_small_escape_risk": raise_small_escape_risk,
        "raise_big_escape_risk": raise_big_escape_risk,
        "is_reraise_spot": is_reraise_spot,
        "is_preflop_reraise_spot": is_preflop_reraise_spot,
        "is_postflop_reraise_spot": is_postflop_reraise_spot,
        "raise_commitment_pressure": raise_commitment_pressure,
        "raise_big_commitment_pressure": raise_big_commitment_pressure,
        "raise_small_allowed": raise_small_allowed,
        "raise_big_allowed": raise_big_allowed,
        "raise_commitment_notes": notes,
    }


def build_decision_vector_v21(
    parsed,
    table_context,
    price_context,
    hand_features,
    board_features,
    profile,
    villain_range,
    raise_commitment,
    cfg,
):
    raw_equity = hand_features["raw_equity"]
    strong_hand_protection = _clamp(
        0.30 * hand_features["value_confidence"]
        + 0.28 * hand_features["private_contribution_score"]
        + 0.22 * hand_features["nut_potential"]
        + 0.20 * hand_features["showdown_value"]
    )
    if (
        hand_features["made_strength"] >= cfg["v21_strong_hand_min_made"]
        and hand_features["value_confidence"] >= cfg["v21_strong_hand_min_value"]
        and hand_features["private_contribution_score"] >= cfg["v21_strong_hand_min_private"]
    ):
        strong_hand_protection = max(strong_hand_protection, 0.85)
    raw_pressure_equity_penalty = villain_range["pressure_equity_penalty"]
    adjusted_pressure_equity_penalty = _clamp(
        raw_pressure_equity_penalty
        * (1.0 - cfg["v21_strong_hand_protection_weight"] * strong_hand_protection)
    )
    effective_equity = _clamp(raw_equity - adjusted_pressure_equity_penalty)
    required_equity = _clamp(
        price_context["required_equity"] + villain_range["range_adjusted_required_buffer"]
    )
    equity_margin = effective_equity - required_equity
    multiway_risk = _clamp((table_context["opponents"] - 1) / 4.0)

    value_confidence = _clamp(
        hand_features["value_confidence"]
        - 0.18 * board_features["board_risk"]
        - 0.18 * board_features["board_lock_risk"]
        - 0.15 * table_context["multiway_pressure_risk"]
        + cfg["private_contribution_bonus"] * 0.12 * hand_features["private_contribution_score"]
    )
    showdown_value = hand_features["showdown_value"]
    fold_equity_proxy = _clamp(
        0.28 * profile["villain_tightness"]
        + 0.20 * villain_range["villain_bluff_density"]
        + 0.15 * parsed["position_score"]
        - 0.20 * profile["villain_station"]
        - 0.20 * multiway_risk
        - 0.15 * board_features["board_lock_risk"]
    )
    fold_pressure = _clamp(
        0.22 * price_context["stack_preservation_pressure"]
        + 0.20 * villain_range["villain_range_narrowness"]
        + 0.20 * board_features["multiway_board_pressure_risk"]
        + 0.18 * board_features["board_lock_risk"]
        - 0.14 * equity_margin
        - 0.16 * showdown_value
    )
    call_confidence = _clamp(
        0.30 * (equity_margin + 0.5)
        + 0.25 * showdown_value
        + 0.18 * hand_features["draw_strength"]
        - 0.18 * price_context["effective_call_risk"]
        - 0.16 * villain_range["villain_range_narrowness"]
        - 0.14 * board_features["multiway_board_pressure_risk"]
    )
    raise_confidence = _clamp(
        0.26 * value_confidence
        + 0.22 * hand_features["private_contribution_score"]
        + 0.20 * hand_features["nut_potential"]
        + 0.12 * fold_equity_proxy
        - 0.18 * board_features["board_lock_risk"]
        - 0.16 * board_features["multiway_board_pressure_risk"]
        - 0.14 * price_context["stack_preservation_pressure"]
    )
    semi_bluff_quality = _clamp(
        0.45 * hand_features["draw_strength"]
        + 0.25 * fold_equity_proxy
        + 0.15 * parsed["position_score"]
        - 0.20 * board_features["multiway_board_pressure_risk"]
    )
    bluff_quality = _clamp(
        0.45 * fold_equity_proxy
        + 0.25 * villain_range["villain_bluff_density"]
        - 0.25 * board_features["board_lock_risk"]
        - 0.25 * price_context["stack_preservation_pressure"]
    )
    villain_unknown_risk = 1.0 if profile.get("action_count", 0) < cfg["min_profile_actions"] else 0.15
    vector = {
        "raw_equity": raw_equity,
        "effective_equity": effective_equity,
        "raw_pressure_equity_penalty": raw_pressure_equity_penalty,
        "adjusted_pressure_equity_penalty": adjusted_pressure_equity_penalty,
        "strong_hand_protection": strong_hand_protection,
        "required_equity": required_equity,
        "equity_margin": equity_margin,
        "pot_odds": price_context["pot_odds"],
        "effective_call_risk": price_context["effective_call_risk"],
        "call_commitment": price_context["call_commitment"],
        "stack_preservation_pressure": price_context["stack_preservation_pressure"],
        "spr_score": price_context["spr_score"],
        "commitment_risk": price_context["commitment_risk"],
        "made_strength": hand_features["made_strength"],
        "hand_strength": hand_features["made_strength"],
        "preflop_strength": hand_features["preflop_strength"],
        "draw_strength": hand_features["draw_strength"],
        "nut_potential": hand_features["nut_potential"],
        "private_contribution_score": hand_features["private_contribution_score"],
        "board_only_strength": hand_features["board_only_strength"],
        "showdown_value": showdown_value,
        "value_confidence": value_confidence,
        "hand_fragility": hand_features["hand_fragility"],
        "board_risk": board_features["board_risk"],
        "board_lock_risk": board_features["board_lock_risk"],
        "multiway_risk": multiway_risk,
        "multiway_pressure_risk": table_context["multiway_pressure_risk"],
        "multiway_board_pressure_risk": board_features["multiway_board_pressure_risk"],
        "street_action_pressure": table_context["street_action_pressure"],
        "last_aggressor_strength": villain_range["last_aggressor_strength"],
        "villain_range_narrowness": villain_range["villain_range_narrowness"],
        "villain_value_density": villain_range["villain_value_density"],
        "villain_bluff_density": villain_range["villain_bluff_density"],
        "villain_aggression": profile["villain_aggression"],
        "villain_station": profile["villain_station"],
        "villain_tightness": profile["villain_tightness"],
        "villain_unknown_risk": villain_unknown_risk,
        "fold_pressure": fold_pressure,
        "call_confidence": call_confidence,
        "raise_confidence": raise_confidence,
        "bluff_quality": bluff_quality,
        "semi_bluff_quality": semi_bluff_quality,
        "fold_equity_proxy": fold_equity_proxy,
        "raise_small_cost_risk": raise_commitment["raise_small_cost_risk"],
        "raise_big_cost_risk": raise_commitment["raise_big_cost_risk"],
        "raise_small_commitment": raise_commitment["raise_small_commitment"],
        "raise_big_commitment": raise_commitment["raise_big_commitment"],
        "raise_small_escape_risk": raise_commitment["raise_small_escape_risk"],
        "raise_big_escape_risk": raise_commitment["raise_big_escape_risk"],
        "raise_commitment_pressure": raise_commitment["raise_commitment_pressure"],
        "raise_big_commitment_pressure": raise_commitment["raise_big_commitment_pressure"],
        "raise_small_allowed": raise_commitment["raise_small_allowed"],
        "raise_big_allowed": raise_commitment["raise_big_allowed"],
        "raise_small_to": raise_commitment["raise_small_to"],
        "raise_big_to": raise_commitment["raise_big_to"],
        "raise_small_cost": raise_commitment["raise_small_cost"],
        "raise_big_cost": raise_commitment["raise_big_cost"],
        "post_raise_small_stack": raise_commitment["post_raise_small_stack"],
        "post_raise_big_stack": raise_commitment["post_raise_big_stack"],
        "post_raise_small_spr": raise_commitment["post_raise_small_spr"],
        "post_raise_big_spr": raise_commitment["post_raise_big_spr"],
        "is_reraise_spot": raise_commitment["is_reraise_spot"],
        "is_preflop_reraise_spot": raise_commitment["is_preflop_reraise_spot"],
        "is_postflop_reraise_spot": raise_commitment["is_postflop_reraise_spot"],
        "raise_commitment_notes": list(raise_commitment["raise_commitment_notes"]),
        "can_check": parsed["can_check"],
        "can_raise": parsed["can_raise"],
        "is_preflop": parsed["street_index"] == 0,
        "is_river": parsed["street_index"] == 3,
        "pot": parsed["pot"],
        "owed": parsed["owed"],
        "stack": parsed["stack"],
        "current_bet": parsed["current_bet"],
        "min_raise_to": parsed["min_raise_to"],
        "bet_this_street": parsed["bet_this_street"],
    }
    vector["pressure"] = vector["street_action_pressure"]
    vector["stack_risk"] = vector["effective_call_risk"]
    return vector


def build_line_escalation_context_v22(state, parsed, table_context, profile, cfg):
    current_street = parsed["street_index"]
    hero_seat = parsed["seat"]
    actions = []
    for entry in parsed.get("action_log", []) or state.get("action_log", []) or []:
        if _to_int(entry.get("seat"), -999) == hero_seat:
            continue
        action = str(entry.get("action", "") or "").lower()
        if action not in ("check", "call", "bet", "raise", "all_in"):
            continue
        street_index = STREET_INDEX.get(str(entry.get("street", "") or "").lower(), current_street)
        actions.append((street_index, action, max(0, _to_int(entry.get("amount"), 0))))

    earlier_passive = any(
        street_index < current_street and action in ("check", "call")
        for street_index, action, _amount in actions
    )
    current_aggression = bool(
        table_context["facing_bet"]
        or table_context["facing_raise"]
        or table_context["last_aggressor_action"] == "all_in"
    )
    delayed_aggression = current_street >= 2 and earlier_passive and current_aggression
    multiway_raise = table_context["is_multiway"] and table_context["facing_raise"]
    river_large_bet = (
        current_street == 3
        and table_context["last_aggressor_bet_pct_pot"] >= cfg["v22_river_big_bet_threshold"]
    )
    passive_profile_jump = profile.get("villain_aggression", 0.30) < 0.38 and current_aggression
    repeated_raise = table_context["num_raisers_this_street"] >= 2
    score = _clamp(
        0.18 * table_context["street_action_pressure"]
        + cfg["v22_delayed_aggression_weight"] * 0.32 * float(delayed_aggression)
        + cfg["v22_multiway_raise_strength_weight"] * 0.24 * float(multiway_raise)
        + 0.22 * float(river_large_bet)
        + 0.12 * float(passive_profile_jump)
        + 0.16 * float(repeated_raise)
    )
    return {
        "line_escalation_score": score,
        "delayed_aggression": delayed_aggression,
        "multiway_raise_escalation": multiway_raise,
        "river_large_bet_escalation": river_large_bet,
        "passive_profile_jump": passive_profile_jump,
        "repeated_raise_escalation": repeated_raise,
    }


def build_disaster_risk_context_v22(
    parsed,
    table_context,
    price_context,
    hand_features,
    board_features,
    villain_range,
    raise_commitment,
    line_escalation,
    cfg,
):
    private_score = hand_features["private_contribution_score"]
    protection = _clamp(
        0.30 * hand_features["value_confidence"]
        + 0.28 * private_score
        + 0.22 * hand_features["nut_potential"]
        + 0.20 * hand_features["showdown_value"]
    )
    shared_component = _clamp(hand_features["board_only_strength"] * (1.0 - private_score))
    range_margin = (
        hand_features["raw_equity"]
        - price_context["required_equity"]
        - villain_range["range_adjusted_required_buffer"]
    )
    negative_margin = _clamp(-range_margin)
    street_late_risk = (0.0, 0.04, 0.10, 0.16)[parsed["street_index"]]
    raw_catastrophic = _clamp(
        0.16 * price_context["effective_call_risk"]
        + 0.10 * price_context["commitment_risk"]
        + 0.11 * price_context["stack_preservation_pressure"]
        + 0.13 * villain_range["villain_range_narrowness"]
        + 0.08 * villain_range["last_aggressor_strength"]
        + 0.08 * table_context["street_action_pressure"]
        + 0.09 * board_features["board_lock_risk"]
        + 0.06 * board_features["multiway_board_pressure_risk"]
        + 0.08 * shared_component
        + 0.08 * negative_margin
        + 0.09 * line_escalation["line_escalation_score"]
        + street_late_risk
    )
    catastrophe_discount = min(
        0.42,
        cfg["v22_catastrophic_loss_strong_hand_discount"] * protection * private_score,
    )
    catastrophic_loss_risk = _clamp(
        raw_catastrophic * (1.0 - catastrophe_discount) * cfg["v22_catastrophic_loss_weight"]
    )
    raw_raise_fold_disaster_risk = _clamp(
        0.17 * raise_commitment["raise_commitment_pressure"]
        + 0.21 * raise_commitment["raise_big_commitment_pressure"]
        + 0.10 * raise_commitment["raise_small_escape_risk"]
        + 0.16 * raise_commitment["raise_big_escape_risk"]
        + 0.08 * float(raise_commitment["is_reraise_spot"])
        + 0.07 * float(raise_commitment["is_postflop_reraise_spot"])
        + 0.08 * villain_range["villain_range_narrowness"]
        + 0.06 * board_features["board_lock_risk"]
        + 0.08 * (1.0 - protection)
        + 0.07 * (1.0 - private_score)
    )
    raise_fold_disaster_risk = _clamp(
        raw_raise_fold_disaster_risk * cfg["v22_raise_fold_disaster_weight"]
    )
    shared_board_trap_risk = _clamp(
        0.52 * shared_component
        + 0.12 * table_context["street_action_pressure"]
        + 0.11 * table_context["multiway_pressure_risk"]
        + 0.10 * villain_range["villain_range_narrowness"]
        + 0.15 * board_features["board_lock_risk"]
    )
    river_polarization_risk = 0.0
    if parsed["street_index"] == 3 and table_context["facing_bet"]:
        bet_pct = table_context["last_aggressor_bet_pct_pot"]
        big_bet = _clamp(
            (bet_pct - cfg["v22_river_big_bet_threshold"])
            / max(0.01, 1.0 - cfg["v22_river_big_bet_threshold"])
        )
        river_polarization_risk = _clamp(
            0.24 * big_bet
            + 0.15 * villain_range["villain_range_narrowness"]
            + 0.14 * villain_range["last_aggressor_strength"]
            + 0.12 * board_features["board_lock_risk"]
            + 0.12 * (1.0 - hand_features["showdown_value"])
            + 0.13 * (1.0 - private_score)
            + 0.10 * negative_margin
        )
    facing_all_in = table_context["last_aggressor_action"] == "all_in"
    all_in_call_risk = 0.0
    if facing_all_in:
        all_in_call_risk = _clamp(
            0.18
            + 0.15 * price_context["effective_call_risk"]
            + 0.12 * price_context["required_equity"]
            + 0.14 * negative_margin
            + 0.12 * villain_range["villain_range_narrowness"]
            + 0.11 * (1.0 - hand_features["made_strength"])
            + 0.09 * shared_component
            + 0.09 * (1.0 - private_score)
        )
    medium_made = _clamp(1.0 - abs(hand_features["made_strength"] - 0.57) / 0.34)
    thin_value_overplay_risk = _clamp(
        medium_made
        * (
            0.20
            + 0.18 * (1.0 - hand_features["nut_potential"])
            + 0.17 * (1.0 - private_score)
            + 0.15 * board_features["board_risk"]
            + 0.15 * villain_range["villain_range_narrowness"]
            + 0.15 * table_context["multiway_pressure_risk"]
        )
    )
    return {
        "catastrophic_loss_risk": catastrophic_loss_risk,
        "raw_catastrophic_loss_risk": raw_catastrophic,
        "raise_fold_disaster_risk": raise_fold_disaster_risk,
        "raw_raise_fold_disaster_risk": raw_raise_fold_disaster_risk,
        "shared_board_trap_risk": shared_board_trap_risk,
        "river_polarization_risk": river_polarization_risk,
        "all_in_call_risk": all_in_call_risk,
        "thin_value_overplay_risk": thin_value_overplay_risk,
        "shared_board_component": shared_component,
        "facing_all_in": facing_all_in,
    }


def build_decision_vector_v22(
    parsed,
    table_context,
    price_context,
    hand_features,
    board_features,
    profile,
    villain_range,
    raise_commitment,
    line_escalation,
    disaster_risk,
    cfg,
):
    vector = build_decision_vector_v21(
        parsed=parsed,
        table_context=table_context,
        price_context=price_context,
        hand_features=hand_features,
        board_features=board_features,
        profile=profile,
        villain_range=villain_range,
        raise_commitment=raise_commitment,
        cfg=cfg,
    )
    vector.update(line_escalation)
    vector.update(disaster_risk)
    escalation = line_escalation["line_escalation_score"]
    vector["villain_range_narrowness"] = _clamp(
        vector["villain_range_narrowness"] + cfg["v22_line_escalation_weight"] * 0.16 * escalation
    )
    vector["last_aggressor_strength"] = _clamp(
        vector["last_aggressor_strength"] + cfg["v22_line_escalation_weight"] * 0.14 * escalation
    )
    vector["required_equity"] = _clamp(vector["required_equity"] + 0.06 * escalation)
    vector["effective_equity"] = _clamp(vector["effective_equity"] - 0.08 * escalation)
    vector["equity_margin"] = vector["effective_equity"] - vector["required_equity"]
    vector["fold_pressure"] = _clamp(
        vector["fold_pressure"]
        + 0.20 * vector["catastrophic_loss_risk"]
        + 0.12 * vector["shared_board_trap_risk"]
        + 0.10 * escalation
        + 0.10 * vector["river_polarization_risk"]
        + 0.10 * vector["all_in_call_risk"]
    )
    vector["call_confidence"] = _clamp(
        vector["call_confidence"]
        - 0.15 * vector["catastrophic_loss_risk"]
        - 0.12 * vector["shared_board_trap_risk"]
        - 0.10 * vector["river_polarization_risk"]
        - 0.12 * vector["all_in_call_risk"]
    )
    vector["raise_confidence"] = _clamp(
        vector["raise_confidence"]
        - 0.18 * vector["raise_fold_disaster_risk"]
        - 0.16 * vector["shared_board_trap_risk"]
        - 0.14 * vector["thin_value_overplay_risk"]
        - 0.10 * vector["catastrophic_loss_risk"]
    )
    if (
        vector["raise_fold_disaster_risk"] > cfg["v22_raise_fold_disaster_big_threshold"]
        or vector["shared_board_trap_risk"] > cfg["v22_shared_board_trap_threshold"]
        or vector["thin_value_overplay_risk"] > cfg["v22_thin_value_overplay_threshold"]
    ):
        vector["raise_big_allowed"] = False
    if (
        vector["raise_fold_disaster_risk"] > cfg["v22_raise_fold_disaster_threshold"]
        and vector["strong_hand_protection"] < 0.85
    ):
        vector["raise_small_allowed"] = False
    return vector


def score_actions_v21(vector, cfg):
    strong_hand_protection = vector.get("strong_hand_protection", 0.0)
    protected_equity_margin = max(
        vector["equity_margin"],
        -0.20 * (1.0 - strong_hand_protection)
    )
    fold_score = (
        cfg["fold_w_fold_pressure"] * vector["fold_pressure"]
        + cfg["fold_w_effective_call_risk"] * vector["effective_call_risk"]
        + cfg["fold_w_stack_preservation"] * vector["stack_preservation_pressure"]
        + cfg["fold_w_villain_range"] * vector["villain_range_narrowness"]
        + cfg["fold_w_multiway_board_pressure"] * vector["multiway_board_pressure_risk"]
        + cfg["fold_w_board_only"] * vector["board_only_strength"] * (1.0 - vector["private_contribution_score"])
        + cfg["fold_w_equity_margin"] * protected_equity_margin
        + cfg["v21_fold_w_strong_hand_protection"] * strong_hand_protection
    )
    call_score = (
        cfg["call_w_confidence"] * vector["call_confidence"]
        + cfg["call_w_equity_margin"] * protected_equity_margin
        + cfg["call_w_showdown_value"] * vector["showdown_value"]
        + cfg["call_w_draw_strength"] * vector["draw_strength"]
        + cfg["call_w_effective_call_risk"] * vector["effective_call_risk"]
        + cfg["call_w_villain_range"] * vector["villain_range_narrowness"]
        + cfg["call_w_multiway_board_pressure"] * vector["multiway_board_pressure_risk"]
        + cfg["v21_call_w_strong_hand_protection"] * strong_hand_protection
    )
    raise_base = (
        cfg["raise_w_confidence"] * vector["raise_confidence"]
        + cfg["raise_w_value_confidence"] * vector["value_confidence"]
        + cfg["raise_w_private_contribution"] * vector["private_contribution_score"]
        + cfg["raise_w_nut_potential"] * vector["nut_potential"]
        + cfg["raise_w_fold_equity"] * vector["fold_equity_proxy"]
        + cfg["raise_w_board_lock"] * vector["board_lock_risk"]
        + cfg["raise_w_multiway_board_pressure"] * vector["multiway_board_pressure_risk"]
        + cfg["raise_w_stack_preservation"] * vector["stack_preservation_pressure"]
        + 0.35 * strong_hand_protection
        + cfg["v21_raise_w_low_confidence_penalty"] * max(0.0, 0.25 - vector["raise_confidence"])
        - cfg["v21_raise_commitment_score_penalty"] * vector.get("raise_commitment_pressure", 0.0)
    )
    raise_small_score = (
        raise_base
        + 0.10 * vector["fold_equity_proxy"]
        - 0.10 * vector["effective_call_risk"]
        - 0.65 * cfg["v21_raise_commitment_score_penalty"] * vector.get("raise_small_escape_risk", 0.0)
    )
    raise_big_score = (
        raise_base
        + 0.30 * vector["value_confidence"]
        + 0.20 * vector["nut_potential"]
        - 0.25 * vector["board_lock_risk"]
        - 0.20 * vector["multiway_board_pressure_risk"]
        - 0.20 * vector["stack_preservation_pressure"]
        - cfg["v21_raise_big_commitment_score_penalty"] * vector.get("raise_big_commitment_pressure", 0.0)
    )
    if vector.get("is_reraise_spot"):
        raise_small_score -= cfg["v21_reraise_commit_penalty"] * vector.get("raise_small_commitment", 0.0)
        raise_big_score -= cfg["v21_reraise_commit_penalty"] * vector.get("raise_big_commitment", 0.0)
    if vector.get("is_preflop_reraise_spot"):
        pf_strength = vector.get("preflop_strength", vector.get("made_strength", 0.0))
        if 0.50 <= pf_strength <= 0.75 and pf_strength < 0.82:
            raise_big_score -= cfg["v21_preflop_pair_reraise_caution"]
    if vector.get("is_postflop_reraise_spot"):
        raise_big_score -= cfg["v21_postflop_raise_fold_penalty"] * vector.get("raise_big_escape_risk", 0.0)
    if not vector.get("raise_small_allowed", True):
        raise_small_score -= 4.0
    if not vector.get("raise_big_allowed", True):
        raise_big_score -= 5.0
    if vector["can_check"]:
        fold_score -= 2.6
        call_score += 0.25
    if not vector["can_raise"]:
        raise_small_score -= 3.0
        raise_big_score -= 3.4
    if vector["is_preflop"]:
        raise_big_score -= 0.35
    return {
        "fold": fold_score,
        "call": call_score,
        "raise_small": raise_small_score,
        "raise_big": raise_big_score,
    }


def score_actions_v22(vector, cfg):
    scores = score_actions_v21(vector, cfg)
    catastrophic = vector["catastrophic_loss_risk"]
    shared_trap = vector["shared_board_trap_risk"]
    river_polarization = vector["river_polarization_risk"]
    all_in_risk = vector["all_in_call_risk"]
    thin_value = vector["thin_value_overplay_risk"]
    raise_fold = vector["raise_fold_disaster_risk"]
    scores["fold"] += (
        cfg["v22_catastrophic_loss_fold_weight"] * catastrophic
        + cfg["v22_shared_board_trap_weight"] * shared_trap
        + cfg["v22_river_polarization_weight"] * river_polarization
        + cfg["v22_all_in_call_risk_weight"] * all_in_risk
    )
    scores["call"] -= (
        cfg["v22_catastrophic_loss_call_penalty"] * catastrophic
        + cfg["v22_shared_board_trap_weight"] * shared_trap
        + cfg["v22_river_polarization_weight"] * river_polarization
        + cfg["v22_all_in_call_risk_weight"] * all_in_risk
        + cfg["v22_thin_value_overplay_weight"] * thin_value
    )
    raise_penalty = (
        cfg["v22_catastrophic_loss_raise_penalty"] * catastrophic
        + cfg["v22_raise_fold_disaster_raise_penalty"] * raise_fold
        + cfg["v22_shared_board_trap_weight"] * shared_trap
        + cfg["v22_thin_value_overplay_weight"] * thin_value
    )
    scores["raise_small"] -= raise_penalty
    scores["raise_big"] -= raise_penalty + 0.25 * raise_fold + 0.20 * thin_value
    return scores


def hard_safety_filter_v21(raw_intent, vector, parsed, cfg):
    intent = raw_intent if raw_intent in INTENTS else "call"
    if intent == "fold" and parsed["can_check"]:
        return "call"
    if intent.startswith("raise") and not parsed["can_raise"]:
        return fallback_non_raise_v21(vector, parsed, cfg)
    if (
        intent == "fold"
        and not parsed["can_check"]
        and vector.get("strong_hand_protection", 0.0) > 0.82
        and vector["showdown_value"] > 0.78
        and vector["private_contribution_score"] > 0.75
        and vector["effective_call_risk"] < 0.50
        and not (
            vector["board_only_strength"] > cfg["safety_board_only_strength"]
            and vector["private_contribution_score"] < cfg["safety_private_contribution_min"]
        )
    ):
        return "call"

    if (
        not parsed["can_check"]
        and vector["effective_call_risk"] > cfg["safety_large_call_risk"]
        and vector["equity_margin"] < cfg["safety_large_call_min_margin"]
        and vector["showdown_value"] < cfg["safety_large_call_min_showdown"]
    ):
        return "fold"
    if (
        not parsed["can_check"]
        and vector["villain_range_narrowness"] > cfg["safety_villain_range_narrow"]
        and vector["equity_margin"] < 0.0
        and vector["made_strength"] < cfg["safety_min_made_vs_strong_range"]
    ):
        return "fold"
    if (
        not parsed["can_check"]
        and vector["multiway_board_pressure_risk"] > cfg["safety_multiway_board_pressure"]
        and vector["value_confidence"] < cfg["safety_multiway_min_value"]
    ):
        return "fold"
    if (
        not parsed["can_check"]
        and vector["board_only_strength"] > cfg["safety_board_only_strength"]
        and vector["private_contribution_score"] < cfg["safety_private_contribution_min"]
        and vector["street_action_pressure"] > cfg["safety_board_only_pressure"]
    ):
        return "fold"
    if (
        intent.startswith("raise")
        and vector["raise_confidence"] < 0.40
        and vector["value_confidence"] < 0.48
        and vector["draw_strength"] < 0.45
    ):
        return fallback_non_raise_v21(vector, parsed, cfg)
    if intent == "raise_big" and not vector.get("raise_big_allowed", True):
        return "raise_small" if vector.get("raise_small_allowed", False) else fallback_non_raise_v21(vector, parsed, cfg)
    if intent == "raise_small" and not vector.get("raise_small_allowed", True):
        return fallback_non_raise_v21(vector, parsed, cfg)
    if (
        intent.startswith("raise")
        and vector.get("raise_big_commitment", 0.0) > cfg["v21_raise_commitment_extreme"]
        and vector.get("strong_hand_protection", 0.0) < 0.82
    ):
        return fallback_non_raise_v21(vector, parsed, cfg)
    if (
        intent == "raise_big"
        and vector.get("is_reraise_spot", False)
        and vector.get("raise_big_commitment", 0.0) > cfg["v21_raise_commitment_high"]
        and vector.get("value_confidence", 0.0) < cfg["v21_min_value_for_high_commit_raise"]
    ):
        return fallback_non_raise_v21(vector, parsed, cfg)
    if (
        intent == "raise_big"
        and vector.get("is_postflop_reraise_spot", False)
        and vector.get("raise_big_escape_risk", 0.0) > 0.65
        and vector.get("nut_potential", 0.0) < 0.65
        and vector.get("value_confidence", 0.0) < 0.72
    ):
        return fallback_non_raise_v21(vector, parsed, cfg)
    if (
        intent == "raise_big"
        and vector["value_confidence"] < 0.62
        and vector["nut_potential"] < 0.60
    ):
        return "raise_small"
    return intent


def fallback_non_raise_v22(vector, parsed, cfg):
    if parsed["can_check"]:
        return "call"
    if (
        vector.get("all_in_call_risk", 0.0) > 0.50
        or vector.get("river_polarization_risk", 0.0) > 0.55
        or vector.get("shared_board_trap_risk", 0.0) > cfg["v22_shared_board_trap_threshold"]
    ):
        return "fold"
    return fallback_non_raise_v21(vector, parsed, cfg)


def hard_safety_filter_v22(raw_intent, vector, parsed, cfg):
    intent = hard_safety_filter_v21(raw_intent, vector, parsed, cfg)
    if (
        not parsed["can_check"]
        and vector["catastrophic_loss_risk"] > cfg["v22_catastrophic_loss_threshold"]
        and vector["strong_hand_protection"] < 0.82
        and (
            vector["equity_margin"] < cfg["v22_river_required_margin"]
            or vector["effective_call_risk"] > cfg["safety_large_call_risk"]
        )
    ):
        return "fold"
    if not parsed["can_check"] and vector.get("facing_all_in", False):
        if (
            vector["all_in_call_risk"] > 0.50
            and vector["equity_margin"] < cfg["v22_all_in_required_margin"]
        ):
            return "fold"
        if (
            vector["made_strength"] < cfg["v22_all_in_min_strong_hand"]
            and vector["strong_hand_protection"] < 0.85
        ):
            return "fold"
    if (
        not parsed["can_check"]
        and vector["is_river"]
        and vector["river_polarization_risk"] > 0.48
        and vector["showdown_value"] < 0.68
        and vector["private_contribution_score"] < 0.62
    ):
        return "fold"
    if intent.startswith("raise"):
        if (
            vector["shared_board_trap_risk"] > cfg["v22_shared_board_trap_threshold"]
            or vector["thin_value_overplay_risk"] > cfg["v22_thin_value_overplay_threshold"]
        ) and intent == "raise_big":
            intent = "raise_small" if vector.get("raise_small_allowed", False) else fallback_non_raise_v22(vector, parsed, cfg)
        if vector["raise_fold_disaster_risk"] > cfg["v22_raise_fold_disaster_big_threshold"] and intent == "raise_big":
            intent = "raise_small" if vector.get("raise_small_allowed", False) else fallback_non_raise_v22(vector, parsed, cfg)
        if (
            vector["raise_fold_disaster_risk"] > cfg["v22_raise_fold_disaster_threshold"]
            and vector["strong_hand_protection"] < 0.85
        ):
            return fallback_non_raise_v22(vector, parsed, cfg)
        if (
            vector["shared_board_trap_risk"] > cfg["v22_shared_board_trap_threshold"]
            and (
                vector["is_river"]
                or vector["is_reraise_spot"]
                or vector["multiway_pressure_risk"] > 0.35
            )
        ):
            return fallback_non_raise_v22(vector, parsed, cfg)
    if (
        not parsed["can_check"]
        and vector["thin_value_overplay_risk"] > cfg["v22_thin_value_overplay_threshold"]
        and vector["effective_call_risk"] > cfg["safety_large_call_risk"]
        and vector["equity_margin"] < cfg["v22_river_required_margin"]
    ):
        return "fold"
    return intent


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


def apply_v21_probability_caps(probs, vector, cfg):
    capped = dict(probs)
    if vector.get("raise_confidence", 0.0) < 0.15:
        capped = cap_probability_total(
            capped, ("raise_small", "raise_big"), cfg["v21_raise_cap_low_confidence"], vector
        )
    if (
        vector.get("board_only_strength", 0.0) > cfg["safety_board_only_strength"]
        and vector.get("private_contribution_score", 0.0) < cfg["safety_private_contribution_min"]
    ):
        capped = cap_probability_total(
            capped, ("raise_small", "raise_big"), cfg["v21_raise_cap_board_only"], vector
        )
    if vector.get("board_lock_risk", 0.0) > 0.60:
        capped = cap_probability_total(
            capped, ("raise_big",), cfg["v21_raise_big_cap_board_lock"], vector
        )
    if (
        vector.get("raise_big_commitment", 0.0) > cfg["v21_raise_commitment_high"]
        or vector.get("raise_commitment_pressure", 0.0) > 0.65
    ):
        capped = cap_probability_total(
            capped, ("raise_small", "raise_big"), cfg["v21_raise_cap_high_commit"], vector
        )
    if (
        vector.get("raise_big_commitment", 0.0) > cfg["v21_raise_commitment_extreme"]
        or vector.get("raise_big_commitment_pressure", 0.0) > 0.78
    ):
        capped = cap_probability_total(
            capped, ("raise_small", "raise_big"), cfg["v21_raise_cap_extreme_commit"], vector
        )
    if vector.get("raise_big_commitment", 0.0) > cfg["v21_raise_commitment_high"]:
        capped = cap_probability_total(
            capped, ("raise_big",), cfg["v21_raise_big_cap_high_commit"], vector
        )
    if not vector.get("raise_small_allowed", True):
        capped = cap_probability_total(capped, ("raise_small",), 0.01, vector)
    if not vector.get("raise_big_allowed", True):
        capped = cap_probability_total(capped, ("raise_big",), 0.005, vector)
    if vector.get("is_reraise_spot", False) and vector.get("strong_hand_protection", 0.0) < 0.70:
        capped = cap_probability_total(capped, ("raise_small", "raise_big"), 0.06, vector)
    if (
        vector.get("strong_hand_protection", 0.0) > 0.80
        and vector.get("showdown_value", 0.0) > 0.75
        and vector.get("private_contribution_score", 0.0) > 0.70
        and vector.get("effective_call_risk", 0.0) < 0.50
    ):
        capped = cap_probability_total(capped, ("fold",), cfg["v21_fold_cap_strong_value"], vector)
    elif (
        vector.get("strong_hand_protection", 0.0) > 0.60
        and vector.get("showdown_value", 0.0) > 0.60
        and vector.get("effective_call_risk", 0.0) < 0.35
    ):
        capped = cap_probability_total(capped, ("fold",), cfg["v21_fold_cap_medium_value"], vector)
    return _renormalize(capped)


def apply_v22_probability_caps(probs, vector, cfg):
    capped = apply_v21_probability_caps(probs, vector, cfg)
    protected_value = (
        vector.get("strong_hand_protection", 0.0) > 0.88
        and vector.get("private_contribution_score", 0.0) > 0.82
        and vector.get("nut_potential", 0.0) > 0.78
    )
    if (
        vector.get("catastrophic_loss_risk", 0.0) > cfg["v22_catastrophic_loss_threshold"]
        and not protected_value
    ):
        capped = cap_probability_total(capped, ("raise_small", "raise_big"), 0.02, vector)
    if vector.get("raise_fold_disaster_risk", 0.0) > cfg["v22_raise_fold_disaster_big_threshold"]:
        capped = cap_probability_total(capped, ("raise_big",), 0.005, vector)
    if (
        vector.get("raise_fold_disaster_risk", 0.0) > cfg["v22_raise_fold_disaster_threshold"]
        and not protected_value
    ):
        capped = cap_probability_total(capped, ("raise_small", "raise_big"), 0.03, vector)
    if vector.get("shared_board_trap_risk", 0.0) > cfg["v22_shared_board_trap_threshold"]:
        capped = cap_probability_total(
            capped, ("raise_small", "raise_big"), cfg["v22_shared_board_trap_raise_cap"], vector
        )
    if (
        vector.get("river_polarization_risk", 0.0) > 0.50
        and vector.get("private_contribution_score", 0.0) < 0.50
    ):
        capped = cap_probability_total(capped, ("raise_small", "raise_big"), 0.01, vector)
        if not vector.get("can_check", False):
            capped = cap_probability_total(capped, ("call",), 0.24, vector)
    if vector.get("thin_value_overplay_risk", 0.0) > cfg["v22_thin_value_overplay_threshold"]:
        capped = cap_probability_total(capped, ("raise_big",), cfg["v22_thin_value_raise_cap"], vector)
    return _renormalize(capped)


def cap_probability_total(probs, keys, cap, vector):
    cap = _clamp(cap)
    current = sum(max(0.0, probs.get(k, 0.0)) for k in keys)
    if current <= cap or current <= 0.0:
        return _renormalize(probs)
    capped = dict(probs)
    scale = cap / current
    removed = 0.0
    for key in keys:
        old = max(0.0, capped.get(key, 0.0))
        capped[key] = old * scale
        removed += old - capped[key]

    receivers = [k for k in INTENTS if k not in keys]
    if not receivers:
        return _renormalize(capped)
    if vector.get("can_check", False) and "call" in receivers:
        receiver_weights = {k: (1.0 if k == "call" else 0.15) for k in receivers}
    elif not vector.get("can_check", False):
        receiver_weights = {
            k: (1.0 if k == "call" else 0.45 if k == "raise_small" else 0.20)
            for k in receivers
        }
    else:
        receiver_weights = {k: max(0.05, capped.get(k, 0.0)) for k in receivers}
    total_weight = sum(receiver_weights.values())
    if total_weight <= 0.0:
        share = removed / len(receivers)
        for key in receivers:
            capped[key] = capped.get(key, 0.0) + share
    else:
        for key in receivers:
            capped[key] = capped.get(key, 0.0) + removed * receiver_weights[key] / total_weight
    return _renormalize(capped)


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
    can_check = bool(features.get("can_check", vector.get("can_check", False)))
    can_raise = bool(features.get("can_raise", vector.get("can_raise", False)))
    if intent == "fold":
        return {"action": "check"} if can_check else {"action": "fold"}
    if intent == "call":
        return {"action": "check"} if can_check else {"action": "call"}
    if not intent.startswith("raise") or not can_raise:
        return {"action": "check"} if can_check else {"action": "call"}
    if intent == "raise_big" and not vector.get("raise_big_allowed", True):
        intent = "raise_small" if vector.get("raise_small_allowed", False) else "call"
    if intent == "raise_small" and not vector.get("raise_small_allowed", True):
        intent = "call"
    if not intent.startswith("raise"):
        return {"action": "check"} if can_check else {"action": "call"}

    pot = max(1, _to_int(features.get("pot", vector.get("pot", 1)), 1))
    owed = max(0, _to_int(features.get("owed", vector.get("owed", 0)), 0))
    current_bet = max(0, _to_int(features.get("current_bet", vector.get("current_bet", 0)), 0))
    min_raise_to = max(0, _to_int(features.get("min_raise_to", vector.get("min_raise_to", 0)), 0))
    stack = max(0, _to_int(features.get("stack", vector.get("stack", 0)), 0))
    already = max(0, _to_int(features.get("bet_this_street", vector.get("bet_this_street", 0)), 0))
    max_total = stack + already
    if stack <= 0 or max_total < min_raise_to:
        return {"action": "check"} if can_check else {"action": "call"}

    if intent == "raise_small":
        frac = cfg["size_small"] + (cfg.get("size_medium", 0.46) - cfg["size_small"]) * vector.get("value_confidence", 0.0)
    else:
        frac = cfg.get("size_large", 0.66)

    board_lock = vector.get("board_lock_risk", 0.0)
    multiway_pressure = vector.get("multiway_board_pressure_risk", vector.get("multiway_risk", 0.0))
    stack_pressure = vector.get("stack_preservation_pressure", vector.get("stack_risk", 0.0))
    frac *= 1.0 - 0.22 * board_lock - 0.18 * multiway_pressure - 0.18 * stack_pressure

    private_score = vector.get("private_contribution_score", 0.0)
    value_line = (
        vector.get("value_confidence", 0.0) >= 0.55 and private_score >= 0.22
    ) or vector.get("hand_strength", vector.get("made_strength", 0.0)) >= 0.64
    bluff_line = (
        not value_line
        and vector.get("fold_equity_proxy", 0.0) > 0.38
        and vector.get("raise_confidence", 0.0) > 0.44
        and cfg.get("max_bluff_prob", 0.0) >= 0.02
    )
    if value_line:
        frac *= 1.0 + (cfg["size_value_multiplier"] - 1.0) * vector.get("value_confidence", 0.0)
        frac += cfg["size_wet_board_protection"] * vector.get("board_risk", 0.0) * private_score
        frac += cfg["size_station_value_boost"] * vector.get("villain_station", 0.0)
    elif bluff_line:
        frac *= cfg["size_bluff_multiplier"] * (0.75 + 0.25 * vector.get("raise_confidence", 0.0))

    effective_pot = pot + owed
    target = current_bet + int(effective_pot * max(0.20, frac))
    if intent == "raise_small" and vector.get("raise_small_to", 0) > 0:
        target = min(target, _to_int(vector.get("raise_small_to"), target))
    elif intent == "raise_big" and vector.get("raise_big_to", 0) > 0:
        target = min(target, _to_int(vector.get("raise_big_to"), target))
    target = max(min_raise_to, target)
    cost = max(0, target - already)
    cost_risk = cost / max(1, stack)
    commitment = cost / max(1, stack + pot)
    if (
        cost_risk > cfg["v21_raise_cost_high"]
        and vector.get("strong_hand_protection", 0.0) < 0.82
    ):
        return {"action": "check"} if can_check else {"action": "call"}
    if commitment > cfg["v21_non_allin_raise_max_commitment"] and target < max_total:
        return {"action": "check"} if can_check else {"action": "call"}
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


def board_only_strength_score(board):
    if len(board) < 3:
        return 0.0
    texture = board_texture(board)
    if len(board) < 5:
        return _clamp(
            0.22 * texture["paired_risk"]
            + 0.24 * texture["monotone_risk"]
            + 0.24 * texture["straight_risk"]
            + 0.12 * texture["high_card_score"]
        )
    cards = card_objects(board)
    if len(cards) != 5:
        return texture["board_risk"]
    try:
        handtype = str(eval7.handtype(eval7.evaluate(cards)))
        base = HANDTYPE_STRENGTH.get(handtype, 0.0)
    except Exception:
        base = 0.0
    danger_bonus = _clamp(
        0.16 * texture["monotone_risk"]
        + 0.14 * texture["straight_risk"]
        + 0.12 * texture["paired_risk"]
    )
    return _clamp(base + danger_bonus)


def private_contribution_score(hole_cards, board, made_strength, board_only_strength):
    if len(hole_cards) != 2:
        return 0.0
    if len(board) < 3:
        return _clamp(made_strength)
    score = _clamp(0.22 + 0.78 * max(0.0, made_strength - board_only_strength))
    hole_ranks = [rank_value(c) for c in hole_cards if rank_value(c) > 0]
    board_ranks = [rank_value(c) for c in board if rank_value(c) > 0]
    board_counts = defaultdict(int)
    for rank in board_ranks:
        board_counts[rank] += 1
    hole_pair = len(hole_ranks) == 2 and hole_ranks[0] == hole_ranks[1]
    if hole_pair:
        score += 0.18
    if any(rank in board_counts for rank in hole_ranks):
        score += 0.16
    if hole_pair and hole_ranks[0] in board_counts:
        score += 0.24

    suits = defaultdict(int)
    for card in board:
        if len(card) > 1:
            suits[card[1]] += 1
    for card in hole_cards:
        if len(card) > 1 and suits.get(card[1], 0) >= 3:
            score += 0.16
            break

    all_ranks = set(board_ranks + hole_ranks)
    if 14 in all_ranks:
        all_ranks.add(1)
    board_set = set(board_ranks)
    if 14 in board_set:
        board_set.add(1)
    for start in range(1, 11):
        window = set(range(start, start + 5))
        if len(window & all_ranks) >= 5 and len(window & set(hole_ranks)) > 0:
            score += 0.14
            break
    if board_only_strength > 0.70 and made_strength <= board_only_strength + 0.06:
        score -= 0.32
    return _clamp(score)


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


def fallback_non_raise_v21(vector, parsed, cfg):
    if parsed["can_check"]:
        return "call"
    if vector.get("equity_margin", -1.0) > 0.04 or vector.get("showdown_value", 0.0) > 0.58:
        return "call"
    if (
        vector.get("strong_hand_protection", 0.0) > 0.72
        and vector.get("effective_call_risk", 1.0) < 0.40
    ):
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
