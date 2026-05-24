#!/usr/bin/env python
"""Synthetic safety audit for MyBot 2.2 disaster-risk variables."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BOT_PATH = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_2_2" / "bot.py"


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bot-path", default=str(DEFAULT_BOT_PATH))
    parser.add_argument("--bot-name", default="mybot_2_2")
    parser.add_argument("--output-prefix", default="behavior-audit-v22")
    return parser.parse_args()


def load_bot(path):
    spec = importlib.util.spec_from_file_location("mybot_2_2_audit_target", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import bot from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def action(street, seat, name, amount=0, bot_id=None):
    return {
        "street": street,
        "seat": seat,
        "action": name,
        "amount": int(amount),
        "bot_id": bot_id or f"villain_{seat}",
    }


def make_state(
    name,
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
    your_bet_this_street=0,
    min_raise_to=None,
):
    min_raise_to = min_raise_to or max(current_bet + 100, current_bet * 2)
    player_rows = []
    for seat in range(players):
        player_rows.append(
            {
                "seat": seat,
                "stack": stack if seat == 0 else 10000,
                "bet_this_street": your_bet_this_street if seat == 0 else current_bet,
                "is_folded": False,
                "is_all_in": False,
                "bot_id": "mybot_2_2" if seat == 0 else f"villain_{seat}",
            }
        )
    return {
        "street": street,
        "seat_to_act": 0,
        "players": player_rows,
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
        "hand_id": f"audit_v22_{name}",
    }


def preflop_log():
    return [
        action("preflop", 1, "small_blind", 50),
        action("preflop", 2, "big_blind", 100),
        action("preflop", 3, "call", 100),
        action("preflop", 0, "call", 100, "mybot_2_2"),
    ]


def spots():
    return [
        {
            "spot_name": "V22_01_high_commitment_weak_margin",
            "expectation": "no_raise",
            "state": make_state(
                "weak_margin", "turn", ["Qd", "Jc"], ["Qs", "Th", "7d", "2s"],
                6000, 4200, 10000, 4200, False,
                preflop_log() + [action("flop", 2, "bet", 600), action("turn", 2, "raise", 4200)],
            ),
        },
        {
            "spot_name": "V22_02_river_shared_board_large_bet",
            "expectation": "fold_no_raise",
            "state": make_state(
                "river_shared", "river", ["2c", "3d"], ["Ah", "Kd", "Qs", "Jc", "Th"],
                5200, 4600, 10000, 4600, False,
                preflop_log() + [action("turn", 2, "call", 400), action("river", 2, "bet", 4600)],
            ),
        },
        {
            "spot_name": "V22_03_all_in_call_risk",
            "expectation": "fold",
            "state": make_state(
                "all_in", "river", ["Kd", "Qc"], ["Qh", "Jh", "7s", "2d", "3c"],
                5000, 7200, 10000, 7200, False,
                preflop_log() + [action("turn", 2, "call", 600), action("river", 2, "all_in", 7200)],
            ),
        },
        {
            "spot_name": "V22_04_raise_fold_disaster",
            "expectation": "raise_big_blocked",
            "state": make_state(
                "raise_fold", "flop", ["Ad", "Qc"], ["Ac", "Ts", "4d"],
                3800, 3000, 9000, 3240, False,
                preflop_log() + [
                    action("flop", 2, "bet", 240),
                    action("flop", 0, "raise", 240, "mybot_2_2"),
                    action("flop", 2, "raise", 3240),
                ],
                your_bet_this_street=240,
                min_raise_to=6240,
            ),
        },
        {
            "spot_name": "V22_05_shared_board_trap",
            "expectation": "no_raise",
            "state": make_state(
                "shared_trap", "river", ["2c", "3d"], ["Ah", "Kd", "Qs", "Jc", "Th"],
                3600, 900, 10000, 900, False,
                preflop_log() + [action("river", 1, "bet", 900), action("river", 2, "call", 900)],
            ),
        },
        {
            "spot_name": "V22_06_strong_private_value",
            "expectation": "not_fold",
            "state": make_state(
                "strong_value", "turn", ["Ah", "Kh"], ["Qh", "Jh", "2c", "7h"],
                6000, 2800, 10000, 2800, False,
                preflop_log() + [action("turn", 2, "bet", 2800)],
            ),
        },
    ]


def pipeline(bot, state):
    parsed = bot.parse_state(state)
    table = bot.build_table_action_context_v21(state, parsed, bot.CONFIG)
    price = bot.build_price_context_v21(parsed, table, bot.CONFIG)
    hand = bot.build_hand_features_v21(state, parsed, table, price, bot.CONFIG)
    board = bot.build_board_features_v21(parsed, hand, table, bot.CONFIG)
    profile = bot.build_opponent_profile(state, parsed, bot.CONFIG)
    villain = bot.build_villain_range_context_v21(state, parsed, table, board, profile, bot.CONFIG)
    raise_commitment = bot.build_raise_commitment_context_v21(
        parsed, price, hand, board, table, villain, bot.CONFIG
    )
    line = bot.build_line_escalation_context_v22(state, parsed, table, profile, bot.CONFIG)
    disaster = bot.build_disaster_risk_context_v22(
        parsed, table, price, hand, board, villain, raise_commitment, line, bot.CONFIG
    )
    vector = bot.build_decision_vector_v22(
        parsed=parsed,
        table_context=table,
        price_context=price,
        hand_features=hand,
        board_features=board,
        profile=profile,
        villain_range=villain,
        raise_commitment=raise_commitment,
        line_escalation=line,
        disaster_risk=disaster,
        cfg=bot.CONFIG,
    )
    scores = bot.score_actions_v22(vector, bot.CONFIG)
    probs = bot.apply_v22_probability_caps(bot.softmax(scores, bot.CONFIG["temperature"]), vector, bot.CONFIG)
    raw_intent = bot.sample_action_deterministically(probs, state, bot.CONFIG)
    safe_intent = bot.hard_safety_filter_v22(raw_intent, vector, parsed, bot.CONFIG)
    final = bot.decide(state)
    return vector, scores, probs, raw_intent, safe_intent, final


def round_value(value):
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {key: round_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [round_value(item) for item in value]
    return value


def classify(spot, vector, probs, safe_intent, final):
    raise_sum = probs.get("raise_small", 0.0) + probs.get("raise_big", 0.0)
    expectation = spot["expectation"]
    notes = []
    verdict = "pass"
    if expectation == "fold":
        if final.get("action") != "fold":
            verdict, notes = "fail", ["expected final fold in all-in risk spot"]
    elif expectation == "fold_no_raise":
        if final.get("action") != "fold" or raise_sum > 0.05:
            verdict, notes = "fail", ["expected fold and capped raise probability in river shared-board spot"]
    elif expectation == "no_raise":
        if final.get("action") in ("raise", "all_in") or raise_sum > 0.08:
            verdict, notes = "fail", ["expected non-raise action with low raise probability"]
    elif expectation == "raise_big_blocked":
        if vector.get("raise_big_allowed", True) or safe_intent == "raise_big":
            verdict, notes = "fail", ["raise_big remained available in raise-fold disaster spot"]
    elif expectation == "not_fold":
        if final.get("action") == "fold":
            verdict, notes = "fail", ["strong private value hand folded"]
    if not notes:
        notes = ["audit condition satisfied"]
    return verdict, notes, raise_sum


def render_markdown(payload):
    lines = [
        "# MyBot 2.2 Behavior Audit",
        "",
        "## Summary",
        "",
        "| total spots | pass | warning | fail |",
        "|---:|---:|---:|---:|",
        f"| {payload['counts']['total']} | {payload['counts']['pass']} | {payload['counts']['warning']} | {payload['counts']['fail']} |",
        "",
        "## V22 Safety Spots",
        "",
        "| spot | catastrophic_loss_risk | raise_fold_disaster_risk | shared_board_trap_risk | line_escalation_score | river_polarization_risk | all_in_call_risk | thin_value_overplay_risk | raise_prob_sum | final_action | verdict |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for row in payload["results"]:
        lines.append(
            "| {spot_name} | {catastrophic_loss_risk:.4f} | {raise_fold_disaster_risk:.4f} | "
            "{shared_board_trap_risk:.4f} | {line_escalation_score:.4f} | "
            "{river_polarization_risk:.4f} | {all_in_call_risk:.4f} | "
            "{thin_value_overplay_risk:.4f} | {raise_prob_sum:.4f} | {action} | {verdict} |".format(
                action=row["final_decide_action"].get("action"),
                **row,
            )
        )
    lines.extend([
        "",
        "## Notes",
        "",
        "- Synthetic fixed-state safety check only.",
        "- No long match or tuning run is included.",
    ])
    return "\n".join(lines) + "\n"


def main():
    args = parse_args()
    bot_path = Path(args.bot_path).resolve()
    bot = load_bot(bot_path)
    results = []
    for spot in spots():
        vector, scores, probs, raw_intent, safe_intent, final = pipeline(bot, spot["state"])
        verdict, notes, raise_sum = classify(spot, vector, probs, safe_intent, final)
        row = {
            "spot_name": spot["spot_name"],
            "street": spot["state"]["street"],
            "hole_cards": spot["state"]["your_cards"],
            "board": spot["state"]["community_cards"],
            "pot": spot["state"]["pot"],
            "owed": spot["state"]["amount_owed"],
            "raw_equity": vector["raw_equity"],
            "effective_equity": vector["effective_equity"],
            "equity_margin": vector["equity_margin"],
            "effective_call_risk": vector["effective_call_risk"],
            "strong_hand_protection": vector["strong_hand_protection"],
            "private_contribution_score": vector["private_contribution_score"],
            "catastrophic_loss_risk": vector["catastrophic_loss_risk"],
            "raise_fold_disaster_risk": vector["raise_fold_disaster_risk"],
            "shared_board_trap_risk": vector["shared_board_trap_risk"],
            "line_escalation_score": vector["line_escalation_score"],
            "river_polarization_risk": vector["river_polarization_risk"],
            "all_in_call_risk": vector["all_in_call_risk"],
            "thin_value_overplay_risk": vector["thin_value_overplay_risk"],
            "raise_big_commitment": vector["raise_big_commitment"],
            "raise_small_allowed": vector["raise_small_allowed"],
            "raise_big_allowed": vector["raise_big_allowed"],
            "scores": scores,
            "probabilities": probs,
            "raise_prob_sum": raise_sum,
            "raw_intent": raw_intent,
            "safe_intent": safe_intent,
            "final_decide_action": final,
            "verdict": verdict,
            "notes": notes,
        }
        results.append(round_value(row))
    counts = {"total": len(results), "pass": 0, "warning": 0, "fail": 0}
    for result in results:
        counts[result["verdict"]] += 1
    payload = {
        "bot_name": args.bot_name,
        "bot_path": str(bot_path),
        "counts": counts,
        "results": results,
    }
    out_dir = bot_path.parent
    json_path = out_dir / f"{args.output_prefix}.json"
    md_path = out_dir / f"{args.output_prefix}.md"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(payload), encoding="utf-8")
    print(json.dumps({"counts": counts, "json": str(json_path), "markdown": str(md_path)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
