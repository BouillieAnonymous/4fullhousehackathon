"""Interactive local dashboard for Fullhouse poker bot research.

The dashboard is intentionally read-only. It loads existing JSON/Markdown
research artifacts and never runs matches or edits bot strategy files.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

try:
    import streamlit as st
except ModuleNotFoundError as exc:  # pragma: no cover - visible only at runtime
    print(
        "Missing dependency: streamlit\n"
        "Install with:\n"
        r".\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m pip install streamlit plotly pandas networkx pyvis"
    )
    raise exc

try:
    import networkx as nx
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
except ModuleNotFoundError as exc:  # pragma: no cover - visible only at runtime
    st.error(
        "Missing dashboard dependency. Install with:\n\n"
        r"`.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m pip install streamlit plotly pandas networkx pyvis`"
    )
    st.stop()

try:
    from pyvis.network import Network
    import streamlit.components.v1 as components

    HAS_PYVIS = True
except ModuleNotFoundError:  # pragma: no cover - optional dependency
    HAS_PYVIS = False


ROOT = Path(__file__).resolve().parents[1]
try:
    from bot_knowledge_graph_data import (
        DECISION_FLOW,
        EDGES,
        NODES,
        PHASES,
        STATUS_COLORS as GRAPH_STATUS_COLORS,
        STATUS_LABELS,
        children_of,
        node_map,
        parents_of,
    )
except ModuleNotFoundError:  # pragma: no cover - when imported as package
    from tools.bot_knowledge_graph_data import (
        DECISION_FLOW,
        EDGES,
        NODES,
        PHASES,
        STATUS_COLORS as GRAPH_STATUS_COLORS,
        STATUS_LABELS,
        children_of,
        node_map,
        parents_of,
    )

DEFAULT_DATA_DIRS = [
    "docs/swiss-objective-benchmark",
    "docs/swiss-final-results",
    "docs/swiss-endurance-results",
    "docs",
]
FOCUS_BOTS = [
    "mybot",
    "mybot_value_risk_v3",
    "mybot_stable_v4",
    "mybot_v5_candidate",
    "mybot_v5_low_variance",
    "mybot_v_final",
    "mybot_v_final_c",
    "mybot_final_drawdiscipline_v1",
    "mybot_final_pressure_v1",
    "mybot_final_potcontrol_v1",
]
LINEAGE = {item["id"]: parents_of(item["id"]) for item in NODES}
NODE_INFO = node_map()
STATUS_COLORS = {STATUS_LABELS[key]: color for key, color in GRAPH_STATUS_COLORS.items()}
PHASE_ORDER = {phase["id"]: index for index, phase in enumerate(PHASES)}
PHASE_TITLES = {phase["id"]: phase["title"] for phase in PHASES}


def resolve_path(path_text: str) -> Path:
    path = Path(path_text.strip())
    if not path.is_absolute():
        path = ROOT / path
    return path


def load_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return None


def is_raw_run_json(data: dict[str, Any]) -> bool:
    return isinstance(data.get("config"), dict) and isinstance(data.get("bots"), dict)


def read_markdown_tables(path: Path) -> list[pd.DataFrame]:
    """Best-effort parser for simple pipe Markdown tables."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except Exception:
        return []
    tables: list[pd.DataFrame] = []
    i = 0
    while i < len(lines) - 1:
        if not lines[i].lstrip().startswith("|") or "---" not in lines[i + 1]:
            i += 1
            continue
        header = [cell.strip() for cell in lines[i].strip().strip("|").split("|")]
        rows = []
        i += 2
        while i < len(lines) and lines[i].lstrip().startswith("|"):
            rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
            i += 1
        if header and rows:
            width = len(header)
            clean = [row[:width] + [""] * max(0, width - len(row)) for row in rows]
            tables.append(pd.DataFrame(clean, columns=header))
    return tables


