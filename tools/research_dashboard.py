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


LINEAGE = {
    "mybot": [],
    "logic_suite": [],
    "reference_bots": [],
    "template": ["reference_bots"],
    "shark": ["reference_bots"],
    "mathematician": ["reference_bots"],
    "ref_bot_2": ["reference_bots"],
    "aggressor": ["reference_bots"],
    "logic_pot_odds": ["logic_suite"],
    "logic_range": ["logic_suite"],
    "logic_position": ["logic_suite"],
    "logic_texture": ["logic_suite"],
    "logic_bluff": ["logic_suite"],
    "logic_value": ["logic_suite"],
    "logic_risk": ["logic_suite"],
    "logic_balanced": ["logic_suite"],
    "logic_exploit": ["logic_suite"],
    "logic_tuning": ["logic_suite"],
    "logic_random": ["logic_suite"],
    "mybot_value_v2": ["mybot"],
    "mybot_risk_v2": ["mybot"],
    "mybot_balanced_v2": ["mybot"],
    "mybot_exploit_v2": ["mybot"],
    "mybot_range_v2": ["mybot"],
    "mybot_value_risk_v3": ["mybot_value_v2", "mybot_risk_v2"],
    "mybot_balanced_exploit_v3": ["mybot_balanced_v2", "mybot_exploit_v2"],
    "mybot_stable_v4": ["mybot_value_risk_v3"],
    "mybot_v5_candidate": ["mybot_stable_v4"],
    "mybot_v5_low_variance": ["mybot_stable_v4"],
    "mybot_v5_anti_balanced": ["mybot_stable_v4"],
    "mybot_v_final": ["mybot_stable_v4", "mybot_final_drawdiscipline_v1"],
    "mybot_final_pressure_v1": ["mybot_v_final"],
    "mybot_final_potcontrol_v1": ["mybot_v_final"],
    "mybot_final_drawdiscipline_v1": ["mybot_v_final"],
}


BOT_NOTES = {
    "mybot": ("Original baseline", "RangeFinder baseline.", "Old/reference", "Superseded by later Swiss candidates."),
    "logic_suite": ("Mathematical logic suite", "A-J single-logic bots used to isolate poker concepts.", "Old/reference", "Research controls, not submission bots."),
    "reference_bots": ("Official/reference pool", "Official and simple comparison bots.", "Old/reference", "Used as local benchmark opponents."),
    "template": ("Official template", "Minimal legal baseline.", "Old/reference", "Usually weak but useful for sanity checks."),
    "shark": ("Official shark", "Reference bot supplied with the local engine.", "Old/reference", "Used throughout local match testing."),
    "mathematician": ("Reference bot", "Probability-oriented reference opponent.", "Old/reference", "Benchmark pool member."),
    "ref_bot_2": ("Reference bot", "Additional copied/reference opponent.", "Old/reference", "Benchmark pool member."),
    "aggressor": ("Aggressive reference", "High-aggression comparison opponent.", "Old/reference", "Stress-tests risk control."),
    "logic_pot_odds": ("Logic bot", "Pure pot-odds call/fold route.", "Old/reference", "Isolated concept bot."),
    "logic_range": ("Logic bot", "Opponent-range pressure route.", "Old/reference", "Isolated concept bot."),
    "logic_position": ("Logic bot", "Position-first route.", "Old/reference", "Isolated concept bot."),
    "logic_texture": ("Logic bot", "Board-texture route.", "Old/reference", "Isolated concept bot."),
    "logic_bluff": ("Logic bot", "Fold-equity/bluff route.", "Old/reference", "Isolated concept bot."),
    "logic_value": ("Logic bot", "Value/protection route.", "Old/reference", "Isolated concept bot."),
    "logic_risk": ("Logic bot", "Risk-control route.", "Old/reference", "Isolated concept bot."),
    "logic_balanced": ("Logic bot", "Low-frequency balanced route.", "Old/reference", "Important anti-balanced opponent."),
    "logic_exploit": ("Logic bot", "Exploit-profile route.", "Old/reference", "Isolated concept bot."),
    "logic_tuning": ("Logic bot", "Static regret-tuning route.", "Old/reference", "Isolated concept bot."),
    "logic_random": ("Random bot", "Random legal actions except no all-in.", "Old/reference", "Lower-bound control."),
    "mybot_value_v2": ("Value/protection branch", "Improve value and protection betting.", "Kept branch", "Strong in mixed tables."),
    "mybot_risk_v2": ("Risk-control branch", "Reduce bust rate and marginal calls.", "Kept branch", "Useful safety evidence."),
    "mybot_balanced_v2": ("Balanced branch", "Low-frequency bluff/semi-bluff.", "Useful but not submitted", "Strong in some battle royale runs."),
    "mybot_exploit_v2": ("Exploit branch", "Light opponent profiling.", "Useful but not submitted", "Good research signal, not final."),
    "mybot_range_v2": ("Range branch", "Range pressure adjustment.", "Frozen/failed branch", "High bust risk historically."),
    "mybot_value_risk_v3": ("Stable value-risk merge", "Combine value/protection and risk controls.", "Kept branch", "Strong 6-max Swiss reference."),
    "mybot_balanced_exploit_v3": ("High-EV branch", "Combine low-frequency aggression with exploit adjustments.", "Useful but not submitted", "Good battle results, higher variance."),
    "mybot_stable_v4": ("Stable convergence", "Swiss-style stable base.", "Kept branch", "Best pre-final base."),
    "mybot_v5_candidate": ("Battle candidate", "High battle-royale EV.", "Frozen/failed branch", "Swiss median/positive rate not stable enough."),
    "mybot_v5_low_variance": ("Low-variance branch", "Tighter weak steals and draw calls.", "Useful but not submitted", "Some tail-risk value, lower score."),
    "mybot_v5_anti_balanced": ("Anti-balanced branch", "Specialized versus balanced bots.", "Frozen/failed branch", "Too narrow for broad Swiss."),
    "mybot_final_pressure_v1": ("Pressure endurance", "Tighter turn/river high-pressure call gate.", "Useful but not submitted", "Excellent 9-max stress seed."),
    "mybot_final_potcontrol_v1": ("Pot-control endurance", "Reduce marginal thin value/protection bets.", "Useful but not submitted", "Improved old final, not best."),
    "mybot_final_drawdiscipline_v1": ("Draw discipline", "Tighter high-pressure draw calls.", "Kept branch", "Won 10-seed 6-max endurance aggregate."),
    "mybot_v_final": ("Current final", "Updated from drawdiscipline_v1 after endurance study.", "Current final", "Current Swiss qualifier candidate."),
}


