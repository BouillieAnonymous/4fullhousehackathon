"""Convert Pav's PokerCoaching "Implementable GTO" ranges to MyBot 6.0 format.

Source: https://github.com/Pav1602/fullhouse-engine/blob/main/bots/skantbot7.13/bot.py
Data: PokerCoaching GTO charts, 100bb cash, no rake
Format: Shorthand range strings -> expanded {hand: frequency} dictionaries

Usage:
  python tools/convert_pav_gto.py
  (generates tools/gto_charts_pav.py with bot-ready chart dicts)
"""

from pathlib import Path

# ═══════════════════════════════════════════════════════════════════
# Range String Parser
# ═══════════════════════════════════════════════════════════════════

RANKS = "AKQJT98765432"
RANK_IDX = {r: i for i, r in enumerate(RANKS)}


def expand_range(range_str: str, freq: float = 1.0) -> dict:
    """Expand shorthand range string to {hand: frequency} dict.

    Examples:
      "66+"      -> {"66":1.0, "77":1.0, ..., "AA":1.0}
      "A3s+"     -> {"A3s":1.0, "A4s":1.0, ..., "AKs":1.0}
      "22-99"    -> {"22":1.0, "33":1.0, ..., "99":1.0}
      "A2s-AJs"  -> {"A2s":1.0, ..., "AJs":1.0}
      "ATo+"     -> {"ATo":1.0, "AJo":1.0, "AQo":1.0, "AKo":1.0}
    """
    result = {}
    parts = range_str.replace(" ", "").split(",")

    for part in parts:
        if not part:
            continue
        try:
            _parse_part(part, freq, result)
        except Exception:
            pass  # Skip malformed parts

    return result


def _parse_part(part: str, freq: float, result: dict):
    """Parse a single range element."""
    # Handle range with minus: "22-99" or "A2s-AJs"
    if "-" in part and not part.endswith("+"):
        lo, hi = part.split("-", 1)
        _expand_range_pair(lo, hi, freq, result)
        return

    # Handle plus: "66+", "A3s+", "ATo+"
    if "+" in part:
        base = part.replace("+", "")
        _expand_plus(base, freq, result)
        return

    # Single hand
    result[part] = freq


def _expand_plus(base: str, freq: float, result: dict):
    """Expand base+ to all hands >= base."""
    if len(base) == 2:  # Pocket pair: "66"+
        base_rank = base[0]
        for r in RANKS:
            hand = r + r
            if RANK_IDX[r] >= RANK_IDX[base_rank]:
                result[hand] = freq
    elif base.endswith("s"):  # Suited: "A3s"+
        hi = base[0]
        lo_base = base[1]
        for r in RANKS:
            lo = r
            if RANK_IDX[lo] >= RANK_IDX[lo_base] and lo != hi:
                result[hi + lo + "s"] = freq
    elif base.endswith("o"):  # Offsuit: "ATo"+
        hi = base[0]
        lo_base = base[1]
        for r in RANKS:
            lo = r
            if RANK_IDX[lo] >= RANK_IDX[lo_base] and lo != hi:
                result[hi + lo + "o"] = freq


def _expand_range_pair(lo: str, hi: str, freq: float, result: dict):
    """Expand a range like "22-88" or "A2s-A8s"."""
    if len(lo) == 2 and len(hi) == 2:  # Pocket pair range
        for r in RANKS:
            if RANK_IDX[hi[0]] <= RANK_IDX[r] <= RANK_IDX[lo[0]]:
                result[r + r] = freq
    elif lo.endswith("s") and hi.endswith("s"):  # Suited range
        hi_card = lo[0]  # Same high card
        lo_lo = lo[1]
        hi_lo = hi[1]
        for r in RANKS:
            if RANK_IDX[hi_lo] <= RANK_IDX[r] <= RANK_IDX[lo_lo] and r != hi_card:
                result[hi_card + r + "s"] = freq
    elif lo.endswith("o") and hi.endswith("o"):  # Offsuit range
        hi_card = lo[0]
        lo_lo = lo[1]
        hi_lo = hi[1]
        for r in RANKS:
            if RANK_IDX[hi_lo] <= RANK_IDX[r] <= RANK_IDX[lo_lo] and r != hi_card:
                result[hi_card + r + "o"] = freq


