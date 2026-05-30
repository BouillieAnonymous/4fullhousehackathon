"""Parse PioSOLVER format ranges into MyBot 6.0 chart dictionaries.

PioSOLVER format examples:
  - "AA:0.5,KK:0.3,QQ,AKs:0.7"  (missing freq = 1.0)
  - "AA:1.0,KK:1.0,QQ:0.8,AKs:0.7,AKo:0.5"
  - Mixed strategies with precise frequencies

Usage:
  python parse_piosolver.py
  (paste PioSOLVER strings when prompted, or use as a library)

Or process a file:
  python parse_piosolver.py --input ranges.txt --output charts.py
"""

import re
import sys
import json
from pathlib import Path

# ── Hand enumeration ──────────────────────────────────────────────

ALL_HANDS = []

# Pairs
RANKS = "AKQJT98765432"
for r in RANKS:
    ALL_HANDS.append(r + r)

# Suited
for i, r1 in enumerate(RANKS):
    for j, r2 in enumerate(RANKS):
        if i < j:
            ALL_HANDS.append(r1 + r2 + "s")

# Offsuit
for i, r1 in enumerate(RANKS):
    for j, r2 in enumerate(RANKS):
        if i < j:
            ALL_HANDS.append(r1 + r2 + "o")

ALL_HANDS_SET = set(ALL_HANDS)


def parse_piosolver(text: str) -> dict:
    """Parse a PioSOLVER format string into {hand: frequency} dict.

    Handles:
      - "AA" -> {"AA": 1.0}
      - "AA:0.5" -> {"AA": 0.5}
      - "AA:0.5,KK,AKs:0.7" -> {"AA": 0.5, "KK": 1.0, "AKs": 0.7}
      - Multiple lines (newline-separated)
      - Range with commas or semicolons

    Returns dict of {hand_key: frequency_float}
    """
    result = {}
    # Normalize: remove spaces, handle both commas and semicolons
    text = text.strip()
    # Split by common delimiters
    parts = re.split(r'[,\n;]+', text)

    for part in parts:
        part = part.strip()
        if not part:
            continue

        if ":" in part:
            hand, freq_str = part.split(":", 1)
            hand = hand.strip()
            try:
                freq = float(freq_str.strip())
            except ValueError:
                freq = 1.0
        else:
            hand = part.strip()
            freq = 1.0

        if hand in ALL_HANDS_SET:
            result[hand] = freq
        elif hand:
            print(f"  Warning: Unknown hand '{hand}' — skipping")

    return result


def format_as_python_dict(data: dict, indent: int = 8) -> str:
    """Format a {hand: freq} dict as Python code, multi-line with grouping.

    Groups hands by type: pairs, suited, offsuit.
    """
    pairs = []
    suited = []
    offsuit = []
    for hand, freq in sorted(data.items()):
        if len(hand) == 2:  # pair
            pairs.append((hand, freq))
        elif hand.endswith("s"):
            suited.append((hand, freq))
        else:
            offsuit.append((hand, freq))

    lines = ["{"]
    prefix = " " * indent

    def fmt_group(hands):
        items = []
        for hand, freq in hands:
            if freq == 1.0:
                items.append(f'"{hand}": 1.0')
            else:
                # Round to 2 decimal places for readability, keep precision
                f = round(freq, 4)
                items.append(f'"{hand}": {f}')
        return ", ".join(items)

    if pairs:
        lines.append(prefix + fmt_group(pairs) + ",")
    if suited:
        lines.append(prefix + fmt_group(suited) + ",")
    if offsuit:
        lines.append(prefix + fmt_group(offsuit) + ",")

    lines.append(" " * (indent - 4) + "}")
    return "\n".join(lines)


def format_as_piosolver(data: dict) -> str:
    """Format a {hand: freq} dict as PioSOLVER string."""
    parts = []
    for hand, freq in sorted(data.items()):
        if freq == 1.0:
            parts.append(hand)
        else:
            parts.append(f"{hand}:{freq}")
    return ", ".join(parts)


# ── Chart type definitions ────────────────────────────────────────

