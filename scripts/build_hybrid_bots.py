"""Build MyBot 3.0 Phase 3 v0 hybrid bots from baselines + safety veto."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"

HYBRIDS = {
    "mybot_3_0_hybrid_a": "mybot_v_final_c",
    "mybot_3_0_hybrid_b": "mybot_final_drawdiscipline_v1",
    "mybot_3_0_hybrid_c": "mybot_v5_candidate",
}

VETO_MODULE = BOTS_DIR / "mybot_3_0" / "_safety_veto_v0.py"


def build_hybrid(hybrid_name, baseline_name):
    hybrid_dir = BOTS_DIR / hybrid_name
    hybrid_dir.mkdir(parents=True, exist_ok=True)
    baseline_path = BOTS_DIR / baseline_name / "bot.py"
    hybrid_path = hybrid_dir / "bot.py"

    baseline_code = baseline_path.read_text(encoding="utf-8")

    # Inject the safety veto wrapper
    # 1. Change BOT_NAME
    original_bot_name = None
    for line in baseline_code.split("\n"):
        if line.strip().startswith("BOT_NAME"):
            original_bot_name = line.strip()
            break
    if original_bot_name:
        baseline_code = baseline_code.replace(
            original_bot_name,
            f'BOT_NAME = "{hybrid_name.upper()}"',
        )

    # 2. Rename baseline decide() to _baseline_decide()
    #    The function is: def decide(game_state: dict) -> dict:
    baseline_code = baseline_code.replace(
        "def decide(game_state: dict) -> dict:",
        "def _baseline_decide(game_state: dict) -> dict:",
    )

    # 3. Append veto import + new decide() wrapper + veto code
    veto_code = VETO_MODULE.read_text(encoding="utf-8")

    wrapper = """

# ===== MyBot 3.0 Phase 3 v0 Safety Veto Wrapper =====
# Inlined from _safety_veto_v0.py

""" + veto_code + """


def decide(game_state: dict) -> dict:
    \"\"\"MyBot 3.0 Hybrid: baseline core + narrow safety veto.\"\"\"
    try:
        action = _baseline_decide(game_state)
    except Exception:
        if game_state.get("can_check", False):
            return {"action": "check"}
        return {"action": "fold"}

    # Apply narrow safety veto
    try:
        vetoed_action, triggered, reason = safety_veto_v0(game_state, action)
        return vetoed_action
    except Exception:
        # If veto crashes, return original baseline action
        return action
"""

    full_code = baseline_code + wrapper
    hybrid_path.write_text(full_code, encoding="utf-8")
    print(f"  Created: {hybrid_name} ({len(full_code)} bytes) — baseline={baseline_name}")

    # Also copy any auxiliary files from baseline
    for aux_name in ["README.md"]:
        aux_path = BOTS_DIR / baseline_name / aux_name
        if aux_path.exists():
            dest = hybrid_dir / aux_name
            dest.write_text(aux_path.read_text(encoding="utf-8"))
            print(f"    Copied: {aux_name}")


def main():
    print("=== Building MyBot 3.0 Hybrid Bots ===")
    for hybrid_name, baseline_name in HYBRIDS.items():
        build_hybrid(hybrid_name, baseline_name)
    print("\nDone. Run validator to verify.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
