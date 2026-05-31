"""Quick bust-path probe: 2 seeds x 400 hands, capture per-hand data. Temporary."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from sandbox.match import run_match

BOT_DIR = os.path.join(os.path.dirname(__file__), "bots")
BOTS = {
    "value_risk_v3":       f"{BOT_DIR}/mybot_value_risk_v3",
    "drawdisc_v1":         f"{BOT_DIR}/mybot_final_drawdiscipline_v1",
    "anti_balanced_v1":    f"{BOT_DIR}/mybot_anti_balanced_v1",
    "Pav_7_7":             f"{BOT_DIR}/external_pav_skantbot7_7",
    "Pav_7_8":             f"{BOT_DIR}/external_pav_skantbot7_8",
    "Pav_7_9":             f"{BOT_DIR}/external_pav_skantbot7_9",
}

out_dir = os.path.join(os.path.dirname(__file__), "bust_probe_output")
os.makedirs(out_dir, exist_ok=True)

results = {}
for seed in [8101, 8102]:
    print(f"Running seed {seed} ...", flush=True)
    result = run_match(f"bust_probe_{seed}", BOTS, n_hands=400, verbose=False, seed=seed)

    # Extract per-hand summaries
    hands = []
    for h in result.get("hands", []):
        hands.append({
            "hand_num": h.get("hand_num"),
            "street": h.get("street", ""),
            "pot": h.get("pot", 0),
            "community_cards": h.get("community_cards", []),
            "showdown": h.get("showdown", False),
            "winners": h.get("winners", []),
            "action_log": h.get("action_log", []),
            "final_stacks": h.get("final_stacks", {}),
        })

    summary = {
        "match_id": result["match_id"],
        "seed": seed,
        "n_hands": result["n_hands"],
        "duration_s": result["duration_s"],
        "final_stacks": result["final_stacks"],
        "chip_delta": result["chip_delta"],
        "bot_errors": result["bot_errors"],
        "hands": hands,
    }
    results[f"seed_{seed}"] = summary

with open(os.path.join(out_dir, "bust_probe.json"), "w") as f:
    json.dump(results, f, indent=2)

print("Done.")
for s, r in results.items():
    deltas = r["chip_delta"]
    print(f"\n{s}: {r['n_hands']} hands, {r['duration_s']}s")
    for bid, d in sorted(deltas.items(), key=lambda x: -x[1]):
        print(f"  {bid}: {d:+}")