CHART_TYPES = {
    "rfi": {
        "name": "RFI (Open Raise)",
        "positions": ["LJ", "HJ", "CO", "BTN", "SB"],
        "description": "Open-raise first in by position",
    },
    "threebet": {
        "name": "3bet vs Open",
        "positions": None,  # All position pairs
        "description": "3bet ranges when facing an open raise",
    },
    "call_vs_open": {
        "name": "Call vs Open",
        "positions": None,  # All position pairs
        "description": "Call ranges when facing an open raise",
    },
    "fourbet_value": {
        "name": "4bet Value",
        "positions": None,
        "description": "4bet value range (vs 3bet)",
    },
    "fourbet_bluff": {
        "name": "4bet Bluff",
        "positions": None,
        "description": "4bet bluff range (vs 3bet)",
    },
    "fivebet_jam": {
        "name": "5bet Jam",
        "positions": None,
        "description": "5bet all-in range",
    },
}

POSITIONS = ["LJ", "HJ", "CO", "BTN", "SB", "BB"]


# ── Interactive mode ──────────────────────────────────────────────

def interactive():
    """Interactive wizard to collect GTO chart data from user."""
    print("=" * 60)
    print("  MyBot 6.0 GTO Chart Builder — PioSOLVER Format Parser")
    print("=" * 60)
    print()
    print("Paste PioSOLVER format ranges (from freebetrange.com export).")
    print("Enter a blank line to finish each range.")
    print("Type 'done' to finish a section.")
    print()

    charts = {}

    # ── RFI ──
    print("─" * 60)
    print("STEP 1: RFI (Open Raise) Ranges")
    print("─" * 60)
    rfi = {}
    for pos in ["LJ", "HJ", "CO", "BTN", "SB"]:
        print(f"\n  Position: {pos}")
        print(f"  Paste PioSOLVER range (or 'skip'):")
        text = read_multiline()
        if text.lower() != "skip":
            rfi[pos] = parse_piosolver(text)
            print(f"  -> Parsed {len(rfi[pos])} hands")
    charts["rfi"] = rfi

    # ── 3bet vs Open ──
    print("\n" + "─" * 60)
    print("STEP 2: 3bet vs Open (by position pair)")
    print("─" * 60)
    print("Format: (hero_pos, aggressor_pos)")
    print("Common pairs: (BB,LJ) (BB,HJ) (BB,CO) (BB,BTN) (BB,SB)")
    print("              (SB,LJ) (SB,HJ) (SB,CO) (SB,BTN)")
    print("              (BTN,LJ) (BTN,HJ) (BTN,CO)")
    print("              (CO,LJ) (CO,HJ) (HJ,LJ)")
    threebet = {}
    while True:
        pair_str = input("\n  Position pair (e.g., 'BB,LJ') or 'done': ").strip()
        if pair_str.lower() == "done":
            break
        if "," not in pair_str:
            print("  Format: hero_pos,agg_pos (e.g., BB,LJ)")
            continue
        hero, agg = pair_str.split(",", 1)
        hero, agg = hero.strip().upper(), agg.strip().upper()
        if hero not in POSITIONS or agg not in POSITIONS:
            print(f"  Invalid position. Valid: {POSITIONS}")
            continue
        print(f"  Paste PioSOLVER for ({hero},{agg}):")
        text = read_multiline()
        threebet[(hero, agg)] = parse_piosolver(text)
        print(f"  -> Parsed {len(threebet[(hero, agg)])} hands")
    charts["threebet"] = threebet

    # ── Call vs Open ──
    print("\n" + "─" * 60)
    print("STEP 3: Call vs Open (by position pair)")
    print("─" * 60)
    call_vo = {}
    while True:
        pair_str = input("\n  Position pair (e.g., 'BB,LJ') or 'done': ").strip()
        if pair_str.lower() == "done":
            break
        if "," not in pair_str:
            print("  Format: hero_pos,agg_pos")
            continue
        hero, agg = pair_str.split(",", 1)
        hero, agg = hero.strip().upper(), agg.strip().upper()
        print(f"  Paste PioSOLVER for ({hero},{agg}):")
        text = read_multiline()
        call_vo[(hero, agg)] = parse_piosolver(text)
        print(f"  -> Parsed {len(call_vo[(hero, agg)])} hands")
    charts["call_vs_open"] = call_vo

    # ── 4bet / 5bet ──
    print("\n" + "─" * 60)
    print("STEP 4: 4bet / 5bet Ranges")
    print("─" * 60)
    for chart_name in ["fourbet_value", "fourbet_bluff", "fivebet_jam"]:
        print(f"\n  {chart_name}:")
        text = read_multiline()
        if text.strip():
            charts[chart_name] = parse_piosolver(text)
            print(f"  -> Parsed {len(charts[chart_name])} hands")

    # ── Save ──
    output_path = Path(__file__).parent / "gto_charts_export.json"
    # Convert tuple keys to strings for JSON
    charts_json = {}
    for key, value in charts.items():
        if key in ("threebet", "call_vs_open"):
            charts_json[key] = {f"{k[0]},{k[1]}": v for k, v in value.items()}
        else:
            charts_json[key] = value
    with open(output_path, "w") as f:
        json.dump(charts_json, f, indent=2)
    print(f"\nSaved to: {output_path}")

    # ── Generate Python code ──
    generate_python(charts)

    return charts


