"""Fair GTO chart comparison: same bot framework, only preflop charts differ.

Creates two identical bots differing ONLY in their preflop chart source:
  - original: 5.2.7 hand-crafted charts
  - pav: PokerCoaching solver charts (from Pav7.9)

Both use the same Beta postflop engine, exploit logic, and config.
"""

import json, os, random, shutil, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
BETA_DIR = BOTS_DIR / "mybot_6_0_beta"
PAV79_PATH = BOTS_DIR / "external_pav_skantbot7_9" / "bot.py"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match


def build_pav_chart_bot():
    """Copy Beta, replace its charts with Pav79's PokerCoaching charts."""
    tmp_dir = ENGINE_DIR / "_chart_test_pav"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    shutil.copytree(BETA_DIR, tmp_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    # Read Pav79's charts
    pav79_src = PAV79_PATH.read_text(encoding="utf-8")

    # Extract _expand_to_freq_dict function
    func_start = pav79_src.find("def _expand_to_freq_dict")
    func_end = pav79_src.find("\ndef ", func_start + 10)
    expand_func = pav79_src[func_start:func_end]

    # Extract RANK_IDX
    rank_idx_line = "RANK_IDX = {r: i for i, r in enumerate(RANKS)}\n"

    # Extract chart sections from Pav79
    rfi_start = pav79_src.find("# === RFI (open) ranges by position ===")
    hu_end = pav79_src.find("# =============================================", rfi_start + 5000)
    if hu_end < 0:
        hu_end = pav79_src.find("\n\n\n", rfi_start + 5000)
    pav_charts = pav79_src[rfi_start:hu_end]

    # Build replacement for Beta's actions.py chart section
    beta_actions_path = tmp_dir / "core" / "actions.py"
    beta_actions = beta_actions_path.read_text(encoding="utf-8")

    # Find where to insert
    chart_marker = "# GTO Preflop Charts"
    chart_end_marker = "# Chart Helpers"

    # Build new charts section
    new_charts = f"""# GTO Preflop Charts (PokerCoaching solver-based)
# Source: Pav7.9 / PokerCoaching "Implementable GTO", 100bb cash, no rake

from typing import Dict, Tuple

RANKS = "23456789TJQKA"
RANK_IDX = {{r: i for i, r in enumerate(RANKS)}}

{expand_func}

{pav_charts}

# Compat aliases for Beta code
CALL_VS_OPEN = THREEBET_CALL_FREQS  # Beta uses CALL_VS_OPEN, Pav uses THREEBET_CALL_FREQS
HU_BTN_OPEN = HU_BTN_OPEN_FREQS
HU_BB_CALL_VS_BTN = HU_BB_CALL_FREQS
FOURBET_VALUE = _expand_to_freq_dict("QQ+,AKs,AKo")
FOURBET_BLUFF = _expand_to_freq_dict("A5s,A4s")
FIVEBET_JAM = _expand_to_freq_dict("KK+,AKs")
TIGHT_MONSTERS = {{"AA", "KK"}}
PURE_MONSTERS = {{"AA", "KK", "QQ", "AKs"}}

# Chart Helpers
"""

    # Find positions in beta_actions
    chart_start = beta_actions.find(chart_marker)
    chart_end = beta_actions.find(chart_end_marker)

    if chart_start < 0 or chart_end < 0:
        print("ERROR: Could not find chart section markers in actions.py")
        print(f"  chart_marker found: {chart_start >= 0}")
        print(f"  chart_end_marker found: {chart_end >= 0}")
        return None

    new_actions = beta_actions[:chart_start] + new_charts + beta_actions[chart_end + len(chart_end_marker):]
    beta_actions_path.write_text(new_actions, encoding="utf-8")

    # Update config
    cfg_path = tmp_dir / "config.py"
    cfg = cfg_path.read_text(encoding="utf-8")
    cfg = cfg.replace("MYBOT_6_0_BETA", "CHART_TEST_PAV")
    cfg_path.write_text(cfg, encoding="utf-8")

    # Update bot.py docstring
    bot_path = tmp_dir / "bot.py"
    bot = bot_path.read_text(encoding="utf-8")
    bot = bot.replace("MyBot 6.0 Beta", "ChartTest_PokerCoaching")
    bot_path.write_text(bot, encoding="utf-8")

    # Create submit version
    submit_dir = BOTS_DIR / "_chart_test_pav_submit"
    if submit_dir.exists():
        shutil.rmtree(submit_dir)
    submit_dir.mkdir()

    # Bundle
    sys.path.insert(0, str(tmp_dir))
    import importlib.util
    spec = importlib.util.spec_from_file_location("bot", str(tmp_dir / "bot.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # Write bundled bot.py (simple concatenation for testing)
    # For proper bundling, run the bundle script
    bundle_script = tmp_dir / "bundle.py"
    bundle_src = bundle_script.read_text(encoding="utf-8")
    bundle_src = bundle_src.replace("mybot_6_0_beta_submit", "_chart_test_pav_submit")
    bundle_script.write_text(bundle_src, encoding="utf-8")

    # Use source directory directly (skip bundling to avoid Windows file locks)
    print(f"Built variant at: {tmp_dir}")
    return str(tmp_dir)


def test_charts():
    """H2H comparison: same framework, different charts."""
    # Build PokerCoaching variant
    pav_bot = build_pav_chart_bot()
    if not pav_bot:
        return

    original_bot = str(BOTS_DIR / "mybot_6_0_beta_submit" / "bot.py")

    opponents = [
        ("shark", str(BOTS_DIR / "shark" / "bot.py")),
        ("logic_balanced", str(BOTS_DIR / "logic_balanced" / "bot.py")),
        ("logic_position", str(BOTS_DIR / "logic_position" / "bot.py")),
        ("anti_balanced_v1", str(BOTS_DIR / "mybot_anti_balanced_v1" / "bot.py")),
        ("toby_loose_aggr", str(BOTS_DIR / "external_toby_loose_aggressive" / "bot.py")),
    ]

    print("\n" + "=" * 60)
    print("GTO CHART COMPARISON (same Beta framework)")
    print("original = 5.2.7 hand-crafted | pav = PokerCoaching solver")
    print("=" * 60)

    results = []

    # Test 1: Direct H2H
    print("\n--- Direct H2H ---")
    h2h_total = 0
    for seed in [9001, 9002, 9003]:
        r = run_match(
            f"chart_test_h2h_{seed}",
            {"original": original_bot, "pav": pav_bot},
            n_hands=200, verbose=False, seed=seed,
        )
        d = int(r["chip_delta"]["pav"])
        h2h_total += d
        print(f"  s={seed}: pav(PokerCoaching) vs original: {d:+7d}")
    results.append(("Direct H2H (pav vs original)", h2h_total, h2h_total / 3))

    # Test 2: Both vs common opponents
    print("\n--- Cross-comparison vs common opponents ---")
    for opp_name, opp_path in opponents:
        orig_total = 0
        pav_total = 0
        for seed in [9001, 9002]:
            r1 = run_match(
                f"chart_orig_{opp_name}_{seed}",
                {"original": original_bot, opp_name: opp_path},
                n_hands=200, verbose=False, seed=seed,
            )
            r2 = run_match(
                f"chart_pav_{opp_name}_{seed}",
                {"pav": pav_bot, opp_name: opp_path},
                n_hands=200, verbose=False, seed=seed,
            )
            orig_total += int(r1["chip_delta"]["original"])
            pav_total += int(r2["chip_delta"]["pav"])
        diff = pav_total - orig_total
        better = "PokerCoaching" if diff > 0 else "original" if diff < 0 else "TIE"
        print(f"  vs {opp_name:25s}: orig={orig_total:+7d}  pav={pav_total:+7d}  diff={diff:+6d}  ({better})")
        results.append((f"vs {opp_name}", pav_total - orig_total, (pav_total - orig_total) / 2))

    print("\n=== SUMMARY ===")
    total_diff = sum(r[1] for r in results)
    wins = sum(1 for r in results if r[1] > 0)
    losses = sum(1 for r in results if r[1] < 0)
    print(f"PokerCoaching charts: {wins}W/{losses}L, total diff={total_diff:+d}")
    if total_diff > 0:
        print("VERDICT: PokerCoaching charts are BETTER. Use them in Gamma.")
    else:
        print("VERDICT: original charts are better. Keep them.")

    # Cleanup
    shutil.rmtree(ENGINE_DIR / "_chart_test_pav", ignore_errors=True)
    shutil.rmtree(BOTS_DIR / "_chart_test_pav_submit", ignore_errors=True)


if __name__ == "__main__":
    test_charts()
