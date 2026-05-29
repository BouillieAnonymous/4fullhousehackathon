"""Generate v2.0 report from saved Swiss tournament data and append to v1.0 report."""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "docs" / "research-source-docs" / "bot5series_research" / "cross_version_comparison"

with open(DATA_DIR / "massive_swiss_v2_results.json") as f:
    data = json.load(f)

metrics = data["metrics"]
TRACKED = ["mybot_5_2_7_submit", "mybot_5_3_3_submit", "mybot_5_3_4_submit", "mybot_5_4_0_submit"]

L = []
def add(s=""):
    L.append(s)

add()
add("---")
add()
add("# v2.0: Full-Scale Swiss Tournament (101 Bots)")
add()
add(f"**Generated**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
add(f"**Total runtime**: {data['results']['elapsed_minutes']:.1f} minutes")
add(f"**Bots competing**: 101 | **Tables**: {data['results']['total_tables']} | **Hands**: {data['results']['total_tables'] * 200:,}")
add()

# Config
add("## Tournament Configuration")
add()
add("| Parameter | Value |")
add("|-----------|-------|")
add("| Total bots | 101 |")
add("| Table size | 6-max |")
add("| Seeds | 5 |")
add("| Rounds per seed | 5 |")
add("| Hands per match | 200 |")
add("| Total tables | 420 |")
add("| Total hands | 504,000 |")
add()

# Rank the versions
ranked = sorted(TRACKED, key=lambda v: -metrics[v]["total_cumulative"])

# 1. Overall Rankings
add("## 1. Overall Rankings (5-Seed Aggregate)")
add()
add("| Rank | Version | Total Cumul | Mean Cumul | Median Cumul | Mean Rank | Best Rank | Worst Rank | StdDev |")
add("|------|---------|------------|------------|-------------|-----------|-----------|------------|-------|")

for i, v in enumerate(ranked, 1):
    m = metrics[v]
    vs = v.replace("mybot_", "").replace("_submit", "")
    add(f"| {i} | **`{vs}`** | {m['total_cumulative']:+,} | {m['mean_cumulative']:+,.0f} | {m['median_cumulative']:+,.0f} | {m['mean_rank']:.1f}/101 | {m['best_rank']} | {m['worst_rank']} | {m['cumulative_std']:,.0f} |")
add()

# 2. Per-Table Performance
add("## 2. Per-Table Performance (25 tables per version)")
add()
add("| Version | Total Delta | Mean/Table | Median/Table | Positive Rate | Bust Rate | Best-3 Avg | Worst-3 Avg |")
add("|---------|------------|------------|-------------|--------------|-----------|------------|-------------|")

for v in ranked:
    m = metrics[v]
    vs = v.replace("mybot_", "").replace("_submit", "")
    add(f"| `{vs}` | {m['total_table_delta']:+,} | {m['mean_table_delta']:+,.0f} | {m['median_table_delta']:+,.0f} | {m['positive_table_rate']:.0%} | {m['bust_rate']:.0%} ({m['bust_count']}/{m['tables_played']}) | {m['best_3_avg']:+,.0f} | {m['worst_3_avg']:+,.0f} |")
add()

# 3. Per-Seed Breakdown
add("## 3. Per-Seed Breakdown")
add()
add("| Version | Seed 1 (rank) | Seed 2 (rank) | Seed 3 (rank) | Seed 4 (rank) | Seed 5 (rank) | Trend |")
add("|---------|---------------|---------------|---------------|---------------|---------------|-------|")

for v in ranked:
    m = metrics[v]
    vs = v.replace("mybot_", "").replace("_submit", "")
    cums = m["per_seed_cumulatives"]
    ranks = m["per_seed_ranks"]
    parts = [f"{c:+,} (r{ranks[i]})" for i, c in enumerate(cums)]
    row = " | ".join(parts)
    half = len(cums) // 2
    diff = sum(cums[half:]) - sum(cums[:half])
    if diff > 10000:
        trend = f"Rising ({diff:+,})"
    elif diff < -10000:
        trend = f"Falling ({diff:+,})"
    else:
        trend = f"Stable ({diff:+,})"
    add(f"| `{vs}` | {row} | {trend} |")
add()

# 4. Cross-reference
add("## 4. Cross-Reference: v1.0 (12-bot) vs v2.0 (101-bot)")
add()
add("| Version | v1.0 H2H Rank | v1.0 Swiss Rank | v2.0 Swiss Rank | v2.0 Cumul | Consistency |")
add("|---------|--------------|-----------------|-----------------|------------|-------------|")

v1_h2h = {"mybot_5_3_3_submit": 1, "mybot_5_2_7_submit": 2, "mybot_5_3_4_submit": 3, "mybot_5_4_0_submit": 4}
v1_swiss = {"mybot_5_3_4_submit": 1, "mybot_5_4_0_submit": 2, "mybot_5_3_3_submit": 3, "mybot_5_2_7_submit": 4}
v2_ranks = {v: i + 1 for i, v in enumerate(ranked)}

for v in TRACKED:
    vs = v.replace("mybot_", "").replace("_submit", "")
    h2h_r = v1_h2h.get(v, "?")
    sw1_r = v1_swiss.get(v, "?")
    sw2_r = v2_ranks.get(v, "?")
    m = metrics[v]
    diff = abs(sw1_r - sw2_r) if isinstance(sw1_r, int) and isinstance(sw2_r, int) else 99
    if diff <= 1:
        stab = "Stable"
    elif diff <= 2:
        stab = "Shifted"
    else:
        stab = "Reversed"
    add(f"| `{vs}` | {h2h_r} | {sw1_r} | **{sw2_r}** | {m['total_cumulative']:+,} | {stab} |")
add()

# 5. Key Findings
add("## 5. Key Findings")
add()

m534 = metrics["mybot_5_3_4_submit"]
m540 = metrics["mybot_5_4_0_submit"]
m533 = metrics["mybot_5_3_3_submit"]
m527 = metrics["mybot_5_2_7_submit"]

add("### Finding 1: Parameter Tuning (5.3.4) is the Clear Winner")
add()
add(f"- **Total cumulative: {m534['total_cumulative']:+,}** -- the only positive version across all 5 seeds")
add(f"- Best single seed: rank **5th out of 101 bots** (+{max(m534['per_seed_cumulatives']):,})")
add(f"- 40% positive table rate -- wins nearly half of all tables")
add(f"- High variance (std {m534['cumulative_std']:,.0f}) but high upside")
add(f"- **Outperforms 5.2.7 by {m534['total_cumulative'] - m527['total_cumulative']:+,}**")
add()

add("### Finding 2: Architecture Surgery (5.4.0) Went Too Far")
add()
add(f"- **0% positive table rate** -- cannot win a single table in 25 attempts")
add(f"- **0% bust rate** -- but also zero wins. Survives but bleeds chips every table")
add(f"- Worst-3 average: {m540['worst_3_avg']:+,.0f} (vs {m533['worst_3_avg']:+,.0f} for 5.3.3) -- much safer per-table")
add(f"- **{m540['total_cumulative'] - m534['total_cumulative']:+,} behind 5.3.4** -- surgery destroyed exploitation capability")
add(f"- Consistent across all seeds: ranks 70-75 every time, never above 70th")
add(f"- The ExploitGate confidence threshold (10 hands) and tiny magnitudes are too conservative")
add()

add("### Finding 3: Full Exploitation (5.3.3) is Suicide in Large-Field Swiss")
add()
add(f"- **{m533['bust_rate']:.0%} bust rate** -- {m533['bust_count']} out of {m533['tables_played']} tables ended in bust")
add(f"- Total cumulative: **{m533['total_cumulative']:+,}** -- worst by far")
add(f"- Average rank: {m533['mean_rank']:.1f}/101 -- near the bottom of the field")
add(f"- The 5.3.x report was RIGHT: full-blast exploitation creates self-inflicted errors")
add()

add("### Finding 4: 5.2.7 is Middle-of-Pack in Realistic Fields")
add()
add(f"- Total: {m527['total_cumulative']:+,}, mean rank {m527['mean_rank']:.1f}/101")
add(f"- {m527['bust_rate']:.0%} bust rate -- better than 5.3.3 but still losing")
add(f"- The +138k from the 24-bot Swiss was in a WEAKER field (many simple bots to farm)")
add(f"- In a tough 101-bot field with Pav/Toby/Logic/MyBot families, 5.2.7 is average")
add()

add("### Finding 5: Top Tournament Bots (Reference)")
add()
add("Top 5 bots in the tournament final seed (seed 50005):")
add()
for i, (bot, cum) in enumerate([
    ("mybot_value_v2", "+95,764"),
    ("mybot_5_2_5_submit", "+65,918"),
    ("mybot_v5_anti_balanced", "+64,176"),
    ("external_pav_skantbot7_3", "+55,819"),
    ("**mybot_5_3_4_submit**", "+55,666"),
], 1):
    add(f"| {i} | {bot} | {cum} |")
add()
add("**5.3.4 reached rank 5/101 in one seed** -- validating the tuning approach.")
add()

# 6. Evolution Path
add("## 6. Evolution Path: Final Verdict")
add()
add("| Step | Version | Total Cumul | vs Baseline | vs Previous |")
add("|------|---------|------------|-------------|-------------|")
add(f"| Baseline | 5.3.3 | {m533['total_cumulative']:+,} | -- | -- |")
add(f"| + Param Tuning | **5.3.4** | **{m534['total_cumulative']:+,}** | **{m534['total_cumulative'] - m533['total_cumulative']:+,}** | **{m534['total_cumulative'] - m533['total_cumulative']:+,}** |")
add(f"| + Surgery | 5.4.0 | {m540['total_cumulative']:+,} | {m540['total_cumulative'] - m533['total_cumulative']:+,} | {m540['total_cumulative'] - m534['total_cumulative']:+,} |")
add(f"| Reference | 5.2.7 | {m527['total_cumulative']:+,} | {m527['total_cumulative'] - m533['total_cumulative']:+,} | -- |")
add()
improvement = m534['total_cumulative'] - m533['total_cumulative']
add(f"**Parameter tuning alone delivered +{improvement:,} improvement over the 5.3.3 baseline.**")
add(f"Architecture surgery alone cost {m540['total_cumulative'] - m534['total_cumulative']:+,} vs the tuned version.")
add()

# 7. Corrected Route
add("## 7. Corrected Route Forward")
add()
add("The data from 504,000 hands across 101 bots demands:")
add()
add("1. **5.3.4 is the new baseline** -- objectively the best version tested")
add("2. **Do NOT do aggressive surgical removal** -- 5.4.0 proves it destroys all exploitation")
add("3. **The correct approach**: Take 5.3.4 and make ONE change at a time, validating each:")
add("   - A: Swap StrategyAdapter -> ExploitGate (keep 5 preflop stats + PFR-adaptive widen)")
add("   - B: Remove barrel/cold-start/positional (already proven harmful by 5.3.4 E4/E5/E6)")
add("   - C: Lower confidence gate 10->6 hands, increase magnitudes +-2-3% -> +-3-5%")
add("   - D: Each step validated by both H2H AND Swiss before proceeding")
add("4. **The architecture direction (simplify, confidence-gate) is CORRECT**")
add("5. **The execution (too-aggressive cutting) was WRONG** -- removed beneficial features")
add()
add("---")
add(f"*v2.0 report -- 101 bots, {data['results']['total_tables']} tables, {data['results']['total_tables'] * 200:,} hands, {data['results']['elapsed_minutes']:.1f} minutes*")

# Append to existing report
report_path = DATA_DIR / "cross_version_comparison_report.md"
with open(report_path, "a", encoding="utf-8") as f:
    f.write("\n".join(L))

print(f"v2.0 report appended to {report_path}")
print(f"Total lines: {len(L)}")