def read_multiline() -> str:
    """Read multi-line input until blank line."""
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            break
        lines.append(line)
    return " ".join(lines)


def generate_python(charts: dict):
    """Generate Python code for actions.py from parsed charts."""
    output_path = Path(__file__).parent / "generated_charts.py"
    lines = ['"""Auto-generated GTO Preflop Charts from Freebetrange.com solver data."""', "", ""]

    # RFI
    lines.append("# RFI frequencies by position")
    lines.append("RFI_FREQS = {")
    for pos in ["LJ", "HJ", "CO", "BTN", "SB"]:
        if pos in charts.get("rfi", {}):
            lines.append(f'    "{pos}":')
            lines.append(format_as_python_dict(charts["rfi"][pos], indent=8))
            lines[-1] += ","
    lines.append("}")
    lines.append("")

    # 3bet
    lines.append("# 3bet frequencies by (hero_position, aggressor_position)")
    lines.append("THREEBET_FREQS = {}")
    for (hero, agg), data in sorted(charts.get("threebet", {}).items()):
        lines.append(f'THREEBET_FREQS[("{hero}", "{agg}")] = \\')
        lines.append("    " + format_as_python_dict(data, indent=4))
    lines.append("")

    # Call vs Open
    lines.append("# Call vs open by (hero_position, aggressor_position)")
    lines.append("CALL_VS_OPEN = {}")
    for (hero, agg), data in sorted(charts.get("call_vs_open", {}).items()):
        lines.append(f'CALL_VS_OPEN[("{hero}", "{agg}")] = \\')
        lines.append("    " + format_as_python_dict(data, indent=4))
    lines.append("")

    # 4bet/5bet
    for chart_name, var_name in [
        ("fourbet_value", "FOURBET_VALUE"),
        ("fourbet_bluff", "FOURBET_BLUFF"),
        ("fivebet_jam", "FIVEBET_JAM"),
    ]:
        if chart_name in charts:
            lines.append(f"{var_name} = {format_as_python_dict(charts[chart_name], indent=4)}")
            lines.append("")

    code = "\n".join(lines)
    with open(output_path, "w") as f:
        f.write(code)
    print(f"Generated Python charts: {output_path}")


# ── CLI ───────────────────────────────────────────────────────────

def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == "--test":
            # Test the parser
            test_cases = [
                "AA:0.5,KK:0.3,QQ,AKs:0.7",
                "AA,KK,QQ:0.8,JJ:1.0,TT:0.5,AKs:0.7,AKo:0.5",
                "AA:1.0\nKK:1.0\nQQ:0.8\nAKs:0.7",
            ]
            for tc in test_cases:
                print(f"Input:  {tc}")
                result = parse_piosolver(tc)
                print(f"Parsed: {result}")
                print(f"PioSOLVER: {format_as_piosolver(result)}")
                print(f"Python:\n{format_as_python_dict(result)}")
                print()
            return

        if sys.argv[1] == "--parse":
            text = sys.argv[2] if len(sys.argv) > 2 else sys.stdin.read()
            result = parse_piosolver(text)
            print(format_as_python_dict(result))
            return

        if sys.argv[1] == "--input":
            input_path = Path(sys.argv[2])
            with open(input_path) as f:
                data = json.load(f)
            generate_python(data)
            return

    # Default: interactive mode
    interactive()


if __name__ == "__main__":
    main()
