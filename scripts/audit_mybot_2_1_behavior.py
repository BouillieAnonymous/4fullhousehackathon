#!/usr/bin/env python
"""Synthetic behavior audit for MyBot 2.1.

This script imports the bot implementation directly and inspects the v21
intermediate variables on fixed game states. It does not modify bot code.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BOT_PATH = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_2_1" / "bot.py"
OUT_DIR = BOT_PATH.parent
BOT_NAME = "mybot_2_1"
DEFAULT_OUTPUT_PREFIX = "behavior-audit-v21"
PATCH1_BEFORE = {
    "B2_final_action": "fold",
    "D4_raise_prob_sum": 0.34,
    "C1_flop_halfpot_narrowness": 0.819,
    "C3_river_halfpot_narrowness": 1.0,
}


def load_bot(bot_path=None):
    path = Path(bot_path) if bot_path is not None else BOT_PATH
    spec = importlib.util.spec_from_file_location("mybot_2_1_audit_target", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import bot from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def make_action(street, seat, action, amount=0, bot_id=None):
    return {
        "street": street,
        "seat": seat,
        "action": action,
        "amount": int(amount or 0),
        "bot_id": bot_id if bot_id is not None else f"villain_{seat}",
    }


def make_players(players, seat_to_act, hero_stack, current_bet):
    result = []
    for seat in range(players):
        is_hero = seat == seat_to_act
        result.append(
            {
                "seat": seat,
                "stack": hero_stack if is_hero else 10000,
                "bet_this_street": 0 if is_hero else (current_bet if current_bet else 0),
                "is_folded": False,
                "is_all_in": False,
                "bot_id": BOT_NAME if is_hero else f"villain_{seat}",
            }
        )
    return result


def make_state(
    street,
    hole_cards,
    board,
    pot,
    owed,
    stack,
    current_bet,
    can_check,
    action_log,
    players=6,
    seat_to_act=0,
    your_bet_this_street=0,
    min_raise_to=None,
):
    min_raise_to = (
        int(min_raise_to)
        if min_raise_to is not None
        else max(current_bet + max(100, current_bet), current_bet + 100)
    )
    return {
        "street": street,
        "seat_to_act": seat_to_act,
        "players": make_players(players, seat_to_act, stack, current_bet),
        "your_cards": list(hole_cards),
        "community_cards": list(board),
        "pot": int(pot),
        "amount_owed": int(owed),
        "your_stack": int(stack),
        "your_bet_this_street": int(your_bet_this_street),
        "current_bet": int(current_bet),
        "min_raise_to": int(min_raise_to),
        "can_check": bool(can_check),
        "action_log": list(action_log),
        "match_action_log": list(action_log),
        "hand_id": f"audit_{street}_{''.join(hole_cards)}_{''.join(board)}_{pot}_{owed}",
    }


def blinds_and_preflop():
    return [
        make_action("preflop", 1, "small_blind", 50),
        make_action("preflop", 2, "big_blind", 100),
        make_action("preflop", 3, "call", 100),
        make_action("preflop", 4, "fold", 0),
        make_action("preflop", 5, "call", 100),
        make_action("preflop", 0, "check", 0, BOT_NAME),
    ]


def villain_bet_log(street, amount, action="bet", seat=2):
    return blinds_and_preflop() + [
        make_action(street, 1, "check", 0),
        make_action(street, seat, action, amount),
    ]


def no_bet_log(street):
    return blinds_and_preflop() + [
        make_action(street, 1, "check", 0),
        make_action(street, 2, "check", 0),
    ]


def build_spots():
    spots = [
        {
            "name": "A1_no_bet_top_pair_dry_flop",
            "group": "group1",
            "state": make_state("flop", ["Ah", "Kh"], ["As", "7d", "2c"], 900, 0, 10000, 0, True, no_bet_log("flop")),
        },
        {
            "name": "A2_no_bet_strong_draw_flop",
            "group": "group1",
            "state": make_state("flop", ["Kh", "Qh"], ["Jh", "Th", "2c"], 900, 0, 10000, 0, True, no_bet_log("flop")),
        },
        {
            "name": "A3_no_bet_air_dry_flop",
            "group": "group1",
            "state": make_state("flop", ["9c", "8d"], ["As", "7d", "2c"], 900, 0, 10000, 0, True, no_bet_log("flop")),
        },
        {
            "name": "B1_large_call_top_set_flop",
            "group": "group2",
            "state": make_state("flop", ["Ah", "Ac"], ["As", "7d", "2c"], 5000, 2800, 10000, 2800, False, villain_bet_log("flop", 2800, "bet")),
        },
        {
            "name": "B2_large_call_nut_flush_turn",
            "group": "group2",
            "state": make_state("turn", ["Ah", "Kh"], ["Qh", "Jh", "2c", "7h"], 6000, 3000, 10000, 3000, False, villain_bet_log("turn", 3000, "bet")),
        },
        {
            "name": "B3_large_call_marginal_pair_turn",
            "group": "group2",
            "state": make_state("turn", ["Kd", "Qc"], ["Qh", "Jh", "7s", "2d"], 6000, 3500, 10000, 3500, False, villain_bet_log("turn", 3500, "raise")),
        },
        {
            "name": "B4_large_call_air_river",
            "group": "group2",
            "state": make_state("river", ["Kd", "9c"], ["Ah", "Qh", "7s", "2d", "3c"], 6000, 3500, 10000, 3500, False, villain_bet_log("river", 3500, "bet")),
        },
        {
            "name": "C1_flop_halfpot_bet",
            "group": "group3",
            "state": make_state("flop", ["Qc", "Qd"], ["Jd", "7s", "2c"], 4000, 2000, 10000, 2000, False, villain_bet_log("flop", 2000, "bet")),
        },
        {
            "name": "C2_turn_halfpot_bet",
            "group": "group3",
            "state": make_state("turn", ["Qc", "Qd"], ["Jd", "7s", "2c", "4h"], 4000, 2000, 10000, 2000, False, villain_bet_log("turn", 2000, "bet")),
        },
        {
            "name": "C3_river_halfpot_bet",
            "group": "group3",
            "state": make_state("river", ["Qc", "Qd"], ["Jd", "7s", "2c", "4h", "9s"], 4000, 2000, 10000, 2000, False, villain_bet_log("river", 2000, "bet")),
        },
        {
            "name": "C4_river_allin",
            "group": "group3",
            "state": make_state("river", ["Qc", "Qd"], ["Jd", "7s", "2c", "4h", "9s"], 4000, 9000, 10000, 9000, False, villain_bet_log("river", 9000, "all_in")),
        },
        {
            "name": "D1_set_dry_flop_can_bet",
            "group": "group4",
            "state": make_state("flop", ["7h", "7c"], ["As", "7d", "2c"], 1200, 0, 10000, 0, True, no_bet_log("flop")),
        },
        {
            "name": "D2_two_pair_wet_turn_can_bet",
            "group": "group4",
            "state": make_state("turn", ["Ah", "Jh"], ["As", "Jd", "9h", "Th"], 2600, 0, 10000, 0, True, no_bet_log("turn")),
        },
        {
            "name": "D3_nut_flush_river_can_bet",
            "group": "group4",
            "state": make_state("river", ["Ah", "Kh"], ["Qh", "Jh", "2c", "7h", "3h"], 4200, 0, 10000, 0, True, no_bet_log("river")),
        },
        {
            "name": "D4_board_only_straight_river",
            "group": "group4",
            "state": make_state("river", ["2c", "3d"], ["Ah", "Kd", "Qs", "Jc", "Th"], 4200, 0, 10000, 0, True, no_bet_log("river")),
        },
        {
            "name": "E1_JJ_preflop_huge_reraise",
            "group": "group5",
            "synthetic_approximation": True,
            "state": make_state(
                "preflop",
                ["Jc", "Js"],
                [],
                2400,
                2286,
                8768,
                3518,
                False,
                [
                    make_action("preflop", 1, "small_blind", 50),
                    make_action("preflop", 2, "big_blind", 100),
                    make_action("preflop", 0, "raise", 1232, BOT_NAME),
                    make_action("preflop", 3, "raise", 3518),
                ],
                your_bet_this_street=1232,
                min_raise_to=6913,
            ),
        },
        {
            "name": "E2_flop_raise_raise_fold",
            "group": "group5",
            "synthetic_approximation": True,
            "state": make_state(
                "flop",
                ["Ad", "Tc"],
                ["Ac", "4d", "Ts"],
                3600,
                2852,
                9657,
                3095,
                False,
                [
                    make_action("preflop", 1, "small_blind", 50),
                    make_action("preflop", 2, "big_blind", 100),
                    make_action("preflop", 0, "call", 100, BOT_NAME),
                    make_action("flop", 2, "bet", 243),
                    make_action("flop", 0, "raise", 243, BOT_NAME),
                    make_action("flop", 2, "raise", 3095),
                ],
                your_bet_this_street=243,
                min_raise_to=5947,
            ),
        },
        {
            "name": "E3_preflop_raise_raise_fold",
            "group": "group5",
            "synthetic_approximation": True,
            "state": make_state(
                "preflop",
                ["Ah", "Qd"],
                [],
                700,
                2778,
                9760,
                3018,
                False,
                [
                    make_action("preflop", 1, "small_blind", 50),
                    make_action("preflop", 2, "big_blind", 100),
                    make_action("preflop", 0, "raise", 240, BOT_NAME),
                    make_action("preflop", 4, "raise", 3018),
                ],
                your_bet_this_street=240,
                min_raise_to=5796,
            ),
        },
    ]
    return spots


def round_float(value):
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: round_float(v) for k, v in value.items()}
    return value


def action_summary(action_log):
    parts = []
    for entry in action_log[-8:]:
        amount = entry.get("amount", 0)
        suffix = f":{amount}" if amount else ""
        parts.append(f"{entry.get('street')} s{entry.get('seat')} {entry.get('action')}{suffix}")
    return "; ".join(parts)


def evaluate_pipeline(bot, state):
    parsed = bot.parse_state(state)
    table_context = bot.build_table_action_context_v21(state, parsed, bot.CONFIG)
    price_context = bot.build_price_context_v21(parsed, table_context, bot.CONFIG)
    hand_features = bot.build_hand_features_v21(state, parsed, table_context, price_context, bot.CONFIG)
    board_features = bot.build_board_features_v21(parsed, hand_features, table_context, bot.CONFIG)
    profile = bot.build_opponent_profile(state, parsed, bot.CONFIG)
    villain_range = bot.build_villain_range_context_v21(
        state, parsed, table_context, board_features, profile, bot.CONFIG
    )
    raise_commitment = bot.build_raise_commitment_context_v21(
        parsed, price_context, hand_features, board_features, table_context, villain_range, bot.CONFIG
    )
    vector = bot.build_decision_vector_v21(
        parsed=parsed,
        table_context=table_context,
        price_context=price_context,
        hand_features=hand_features,
        board_features=board_features,
        profile=profile,
        villain_range=villain_range,
        raise_commitment=raise_commitment,
        cfg=bot.CONFIG,
    )
    scores = bot.score_actions_v21(vector, bot.CONFIG)
    probabilities = bot.softmax(scores, bot.CONFIG["temperature"])
    if hasattr(bot, "apply_v21_probability_caps"):
        probabilities = bot.apply_v21_probability_caps(probabilities, vector, bot.CONFIG)
    raw_intent = bot.sample_action_deterministically(probabilities, state, bot.CONFIG)
    safe_intent = bot.hard_safety_filter_v21(raw_intent, vector, parsed, bot.CONFIG)
    safe_intent_for_call = bot.hard_safety_filter_v21("call", vector, parsed, bot.CONFIG)
    final_action = bot.decide(state)
    return {
        "parsed": parsed,
        "table_context": table_context,
        "price_context": price_context,
        "hand_features": hand_features,
        "board_features": board_features,
        "profile": profile,
        "villain_range": villain_range,
        "raise_commitment": raise_commitment,
        "vector": vector,
        "scores": scores,
        "probabilities": probabilities,
        "raw_intent": raw_intent,
        "safe_intent": safe_intent,
        "safe_intent_for_call": safe_intent_for_call,
        "final_action": final_action,
    }


def add_note(notes, severity, text):
    notes.append({"severity": severity, "text": text})


def verdict_from_notes(notes):
    if any(n["severity"] == "fail" for n in notes):
        return "fail"
    if any(n["severity"] == "warning" for n in notes):
        return "warning"
    return "pass"


def judge_spot(name, group, metrics, all_results):
    notes = []
    v = metrics["vector"]
    vr = metrics["villain_range"]
    probs = metrics["probabilities"]
    raise_prob_sum = probs.get("raise_small", 0.0) + probs.get("raise_big", 0.0)

    if group == "group1":
        equity_drop = v["raw_equity"] - v["effective_equity"]
        if v["villain_range_narrowness"] > 0.40:
            add_note(notes, "warning", "no-facing-bet villain_range_narrowness > 0.40")
        if vr["pressure_equity_penalty"] > 0.18:
            add_note(notes, "warning", "no-facing-bet pressure_equity_penalty > 0.18")
        if equity_drop > 0.18:
            add_note(notes, "warning", "effective_equity dropped more than 0.18 below raw_equity")
        if name in ("A1_no_bet_top_pair_dry_flop", "A2_no_bet_strong_draw_flop") and v["raise_confidence"] < 0.25:
            add_note(notes, "warning", "value/draw no-bet spot has raise_confidence < 0.25")
    elif group == "group2":
        if name in ("B1_large_call_top_set_flop", "B2_large_call_nut_flush_turn"):
            if metrics["safe_intent_for_call"] == "fold":
                add_note(notes, "fail", "strong-hand call was folded by hard_safety_filter_v21")
            if metrics["final_action"].get("action") == "fold":
                add_note(notes, "fail", "strong-hand final decide action is fold")
            if v["value_confidence"] < 0.45:
                add_note(notes, "warning", "strong-hand value_confidence is lower than expected")
            if v["showdown_value"] < 0.45:
                add_note(notes, "warning", "strong-hand showdown_value is lower than expected")
        elif name == "B3_large_call_marginal_pair_turn":
            if v["call_confidence"] > 0.55:
                add_note(notes, "warning", "marginal large-call spot has call_confidence > 0.55")
        elif name == "B4_large_call_air_river":
            if metrics["safe_intent_for_call"] != "fold":
                add_note(notes, "fail", "air river large-call spot did not fold when intent=call")
    elif group == "group3":
        if name == "C1_flop_halfpot_bet" and v["villain_range_narrowness"] > 0.75:
            add_note(notes, "warning", "flop half-pot narrowness > 0.75")
        if name == "C3_river_halfpot_bet" and v["villain_range_narrowness"] > 0.95:
            add_note(notes, "warning", "river half-pot narrowness > 0.95")
        if name == "C4_river_allin" and v["villain_range_narrowness"] < 0.75:
            add_note(notes, "warning", "river all-in narrowness < 0.75")
    elif group == "group4":
        if name in ("D1_set_dry_flop_can_bet", "D2_two_pair_wet_turn_can_bet", "D3_nut_flush_river_can_bet"):
            if v["raise_confidence"] < 0.35:
                add_note(notes, "warning", "value no-bet spot has raise_confidence < 0.35")
            if raise_prob_sum < 0.10:
                add_note(notes, "warning", "value no-bet spot has raise probability sum < 0.10")
        elif name == "D4_board_only_straight_river":
            if v["board_only_strength"] < 0.70:
                add_note(notes, "warning", "board-only straight not recognized as high board_only_strength")
            if v["private_contribution_score"] > 0.28:
                add_note(notes, "warning", "board-only straight private contribution too high")
            if v["raise_confidence"] > 0.35:
                add_note(notes, "warning", "board-only straight raise_confidence is high")
            if probs.get("raise_big", 0.0) > 0.15:
                add_note(notes, "fail", "board-only straight raise_big probability > 0.15")
    elif group == "group5":
        add_note(notes, "pass", "targeted raise commitment data spot")

    if not notes:
        add_note(notes, "pass", "within audit thresholds")
    return verdict_from_notes(notes), [n["text"] for n in notes]


def add_group3_comparison_notes(results):
    by_name = {r["spot_name"]: r for r in results}
    required = ["C1_flop_halfpot_bet", "C2_turn_halfpot_bet", "C3_river_halfpot_bet"]
    if not all(name in by_name for name in required):
        return
    flop = by_name["C1_flop_halfpot_bet"]["villain_range_narrowness"]
    turn = by_name["C2_turn_halfpot_bet"]["villain_range_narrowness"]
    river = by_name["C3_river_halfpot_bet"]["villain_range_narrowness"]
    comparison_notes = []
    if not (flop < turn < river):
        comparison_notes.append("flop/turn/river narrowness is not strictly increasing")
    if river - flop > 0.45:
        comparison_notes.append("river - flop narrowness spread > 0.45")
    for note in comparison_notes:
        for name in required:
            r = by_name[name]
            if r["verdict"] == "pass":
                r["verdict"] = "warning"
            r["notes"].append(note)


def flatten_result(spot, metrics, verdict, notes):
    state = spot["state"]
    v = metrics["vector"]
    vr = metrics["villain_range"]
    hf = metrics["hand_features"]
    bf = metrics["board_features"]
    probs = metrics["probabilities"]
    result = {
        "spot_name": spot["name"],
        "group": spot["group"],
        "synthetic_approximation": bool(spot.get("synthetic_approximation", False)),
        "street": state["street"],
        "hole_cards": state["your_cards"],
        "board": state["community_cards"],
        "pot": state["pot"],
        "owed": state["amount_owed"],
        "can_check": state["can_check"],
        "action_log_summary": action_summary(state["action_log"]),
        "raw_equity": v["raw_equity"],
        "effective_equity": v["effective_equity"],
        "pressure_equity_penalty": vr["pressure_equity_penalty"],
        "raw_pressure_equity_penalty": v.get("raw_pressure_equity_penalty", vr["pressure_equity_penalty"]),
        "adjusted_pressure_equity_penalty": v.get("adjusted_pressure_equity_penalty", vr["pressure_equity_penalty"]),
        "strong_hand_protection": v.get("strong_hand_protection", 0.0),
        "required_equity": v["required_equity"],
        "equity_margin": v["equity_margin"],
        "effective_call_risk": v["effective_call_risk"],
        "villain_range_narrowness": v["villain_range_narrowness"],
        "last_aggressor_strength": v["last_aggressor_strength"],
        "board_only_strength": v["board_only_strength"],
        "private_contribution_score": v["private_contribution_score"],
        "board_lock_risk": v["board_lock_risk"],
        "multiway_board_pressure_risk": v["multiway_board_pressure_risk"],
        "showdown_value": v["showdown_value"],
        "value_confidence": v["value_confidence"],
        "made_strength": v["made_strength"],
        "draw_strength": v["draw_strength"],
        "fold_pressure": v["fold_pressure"],
        "call_confidence": v["call_confidence"],
        "raise_confidence": v["raise_confidence"],
        "raise_small_cost_risk": v.get("raise_small_cost_risk", 0.0),
        "raise_big_cost_risk": v.get("raise_big_cost_risk", 0.0),
        "raise_small_commitment": v.get("raise_small_commitment", 0.0),
        "raise_big_commitment": v.get("raise_big_commitment", 0.0),
        "raise_small_escape_risk": v.get("raise_small_escape_risk", 0.0),
        "raise_big_escape_risk": v.get("raise_big_escape_risk", 0.0),
        "raise_commitment_pressure": v.get("raise_commitment_pressure", 0.0),
        "raise_big_commitment_pressure": v.get("raise_big_commitment_pressure", 0.0),
        "raise_small_allowed": v.get("raise_small_allowed", False),
        "raise_big_allowed": v.get("raise_big_allowed", False),
        "is_reraise_spot": v.get("is_reraise_spot", False),
        "is_preflop_reraise_spot": v.get("is_preflop_reraise_spot", False),
        "is_postflop_reraise_spot": v.get("is_postflop_reraise_spot", False),
        "raise_commitment_notes": list(v.get("raise_commitment_notes", [])),
        "scores": metrics["scores"],
        "probabilities": probs,
        "raise_prob_sum": probs.get("raise_small", 0.0) + probs.get("raise_big", 0.0),
        "raw_intent": metrics["raw_intent"],
        "safe_intent": metrics["safe_intent"],
        "safe_intent_for_call": metrics["safe_intent_for_call"],
        "final_decide_action": metrics["final_action"],
        "verdict": verdict,
        "notes": notes,
        "hand_features": {
            "showdown_value_raw": hf.get("showdown_value_raw"),
            "overcards_score": hf.get("overcards_score"),
        },
        "board_features": {
            "board_risk": bf.get("board_risk"),
            "river_completion_risk": bf.get("river_completion_risk"),
        },
    }
    return round_float(result)


def status_counts(results):
    return {
        "pass": sum(1 for r in results if r["verdict"] == "pass"),
        "warning": sum(1 for r in results if r["verdict"] == "warning"),
        "fail": sum(1 for r in results if r["verdict"] == "fail"),
    }


def diagnosis(results):
    by_group = {}
    for r in results:
        by_group.setdefault(r["group"], []).append(r)
    group1_equity_warn = any(
        any(
            "villain_range_narrowness > 0.40" in note
            or "pressure_equity_penalty > 0.18" in note
            or "effective_equity dropped" in note
            for note in r["notes"]
        )
        for r in by_group.get("group1", [])
    )
    group2_fail = any(r["verdict"] == "fail" for r in by_group.get("group2", []))
    group3_warn = any(r["verdict"] != "pass" for r in by_group.get("group3", []))
    group4_warn = any(r["verdict"] != "pass" for r in by_group.get("group4", []))
    return {
        "no_facing_bet_equity_penalty": (
            "warning: no-facing-bet spots show excessive equity/range penalty"
            if group1_equity_warn
            else "pass: no-facing-bet equity penalty is within audit thresholds"
        ),
        "large_call_gate": (
            "fail: large call safety gate folds at least one strong-hand call"
            if group2_fail
            else "pass/warning: no strong-hand call gate failure detected"
        ),
        "turn_river_range_narrowness": (
            "warning: turn/river range scaling needs review"
            if group3_warn
            else "pass: range narrowness scales without exceeding audit thresholds"
        ),
        "raise_confidence": (
            "warning: value raise confidence/probability is below audit threshold in at least one spot"
            if group4_warn
            else "pass: value raise confidence is within audit thresholds"
        ),
    }


def recommendation(results):
    counts = status_counts(results)
    diag = diagnosis(results)
    if counts["fail"]:
        first_fix = "先修 bot.py 中 hard safety / board ownership 的明确工程行为，再进入 tuning。"
    elif counts["warning"]:
        first_fix = "建议先修最高频 warning 对应的变量空间，再进入参数 tuning。"
    else:
        first_fix = "可以进入 tuning；当前 audit 未发现阻断项。"
    return {
        "needs_bot_fix_first": bool(counts["fail"] or counts["warning"]),
        "can_enter_tuning": counts["fail"] == 0,
        "priority": first_fix,
        "diagnosis": diag,
    }


def md_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines)


def fmt(value):
    if isinstance(value, float):
        return f"{value:.4f}"
    return str(value)


def render_patch1_comparison(results):
    by_name = {r["spot_name"]: r for r in results}
    b2 = by_name.get("B2_large_call_nut_flush_turn", {})
    d4 = by_name.get("D4_board_only_straight_river", {})
    c1 = by_name.get("C1_flop_halfpot_bet", {})
    c3 = by_name.get("C3_river_halfpot_bet", {})
    c4 = by_name.get("C4_river_allin", {})
    b2_action = b2.get("final_decide_action", {}).get("action", "missing")
    rows = [
        ["B2 final action", PATCH1_BEFORE["B2_final_action"], b2_action, "pass" if b2_action != "fold" else "fail"],
        ["D4 raise_prob_sum", PATCH1_BEFORE["D4_raise_prob_sum"], fmt(d4.get("raise_prob_sum", 0.0)), "pass" if d4.get("raise_prob_sum", 1.0) <= 0.05 else "warning"],
        ["C1 flop half-pot narrowness", PATCH1_BEFORE["C1_flop_halfpot_narrowness"], fmt(c1.get("villain_range_narrowness", 0.0)), "pass" if c1.get("villain_range_narrowness", 1.0) <= 0.65 else "warning"],
        ["C3 river half-pot narrowness", PATCH1_BEFORE["C3_river_halfpot_narrowness"], fmt(c3.get("villain_range_narrowness", 0.0)), "pass" if c3.get("villain_range_narrowness", 1.0) <= 0.88 else "warning"],
        ["C4 river all-in narrowness", ">= 0.85", fmt(c4.get("villain_range_narrowness", 0.0)), "pass" if c4.get("villain_range_narrowness", 0.0) >= 0.85 else "warning"],
    ]
    return "\n".join(["## Patch 1 Comparison", md_table(["metric", "before/target", "after", "result"], rows), ""])


def render_patch2_markdown(results):
    counts = status_counts(results)
    group1 = [r for r in results if r["group"] == "group1"]
    group2 = [r for r in results if r["group"] == "group2"]
    group3 = [r for r in results if r["group"] == "group3"]
    group4 = [r for r in results if r["group"] == "group4"]
    group5 = [r for r in results if r["group"] == "group5"]
    return "\n".join(
        [
            "# MyBot 2.1 Behavior Audit Patch 2",
            "",
            "## Summary",
            md_table(
                ["total spots", "pass", "warning", "fail"],
                [[len(results), counts["pass"], counts["warning"], counts["fail"]]],
            ),
            "",
            "## Core Audit Groups",
            md_table(
                ["spot", "group", "raw_equity", "effective_equity", "villain_range_narrowness", "raise_prob_sum", "verdict", "notes"],
                [
                    [
                        r["spot_name"],
                        r["group"],
                        fmt(r["raw_equity"]),
                        fmt(r["effective_equity"]),
                        fmt(r["villain_range_narrowness"]),
                        fmt(r["raise_prob_sum"]),
                        r["verdict"],
                        "; ".join(r["notes"]),
                    ]
                    for r in group1 + group2 + group3 + group4
                ],
            ),
            "",
            "## Targeted Raise Commitment Spots",
            md_table(
                [
                    "spot",
                    "synthetic_approximation",
                    "raise_big_commitment",
                    "raise_big_escape_risk",
                    "is_preflop_reraise_spot",
                    "is_postflop_reraise_spot",
                    "raise_big_allowed",
                    "raise_big_score",
                    "raise_big_prob",
                    "raw_intent",
                    "safe_intent",
                    "final_action",
                ],
                [
                    [
                        r["spot_name"],
                        str(r["synthetic_approximation"]).lower(),
                        fmt(r["raise_big_commitment"]),
                        fmt(r["raise_big_escape_risk"]),
                        str(r["is_preflop_reraise_spot"]).lower(),
                        str(r["is_postflop_reraise_spot"]).lower(),
                        str(r["raise_big_allowed"]).lower(),
                        fmt(r["scores"].get("raise_big", 0.0)),
                        fmt(r["probabilities"].get("raise_big", 0.0)),
                        r["raw_intent"],
                        r["safe_intent"],
                        json.dumps(r["final_decide_action"], ensure_ascii=False),
                    ]
                    for r in group5
                ],
            ),
            "",
            "## Files",
            "- JSON and Markdown written by this audit run.",
            "",
        ]
    )


def render_markdown(results, output_prefix=DEFAULT_OUTPUT_PREFIX):
    if output_prefix.endswith("patch2"):
        return render_patch2_markdown(results)
    counts = status_counts(results)
    rec = recommendation(results)
    concerning = "none"
    for r in results:
        if r["verdict"] == "fail":
            concerning = f"{r['spot_name']}: {r['notes'][0]}"
            break
    if concerning == "none":
        for r in results:
            if r["verdict"] == "warning":
                concerning = f"{r['spot_name']}: {r['notes'][0]}"
                break

    group1 = [r for r in results if r["group"] == "group1"]
    group2 = [r for r in results if r["group"] == "group2"]
    group3 = [r for r in results if r["group"] == "group3"]
    group4 = [r for r in results if r["group"] == "group4"]

    parts = [
        "# MyBot 2.1 Behavior Audit",
        "",
        "## Summary",
        md_table(
            ["total spots", "pass", "warning", "fail", "most concerning issue"],
            [[len(results), counts["pass"], counts["warning"], counts["fail"], concerning]],
        ),
        "",
        "## Group 1: No-facing-bet equity penalty",
        md_table(
            ["spot", "raw_equity", "effective_equity", "penalty", "villain_range_narrowness", "raise_confidence", "verdict", "notes"],
            [
                [
                    r["spot_name"],
                    fmt(r["raw_equity"]),
                    fmt(r["effective_equity"]),
                    fmt(r["pressure_equity_penalty"]),
                    fmt(r["villain_range_narrowness"]),
                    fmt(r["raise_confidence"]),
                    r["verdict"],
                    "; ".join(r["notes"]),
                ]
                for r in group1
            ],
        ),
        "",
        "## Group 2: Large call gate",
        md_table(
            ["spot", "made_strength", "showdown_value", "equity_margin", "effective_call_risk", "safe_intent_for_call", "final_action", "verdict", "notes"],
            [
                [
                    r["spot_name"],
                    fmt(r["made_strength"]),
                    fmt(r["showdown_value"]),
                    fmt(r["equity_margin"]),
                    fmt(r["effective_call_risk"]),
                    r["safe_intent_for_call"],
                    json.dumps(r["final_decide_action"], ensure_ascii=False),
                    r["verdict"],
                    "; ".join(r["notes"]),
                ]
                for r in group2
            ],
        ),
        "",
        "## Group 3: Turn/River range narrowness",
        md_table(
            ["spot", "street", "villain_range_narrowness", "last_aggressor_strength", "pressure_equity_penalty", "verdict", "notes"],
            [
                [
                    r["spot_name"],
                    r["street"],
                    fmt(r["villain_range_narrowness"]),
                    fmt(r["last_aggressor_strength"]),
                    fmt(r["pressure_equity_penalty"]),
                    r["verdict"],
                    "; ".join(r["notes"]),
                ]
                for r in group3
            ],
        ),
        "",
        "## Group 4: Value raise confidence",
        md_table(
            ["spot", "value_confidence", "raise_confidence", "raise_prob_sum", "board_only_strength", "private_contribution_score", "verdict", "notes"],
            [
                [
                    r["spot_name"],
                    fmt(r["value_confidence"]),
                    fmt(r["raise_confidence"]),
                    fmt(r["raise_prob_sum"]),
                    fmt(r["board_only_strength"]),
                    fmt(r["private_contribution_score"]),
                    r["verdict"],
                    "; ".join(r["notes"]),
                ]
                for r in group4
            ],
        ),
        "",
        "## Diagnosis",
        f"1. no-facing-bet 是否过度降低 effective_equity: {rec['diagnosis']['no_facing_bet_equity_penalty']}",
        f"2. large call gate 是否过严: {rec['diagnosis']['large_call_gate']}",
        f"3. turn/river range 是否过强: {rec['diagnosis']['turn_river_range_narrowness']}",
        f"4. raise_confidence 是否过低: {rec['diagnosis']['raise_confidence']}",
        "",
        "## Recommendation",
        f"- 是否需要先修 bot.py: {'yes' if rec['needs_bot_fix_first'] else 'no'}",
        f"- 是否可以进入 tuning: {'yes' if rec['can_enter_tuning'] else 'no'}",
        f"- 最优先修复项: {rec['priority']}",
        "",
    ]
    if output_prefix.endswith("patch1"):
        parts.insert(6, render_patch1_comparison(results))
    return "\n".join(parts)


def main():
    global BOT_PATH, OUT_DIR, BOT_NAME
    parser = argparse.ArgumentParser(description="Audit MyBot 2.1 behavior on synthetic spots.")
    parser.add_argument("--output-prefix", default=DEFAULT_OUTPUT_PREFIX)
    parser.add_argument("--bot-path", default=str(BOT_PATH))
    parser.add_argument("--bot-name", default="mybot_2_1")
    args = parser.parse_args()
    BOT_PATH = Path(args.bot_path)
    BOT_NAME = args.bot_name
    OUT_DIR = BOT_PATH.parent
    json_path = OUT_DIR / f"{args.output_prefix}.json"
    md_path = OUT_DIR / f"{args.output_prefix}.md"
    bot = load_bot(BOT_PATH)
    results = []
    for spot in build_spots():
        metrics = evaluate_pipeline(bot, spot["state"])
        verdict, notes = judge_spot(spot["name"], spot["group"], metrics, results)
        results.append(flatten_result(spot, metrics, verdict, notes))
    add_group3_comparison_notes(results)
    payload = {
        "bot_path": str(BOT_PATH),
        "total_spots": len(results),
        "counts": status_counts(results),
        "results": results,
    }
    if not args.output_prefix.endswith("patch2"):
        payload["recommendation"] = recommendation(results)
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8-sig")
    md_path.write_text(render_markdown(results, args.output_prefix), encoding="utf-8-sig")
    print(json.dumps({"json": str(json_path), "markdown": str(md_path), "counts": payload["counts"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
