"""Bot 5.3.4 Independent Route Direct Comparison — Match Orchestrator.
Runs 12 qualification-format tables (4 Pav-heavy, 4 Mixed, 4 Reference),
400 hands each, seeds 9201-9212, with 4-way Latin square seat rotation.
"""
import json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
ENGINE_DIR = os.path.join(ROOT, "docs", "official-fullhouse-engine")
PYTHON = os.path.join(ENGINE_DIR, ".venv310", "Scripts", "python.exe")
MATCH_PY = os.path.join(ENGINE_DIR, "sandbox", "match.py")
BOTS_DIR = os.path.join(ENGINE_DIR, "bots")
ARTIFACT_DIR = os.path.dirname(os.path.abspath(__file__))

BOT_PATHS = {
    "Bot5.3.4":    os.path.join(BOTS_DIR, "mybot_5_3_4_submit"),
    "drawdisc_v1": os.path.join(BOTS_DIR, "mybot_final_drawdiscipline_v1", "bot.py"),
    "Bot7.6":      os.path.join(BOTS_DIR, "mybot_7_6_barrel_control_v1", "bot.py"),
    "v3":          os.path.join(BOTS_DIR, "mybot_value_risk_v3", "bot.py"),
}

FIELD_BENCHMARKS = {
    "Pav-heavy": [
        os.path.join(BOTS_DIR, "external_pav_skantbot7_8"),
        os.path.join(BOTS_DIR, "external_pav_skantbot7_9"),
    ],
    "Mixed": [
        os.path.join(BOTS_DIR, "mybot_anti_balanced_v1"),
        os.path.join(BOTS_DIR, "logic_balanced"),
    ],
    "Reference": [
        os.path.join(BOTS_DIR, "ref_bot_2"),
        os.path.join(BOTS_DIR, "logic_balanced"),
    ],
}

CANDIDATE_ORDER = ["Bot5.3.4", "drawdisc_v1", "Bot7.6", "v3"]


def rotation(r_idx):
    """4-way Latin square: r_idx shifts candidates, benchmarks stay at seats 4-5."""
    n = len(CANDIDATE_ORDER)
    return [CANDIDATE_ORDER[(i - r_idx) % n] for i in range(n)]


def run_match(match_id, field, seed, r_idx):
    names = rotation(r_idx)
    bench_paths = FIELD_BENCHMARKS[field]
    bot_paths = [BOT_PATHS[n] for n in names] + bench_paths
    bot_order = names + [os.path.basename(p) for p in bench_paths]  # display names

    cmd = [PYTHON, MATCH_PY, "--hands", "400", "--seed", str(seed), "--json", "--match-id", match_id] + bot_paths
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=ENGINE_DIR, env=env, timeout=600)
    if result.returncode != 0:
        print(f"  FAIL {match_id}: exit={result.returncode} stderr={result.stderr[:300]}")
        return None
    try:
        data = json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        print(f"  FAIL {match_id}: bad JSON stdout={result.stdout[:300]}")
        return None
    data["field_type"] = field
    data["rotation_idx"] = r_idx
    data["seat_order"] = bot_order
    data["elapsed_s"] = data.get("duration_s", 0)
    return data


FIELDS = ["Pav-heavy", "Pav-heavy", "Pav-heavy", "Pav-heavy",
          "Mixed", "Mixed", "Mixed", "Mixed",
          "Reference", "Reference", "Reference", "Reference"]

def main():
    print("Bot 5.3.4 Independent Route — 12-table qualifier comparison")
    print("=" * 60)
    t0 = time.time()
    all_results = []
    errors = 0

    for i in range(12):
        seed = 9201 + i
        field = FIELDS[i]
        r_idx = i % 4
        match_id = f"bot534_indep_{field.replace('-', '_')}_r{r_idx}_s{seed}"
        fname = f"match_{field.replace('-', '_')}_r{r_idx}_s{seed}.json"

        print(f"\n[{i+1}/12] {match_id} seed={seed} field={field} rot={r_idx}")
        data = run_match(match_id, field, seed, r_idx)

        if data is None:
            errors += 1
            print(f"  ERROR — skipping")
            continue

        # Save immediately
        out_path = os.path.join(ARTIFACT_DIR, fname)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"  OK {data['n_hands']} hands {data['duration_s']:.1f}s — saved {fname}")

        all_results.append(data)

    t1 = time.time()
    print(f"\n{'='*60}")
    print(f"Done: {len(all_results)}/12 matches, {errors} errors, {t1-t0:.0f}s total")

    # Save aggregate
    agg = {
        "study": "Bot 5.3.4 Independent Route Direct Comparison",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "matches_completed": len(all_results),
        "errors": errors,
        "total_s": round(t1 - t0, 1),
    }
    with open(os.path.join(ARTIFACT_DIR, "run_summary.json"), "w", encoding="utf-8") as f:
        json.dump(agg, f, indent=2)


if __name__ == "__main__":
    main()