# ═══════════════════════════════════════════════════════════════════
# Pav's GTO Range Definitions (from skantbot7.13)
# Source: PokerCoaching "Implementable GTO", 100bb cash, no rake
# ═══════════════════════════════════════════════════════════════════

RFI_STRINGS = {
    "LJ":  "66+,A3s+,K8s+,Q9s+,J9s+,T9s,ATo+,KJo+,QJo",
    "HJ":  "55+,A2s+,K6s+,Q9s+,J9s+,T9s,98s,87s,76s,ATo+,KTo+,QTo+",
    "CO":  "33+,A2s+,K3s+,Q6s+,J8s+,T7s+,97s+,87s,76s,A8o+,KTo+,QTo+,JTo",
    "BTN": "22+,A2s+,K2s+,Q3s+,J4s+,T6s+,96s+,85s+,75s+,64s+,53s+,A4o+,K8o+,Q9o+,J9o+,T8o+,98o",
    "SB":  "22+,A2s+,K2s+,Q4s+,J6s+,T7s+,96s+,85s+,75s+,64s+,54s,A2o+,K7o+,Q8o+,J8o+,T8o+,98o",
}

THREEBET_STRINGS = {
    ("HJ", "LJ"):  "TT+,AKs,AQs,AJs,A5s,KQs,KJs,KTs,AKo,AQo",
    ("CO", "LJ"):  "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo",
    ("CO", "HJ"):  "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,KTs,AKo,AQo,AJo",
    ("BTN", "LJ"): "JJ+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo",
    ("BTN", "HJ"): "QQ+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo",
    ("BTN", "CO"): "TT+,AKs,AQs,AJs,A5s,A4s,KQs,KJs,AKo,AQo,AJo",
    ("SB", "LJ"):  "TT+,AKs,AQs,AJs,A5s,KQs,AKo,AQo",
    ("SB", "HJ"):  "TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo,AJo",
    ("SB", "CO"):  "99+,AKs,AQs,AJs,ATs,A5s,A4s,KQs,KJs,AKo,AQo,AJo",
    ("SB", "BTN"): "88+,A9s+,A5s,A4s,KTs+,QTs+,JTs,AKo,AQo,AJo,KQo",
    ("BB", "LJ"):  "QQ+,AKs,A5s,AKo,AQs",
    ("BB", "HJ"):  "JJ+,AKs,AQs,A5s,A4s,KQs,AKo,AQo",
    ("BB", "CO"):  "TT+,AKs,AQs,AJs,A5s,A4s,KQs,AKo,AQo",
    ("BB", "BTN"): "99+,AKs,AQs,AJs,ATs,A5s,A4s,A3s,KQs,KJs,AKo,AQo,AJo,KQo",
    ("BB", "SB"):  "88+,A9s+,A5s,A4s,KTs+,QTs+,JTs,AKo,AQo,AJo,KQo",
}

CALL_VS_OPEN_STRINGS = {
    ("BTN", "LJ"): "TT,99,88,77,76s,65s,54s,JTs,T9s,98s,QJs,KJs,KTs,ATs,QTs",
    ("BTN", "HJ"): "JJ-77,T9s,98s,87s,76s,JTs,QJs,KJs,KTs,ATs",
    ("BTN", "CO"): "99-66,T9s,98s,87s,76s,JTs,QJs,KTs",
    ("BB", "LJ"):  "22-JJ,A2s-AJs,K9s-KQs,Q9s+,J9s+,T9s,98s,87s,76s,65s,ATo+,KTo+,QTo+,JTo",
    ("BB", "HJ"):  "22-TT,A2s-AJs,K8s-KJs,Q8s+,J8s+,T8s,97s+,86s+,75s+,65s,54s,A9o+,KTo+,QTo+,JTo",
    ("BB", "CO"):  "22-99,A2s-ATs,K6s-KJs,Q6s+,J7s+,T7s+,96s+,85s+,75s+,65s,54s,43s,A7o+,K9o+,Q9o+,J9o+,T9o",
    ("BB", "BTN"): "22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o",
    ("BB", "SB"):  "22-88,A2s-A9s,K2s-KTs,Q2s+,J5s+,T5s+,95s+,84s+,74s+,63s+,53s+,42s+,32s,A2o-ATo,K6o-KJo,Q8o+,J8o+,T8o,97o+,87o,76o,65o",
}

