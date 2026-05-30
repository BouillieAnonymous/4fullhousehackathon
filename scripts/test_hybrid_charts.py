"""Test hybrid charts: PokerCoaching ranges + 0.75 mixed frequencies.

Hypothesis: Pav's solver-verified hand selection + our mixed frequencies
for the tightness pipeline = better than either pure approach.
"""

import json, os, re, shutil, sys, time
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
BETA_DIR = BOTS_DIR / "mybot_6_0_beta"

sys.path.insert(0, str(ENGINE_DIR))
from sandbox.match import run_match

# Parse Pav79's PokerCoaching ranges
pav79 = (BOTS_DIR / "external_pav_skantbot7_9" / "bot.py").read_text(encoding="utf-8")

# Extract range strings from Pav79's RFI_FREQS
pav_rfi = {}
for line in pav79.split("\n"):
    m = re.search(r'"([A-Z]+)":\s*_expand_to_freq_dict\("([^"]+)"\)', line)
    if m:
        pav_rfi[m.group(1)] = m.group(2)

# Extract 3bet ranges
pav_3bet = {}
in_3bet = False
for line in pav79.split("\n"):
    if "THREEBET_FREQS" in line and "Dict" in line:
        in_3bet = True
        continue
    if in_3bet and line.strip().startswith("}"):
        break
    if in_3bet:
        m = re.search(r'\("([A-Z]+)",\s*"([A-Z]+)"\):\s*_expand_to_freq_dict\("([^"]+)"\)', line)
        if m:
            pav_3bet[(m.group(1), m.group(2))] = m.group(3)

# Extract call ranges
pav_call = {}
in_call = False
for line in pav79.split("\n"):
    if "THREEBET_CALL_FREQS" in line and "Dict" in line:
        in_call = True
        continue
    if in_call and line.strip().startswith("}"):
        break
    if in_call:
        m = re.search(r'\("([A-Z]+)",\s*"([A-Z]+)"\):\s*_expand_to_freq_dict\("([^"]+)"\)', line)
        if m:
            pav_call[(m.group(1), m.group(2))] = m.group(3)

RANKS = "23456789TJQKA"

def expand_range(range_str, freq=0.75):
    """Expand a range string into {hand: freq} dict."""
    result = {}
    if not range_str or not range_str.strip():
        return result
    for raw in range_str.split(","):
        part = raw.strip()
        if not part: continue
        # Pairs
        if len(part) >= 2 and part[0] == part[1]:
            r = part[0]
            if len(part) == 2:
                result[r + r] = freq
            elif part[2:] == "+":
                idx = RANKS.index(r)
                for i in range(idx, len(RANKS)):
                    result[RANKS[i] + RANKS[i]] = freq
            elif "-" in part:
                bits = part.split("-")
                lo = RANKS.index(bits[0][0]); hi = RANKS.index(bits[1][0])
                for i in range(min(lo, hi), max(lo, hi) + 1):
                    result[RANKS[i] + RANKS[i]] = freq
            continue
        # Non-pairs
        if len(part) >= 3:
            r1, r2, suit = part[0], part[1], part[2]
            if suit not in ("s", "o"): continue
            if len(part) == 3:
                result[r1 + r2 + suit] = freq
            elif part[3:] == "+":
                idx2 = RANKS.index(r2)
                idx1 = RANKS.index(r1)
                for i in range(idx2, idx1):
                    result[r1 + RANKS[i] + suit] = freq
            elif "-" in part[3:]:
                bits = part.split("-")
                lo = RANKS.index(bits[0][1]); hi = RANKS.index(bits[1][1])
                for i in range(min(lo, hi), max(lo, hi) + 1):
                    result[r1 + RANKS[i] + suit] = freq
    return result


def build_hybrid_rfi(pav_ranges, freq=0.75):
    """Take Pav's range strings, return RFI dict with mixed frequencies."""
    result = {}
    for pos, range_str in pav_ranges.items():
        result[pos] = expand_range(range_str, freq)
    return result


def build_hybrid_dict(pav_ranges, freq=0.75):
    """Take Pav's 3bet/call range strings, return dict with mixed frequencies."""
    result = {}
    for (pos1, pos2), range_str in pav_ranges.items():
        result[(pos1, pos2)] = expand_range(range_str, freq)
    return result


# Build hybrid charts
hybrid_rfi = build_hybrid_rfi(pav_rfi, freq=0.75)
hybrid_3bet = build_hybrid_dict(pav_3bet, freq=0.75)
hybrid_call = build_hybrid_dict(pav_call, freq=0.75)

print(f"Hybrid RFI: {sum(len(v) for v in hybrid_rfi.values())} total hands across {len(hybrid_rfi)} positions")
print(f"Hybrid 3bet: {sum(len(v) for v in hybrid_3bet.values())} entries across {len(hybrid_3bet)} pairs")
print(f"Hybrid call: {sum(len(v) for v in hybrid_call.values())} entries across {len(hybrid_call)} pairs")

# Build the Python code string for the hybrid charts
def dict_to_py(d, indent=4):
    """Convert dict to Python literal string."""
    prefix = " " * indent
    lines = [prefix + "{"]
    for k, v in d.items():
        if isinstance(k, tuple):
            key_str = f'("{k[0]}", "{k[1]}")'
        else:
            key_str = f'"{k}"'
        inner = ", ".join(f'"{h}": {f:.2f}' for h, f in sorted(v.items()))
        lines.append(f"{prefix}    {key_str}: {{{inner}}},")
    lines.append(prefix + "}")
    return "\n".join(lines)