@st.cache_data(show_spinner=False)
def load_research_data(data_dirs: tuple[str, ...]) -> dict[str, Any]:
    json_files: list[Path] = []
    md_files: list[Path] = []
    seen: set[Path] = set()
    skip_parts = {".git", ".venv", ".venv310", "__pycache__", ".pytest_cache"}

    for item in data_dirs:
        path = resolve_path(item)
        if not path.exists():
            continue
        candidates = [path] if path.is_file() else list(path.rglob("*"))
        for candidate in candidates:
            if any(part in skip_parts for part in candidate.parts):
                continue
            if candidate in seen or not candidate.is_file():
                continue
            seen.add(candidate)
            if candidate.suffix.lower() == ".json":
                json_files.append(candidate)
            elif candidate.suffix.lower() == ".md":
                md_files.append(candidate)

    raw_runs: list[dict[str, Any]] = []
    aggregate_sets: dict[str, list[dict[str, Any]]] = {}
    json_errors: list[str] = []

    for path in sorted(json_files):
        data = load_json(path)
        if data is None:
            json_errors.append(str(path.relative_to(ROOT)))
            continue
        if is_raw_run_json(data):
            config = data.get("config", {})
            raw_runs.append(
                {
                    "path": path,
                    "source_file": str(path.relative_to(ROOT)),
                    "run_id": path.stem,
                    "config": config,
                    "bots": data.get("bots", {}),
                    "rounds": data.get("rounds", []),
                    "ranking": data.get("ranking", []),
                }
            )
        elif isinstance(data.get("summary"), dict):
            for set_name, rows in data["summary"].items():
                if isinstance(rows, list):
                    aggregate_sets[f"{path.stem}:{set_name}"] = rows
        else:
            for key, value in data.items():
                if isinstance(value, dict) and isinstance(value.get("bots"), list):
                    aggregate_sets[f"{path.stem}:{key}"] = value["bots"]

    md_table_count = sum(len(read_markdown_tables(path)) for path in md_files[:200])
    match_df, run_df, rank_df = build_dataframes(raw_runs)
    aggregate_df = build_aggregate_df(aggregate_sets)

    return {
        "raw_runs": raw_runs,
        "match_df": match_df,
        "run_df": run_df,
        "rank_df": rank_df,
        "aggregate_df": aggregate_df,
        "json_files": [str(p.relative_to(ROOT)) for p in json_files],
        "md_files": [str(p.relative_to(ROOT)) for p in md_files],
        "md_table_count": md_table_count,
        "json_errors": json_errors,
    }


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        return float(value)
    except Exception:
        return default


def avg_tail(values: list[float], n: int = 3, reverse: bool = False) -> float:
    if not values:
        return 0.0
    tail = sorted(values, reverse=reverse)[: min(n, len(values))]
    return float(mean(tail)) if tail else 0.0