STATUS_COLORS = {
    "Current final": "#2ca02c",
    "Kept branch": "#1f77b4",
    "Useful but not submitted": "#f2c94c",
    "Frozen/failed branch": "#d62728",
    "Old/reference": "#7f7f7f",
}


TIMELINE = [
    {
        "stage": "1. Original mybot",
        "hypothesis": "A stable rule/equity bot can beat the official template.",
        "best": "mybot",
        "frozen": "template-level simple baselines",
        "decision": "Use RangeFinder as the baseline for future branches.",
    },
    {
        "stage": "2. v2 route exploration",
        "hypothesis": "Separate value, range, balanced, risk, and exploit logic to identify useful modules.",
        "best": "mybot_value_v2, mybot_risk_v2, mybot_balanced_v2, mybot_exploit_v2",
        "frozen": "mybot_range_v2 as a main route because of bust risk",
        "decision": "Value/protection and risk gates looked most reliable; balanced/exploit had high-EV signals.",
    },
    {
        "stage": "3. v3 exploration",
        "hypothesis": "Merge the best v2 modules without broad overfitting.",
        "best": "mybot_value_risk_v3, mybot_balanced_exploit_v3",
        "frozen": "heavy range pressure",
        "decision": "Value-risk was stable; balanced-exploit had upside but more variance.",
    },
    {
        "stage": "4. v4 stable convergence",
        "hypothesis": "A stable value-risk base is better for Swiss-style ranking.",
        "best": "mybot_stable_v4",
        "frozen": "high-variance routes as direct submissions",
        "decision": "Use stable_v4 as the main Swiss base.",
    },
    {
        "stage": "5. v5 battle candidate",
        "hypothesis": "A higher-EV version can win large mixed battle royale pools.",
        "best": "mybot_v5_candidate in battle settings",
        "frozen": "anti-balanced as a broad bot",
        "decision": "v5_candidate was promising before Swiss testing.",
    },
    {
        "stage": "6. Swiss re-evaluation",
        "hypothesis": "Qualifier-style cumulative delta and strong-table promotion change the recommendation.",
        "best": "mybot_stable_v4",
        "frozen": "mybot_v5_candidate as default submission",
        "decision": "Swiss median and positive rate favored stable_v4.",
    },
    {
        "stage": "7. Old mybot_v_final",
        "hypothesis": "Copy stable_v4 into a clean final candidate.",
        "best": "old mybot_v_final",
        "frozen": "final_a/final_b/final_c as broad replacements",
        "decision": "A/B/C did not beat stable_v4 overall, so old final copied stable_v4.",
    },
    {
        "stage": "8. Strong-table endurance",
        "hypothesis": "Small gates can reduce collapse after promotion without broad merging.",
        "best": "mybot_final_drawdiscipline_v1",
        "frozen": "pressure_v1 as direct final despite strong 9-max stress; potcontrol_v1 as weaker branch",
        "decision": "Draw discipline improved 10-seed 6-max endurance and replaced old final.",
    },
    {
        "stage": "9. Updated mybot_v_final",
        "hypothesis": "Use draw-discipline final until hand-history logs identify remaining tails.",
        "best": "mybot_v_final",
        "frozen": "Further blind parameter tuning",
        "decision": "Next step should add hand-history logging, not another broad route.",
    },
    {
        "stage": "10. Objective Swiss benchmark",
        "hypothesis": "A larger Swiss sample should judge routes by cumulative, median, busts, and format stability.",
        "best": "mybot_value_risk_v3 overall; mybot_v_final remained a strong final candidate.",
        "frozen": "High-variance branches that rely on a few big wins.",
        "decision": "Next narrow route should compare value-risk controls against the current final instead of broad merging.",
    },
]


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