# Create hybrid bot
tmp_dir = ENGINE_DIR / f"_chart_test_hybrid_{os.getpid()}"
if tmp_dir.exists(): shutil.rmtree(tmp_dir, ignore_errors=True)
shutil.copytree(BETA_DIR, tmp_dir, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

# Read Beta's actions.py
actions_path = tmp_dir / "core" / "actions.py"
actions_src = actions_path.read_text(encoding="utf-8")

# Find chart section
chart_start = actions_src.find("# GTO Preflop Charts")
chart_end = actions_src.find("# Chart Helpers")

# Build replacement
hybrid_code = f"""# GTO Preflop Charts (HYBRID: PokerCoaching ranges + 0.75 mixed freq)
# Range selection from Pav79 PokerCoaching solver charts
# Frequencies: mixed 0.75 for tightness pipeline compatibility

RFI_FREQS = {dict_to_py(hybrid_rfi, 0)}

THREEBET_FREQS = {dict_to_py(hybrid_3bet, 0)}

CALL_VS_OPEN = {dict_to_py(hybrid_call, 0)}

# Build 3bet and call charts from hero positions
for _hero_pos in ["LJ", "HJ", "CO", "BTN", "SB", "BB"]:
    for _agg_pos in ["LJ", "HJ", "CO", "BTN", "SB", "BB"]:
        if (_hero_pos, _agg_pos) not in THREEBET_FREQS:
            THREEBET_FREQS[(_hero_pos, _agg_pos)] = {{}}
        if (_hero_pos, _agg_pos) not in CALL_VS_OPEN:
            CALL_VS_OPEN[(_hero_pos, _agg_pos)] = {{}}

"""

new_actions = actions_src[:chart_start] + hybrid_code + actions_src[chart_end + len("# Chart Helpers"):]
actions_path.write_text(new_actions, encoding="utf-8")

# Update config
cfg = (tmp_dir / "config.py").read_text(encoding="utf-8")
cfg = cfg.replace("MYBOT_6_0_BETA", "CHART_HYBRID")
(tmp_dir / "config.py").write_text(cfg, encoding="utf-8")

# Update bot docstring
bot = (tmp_dir / "bot.py").read_text(encoding="utf-8")
bot = bot.replace("MyBot 6.0 Beta", "ChartTest_Hybrid")
(tmp_dir / "bot.py").write_text(bot, encoding="utf-8")

# Verify imports
sys.path.insert(0, str(tmp_dir))
import importlib.util
spec = importlib.util.spec_from_file_location("bot", str(tmp_dir / "bot.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
print("Hybrid module loads OK")

# Test
hybrid_bot = str(tmp_dir)
original_bot = str(BOTS_DIR / "mybot_6_0_beta_submit" / "bot.py")

print("\n" + "=" * 60)
print("HYBRID CHART TEST (Pav ranges + 0.75 freq)")
print("=" * 60)

opponents = [
    ("shark", str(BOTS_DIR / "shark" / "bot.py")),
    ("logic_balanced", str(BOTS_DIR / "logic_balanced" / "bot.py")),
    ("anti_balanced_v1", str(BOTS_DIR / "mybot_anti_balanced_v1" / "bot.py")),
]

results = []

# Direct H2H
print("\n--- Direct H2H (hybrid vs original) ---")
h2h_total = 0
for seed in [9001, 9002, 9003]:
    r = run_match(f"hybrid_h2h_{seed}", {"hybrid": hybrid_bot, "original": original_bot}, n_hands=200, verbose=False, seed=seed)
    d = int(r["chip_delta"]["hybrid"])
    h2h_total += d
    print(f"  s={seed}: hybrid vs original: {d:+7d}")
results.append(("Direct H2H", h2h_total))

# Cross-comparison
print("\n--- vs common opponents ---")
for opp_name, opp_path in opponents:
    orig_t = 0; hyb_t = 0
    for seed in [9001, 9002]:
        r1 = run_match(f"hyb_o_{opp_name}_{seed}", {"original": original_bot, opp_name: opp_path}, n_hands=200, verbose=False, seed=seed)
        r2 = run_match(f"hyb_h_{opp_name}_{seed}", {"hybrid": hybrid_bot, opp_name: opp_path}, n_hands=200, verbose=False, seed=seed)
        orig_t += int(r1["chip_delta"]["original"])
        hyb_t += int(r2["chip_delta"]["hybrid"])
    diff = hyb_t - orig_t
    better = "HYBRID" if diff > 0 else "original" if diff < 0 else "TIE"
    print(f"  vs {opp_name:25s}: orig={orig_t:+7d}  hybrid={hyb_t:+7d}  diff={diff:+6d}  ({better})")
    results.append((f"vs {opp_name}", diff))

print("\n=== SUMMARY ===")
total_diff = sum(r[1] for r in results)
wins = sum(1 for r in results if r[1] > 0)
print(f"Hybrid: {wins}W/{len(results)-1-wins}L/{sum(1 for r in results if r[1]==0)-1}D, total diff={total_diff:+d}")

# Cleanup (skip on Windows to avoid lock errors)