def build_dataframes(raw_runs: list[dict[str, Any]]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    match_rows: list[dict[str, Any]] = []
    run_rows: list[dict[str, Any]] = []
    rank_rows: list[dict[str, Any]] = []

    for run in raw_runs:
        config = run.get("config", {})
        table_size = config.get("table_size")
        seed = config.get("seed")
        rounds = config.get("rounds")
        hands = config.get("hands")
        run_id = run.get("run_id", "")
        source_file = run.get("source_file", "")

        for bot, bot_data in (run.get("bots") or {}).items():
            rank_history = bot_data.get("rank_history") or []
            table_history = bot_data.get("table_history") or []
            errors = bot_data.get("errors") or []

            run_rows.append(
                {
                    "source_file": source_file,
                    "run_id": run_id,
                    "seed": seed,
                    "table_size": table_size,
                    "rounds": rounds,
                    "hands": hands,
                    "bot": bot,
                    "matches": bot_data.get("matches", len(table_history)),
                    "total_cumulative": bot_data.get("cumulative_delta", 0),
                    "avg_delta": bot_data.get("average_delta", 0),
                    "median_delta": bot_data.get("median_delta", 0),
                    "positive_rate": bot_data.get("positive_rate", 0),
                    "bust_count": bot_data.get("bust_count", 0),
                    "worst_match": bot_data.get("worst_match", 0),
                    "best_match": bot_data.get("best_match", 0),
                    "worst_3_average": bot_data.get("worst_3_average", 0),
                    "best_3_average": avg_tail([safe_float(h.get("delta")) for h in table_history], reverse=True),
                    "final_rank": bot_data.get("final_rank"),
                    "top10_finish": 1 if safe_float(bot_data.get("final_rank"), 9999) <= 10 else 0,
                    "errors": len(errors),
                    "error_messages": "; ".join(map(str, errors)),
                }
            )

            for round_index, rank in enumerate(rank_history):
                cumulative = 0
                if round_index > 0:
                    for h in table_history:
                        if int(h.get("round", -1) or -1) == round_index:
                            cumulative = h.get("cumulative_after", cumulative)
                            break
                rank_rows.append(
                    {
                        "source_file": source_file,
                        "run_id": run_id,
                        "seed": seed,
                        "table_size": table_size,
                        "rounds": rounds,
                        "bot": bot,
                        "round": round_index,
                        "rank": rank,
                        "cumulative_after": cumulative,
                    }
                )

            for item in table_history:
                round_no = int(item.get("round", 0) or 0)
                previous_rank = None
                rank_after = None
                if rank_history and round_no < len(rank_history):
                    previous_rank = rank_history[round_no - 1] if round_no > 0 else rank_history[0]
                    rank_after = rank_history[round_no]
                opponents = item.get("opponents") or []
                match_rows.append(
                    {
                        "source_file": source_file,
                        "run_id": run_id,
                        "seed": seed,
                        "match_seed": item.get("seed"),
                        "table_size": table_size,
                        "rounds": rounds,
                        "hands": hands,
                        "bot": bot,
                        "round": round_no,
                        "table_index": item.get("table_index"),
                        "previous_rank": previous_rank,
                        "rank_after": rank_after,
                        "opponents": ", ".join(map(str, opponents)),
                        "opponent_list": opponents,
                        "match_delta": item.get("delta", 0),
                        "cumulative_after": item.get("cumulative_after", 0),
                        "final_rank": bot_data.get("final_rank"),
                        "errors": len(errors),
                    }
                )

    return pd.DataFrame(match_rows), pd.DataFrame(run_rows), pd.DataFrame(rank_rows)


def build_aggregate_df(aggregate_sets: dict[str, list[dict[str, Any]]]) -> pd.DataFrame:
    rows = []
    for set_name, records in aggregate_sets.items():
        for row in records:
            item = dict(row)
            item["aggregate_set"] = set_name
            rows.append(item)
    return pd.DataFrame(rows)


def summarize_metrics(match_df: pd.DataFrame, run_df: pd.DataFrame, bots: list[str] | None = None) -> pd.DataFrame:
    if match_df.empty:
        return pd.DataFrame()
    df = match_df.copy()
    if bots:
        df = df[df["bot"].isin(bots)]
    if df.empty:
        return pd.DataFrame()

    run_subset = run_df[run_df["bot"].isin(df["bot"].unique())] if not run_df.empty else pd.DataFrame()
    rows = []
    for bot, group in df.groupby("bot"):
        deltas = pd.to_numeric(group["match_delta"], errors="coerce").dropna()
        final_ranks = run_subset[run_subset["bot"] == bot]["final_rank"] if not run_subset.empty else pd.Series(dtype=float)
        top10 = int((pd.to_numeric(final_ranks, errors="coerce") <= 10).sum()) if not final_ranks.empty else 0
        errors = int(run_subset[run_subset["bot"] == bot]["errors"].sum()) if not run_subset.empty else int(group["errors"].sum())
        rows.append(
            {
                "bot": bot,
                "matches": int(len(deltas)),
                "total_cumulative": float(deltas.sum()),
                "avg_match": float(deltas.mean()) if len(deltas) else 0.0,
                "median": float(deltas.median()) if len(deltas) else 0.0,
                "positive_rate": float((deltas > 0).mean()) if len(deltas) else 0.0,
                "bust_count": int((deltas <= -10000).sum()),
                "worst": float(deltas.min()) if len(deltas) else 0.0,
                "best": float(deltas.max()) if len(deltas) else 0.0,
                "worst_3": avg_tail(deltas.tolist()),
                "best_3": avg_tail(deltas.tolist(), reverse=True),
                "avg_final_rank": float(pd.to_numeric(final_ranks, errors="coerce").mean()) if not final_ranks.empty else 0.0,
                "top10_finish_count": top10,
                "errors": errors,
            }
        )
    result = pd.DataFrame(rows)
    return result.sort_values(["total_cumulative", "median"], ascending=[False, False])


def filter_by_sidebar(data: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    match_df = data["match_df"].copy()
    run_df = data["run_df"].copy()
    rank_df = data["rank_df"].copy()
    if match_df.empty:
        return match_df, run_df, rank_df

    table_sizes = sorted(match_df["table_size"].dropna().unique().tolist())
    seeds = sorted(match_df["seed"].dropna().unique().tolist())
    selected_sizes = st.sidebar.multiselect("Table sizes", table_sizes, default=table_sizes)
    selected_seeds = st.sidebar.multiselect("Seeds", seeds, default=seeds)

    for frame_name, frame in {"match": match_df, "run": run_df, "rank": rank_df}.items():
        if frame.empty:
            continue
        mask = frame["table_size"].isin(selected_sizes) & frame["seed"].isin(selected_seeds)
        if frame_name == "match":
            match_df = frame[mask].copy()
        elif frame_name == "run":
            run_df = frame[mask].copy()
        else:
            rank_df = frame[mask].copy()
    return match_df, run_df, rank_df


def draw_overview(match_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    st.subheader("Focus Bot Summary")
    summary = summarize_metrics(match_df, run_df, FOCUS_BOTS)
    if summary.empty:
        st.info("No matching bot data found in the selected directories.")
        return
    display = summary.copy()
    display["positive_rate"] = (display["positive_rate"] * 100).round(1).astype(str) + "%"
    st.dataframe(display, use_container_width=True, hide_index=True)
    st.download_button(
        "Export overview CSV",
        summary.to_csv(index=False).encode("utf-8"),
        file_name="fullhouse_dashboard_overview.csv",
        mime="text/csv",
    )

    cols = st.columns(4)
    cols[0].metric("Bots", summary["bot"].nunique())
    cols[1].metric("Matches", int(summary["matches"].sum()))
    cols[2].metric("Total cumulative", f"{summary['total_cumulative'].sum():,.0f}")
    cols[3].metric("Busts", int(summary["bust_count"].sum()))

    fig = px.bar(
        summary,
        x="bot",
        y="total_cumulative",
        color="bot",
        title="Total cumulative by focus bot",
        hover_data=["median", "positive_rate", "bust_count", "avg_final_rank"],
    )
    fig.update_layout(showlegend=False, xaxis_tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)


def format_rank_lookup(match_df: pd.DataFrame, run_df: pd.DataFrame) -> dict[str, dict[str, int]]:
    ranks: dict[str, dict[str, int]] = {}
    formats = {
        "6max": [6],
        "9max": [9],
        "combined": sorted(match_df["table_size"].dropna().unique().tolist()) if not match_df.empty else [],
    }
    for label, sizes in formats.items():
        if not sizes:
            continue
        sub_match = match_df[match_df["table_size"].isin(sizes)]
        sub_run = run_df[run_df["table_size"].isin(sizes)] if not run_df.empty else pd.DataFrame()
        metrics = summarize_metrics(sub_match, sub_run)
        if metrics.empty:
            continue
        metrics = metrics.sort_values(["total_cumulative", "median"], ascending=[False, False]).reset_index(drop=True)
        for index, row in metrics.iterrows():
            ranks.setdefault(str(row["bot"]), {})[label] = int(index + 1)
    return ranks


def lineage_graph(metrics: pd.DataFrame, rank_lookup: dict[str, dict[str, int]] | None = None) -> nx.DiGraph:
    graph = nx.DiGraph()
    metric_map = metrics.set_index("bot").to_dict("index") if not metrics.empty else {}
    rank_lookup = rank_lookup or {}
    for item in NODES:
        bot = item["id"]
        metric = metric_map.get(bot, {})
        best_result = item.get("best_known", "")
        if metric:
            best_result = (
                f"total={metric.get('total_cumulative', 0):.0f}, "
                f"median={metric.get('median', 0):.1f}, "
                f"busts={metric.get('bust_count', 0)}"
            )
        ranks = rank_lookup.get(bot, {})
        rank_badges = []
        if ranks.get("combined"):
            rank_badges.append(f"combined #{ranks['combined']}")
        if ranks.get("6max"):
            rank_badges.append(f"6-max #{ranks['6max']}")
        if ranks.get("9max"):
            rank_badges.append(f"9-max #{ranks['9max']}")
        graph.add_node(
            bot,
            label=item.get("label", bot),
            phase=item.get("phase", ""),
            phase_title=PHASE_TITLES.get(item.get("phase", ""), item.get("phase", "")),
            route=item.get("route", ""),
            route_type=item.get("route_type", ""),
            status=item.get("status", "reference"),
            status_label=STATUS_LABELS.get(item.get("status", "reference"), item.get("status", "")),
            purpose=item.get("reason", ""),
            decision=item.get("reason", ""),
            added_logic=item.get("added_logic", ""),
            avoided_logic=item.get("avoided_logic", ""),
            report=item.get("report", ""),
            badge=item.get("badge", ""),
            rank_badges=", ".join(rank_badges),
            best_result=best_result,
            color=GRAPH_STATUS_COLORS.get(item.get("status", "reference"), "#7f7f7f"),
            kind=item.get("kind", "bot"),
            level=PHASE_ORDER.get(item.get("phase", ""), 0),
        )
    for src, dst, label in EDGES:
        if src in graph and dst in graph:
            graph.add_edge(src, dst, label=label)
    return graph


def build_react_flow_embed() -> str | None:
    base = ROOT / "docs" / "research-flow-dashboard"
    files = {
        "react": base / "vendor" / "react.production.min.js",
        "react_dom": base / "vendor" / "react-dom.production.min.js",
        "xyflow": base / "vendor" / "xyflow-react.umd.js",
        "xyflow_css": base / "vendor" / "xyflow-react.css",
        "graph_data": base / "graph-data.js",
        "app": base / "app.js",
        "styles": base / "styles.css",
    }
    if not all(path.exists() for path in files.values()):
        return None
    try:
        chunks = {key: path.read_text(encoding="utf-8") for key, path in files.items()}
    except Exception:
        return None
    return f"""
<style>{chunks['xyflow_css']}</style>
<style>{chunks['styles']}</style>
<div id="root"></div>
<script>{chunks['react']}</script>
<script>
window.jsxRuntime = {{
  Fragment: React.Fragment,
  jsx: function(type, props, key) {{
    if (key !== undefined && props && props.key === undefined) props = Object.assign({{}}, props, {{ key: key }});
    return React.createElement(type, props);
  }},
  jsxs: function(type, props, key) {{
    if (key !== undefined && props && props.key === undefined) props = Object.assign({{}}, props, {{ key: key }});
    return React.createElement(type, props);
  }}
}};
</script>
<script>{chunks['react_dom']}</script>
<script>{chunks['xyflow']}</script>
<script>{chunks['graph_data']}</script>
<script>{chunks['app']}</script>
"""


def draw_technology_route_map(match_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    st.subheader("Technology Route Map")
    st.caption("A knowledge graph of bot inheritance, technical modules, experiment status, evaluation stages, and objective Swiss ranking badges.")
    react_flow_html = build_react_flow_embed()
    if react_flow_html:
        components.html(react_flow_html, height=860, scrolling=False)
        st.markdown("Standalone React Flow page: `docs/research-flow-dashboard/index.html`")
        return

    st.warning("React Flow static bundle was not found; falling back to the PyVis/Plotly graph.")
    metrics = summarize_metrics(match_df, run_df)
    rank_lookup = format_rank_lookup(match_df, run_df)
    graph = lineage_graph(metrics, rank_lookup)

    graph_col, detail_col = st.columns([2.3, 1])
    with graph_col:
        phase_options = ["All phases"] + [phase["title"] for phase in PHASES]
        selected_phase = st.selectbox("Phase filter", phase_options)
        shown_nodes = set(graph.nodes())
        if selected_phase != "All phases":
            selected_phase_id = next((phase["id"] for phase in PHASES if phase["title"] == selected_phase), "")
            shown_nodes = {node for node, attrs in graph.nodes(data=True) if attrs.get("phase") == selected_phase_id}
            shown_nodes |= {src for src, dst in graph.edges() if dst in shown_nodes}
            shown_nodes |= {dst for src, dst in graph.edges() if src in shown_nodes}
        shown = graph.subgraph(shown_nodes).copy()

        if HAS_PYVIS:
            net = Network(
                height="760px",
                width="100%",
                directed=True,
                bgcolor="#ffffff",
                font_color="#222222",
                cdn_resources="in_line",
            )
            net.set_options(
                """
                {
                  "layout": {"hierarchical": {"enabled": true, "direction": "LR", "sortMethod": "directed", "levelSeparation": 230, "nodeSpacing": 140}},
                  "physics": {"enabled": false},
                  "edges": {"smooth": {"type": "cubicBezier"}, "font": {"size": 10, "align": "middle"}}
                }
                """
            )
            for node_id, attrs in shown.nodes(data=True):
                badge_text = attrs.get("rank_badges") or attrs.get("badge") or attrs.get("status_label")
                label = f"{attrs.get('label', node_id)}\n{attrs.get('route', '')} | {badge_text}"
                title = (
                    f"<b>{attrs.get('label', node_id)}</b><br>"
                    f"Phase: {attrs.get('phase_title')}<br>"
                    f"Route: {attrs.get('route_type')}<br>"
                    f"Status: {attrs.get('status_label')}<br>"
                    f"Added: {attrs.get('added_logic')}<br>"
                    f"Avoided: {attrs.get('avoided_logic')}<br>"
                    f"Decision: {attrs.get('decision')}<br>"
                    f"Best known result: {attrs.get('best_result')}<br>"
                    f"Ranks: {attrs.get('rank_badges')}"
                )
                net.add_node(
                    node_id,
                    label=label,
                    title=title,
                    color={"background": attrs.get("color"), "border": "#14532d" if attrs.get("status") == "current" else "#3b4652"},
                    shape="box",
                    level=attrs.get("level", 0),
                    borderWidth=4 if attrs.get("status") == "current" else 1,
                    margin=10,
                )
            for src, dst, edge_attrs in shown.edges(data=True):
                net.add_edge(src, dst, label=edge_attrs.get("label", ""), title=edge_attrs.get("label", ""))
            html = net.generate_html(notebook=False)
            components.html(html, height=810, scrolling=True)
        else:
            st.warning("pyvis is not installed; using a Plotly fallback graph.")
            pos = nx.multipartite_layout(shown, subset_key="level", align="vertical")
            edge_x, edge_y = [], []
            label_x, label_y, edge_labels = [], [], []
            for src, dst, edge_attrs in shown.edges(data=True):
                x0, y0 = pos[src]
                x1, y1 = pos[dst]
                edge_x += [x0, x1, None]
                edge_y += [y0, y1, None]
                label_x.append((x0 + x1) / 2)
                label_y.append((y0 + y1) / 2)
                edge_labels.append(edge_attrs.get("label", ""))
            node_x, node_y, labels, colors, hover = [], [], [], [], []
            for node_id, attrs in shown.nodes(data=True):
                x, y = pos[node_id]
                node_x.append(x)
                node_y.append(y)
                labels.append(attrs.get("label", node_id))
                colors.append(attrs.get("color"))
                hover.append(f"{attrs.get('label')}<br>{attrs.get('route')}<br>{attrs.get('status_label')}<br>{attrs.get('best_result')}<br>{attrs.get('rank_badges')}")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(color="#aaa", width=1), hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=label_x, y=label_y, mode="text", text=edge_labels, textfont=dict(size=9, color="#667085"), hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=node_x, y=node_y, mode="markers+text", text=labels, textposition="top center", marker=dict(size=18, color=colors), hovertext=hover, hoverinfo="text"))
            fig.update_layout(title="Fullhouse bot research knowledge graph", showlegend=False, height=760)
            st.plotly_chart(fig, use_container_width=True)

    with detail_col:
        selected = st.selectbox("Select a bot / node", [item["id"] for item in NODES], format_func=lambda key: NODE_INFO[key].get("label", key))
        item = NODE_INFO[selected]
        ranks = rank_lookup.get(selected, {})
        parent_ids = parents_of(selected)
        child_ids = children_of(selected)
        parent_bots = [p for p in parent_ids if NODE_INFO.get(p, {}).get("kind") == "bot"]
        child_bots = [c for c in child_ids if NODE_INFO.get(c, {}).get("kind") == "bot"]
        test_inputs = [p for p in parent_ids if NODE_INFO.get(p, {}).get("kind") in {"test", "decision"}]
        test_outputs = [c for c in child_ids if NODE_INFO.get(c, {}).get("kind") in {"test", "decision"}]
        st.markdown(f"### `{item.get('label', selected)}`")
        st.markdown(f"**Phase:** {PHASE_TITLES.get(item.get('phase', ''), item.get('phase', ''))}")
        st.markdown(f"**Route type:** {item.get('route_type') or item.get('route')}")
        st.markdown(f"**Status:** {STATUS_LABELS.get(item.get('status', ''), item.get('status', ''))}")
        st.markdown(f"**Parent bots:** {', '.join(f'`{p}`' for p in parent_bots) or 'None'}")
        st.markdown(f"**Child bots:** {', '.join(f'`{c}`' for c in child_bots) or 'None'}")
        if test_inputs or test_outputs:
            st.markdown(f"**Related tests/decisions:** {', '.join(f'`{x}`' for x in test_inputs + test_outputs)}")
        st.markdown(f"**Added logic:** {item.get('added_logic') or 'N/A'}")
        st.markdown(f"**Avoided logic:** {item.get('avoided_logic') or 'N/A'}")
        st.markdown(f"**Best known 6-max rank:** {('#' + str(ranks['6max'])) if ranks.get('6max') else item.get('badge') or 'N/A'}")
        st.markdown(f"**Best known combined rank:** {('#' + str(ranks['combined'])) if ranks.get('combined') else item.get('best_known') or 'N/A'}")
        st.markdown(f"**Final decision:** {item.get('reason') or 'N/A'}")
        if item.get("report"):
            st.markdown(f"**Related report:** `{item['report']}`")

    legend = pd.DataFrame(
        [{"status": STATUS_LABELS[key], "color": value} for key, value in GRAPH_STATUS_COLORS.items()]
    )
    st.dataframe(legend, use_container_width=True, hide_index=True)


def draw_lineage(match_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    draw_technology_route_map(match_df, run_df)


def select_run_controls(df: pd.DataFrame, key_prefix: str) -> pd.DataFrame:
    if df.empty:
        return df
    table_sizes = sorted(df["table_size"].dropna().unique().tolist())
    seeds = sorted(df["seed"].dropna().unique().tolist())
    col1, col2 = st.columns(2)
    table_size = col1.selectbox("Table size", table_sizes, key=f"{key_prefix}_table")
    seed = col2.selectbox("Seed", seeds, key=f"{key_prefix}_seed")
    return df[(df["table_size"] == table_size) & (df["seed"] == seed)].copy()


def draw_rank_movement(rank_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    st.subheader("Swiss Rank Movement")
    if rank_df.empty:
        st.info("No rank_history data found.")
        return
    selected = select_run_controls(rank_df, "rank")
    if selected.empty:
        st.info("No data for the selected run.")
        return
    run_selected = run_df[(run_df["seed"].isin(selected["seed"].unique())) & (run_df["table_size"].isin(selected["table_size"].unique()))]
    top_n = st.slider("Default top N by final rank", 3, 40, 12)
    top_bots = run_selected.sort_values("final_rank").head(top_n)["bot"].tolist() if not run_selected.empty else selected["bot"].unique().tolist()[:top_n]
    bots = st.multiselect("Bots", sorted(selected["bot"].unique()), default=[b for b in FOCUS_BOTS if b in selected["bot"].unique()] or top_bots)
    invert = st.checkbox("Invert y-axis because rank 1 is best", value=True)
    if not run_selected.empty:
        st.dataframe(
            run_selected.sort_values("final_rank").head(top_n)[["bot", "final_rank", "total_cumulative", "median_delta", "positive_rate", "bust_count", "errors"]],
            use_container_width=True,
            hide_index=True,
        )
    plot_df = selected[selected["bot"].isin(bots or top_bots)].copy()
    fig = px.line(plot_df, x="round", y="rank", color="bot", markers=True, hover_data=["cumulative_after", "seed", "table_size"])
    if invert:
        fig.update_yaxes(autorange="reversed")
    fig.update_layout(title="Rank after each Swiss round")
    st.plotly_chart(fig, use_container_width=True)


def draw_cumulative(match_df: pd.DataFrame) -> None:
    st.subheader("Cumulative Delta Over Rounds")
    if match_df.empty:
        st.info("No table_history data found.")
        return
    selected = select_run_controls(match_df, "cum")
    bots = st.multiselect("Bots", sorted(selected["bot"].unique()), default=[b for b in FOCUS_BOTS if b in selected["bot"].unique()])
    plot_df = selected[selected["bot"].isin(bots)] if bots else selected
    fig = px.line(
        plot_df,
        x="round",
        y="cumulative_after",
        color="bot",
        markers=True,
        hover_data=["seed", "table_index", "opponents", "match_delta"],
        title="Cumulative chip delta after each match",
    )
    st.plotly_chart(fig, use_container_width=True)


def draw_collapse_explorer(match_df: pd.DataFrame) -> None:
    st.subheader("Collapse Explorer")
    if match_df.empty:
        st.info("No match data found.")
        return
    collapse = match_df[pd.to_numeric(match_df["match_delta"], errors="coerce") <= -8000].copy()
    if collapse.empty:
        st.success("No collapse matches found under the current filters.")
        return
    col1, col2, col3, col4 = st.columns(4)
    bots = col1.multiselect("Bot", sorted(collapse["bot"].unique()), default=[])
    seeds = col2.multiselect("Seed", sorted(collapse["seed"].dropna().unique()), default=[])
    only_top = col3.checkbox("Only top-table collapses")
    only_bust = col4.checkbox("Only -10000 busts")
    if bots:
        collapse = collapse[collapse["bot"].isin(bots)]
    if seeds:
        collapse = collapse[collapse["seed"].isin(seeds)]
    if only_top:
        collapse = collapse[collapse["table_index"] == 1]
    if only_bust:
        collapse = collapse[collapse["match_delta"] <= -10000]

    cols = ["seed", "table_size", "round", "table_index", "bot", "previous_rank", "opponents", "match_delta", "cumulative_after", "rank_after"]
    st.dataframe(collapse[cols].sort_values(["seed", "round", "bot"]), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    counts = collapse.groupby("bot").size().reset_index(name="collapse_count").sort_values("collapse_count", ascending=False)
    c1.plotly_chart(px.bar(counts, x="bot", y="collapse_count", title="Collapse count by bot"), use_container_width=True)
    rounds = collapse.groupby("round").size().reset_index(name="count")
    c2.plotly_chart(px.bar(rounds, x="round", y="count", title="Collapse rounds distribution"), use_container_width=True)

    opponent_counter: Counter[str] = Counter()
    for opponents in collapse["opponent_list"]:
        if isinstance(opponents, list):
            opponent_counter.update(map(str, opponents))
        else:
            opponent_counter.update([name.strip() for name in str(opponents).split(",") if name.strip()])
    common = pd.DataFrame(opponent_counter.most_common(20), columns=["opponent", "count"])
    st.dataframe(common, use_container_width=True, hide_index=True)


def draw_bot_compare(match_df: pd.DataFrame, run_df: pd.DataFrame, rank_df: pd.DataFrame) -> None:
    st.subheader("Bot Compare")
    if match_df.empty:
        st.info("No match data found.")
        return
    default = [b for b in ["mybot_v_final", "mybot_final_drawdiscipline_v1", "mybot_final_pressure_v1", "mybot_v5_candidate"] if b in match_df["bot"].unique()]
    bots = st.multiselect("Select bots", sorted(match_df["bot"].unique()), default=default)
    if not bots:
        st.info("Select at least one bot.")
        return
    summary = summarize_metrics(match_df, run_df, bots)
    collapse_counts = match_df[(match_df["bot"].isin(bots)) & (match_df["match_delta"] <= -8000)].groupby("bot").size().rename("collapses")
    summary = summary.merge(collapse_counts, on="bot", how="left").fillna({"collapses": 0})
    st.dataframe(summary, use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(summary, x="bot", y="total_cumulative", color="bot", title="Total cumulative"), use_container_width=True)
    c2.plotly_chart(px.bar(summary, x="bot", y="bust_count", color="bot", title="Bust count"), use_container_width=True)

    rank_plot = rank_df[rank_df["bot"].isin(bots)]
    if not rank_plot.empty:
        fig = px.line(rank_plot, x="round", y="rank", color="bot", line_group="run_id", hover_data=["seed", "table_size", "cumulative_after"], title="Rank movement by run")
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, use_container_width=True)
    cum_plot = match_df[match_df["bot"].isin(bots)]
    if not cum_plot.empty:
        st.plotly_chart(px.line(cum_plot, x="round", y="cumulative_after", color="bot", line_group="run_id", hover_data=["seed", "table_index", "match_delta", "opponents"], title="Cumulative delta by run"), use_container_width=True)


def draw_format_compare(match_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    st.subheader("6-Max / 9-Max / Combined Compare")
    if match_df.empty:
        st.info("No match data found.")
        return

    available = sorted(match_df["bot"].dropna().unique())
    default = [bot for bot in FOCUS_BOTS if bot in available]
    bots = st.multiselect("Bots", available, default=default, key="format_compare_bots")
    if not bots:
        st.info("Select at least one bot.")
        return

    sections = []
    for label, size_filter in [("6-max", [6]), ("9-max", [9]), ("combined", sorted(match_df["table_size"].dropna().unique()))]:
        sub_match = match_df[(match_df["bot"].isin(bots)) & (match_df["table_size"].isin(size_filter))]
        sub_run = run_df[(run_df["bot"].isin(bots)) & (run_df["table_size"].isin(size_filter))] if not run_df.empty else pd.DataFrame()
        metrics = summarize_metrics(sub_match, sub_run)
        if metrics.empty:
            continue
        metrics.insert(0, "format", label)
        sections.append(metrics)

    if not sections:
        st.info("No 6-max, 9-max, or combined data for the selected bots.")
        return

    table = pd.concat(sections, ignore_index=True)
    table["rank_in_format"] = table.groupby("format")["total_cumulative"].rank(method="min", ascending=False).astype(int)
    table = table.sort_values(["format", "rank_in_format", "median"], ascending=[True, True, False])

    display = table.copy()
    display["positive_rate"] = (display["positive_rate"] * 100).round(1).astype(str) + "%"
    columns = [
        "format",
        "rank_in_format",
        "bot",
        "total_cumulative",
        "avg_match",
        "median",
        "positive_rate",
        "bust_count",
        "worst_3",
        "best_3",
        "avg_final_rank",
        "top10_finish_count",
        "errors",
    ]
    st.dataframe(display[columns], use_container_width=True, hide_index=True)
    st.download_button(
        "Export format comparison CSV",
        table.to_csv(index=False).encode("utf-8"),
        file_name="fullhouse_dashboard_format_compare.csv",
        mime="text/csv",
    )

    fig = px.bar(
        table,
        x="bot",
        y="total_cumulative",
        color="format",
        barmode="group",
        title="Total cumulative by format",
        hover_data=["median", "positive_rate", "bust_count", "avg_final_rank"],
    )
    fig.update_layout(xaxis_tickangle=-35)
    st.plotly_chart(fig, use_container_width=True)

    scatter = px.scatter(
        table,
        x="median",
        y="total_cumulative",
        color="format",
        symbol="bot",
        hover_name="bot",
        hover_data=["positive_rate", "bust_count", "worst_3"],
        title="Cumulative vs median by format",
    )
    st.plotly_chart(scatter, use_container_width=True)


def draw_research_decision_flow() -> None:
    st.subheader("Research Decision Flow")
    st.caption("This is the reasoning path: why each major conclusion changed as the testing standard became more Swiss-like.")
    rows = []
    for index, item in enumerate(DECISION_FLOW, start=1):
        rows.append({"step": index, **item})
    df = pd.DataFrame(rows)

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df["step"],
            y=[0] * len(df),
            mode="lines+markers+text",
            marker=dict(size=18, color=GRAPH_STATUS_COLORS["test"]),
            line=dict(width=3, color="#b7a7e8"),
            text=[str(i) for i in df["step"]],
            textposition="middle center",
            hovertext=[
                f"<b>{row.stage}</b><br>Question: {row.question}<br>Evidence: {row.evidence}<br>Decision: {row.decision}"
                for row in df.itertuples(index=False)
            ],
            hoverinfo="text",
        )
    )
    fig.update_yaxes(visible=False)
    fig.update_xaxes(showgrid=False, tickmode="array", tickvals=df["step"], ticktext=[item["stage"].split(". ", 1)[0] for item in DECISION_FLOW])
    fig.update_layout(title="How the research conclusion changed", height=260, showlegend=False, margin=dict(l=20, r=20, t=60, b=40))
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(df[["step", "stage", "question", "evidence", "decision"]], use_container_width=True, hide_index=True)
    for item in DECISION_FLOW:
        with st.expander(item["stage"], expanded=item["stage"].startswith("9.")):
            st.markdown(f"**Question:** {item['question']}")
            st.markdown(f"**Evidence:** {item['evidence']}")
            st.markdown(f"**Decision:** {item['decision']}")


def draw_timeline() -> None:
    draw_research_decision_flow()


def main() -> None:
    st.set_page_config(page_title="Fullhouse Research Dashboard", layout="wide")
    st.title("Fullhouse Poker Bot Research Dashboard")
    st.caption("Local, read-only visualization for Swiss research and bot lineage.")

    st.sidebar.header("Data")
    data_dir_text = st.sidebar.text_area("Data directories, one per line", value="\n".join(DEFAULT_DATA_DIRS), height=110)
    data_dirs = tuple(line.strip() for line in data_dir_text.splitlines() if line.strip())
    data = load_research_data(data_dirs)

    with st.sidebar.expander("Loaded artifacts", expanded=False):
        st.write(f"Raw JSON files: {len(data['json_files'])}")
        st.write(f"Markdown files: {len(data['md_files'])}")
        st.write(f"Markdown tables parsed: {data['md_table_count']}")
        if data["json_errors"]:
            st.warning("Some JSON files could not be parsed.")
            st.write(data["json_errors"])

    if not data["raw_runs"]:
        st.warning("No Swiss JSON runs found. Add `docs/swiss-final-results/` or `docs/swiss-endurance-results/` in the sidebar.")
        st.stop()

    match_df, run_df, rank_df = filter_by_sidebar(data)

    tabs = st.tabs(
        [
            "Overview",
            "Technology Route Map",
            "Swiss Rank Movement",
            "Cumulative Delta",
            "Collapse Explorer",
            "Bot Compare",
            "Format Compare",
            "Research Decision Flow",
        ]
    )
    with tabs[0]:
        draw_overview(match_df, run_df)
    with tabs[1]:
        draw_lineage(match_df, run_df)
    with tabs[2]:
        draw_rank_movement(rank_df, run_df)
    with tabs[3]:
        draw_cumulative(match_df)
    with tabs[4]:
        draw_collapse_explorer(match_df)
    with tabs[5]:
        draw_bot_compare(match_df, run_df, rank_df)
    with tabs[6]:
        draw_format_compare(match_df, run_df)
    with tabs[7]:
        draw_timeline()


if __name__ == "__main__":
    main()