def lineage_graph(metrics: pd.DataFrame) -> nx.DiGraph:
    graph = nx.DiGraph()
    metric_map = metrics.set_index("bot").to_dict("index") if not metrics.empty else {}
    for bot, parents in LINEAGE.items():
        source, purpose, decision, default_result = BOT_NOTES.get(bot, ("Unknown", "", "Old/reference", ""))
        metric = metric_map.get(bot, {})
        best_result = default_result
        if metric:
            best_result = (
                f"total={metric.get('total_cumulative', 0):.0f}, "
                f"median={metric.get('median', 0):.1f}, "
                f"busts={metric.get('bust_count', 0)}"
            )
        graph.add_node(
            bot,
            source=source,
            purpose=purpose,
            decision=decision,
            best_result=best_result,
            color=STATUS_COLORS.get(decision, "#7f7f7f"),
        )
        for parent in parents:
            graph.add_edge(parent, bot)
    return graph


def draw_lineage(match_df: pd.DataFrame, run_df: pd.DataFrame) -> None:
    st.subheader("Version Lineage")
    metrics = summarize_metrics(match_df, run_df)
    graph = lineage_graph(metrics)
    if HAS_PYVIS:
        net = Network(
            height="720px",
            width="100%",
            directed=True,
            bgcolor="#ffffff",
            font_color="#222222",
            cdn_resources="in_line",
        )
        net.force_atlas_2based(gravity=-45, central_gravity=0.01, spring_length=150, spring_strength=0.08)
        for node, attrs in graph.nodes(data=True):
            title = (
                f"<b>{node}</b><br>"
                f"Source: {attrs.get('source')}<br>"
                f"Purpose: {attrs.get('purpose')}<br>"
                f"Decision: {attrs.get('decision')}<br>"
                f"Best known result: {attrs.get('best_result')}"
            )
            net.add_node(node, label=node, title=title, color=attrs.get("color"), shape="dot", size=18)
        for src, dst in graph.edges():
            net.add_edge(src, dst)
        html = net.generate_html(notebook=False)
        components.html(html, height=760, scrolling=True)
    else:
        st.warning("pyvis is not installed; using a Plotly fallback graph.")
        pos = nx.spring_layout(graph, seed=42)
        edge_x, edge_y = [], []
        for src, dst in graph.edges():
            x0, y0 = pos[src]
            x1, y1 = pos[dst]
            edge_x += [x0, x1, None]
            edge_y += [y0, y1, None]
        node_x, node_y, labels, colors, hover = [], [], [], [], []
        for node, attrs in graph.nodes(data=True):
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            labels.append(node)
            colors.append(attrs.get("color"))
            hover.append(f"{node}<br>{attrs.get('purpose')}<br>{attrs.get('decision')}<br>{attrs.get('best_result')}")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(color="#aaa", width=1), hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=node_x, y=node_y, mode="markers+text", text=labels, textposition="top center", marker=dict(size=16, color=colors), hovertext=hover, hoverinfo="text"))
        fig.update_layout(title="Version lineage", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    legend = pd.DataFrame([{"status": k, "color": v} for k, v in STATUS_COLORS.items()])
    st.dataframe(legend, use_container_width=True, hide_index=True)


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


def draw_timeline() -> None:
    st.subheader("Research Timeline")
    for item in TIMELINE:
        with st.expander(item["stage"], expanded=item["stage"].startswith("9.")):
            st.markdown(f"**Main hypothesis:** {item['hypothesis']}")
            st.markdown(f"**Best bot:** `{item['best']}`")
            st.markdown(f"**Failed/frozen bots:** {item['frozen']}")
            st.markdown(f"**Why the decision changed:** {item['decision']}")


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
            "Version Lineage",
            "Swiss Rank Movement",
            "Cumulative Delta",
            "Collapse Explorer",
            "Bot Compare",
            "Format Compare",
            "Research Timeline",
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
