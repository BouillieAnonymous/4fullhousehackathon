"""Generate static Fullhouse bot research knowledge-map artifacts.

This script reads only local metadata and saved objective benchmark summaries.
It does not run matches and does not edit bot strategy files.
"""

from __future__ import annotations

import csv
import html
import shutil
from collections import defaultdict
from pathlib import Path

try:
    from bot_knowledge_graph_data import EDGES, NODES, PHASES, STATUS_COLORS, STATUS_LABELS, children_of, parents_of
except ModuleNotFoundError:  # pragma: no cover
    from tools.bot_knowledge_graph_data import EDGES, NODES, PHASES, STATUS_COLORS, STATUS_LABELS, children_of, parents_of


ROOT = Path(__file__).resolve().parents[1]
SUMMARY_CSV = ROOT / "docs" / "swiss-objective-benchmark" / "objective-swiss-benchmark-summary.csv"
OUT_HTML = ROOT / "docs" / "bot-lineage.html"
OUT_SVG = ROOT / "docs" / "bot-lineage.svg"
OUT_MD = ROOT / "docs" / "bot-technology-map.md"
OUT_JSON = ROOT / "docs" / "bot-knowledge-graph.json"
OUT_REACT_JSON = ROOT / "tools" / "research_flow_app" / "src" / "graphData.json"
REACT_APP = ROOT / "tools" / "research_flow_app"
OUT_REACT_STATIC = ROOT / "docs" / "research-flow-dashboard"


def load_ranks() -> dict[str, dict[str, int]]:
    ranks: dict[str, dict[str, int]] = defaultdict(dict)
    if not SUMMARY_CSV.exists():
        return ranks
    with SUMMARY_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            bot = row.get("bot", "")
            fmt = row.get("format", "")
            rank = row.get("rank", "")
            if not bot or not fmt or not rank:
                continue
            try:
                ranks[bot][fmt] = int(float(rank))
            except ValueError:
                continue
    return ranks


def phase_layout() -> tuple[dict[str, tuple[int, int]], int, int]:
    phase_nodes: dict[str, list[dict[str, str]]] = {phase["id"]: [] for phase in PHASES}
    for item in NODES:
        phase_nodes.setdefault(item["phase"], []).append(item)

    col_width = 360
    row_height = 92
    top = 88
    left = 28
    positions: dict[str, tuple[int, int]] = {}
    max_rows = 0
    for col, phase in enumerate(PHASES):
        items = phase_nodes.get(phase["id"], [])
        max_rows = max(max_rows, len(items))
        for row, item in enumerate(items):
            positions[item["id"]] = (left + col * col_width + 22, top + row * row_height)
    width = left * 2 + len(PHASES) * col_width
    height = top + max_rows * row_height + 90
    return positions, width, height


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def node_label(item: dict[str, str], ranks: dict[str, dict[str, int]]) -> tuple[str, str]:
    display = item.get("label") or item["id"]
    rank = ranks.get(item["id"], {})
    badges = []
    if rank.get("combined"):
        badges.append(f"combined #{rank['combined']}")
    if rank.get("6max"):
        badges.append(f"6max #{rank['6max']}")
    if rank.get("9max"):
        badges.append(f"9max #{rank['9max']}")
    badge = item.get("badge") or (", ".join(badges[:2]) if badges else STATUS_LABELS.get(item["status"], item["status"]))
    return display, f"{item.get('route', '')} | {badge}"


