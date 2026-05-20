# Fullhouse Research Dashboard

This document describes the local Streamlit dashboard added at:

`tools/research_dashboard.py`

The dashboard is a read-only visualization tool for the Fullhouse poker bot research. It does not edit bot strategy files, does not run new matches, and does not call any external service.

Tab 2 now embeds a local React Flow knowledge graph. React, ReactDOM, and React Flow browser bundles are vendored under `docs/research-flow-dashboard/vendor/`, so the committed static page can run without a dev server.

A React Flow offline knowledge graph, SVG fallback, and route table are also available at:

```text
docs/bot-lineage.html            # React Flow wrapper
docs/research-flow-dashboard/    # vendored React Flow app
docs/bot-lineage.svg             # static SVG fallback
docs/bot-technology-map.md
docs/research-flow-dashboard/index.html
```

## Installation

The current Python 3.10 virtual environment does not include the dashboard dependencies yet. Install them with:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m pip install streamlit plotly pandas networkx pyvis
```

## Launch

From the repository root:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe -m streamlit run tools\research_dashboard.py
```

## Data Sources

The dashboard reads existing files only. Default directories:

```text
docs/swiss-objective-benchmark/
docs/swiss-final-results/
docs/swiss-endurance-results/
docs/
```

Primary JSON files:

```text
docs/swiss-objective-benchmark/objective-swiss-benchmark-aggregate.json
docs/swiss-objective-benchmark/swiss_6max_rounds8_seed3001.json
...
docs/swiss-objective-benchmark/swiss_9max_rounds8_seed4030.json
docs/swiss-endurance-results/mybot_final_endurance_aggregate.json
docs/swiss-endurance-results/swiss_6max_rounds8_seed2701.json
...
docs/swiss-endurance-results/swiss_6max_rounds8_seed2710.json
docs/swiss-endurance-results/swiss_9max_rounds8_seed2801.json
docs/swiss-final-results/mybot_v_final_swiss_aggregate.json
```

The loader is tolerant of missing fields. If a JSON file lacks `table_history`, `rank_history`, `errors`, or aggregate summaries, the affected chart falls back gracefully or shows a friendly empty-state message.

## Tabs

### 1. Overview

Shows the focus bot summary table:

- `mybot`
- `mybot_value_risk_v3`
- `mybot_stable_v4`
- `mybot_v5_candidate`
- `mybot_v5_low_variance`
- `mybot_v_final`
- `mybot_v_final_c`
- `mybot_final_drawdiscipline_v1`
- `mybot_final_pressure_v1`
- `mybot_final_potcontrol_v1`

Metrics include total cumulative, average per match, median, positive rate, bust count, worst, best, worst-3, best-3, average final rank, top-10 finish count, and errors.

The table can be exported as CSV.

### 2. Technology Route Map

Displays the Fullhouse bot research knowledge graph using React Flow. If the static React Flow bundle is missing, the tab falls back to the older PyVis/Plotly graph.

The graph includes:

- bot version inheritance;
- technical route for each bot;
- experiment status;
- phase swimlanes;
- test framework nodes;
- keep/freeze decisions;
- objective Swiss ranking badges.

Node colors:

- green: current final
- blue: kept branch
- yellow: useful but not submitted
- red: frozen or failed branch
- gray: old/reference
- purple: test framework or decision stage

Hover text shows bot name, phase, technical route, added logic, avoided logic, decision, and best known result. Selecting a bot in the right-side panel shows parents, children, related tests/decisions, 6-max rank, combined rank, final decision, and linked report.

If `pyvis` is unavailable, the page falls back to a Plotly network layout.

### 3. Swiss Rank Movement

Reads `rank_history` from raw Swiss JSON files.

Controls:

- table size
- seed
- bot list
- top N by final rank
- invert y-axis because rank 1 is best

The chart shows rank after each Swiss round.

### 4. Cumulative Delta Over Rounds

Reads `table_history`.

The chart shows cumulative chip delta after each match. Hover shows seed, table index, opponents, match delta, and cumulative delta.

### 5. Collapse Explorer

Filters severe losing matches:

```python
match_delta <= -8000
```

Columns:

- seed
- table size
- round
- table index
- bot
- previous rank
- opponents
- match delta
- cumulative after match
- rank after match

Filters:

- bot
- seed
- only top-table collapses
- only `-10000` busts

It also summarizes collapse count by bot, collapse round distribution, and most common opponents in collapse tables.

### 6. Bot Compare

Allows selecting two or more bots and compares:

- cumulative
- median
- positive rate
- bust count
- worst-3
- average final rank
- top-10 finishes
- collapse count
- rank movement
- cumulative delta

### 7. Format Compare

Shows side-by-side 6-max, 9-max, and combined metrics for selected bots. This is the fastest place to compare whether a route is only strong in one table format or robust across both.

Metrics include cumulative chip delta, average per match, median, positive rate, bust count, worst-3, best-3, average final rank, top-10 finish count, and errors.

### 8. Research Decision Flow

Shows a concise decision flow explaining why the recommendation changed:

1. original `mybot`
2. v2 route exploration
3. v3 exploration
4. v4 stable convergence
5. v5 battle candidate
6. Swiss re-evaluation
7. old `mybot_v_final`
8. strong-table endurance
9. updated `mybot_v_final` from draw discipline
10. objective Swiss benchmark

Each stage records the research question, evidence, and decision.

## Static Graph Generation

The static graph files and React Flow data are generated from shared metadata in:

```text
tools/bot_knowledge_graph_data.py
tools/generate_bot_technology_map.py
tools/research_flow_app/
```

Regenerate the static artifacts without running any match:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe tools\generate_bot_technology_map.py
```

The generator writes:

```text
docs/bot-lineage.html
docs/bot-lineage.svg
docs/bot-technology-map.md
docs/bot-knowledge-graph.json
docs/research-flow-dashboard/index.html
tools/research_flow_app/src/graphData.json
```

Optional Vite source is kept in `tools/research_flow_app/`. If `npm` is available, it can be used for local React Flow development, but the committed `docs/research-flow-dashboard/index.html` does not require a build step.

## Sidebar

The sidebar supports:

- selecting data directories, one path per line
- filtering loaded data by table size
- filtering loaded data by seed
- viewing loaded JSON/Markdown artifact counts

## Known Limitations

- The dashboard can only explain what is present in saved JSON. Existing Swiss JSON contains table and rank history, but not full street-by-street hand histories.
- Collapse causes are therefore descriptive, not causal. For example, the dashboard can show that a bot busted in round 6 against a specific table, but it cannot prove whether the bust came from a river bluff-catch, a draw call, or unavoidable all-in variance.
- Markdown table parsing is best-effort and intended for lightweight context. The main metrics come from JSON.
- `pyvis` is optional at runtime because the lineage tab has a Plotly fallback, but the recommended install includes it.
