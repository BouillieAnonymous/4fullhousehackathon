"""Phase 4.2A: Veto telemetry collection + analysis (decision-preserving)."""
import json, sys, random, time, os, tempfile
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "phase4_2_veto_forensics"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout

BASELINE = "mybot_v5_candidate"
HYBRID = "mybot_3_0_hybrid_c"
SEEDS = list(range(3906, 3911))
ROUNDS = 3
HANDS = 100

POOLS = {
    "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                          "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
    "pav_version_stack": ["external_pav_skantbot7_6", "external_pav_skantbot7_5", "external_pav_skantbot7_4", "external_pav_skantbot7_3", "mybot_v_final"],
}


def build_opponents(pool_name, candidate):
    template = POOLS[pool_name]
    members = [b for b in template if b != candidate][:5]
    while len(members) < 5:
        members.append("template")
    return members[:5]


def main():
    print("=== Phase 4.2A: Veto Telemetry Collection ===")
    print(f"Hybrid: {HYBRID}")
    print(f"Seeds: {SEEDS[0]}-{SEEDS[-1]}")
    print(f"Pools: {list(POOLS.keys())}")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Build hybrid first
    print("\nRebuilding hybrid C...")
    import scripts.build_hybrid_bots as builder
    builder.build_hybrid("mybot_3_0_hybrid_c", "mybot_v5_candidate")

    # Collect telemetry
    telemetry_dir = OUT_DIR / "telemetry_logs"
    telemetry_dir.mkdir(parents=True, exist_ok=True)

    all_rows = []
    all_telemetry = []
    total_start = time.time()

    for pool_name in POOLS:
        opponents = build_opponents(pool_name, HYBRID)
        all_bots = [HYBRID] + opponents
        for seed in SEEDS:
            rng = random.Random(seed)
            shuffled = list(all_bots)
            rng.shuffle(shuffled)
            tie_break = {b: i for i, b in enumerate(shuffled)}
            cumulative = {b: 0 for b in all_bots}
            for rnd in range(1, ROUNDS + 1):
                ranked = sorted(cumulative.keys(), key=lambda b: (cumulative[b], tie_break.get(b, 0)))
                tables = [ranked[i:i+6] for i in range(0, len(ranked), 6) if len(ranked[i:i+6]) >= 2]
                for ti, table in enumerate(tables, start=1):
                    match_seed = seed + rnd * 1000 + ti
                    match_id = f"p42_{pool_name}_{seed}_r{rnd}_t{ti}"

                    # Create per-match telemetry log file
                    log_path = telemetry_dir / f"veto_{pool_name}_{seed}_r{rnd}_t{ti}.jsonl"
                    os.environ["MYBOT30_VETO_LOG"] = str(log_path)

                    bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(match_id, bot_paths, HANDS, match_seed, 180)

                    # Collect telemetry from this match
                    if log_path.exists():
                        try:
                            for line in log_path.read_text(encoding="utf-8").strip().split("\n"):
                                if line.strip():
                                    entry = json.loads(line)
                                    entry["pool"] = pool_name
                                    entry["seed"] = seed
                                    entry["round"] = rnd
                                    entry["match_id"] = match_id
                                    all_telemetry.append(entry)
                        except Exception:
                            pass

                    if HYBRID in (result.get("chip_delta") or {}):
                        td = int(result.get("chip_delta", {}).get(HYBRID, 0))
                        cumulative[HYBRID] += td
                        all_rows.append({"pool": pool_name, "seed": seed, "round": rnd, "td": td})

    total_elapsed = time.time() - total_start

    # Clean up env
    os.environ.pop("MYBOT30_VETO_LOG", None)

    td_total = sum(r["td"] for r in all_rows)
    print(f"\nTotal: {len(all_rows)} tables, td={td_total:+d}, {total_elapsed:.0f}s")
    print(f"Telemetry: {len(all_telemetry)} veto events across {len(set(e['match_id'] for e in all_telemetry))} matches")

    if not all_telemetry:
        print("WARNING: No veto events captured. Veto may not be triggering.")
        # Write minimal outputs anyway
        wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
        wj(OUT_DIR / "telemetry_summary.json", {"error": "no_veto_events", "total_tables": len(all_rows)})
        return 1

    # Save raw telemetry
    with open(OUT_DIR / "telemetry_raw.jsonl", "w", encoding="utf-8") as f:
        for entry in all_telemetry:
            f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")

    # ── Telemetry Summary ──
    veto_types = Counter(e["veto"] for e in all_telemetry)
    actions = Counter(f"{e['baseline_action']}->{e['fallback']}" for e in all_telemetry)
    streets = Counter(e.get("street", "?") for e in all_telemetry)
    pool_counts = Counter(e.get("pool", "?") for e in all_telemetry)

    # Per-pool breakdown
    pool_veto_reason = defaultdict(lambda: Counter())
    pool_actions = defaultdict(lambda: Counter())
    pool_streets = defaultdict(lambda: Counter())
    for e in all_telemetry:
        p = e.get("pool", "?")
        pool_veto_reason[p][e["veto"]] += 1
        pool_actions[p][f"{e['baseline_action']}->{e['fallback']}"] += 1
        pool_streets[p][e.get("street", "?")] += 1

    # Reraise analysis
    reraise_vetoes = sum(1 for e in all_telemetry if e.get("reraise"))
    no_reraise_vetoes = len(all_telemetry) - reraise_vetoes

    # Score distributions
    disaster_scores = [e["score"] for e in all_telemetry if e["veto"] == "raise_fold_disaster"]
    cata_scores = [e["score"] for e in all_telemetry if e["veto"] == "catastrophic_loss"]

    # Per-pool veto rate estimate (vetoes per table)
    pool_tables = Counter(r["pool"] for r in all_rows)
    pool_veto_rate = {}
    for p, count in pool_counts.items():
        tables = pool_tables.get(p, 1)
        pool_veto_rate[p] = round(count / tables, 1)

    summary = {
        "total_decisions_estimate": "unknown (no per-decision logging)",
        "total_veto_events": len(all_telemetry),
        "total_tables": len(all_rows),
        "veto_rate_per_table": round(len(all_telemetry) / max(1, len(all_rows)), 1),
        "veto_reason_breakdown": dict(veto_types),
        "action_transform_breakdown": dict(actions),
        "street_breakdown": dict(streets),
        "pool_breakdown": dict(pool_counts),
        "per_pool_veto_rate": pool_veto_rate,
        "per_pool_veto_reason": {p: dict(c) for p, c in pool_veto_reason.items()},
        "per_pool_actions": {p: dict(c) for p, c in pool_actions.items()},
        "per_pool_streets": {p: dict(c) for p, c in pool_streets.items()},
        "reraise_vs_non_reraise": {"with_reraise": reraise_vetoes, "without_reraise": no_reraise_vetoes},
        "avg_disaster_score": sum(disaster_scores) / len(disaster_scores) if disaster_scores else 0,
        "avg_cata_score": sum(cata_scores) / len(cata_scores) if cata_scores else 0,
        "scores": {"disaster_min": min(disaster_scores) if disaster_scores else 0, "disaster_max": max(disaster_scores) if disaster_scores else 0,
                    "cata_min": min(cata_scores) if cata_scores else 0, "cata_max": max(cata_scores) if cata_scores else 0},
        "top_veto_streets": dict(streets.most_common(3)),
    }

    wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
    wj(OUT_DIR / "telemetry_summary.json", summary)

    # ── Analysis ──
    pav_latest_vetoes = pool_counts.get("pav_latest", 0)
    pav_stack_vetoes = pool_counts.get("pav_version_stack", 0)
    strong_ref_vetoes = pool_counts.get("strong_reference", 0)
    pav_latest_tables = pool_tables.get("pav_latest", 1)
    pav_stack_tables = pool_tables.get("pav_version_stack", 1)

    print(f"\n=== Veto Pattern Analysis ===")
    print(f"Vetoes per table: pav_latest={pool_veto_rate.get('pav_latest',0)}, pav_stack={pool_veto_rate.get('pav_version_stack',0)}, strong_ref={pool_veto_rate.get('strong_reference',0)}")
    print(f"Veto types: {dict(veto_types)}")
    print(f"Actions: {dict(actions)}")
    print(f"Reraise vs non: {reraise_vetoes} vs {no_reraise_vetoes}")
    print(f"Per-pool reasons:")
    for p in POOLS:
        print(f"  {p}: {dict(pool_veto_reason.get(p, Counter()))}")
        print(f"       actions: {dict(pool_actions.get(p, Counter()))}")

    # Key questions for analysis
    lines = [
        "# Phase 4.2A: Veto Telemetry Analysis",
        "",
        f"## Summary",
        f"- Total veto events: {len(all_telemetry)}",
        f"- Total tables: {len(all_rows)}",
        f"- Veto rate: {summary['veto_rate_per_table']}/table",
        f"- Most common veto: {veto_types.most_common(1)[0] if veto_types else 'none'}",
        f"- Most common transform: {actions.most_common(1)[0] if actions else 'none'}",
        "",
        "## Q1: Does pav_latest have higher veto rate than pav_version_stack?",
        f"- pav_latest: {pav_latest_vetoes} vetoes / {pav_latest_tables} tables = {pool_veto_rate.get('pav_latest',0)}/table",
        f"- pav_stack: {pav_stack_vetoes} vetoes / {pav_stack_tables} tables = {pool_veto_rate.get('pav_version_stack',0)}/table",
        f"- strong_ref: {strong_ref_vetoes} vetoes / {pool_tables.get('strong_reference',1)} tables = {pool_veto_rate.get('strong_reference',0)}/table",
    ]

    if pav_latest_vetoes > pav_stack_vetoes * 1.5:
        lines.append("**YES** — pav_latest triggers significantly more vetoes. Over-catching hypothesis supported.")
        lines.append("Recommendation: raise thresholds in non-reraise spots to reduce pav_latest false positives.")
    else:
        lines.append("No — veto rates are similar across pools. Over-catching is not pool-specific.")
        lines.append("The pav_latest degradation may be due to action transform effects rather than veto rate.")

    lines.extend([
        "",
        "## Q2: Are profitable pav_latest lines being demoted too often?",
        f"- raise→call: {actions.get('raise->call', 0)}",
        f"- raise→fold: {actions.get('raise->fold', 0)}",
        f"- raise→check: {actions.get('raise->check', 0)}",
        f"- call→fold: {actions.get('call->fold', 0)}",
    ])
    if actions.get("raise->fold", 0) > actions.get("raise->call", 0):
        lines.append("**YES** — More raises are being folded than called. raise→fold is the most aggressive transform.")
        lines.append("Recommendation: prefer raise→call over raise→fold in non-river spots.")
    else:
        lines.append("No clear evidence of excessive raise→fold transforms.")

    lines.extend([
        "",
        "## Q3: Are catastrophic_loss vetoes too frequent?",
        f"- catastrophic_loss: {veto_types.get('catastrophic_loss', 0)}",
        f"- raise_fold_disaster: {veto_types.get('raise_fold_disaster', 0)}",
    ])
    if veto_types.get("catastrophic_loss", 0) > veto_types.get("raise_fold_disaster", 0) * 0.5:
        lines.append("**YES** — catastrophic_loss triggers frequently. May be over-aggressive.")
        lines.append("Recommendation: raise cata threshold from 0.70 to 0.80, require turn/river + reraise.")
    else:
        lines.append("Catastrophic loss rate is acceptable relative to raise_fold_disaster.")

    lines.extend([
        "",
        "## Q4: Are vetoes mostly happening without reraise?",
        f"- With reraise: {reraise_vetoes}",
        f"- Without reraise: {no_reraise_vetoes}",
    ])
    if no_reraise_vetoes > reraise_vetoes:
        lines.append("**YES** — Most vetoes fire WITHOUT a reraise. Threshold may be too low for non-reraise spots.")
        lines.append("Recommendation: require reraise=True for raise_fold_disaster in non-river streets.")
    else:
        lines.append("No — vetoes are concentrated in reraise spots, which is correct behavior.")

    lines.extend([
        "",
        "## Q5: Are vetoes mostly on early streets (flop/turn) instead of river?",
        f"- preflop: {streets.get('preflop', 0)}",
        f"- flop: {streets.get('flop', 0)}",
        f"- turn: {streets.get('turn', 0)}",
        f"- river: {streets.get('river', 0)}",
    ])
    early = streets.get("preflop", 0) + streets.get("flop", 0)
    late = streets.get("turn", 0) + streets.get("river", 0)
    if early > late:
        lines.append("**YES** — Vetoes concentrated on early streets. Veto should primarily activate on turn/river.")
        lines.append("Recommendation: restrict veto to turn/river only.")
    else:
        lines.append("No — vetoes are concentrated on late streets (turn/river), which is correct.")

    lines.extend([
        "",
        "## Per-Pool Veto Actions",
        "",
        "| Pool | raise→call | raise→fold | raise→check | call→fold | all_in→* |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for p in POOLS:
        acts = pool_actions.get(p, Counter())
        lines.append(f"| {p} | {acts.get('raise->call',0)} | {acts.get('raise->fold',0)} | {acts.get('raise->check',0)} | {acts.get('call->fold',0)} | {sum(v for k, v in acts.items() if 'all_in' in k)} |")

    lines.extend([
        "",
        "## Phase 4.2B Recommendations",
        "",
    ])
    recommendations = []
    if no_reraise_vetoes > reraise_vetoes:
        recommendations.append("- Set `reraise_required_for_veto = True` (only veto raise when facing a re-raise)")
    if early > late:
        recommendations.append("- Restrict veto to turn/river only (skip preflop/flop)")
    if veto_types.get("catastrophic_loss", 0) > veto_types.get("raise_fold_disaster", 0) * 0.5:
        recommendations.append("- Raise catastrophic_loss threshold 0.70 → 0.80")
    if actions.get("raise->fold", 0) > actions.get("raise->call", 0):
        recommendations.append("- Prefer raise→call over raise→fold (only fold on river + extreme stack risk)")
    if not recommendations:
        recommendations.append("- No clear threshold repair needed. Veto patterns look correct.")

    lines.extend(recommendations)
    lines.extend([
        "",
        "## Telemetry Availability",
        "- **YES** — Subprocess-safe via MYBOT30_VETO_LOG env var + per-match JSONL files.",
        "- Decision logic NOT modified (telemetry is append-only observation).",
    ])

    (OUT_DIR / "phase4_2a_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\nAnalysis saved to {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
