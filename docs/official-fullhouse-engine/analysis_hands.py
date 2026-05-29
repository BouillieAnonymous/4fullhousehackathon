"""Run matches and save detailed hand records for analysis."""
import json
import sys
import os

# Add sandbox to path
sys.path.insert(0, os.path.dirname(__file__))
from sandbox.match import run_match


def run_and_save(bot_paths, n_hands=200, seed=42, label="hu"):
    """Run a match and save full hand data."""
    print(f"Running {label} match: {len(bot_paths)} bots, {n_hands} hands, seed={seed}")

    result = run_match(
        match_id=f"analysis_{label}_{seed}",
        bot_paths=bot_paths,
        n_hands=n_hands,
        verbose=False,
        seed=seed,
    )

    # Extract key data from each hand
    hands_data = []
    for i, hand in enumerate(result.get("hands", [])):
        entry = {
            "hand_num": hand.get("hand_num", i),
            "hand_id": hand.get("hand_id", ""),
            "street": hand.get("street", ""),
            "pot": hand.get("pot", 0),
            "community_cards": hand.get("community_cards", []),
            "showdown": hand.get("showdown", False),
            "winners": hand.get("winners", []),
            "action_log": hand.get("action_log", []),
            "revealed_cards": hand.get("revealed_cards", {}),
            "final_stacks": hand.get("final_stacks", {}),
        }
        hands_data.append(entry)

    summary = {
        "label": label,
        "match_id": result["match_id"],
        "seed": seed,
        "n_hands_played": len(hands_data),
        "final_stacks": result.get("final_stacks", {}),
        "chip_delta": result.get("chip_delta", {}),
        "bot_errors": result.get("bot_errors", {}),
        "duration_s": result.get("duration_s", 0),
        "hands": hands_data,
    }

    # Save to file
    out_dir = os.path.join(os.path.dirname(__file__), "analysis_output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"match_{label}_seed{seed}.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"  Saved {len(hands_data)} hands to {out_path}")
    return summary


if __name__ == "__main__":
    bot_dir = "bots"

    mybot = f"{bot_dir}/mybot_5_2_1_submit/bot.py"
    pav = f"{bot_dir}/external_pav_skantbot7_9/bot.py"
    shark = f"{bot_dir}/shark/bot.py"
    aggressor = f"{bot_dir}/aggressor/bot.py"
    mathematician = f"{bot_dir}/mathematician/bot.py"
    refbot = f"{bot_dir}/ref_bot_2/bot.py"

    # Run 3 HU matches with detailed logging
    for seed in [42, 123, 777]:
        run_and_save({"mybot_5_2_1": mybot, "pav_7_9": pav}, n_hands=200, seed=seed, label="hu")

    # Run 3 6-player matches
    bots_6p = {"mybot_5_2_1": mybot, "pav_7_9": pav, "aggressor": aggressor,
               "shark": shark, "mathematician": mathematician, "ref_bot_2": refbot}
    for seed in [42, 200, 400]:
        run_and_save(bots_6p, n_hands=200, seed=seed, label="6p")

    print("\nDone! All match data saved to analysis_output/")