def build_svg() -> str:
    ranks = load_ranks()
    positions, width, height = phase_layout()
    node_by_id = {item["id"]: item for item in NODES}
    phase_by_id = {phase["id"]: phase for phase in PHASES}
    col_width = 360

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img">',
        "<title>Fullhouse bot research knowledge graph</title>",
        "<defs>",
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#aab4c0"/></marker>',
        '<filter id="shadow" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="1" stdDeviation="1" flood-color="#0f172a" flood-opacity="0.14"/></filter>',
        "</defs>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#f7f9fb"/>',
    ]

    for col, phase in enumerate(PHASES):
        x = 28 + col * col_width
        title = phase_by_id[phase["id"]]["title"]
        lines.append(f'<rect x="{x}" y="18" width="{col_width - 18}" height="{height - 40}" rx="12" fill="#ffffff" stroke="#d8e0e8"/>')
        lines.append(f'<text x="{x + 16}" y="48" font-family="Segoe UI, Arial" font-size="15" font-weight="700" fill="#1f2933">{esc(title)}</text>')

    for src, dst, label in EDGES:
        if src not in positions or dst not in positions:
            continue
        sx, sy = positions[src]
        dx, dy = positions[dst]
        sx += 302
        sy += 32
        dx -= 2
        dy += 32
        mx = (sx + dx) / 2
        my = (sy + dy) / 2
        curve = max(60, abs(dx - sx) * 0.35)
        lines.append(f'<path d="M {sx:.1f} {sy:.1f} C {sx + curve:.1f} {sy:.1f}, {dx - curve:.1f} {dy:.1f}, {dx:.1f} {dy:.1f}" fill="none" stroke="#aab4c0" stroke-width="1.6" marker-end="url(#arrow)"/>')
        if label:
            lines.append(f'<text x="{mx:.1f}" y="{my - 4:.1f}" font-family="Segoe UI, Arial" font-size="9" fill="#667085" text-anchor="middle">{esc(label)}</text>')

    for item in NODES:
        x, y = positions[item["id"]]
        color = STATUS_COLORS.get(item["status"], "#7f7f7f")
        stroke = "#14532d" if item["status"] == "current" else "#344054"
        stroke_width = 4 if item["status"] == "current" else 1
        name, subtitle = node_label(item, ranks)
        star = " ★" if item.get("badge") or ranks.get(item["id"], {}).get("combined", 99) <= 4 else ""
        lines.append(f'<g filter="url(#shadow)">')
        lines.append(f'<rect x="{x}" y="{y}" width="300" height="64" rx="8" fill="{color}" stroke="{stroke}" stroke-width="{stroke_width}"/>')
        lines.append(f'<text x="{x + 150}" y="{y + 25}" font-family="Segoe UI, Arial" font-size="13" font-weight="700" fill="#101828" text-anchor="middle">{esc(name + star)}</text>')
        lines.append(f'<text x="{x + 150}" y="{y + 45}" font-family="Segoe UI, Arial" font-size="11" fill="#182230" text-anchor="middle">{esc(subtitle[:44])}</text>')
        lines.append("</g>")

    legend_y = height - 32
    legend_x = 38
    for index, (status, color) in enumerate(STATUS_COLORS.items()):
        x = legend_x + index * 310
        label = STATUS_LABELS.get(status, status)
        lines.append(f'<circle cx="{x}" cy="{legend_y}" r="7" fill="{color}"/>')
        lines.append(f'<text x="{x + 12}" y="{legend_y + 4}" font-family="Segoe UI, Arial" font-size="12" fill="#344054">{esc(label)}</text>')

    lines.append("</svg>")
    return "\n".join(lines)