FOURBET_VALUE_STRING = "QQ+,AKs,AKo"
FOURBET_BLUFF_STRING = "A5s,A4s"
FIVEBET_STRING = "KK+,AKs"

HU_BTN_OPEN_STRING = "22+,A2s+,K2s+,Q2s+,J2s+,T2s+,93s+,82s+,72s+,62s+,52s+,42s+,32s,A2o+,K2o+,Q4o+,J5o+,T6o+,97o+,87o,76o,65o,54o"
HU_BB_3BET_STRING = "TT+,A9s+,A5s,A4s,KQs,KJs,QJs,JTs,AJo+,KQo"
HU_BB_CALL_STRING = "22-99,A2s-A8s,K2s-KJs,Q2s-QTs,J3s-JTs,T3s-T9s,93s-98s,83s-87s,73s-76s,63s-65s,53s-54s,A2o-ATo,K2o-KJo,Q4o-QTo,J5o-J9o,T6o-T9o,97o-98o,87o,76o"
HU_BTN_4BET_STRING = "KK+,AKs,AKo"
HU_BB_5BET_STRING = "KK+,AKs"

TIGHT_MONSTERS = {"AA", "KK", "QQ", "AKs"}
PURE_MONSTERS = {"AA", "KK"}


# ═══════════════════════════════════════════════════════════════════
# Formatting Helpers
# ═══════════════════════════════════════════════════════════════════

def format_dict(data: dict, indent: int = 8) -> str:
    """Format a {hand: freq} dict as multi-line Python code."""
    pairs = []
    suited = []
    offsuit = []
    for hand, freq in sorted(data.items()):
        if len(hand) == 2:
            pairs.append((hand, freq))
        elif hand.endswith("s"):
            suited.append((hand, freq))
        else:
            offsuit.append((hand, freq))

    def fmt_group(hands):
        items = []
        for h, f in hands:
            if f == 1.0:
                items.append(f'"{h}": 1.0')
            else:
                items.append(f'"{h}": {round(f, 4)}')
        return ", ".join(items)

    lines = ["{"]
    prefix = " " * indent
    if pairs:
        lines.append(prefix + fmt_group(pairs) + ",")
    if suited:
        lines.append(prefix + fmt_group(suited) + ",")
    if offsuit:
        lines.append(prefix + fmt_group(offsuit) + ",")
    lines.append(" " * (indent - 4) + "}")
    return "\n".join(lines)


def stats(data: dict) -> str:
    """Return count and percentage of all 1326 combos."""
    count = len(data)
    pct = round(count / 1326 * 100, 1)
    return f"{count} hands ({pct}%)"


# ═══════════════════════════════════════════════════════════════════
# Generator
# ═══════════════════════════════════════════════════════════════════

def generate():
    """Generate the complete Python chart file."""
    lines = [
        '"""GTO Preflop Charts from PokerCoaching "Implementable GTO".',
        "",
        "Source: Pav skantbot7.13 (https://github.com/Pav1602/fullhouse-engine)",
        "Charts: PokerCoaching GTO, 100bb cash, no rake",
        "Format: Simplified binary (all freq=1.0) — no mixed strategies.",
        "",
        "Auto-generated by tools/convert_pav_gto.py",
        '"""',
        "",
    ]

    # RFI
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("# RFI Frequencies by Position")
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("RFI_FREQS = {")
    for pos in ["LJ", "HJ", "CO", "BTN", "SB"]:
        data = expand_range(RFI_STRINGS[pos])
        lines.append(f'    "{pos}":  # {stats(data)}')
        lines.append(format_dict(data, indent=8) + ",")
    lines.append("}")
    lines.append("")

    # 3bet
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("# 3bet vs Open by (hero_position, aggressor_position)")
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("THREEBET_FREQS = {}")
    for (hero, agg), s in sorted(THREEBET_STRINGS.items()):
        data = expand_range(s)
        lines.append(f'THREEBET_FREQS[("{hero}", "{agg}")] = \\  # {stats(data)}')
        lines.append("    " + format_dict(data, indent=4))
    lines.append("")

    # Call vs Open
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("# Call vs Open by (hero_position, aggressor_position)")
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("CALL_VS_OPEN = {}")
    for (hero, agg), s in sorted(CALL_VS_OPEN_STRINGS.items()):
        data = expand_range(s)
        lines.append(f'CALL_VS_OPEN[("{hero}", "{agg}")] = \\  # {stats(data)}')
        lines.append("    " + format_dict(data, indent=4))
    lines.append("")

    # 4bet/5bet
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("# 4bet / 5bet Ranges")
    lines.append("# ═══════════════════════════════════════════════════════")
    for name, var, s in [
        ("4bet Value", "FOURBET_VALUE", FOURBET_VALUE_STRING),
        ("4bet Bluff", "FOURBET_BLUFF", FOURBET_BLUFF_STRING),
        ("5bet Jam", "FIVEBET_JAM", FIVEBET_STRING),
    ]:
        data = expand_range(s)
        lines.append(f"# {name}: {stats(data)}")
        lines.append(f"{var} = {format_dict(data, indent=4)}")
        lines.append("")

    lines.append("TIGHT_MONSTERS = " + repr(TIGHT_MONSTERS))
    lines.append("PURE_MONSTERS = " + repr(PURE_MONSTERS))
    lines.append("")

    # HU charts
    lines.append("# ═══════════════════════════════════════════════════════")
    lines.append("# Heads-Up Charts")
    lines.append("# ═══════════════════════════════════════════════════════")
    for name, var, s in [
        ("BTN Open", "HU_BTN_OPEN", HU_BTN_OPEN_STRING),
        ("BB 3bet", "HU_BB_3BET", HU_BB_3BET_STRING),
        ("BB Call vs BTN", "HU_BB_CALL_VS_BTN", HU_BB_CALL_STRING),
        ("BTN 4bet", "HU_BTN_4BET", HU_BTN_4BET_STRING),
        ("BB 5bet", "HU_BB_5BET", HU_BB_5BET_STRING),
    ]:
        data = expand_range(s)
        lines.append(f"# {name}: {stats(data)}")
        lines.append(f"{var} = {format_dict(data, indent=4)}")
        lines.append("")

    code = "\n".join(lines)
    output_path = Path(__file__).parent / "gto_charts_pav.py"
    with open(output_path, "w") as f:
        f.write(code)
    print(f"✅ Generated: {output_path}")
    print(f"   {len(code)} characters, {code.count(chr(10))} lines")
    return output_path


# ═══════════════════════════════════════════════════════════════════
# Comparison Report
# ═══════════════════════════════════════════════════════════════════

def compare():
    """Print comparison between Pav GTO and current 6.0 Beta charts."""
    print("=" * 60)
    print("  Pav GTO (PokerCoaching) vs Current 6.0 Beta Charts")
    print("=" * 60)
    print()

    for pos in ["LJ", "HJ", "CO", "BTN", "SB"]:
        pav_data = expand_range(RFI_STRINGS[pos])
        print(f"  {pos}: Pav={len(pav_data)} hands (binary) vs "
              f"Current=~{_estimate_current_rfi(pos)} hands (mixed)")
    print()
    print("Key differences:")
    print("  - Pav charts are BINARY (all freq=1.0), no mixed strategies")
    print("  - 6.0 Beta charts have partial frequencies (e.g., 77:0.8)")
    print("  - Pav charts have MORE border hands (wider ranges)")
    print("  - Pav covers ALL position pairs for 3bet/call")
    print("  - 6.0 Beta is missing some position pairs")
    print()
    print("Recommendation: Use Pav's HAND COVERAGE, but consider")
    print("adding mixed frequencies from the 6.0 Beta charts for")
    print("borderline hands to avoid being too predictable.")


def _estimate_current_rfi(pos: str) -> int:
    """Quick estimate of current 6.0 Beta RFI hand count."""
    return {"LJ": 38, "HJ": 42, "CO": 54, "BTN": 65, "SB": 64}.get(pos, 0)


# ═══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    generate()
    print()
    compare()