def build_html(svg: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fullhouse Bot Research Knowledge Graph</title>
  <style>
    body {{ margin: 0; font-family: Segoe UI, Arial, sans-serif; background: #f7f9fb; color: #1f2933; }}
    main {{ padding: 24px; }}
    h1 {{ margin: 0 0 8px; font-size: 28px; }}
    p {{ color: #617080; line-height: 1.5; max-width: 980px; }}
    .scroll {{ overflow: auto; border: 1px solid #d8e0e8; border-radius: 10px; background: white; padding: 12px; }}
    code {{ background: #eef2f7; padding: 1px 5px; border-radius: 4px; }}
  </style>
</head>
<body>
<main>
  <h1>Fullhouse Bot Research Knowledge Graph</h1>
  <p>
    Offline static map showing bot inheritance, technical routes, experiment status,
    testing standards, keep/freeze decisions, and objective Swiss benchmark ranking badges.
    The interactive version lives in <code>tools/research_dashboard.py</code>.
  </p>
  <div class="scroll">
{svg}
  </div>
</main>
</body>
</html>
"""


def build_react_flow_wrapper_html() -> str:
    return """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fullhouse React Flow Knowledge Graph</title>
  <style>
    html, body { margin: 0; width: 100%; height: 100%; background: #f7f9fb; }
    iframe { width: 100%; height: 100%; border: 0; display: block; }
  </style>
</head>
<body>
  <iframe src="./research-flow-dashboard/index.html" title="Fullhouse React Flow Knowledge Graph"></iframe>
</body>
</html>
"""


def build_markdown() -> str:
    ranks = load_ranks()
    lines = [
        "# Fullhouse Bot Technology Map",
        "",
        "This table mirrors the static knowledge graph and the Streamlit Technology Route Map tab. It lists the technical route, status, keep/freeze reason, and best known result for each bot or test node.",
        "",
        "| Bot / node | Phase | Parent | Technical route | Status | Reason kept/frozen | Best known result | Related report |",
        "|---|---|---|---|---|---|---|---|",
    ]
    phase_titles = {phase["id"]: phase["title"] for phase in PHASES}
    for item in NODES:
        parents = ", ".join(parents_of(item["id"])) or "-"
        rank = ranks.get(item["id"], {})
        result_bits = []
        if rank.get("combined"):
            result_bits.append(f"combined #{rank['combined']}")
        if rank.get("6max"):
            result_bits.append(f"6-max #{rank['6max']}")
        if rank.get("9max"):
            result_bits.append(f"9-max #{rank['9max']}")
        if item.get("best_known"):
            result_bits.append(item["best_known"])
        best = "; ".join(result_bits) or "-"
        lines.append(
            "| "
            + " | ".join(
                [
                    f"`{item['label']}`",
                    phase_titles.get(item["phase"], item["phase"]),
                    parents,
                    item.get("route_type") or item.get("route") or "-",
                    STATUS_LABELS.get(item["status"], item["status"]),
                    item.get("reason") or "-",
                    best,
                    f"`{item['report']}`" if item.get("report") else "-",
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


def build_react_flow_json() -> str:
    import json

    ranks = load_ranks()
    positions, _, _ = phase_layout()
    phase_titles = {phase["id"]: phase["title"] for phase in PHASES}
    phase_counts = {phase["id"]: 0 for phase in PHASES}
    for item in NODES:
        phase_counts[item["phase"]] = phase_counts.get(item["phase"], 0) + 1

    phase_nodes = []
    col_width = 360
    for index, phase in enumerate(PHASES):
        height = max(220, phase_counts.get(phase["id"], 0) * 92 + 112)
        phase_nodes.append(
            {
                "id": f"phase::{phase['id']}",
                "type": "phase",
                "position": {"x": 28 + index * col_width, "y": 18},
                "data": {"label": phase["title"]},
                "style": {"width": col_width - 18, "height": height},
                "selectable": False,
                "draggable": False,
            }
        )

    flow_nodes = []
    for item in NODES:
        x, y = positions[item["id"]]
        rank = ranks.get(item["id"], {})
        badges = []
        if rank.get("combined"):
            badges.append(f"combined #{rank['combined']}")
        if rank.get("6max"):
            badges.append(f"6max #{rank['6max']}")
        if rank.get("9max"):
            badges.append(f"9max #{rank['9max']}")
        flow_nodes.append(
            {
                "id": item["id"],
                "type": "routeNode",
                "position": {"x": x, "y": y},
                "data": {
                    **item,
                    "phaseTitle": phase_titles.get(item["phase"], item["phase"]),
                    "statusLabel": STATUS_LABELS.get(item["status"], item["status"]),
                    "color": STATUS_COLORS.get(item["status"], "#7f7f7f"),
                    "parents": parents_of(item["id"]),
                    "children": children_of(item["id"]),
                    "rankBadges": badges,
                },
            }
        )

    flow_edges = [
        {
            "id": f"{src}->{dst}:{index}",
            "source": src,
            "target": dst,
            "label": label,
            "type": "smoothstep",
        }
        for index, (src, dst, label) in enumerate(EDGES)
    ]

    payload = {
        "generatedFrom": "tools/generate_bot_technology_map.py",
        "summaryCsv": str(SUMMARY_CSV.relative_to(ROOT)),
        "phases": PHASES,
        "statusColors": STATUS_COLORS,
        "statusLabels": STATUS_LABELS,
        "nodes": flow_nodes,
        "phaseNodes": phase_nodes,
        "edges": flow_edges,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def write_react_flow_static(graph_json: str) -> None:
    OUT_REACT_STATIC.mkdir(parents=True, exist_ok=True)
    vendor_src = REACT_APP / "vendor"
    vendor_dst = OUT_REACT_STATIC / "vendor"
    vendor_dst.mkdir(parents=True, exist_ok=True)
    for name in [
        "react.production.min.js",
        "react-dom.production.min.js",
        "xyflow-react.umd.js",
        "xyflow-react.css",
    ]:
        src = vendor_src / name
        if src.exists():
            shutil.copy2(src, vendor_dst / name)

    app_js = (REACT_APP / "standalone" / "app.js").read_text(encoding="utf-8")
    styles = (REACT_APP / "standalone" / "styles.css").read_text(encoding="utf-8")
    (OUT_REACT_STATIC / "app.js").write_text(app_js, encoding="utf-8")
    (OUT_REACT_STATIC / "styles.css").write_text(styles, encoding="utf-8")
    (OUT_REACT_STATIC / "graph-data.js").write_text(
        "window.FullhouseGraphData = " + graph_json + ";\n",
        encoding="utf-8",
    )
    index = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fullhouse React Flow Research Dashboard</title>
  <link rel="stylesheet" href="./vendor/xyflow-react.css">
  <link rel="stylesheet" href="./styles.css">
</head>
<body>
  <div id="root"></div>
  <script src="./vendor/react.production.min.js"></script>
  <script>
    window.jsxRuntime = {
      Fragment: React.Fragment,
      jsx: function(type, props, key) {
        if (key !== undefined && props && props.key === undefined) props = Object.assign({}, props, { key: key });
        return React.createElement(type, props);
      },
      jsxs: function(type, props, key) {
        if (key !== undefined && props && props.key === undefined) props = Object.assign({}, props, { key: key });
        return React.createElement(type, props);
      }
    };
  </script>
  <script src="./vendor/react-dom.production.min.js"></script>
  <script src="./vendor/xyflow-react.umd.js"></script>
  <script src="./graph-data.js"></script>
  <script src="./app.js"></script>
</body>
</html>
"""
    (OUT_REACT_STATIC / "index.html").write_text(index, encoding="utf-8")


def main() -> None:
    svg = build_svg()
    OUT_SVG.write_text(svg, encoding="utf-8")
    OUT_MD.write_text(build_markdown(), encoding="utf-8")
    graph_json = build_react_flow_json()
    OUT_JSON.write_text(graph_json, encoding="utf-8")
    OUT_REACT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_REACT_JSON.write_text(graph_json, encoding="utf-8")
    write_react_flow_static(graph_json)
    OUT_HTML.write_text(build_react_flow_wrapper_html(), encoding="utf-8")
    print(f"Wrote {OUT_HTML}")
    print(f"Wrote {OUT_SVG}")
    print(f"Wrote {OUT_MD}")
    print(f"Wrote {OUT_JSON}")
    print(f"Wrote {OUT_REACT_JSON}")
    print(f"Wrote {OUT_REACT_STATIC / 'index.html'}")


if __name__ == "__main__":
    main()
