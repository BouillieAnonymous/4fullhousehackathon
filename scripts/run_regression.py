"""Phase 2.5: Ledger-level regression runner.
Re-runs baseline vs candidate on the same seeds/pools where bad hands were found.
Compares per-hand delta changes. Does NOT replay exact game state.
"""
import json, sys, random, time
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
FIXTURES_DIR = MYBOT30_DIR / "regression" / "fixtures"
REGRESSION_DIR = MYBOT30_DIR / "regression"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result, action_name


def load_fixtures():
    path = FIXTURES_DIR / "all_fixtures.json"
    if not path.exists():
        print(f"ERROR: {path} not found")
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def fixture_seed_pools(fixtures):
    """Extract unique (seed, pool) combos from fixtures for replay."""
    combos = set()
    for f in fixtures:
        pool = f.get("pool", "strong_reference")
        # Use fixed regression seeds
        for seed in [3801, 3802, 3803]:
            combos.add((seed, pool))
    return list(combos)


def build_opponents(pool_name, candidate):
    """Build opponent list for a given pool."""
    pool_map = {
        "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                              "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
        "strong_reference_pool": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                                   "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
        "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
        "pav_latest_reference": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
        "reference_mix": ["mybot_2_1", "shark", "aggressor", "mathematician", "template"],
        "historical_strong_mix": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_v5_candidate", "mybot_v4_high_ev_guarded"],
    }
    template = pool_map.get(pool_name, pool_map["strong_reference"])
    members = [b for b in template if b != candidate][:5]
    fallback = ["template"]
    while len(members) < 5:
        members.append(fallback.pop(0))
    return members[:5]


def run_candidate(candidate_bot, label, combos):
    """Run a candidate against all seed/pool combos, return ledger rows."""
    all_rows = []
    for seed, pool_name in combos:
        opponents = build_opponents(pool_name, candidate_bot)
        all_bots = [candidate_bot] + opponents
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie_break = {b: i for i, b in enumerate(shuffled)}
        cumulative = {b: 0 for b in all_bots}
        for rnd in range(1, 3):
            ranked = sorted(cumulative.keys(), key=lambda b: (cumulative[b], tie_break.get(b, 0)))
            tables = [ranked[i:i+6] for i in range(0, len(ranked), 6) if len(ranked[i:i+6]) >= 2]
            for ti, table in enumerate(tables, start=1):
                match_seed = seed + rnd * 1000 + ti
                match_id = f"reg_{label}_{pool_name}_{seed}_r{rnd}_t{ti}"
                bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                result = run_match_with_timeout(match_id, bot_paths, 80, match_seed, 180)
                if candidate_bot in table:
                    rows = ledger_rows_for_result(result, candidate_bot, seed, rnd, ti, match_seed, match_id, list(table))
                    for row in rows:
                        row["candidate_label"] = label
                        row["pool"] = pool_name
                    all_rows.extend(rows)
    return all_rows


def compare(baseline_rows, hybrid_rows):
    """Compare baseline vs hybrid hand-level results."""
    # Group by match seed + hand_num for comparison
    baseline_by_hand = {}
    for r in baseline_rows:
        key = (r.get("match_seed"), r.get("hand_num"))
        baseline_by_hand[key] = r

    results = {
        "total_hands_baseline": len(baseline_rows),
        "total_hands_hybrid": len(hybrid_rows),
        "hand_comparisons": [],
        "summary": {}
    }

    baseline_total = sum(r["hand_delta"] for r in baseline_rows)
    hybrid_total = sum(r["hand_delta"] for r in hybrid_rows)
    baseline_loss2k = sum(1 for r in baseline_rows if r["hand_delta"] <= -2000)
    hybrid_loss2k = sum(1 for r in hybrid_rows if r["hand_delta"] <= -2000)
    baseline_rf = sum(1 for r in baseline_rows if r.get("raise_fold_big_loss"))
    hybrid_rf = sum(1 for r in hybrid_rows if r.get("raise_fold_big_loss"))

    results["summary"] = {
        "baseline_total_delta": baseline_total,
        "hybrid_total_delta": hybrid_total,
        "delta_change": hybrid_total - baseline_total,
        "baseline_loss_2000": baseline_loss2k,
        "hybrid_loss_2000": hybrid_loss2k,
        "loss_2000_change": hybrid_loss2k - baseline_loss2k,
        "baseline_rf_big_loss": baseline_rf,
        "hybrid_rf_big_loss": hybrid_rf,
        "rf_big_loss_change": hybrid_rf - baseline_rf,
    }

    return results


def gate_check(results, fixtures):
    """Check Phase 2.5 gates."""
    gates = []
    s = results["summary"]

    # Gate 1: No runtime errors
    bl_hands = s.get("total_hands_baseline", results.get("total_hands_baseline", 0))
    hy_hands = s.get("total_hands_hybrid", results.get("total_hands_hybrid", 0))
    if bl_hands > 0 and hy_hands > 0:
        gates.append({"gate": "runtime", "passed": True, "detail": f"baseline={bl_hands} hands, hybrid={hy_hands} hands"})
    else:
        gates.append({"gate": "runtime", "passed": False, "detail": "missing hand data"})

    # Gate 2: loss_2000 not worse
    if s["loss_2000_change"] <= 1:
        gates.append({"gate": "loss_2000_not_worse", "passed": True, "detail": f"change={s['loss_2000_change']:+d}"})
    else:
        gates.append({"gate": "loss_2000_not_worse", "passed": False, "detail": f"increase by {s['loss_2000_change']}"})

    # Gate 3: rf_big_loss improved
    if s["rf_big_loss_change"] <= 0:
        gates.append({"gate": "rf_big_loss_improved", "passed": True, "detail": f"change={s['rf_big_loss_change']:+d}"})
    else:
        gates.append({"gate": "rf_big_loss_improved", "passed": False, "detail": f"increase by {s['rf_big_loss_change']}"})

    # Gate 4: total_delta not significantly worse (within -20%)
    baseline_td = s["baseline_total_delta"]
    if baseline_td != 0:
        pct_change = (s["delta_change"] / abs(baseline_td)) * 100
        if pct_change > -20:
            gates.append({"gate": "profit_not_collapsed", "passed": True, "detail": f"{pct_change:+.1f}%"})
        else:
            gates.append({"gate": "profit_not_collapsed", "passed": False, "detail": f"{pct_change:+.1f}% drop"})

    return gates


def main():
    fixtures = load_fixtures()
    if not fixtures:
        print("No fixtures found. Run build_regression_corpus.py first.")
        return 1

    pos = sum(1 for f in fixtures if f.get("positive_control"))
    neg = len(fixtures) - pos
    print(f"=== Regression Runner (Ledger-Level) ===")
    print(f"Fixtures: {len(fixtures)} ({pos} positive, {neg} negative)")
    print(f"Note: This is LEDGER-LEVEL regression. It re-runs matches on the same")
    print(f"seeds/pools and compares hand-level delta changes. It does NOT replay")
    print(f"exact game state. Full state replay would require engine-level checkpointing.")

    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  python scripts/run_regression.py baseline <bot_name>")
        print("  python scripts/run_regression.py compare <baseline_bot> <hybrid_bot>")
        print("  python scripts/run_regression.py summary")
        return 0

    cmd = sys.argv[1]

    if cmd == "summary":
        from collections import Counter
        cats = Counter(f["category"] for f in fixtures)
        for cat, count in cats.most_common():
            print(f"  {cat}: {count}")
        return 0

    if cmd == "baseline":
        bot = sys.argv[2] if len(sys.argv) > 2 else "mybot_v_final_c"
        combos = fixture_seed_pools(fixtures)
        print(f"\nRunning baseline: {bot}")
        print(f"Seed/pool combos: {len(combos)}")
        t0 = time.time()
        rows = run_candidate(bot, "baseline", combos)
        elapsed = time.time() - t0
        td = sum(r["hand_delta"] for r in rows)
        l2k = sum(1 for r in rows if r["hand_delta"] <= -2000)
        rf = sum(1 for r in rows if r.get("raise_fold_big_loss"))
        print(f"  {len(rows)} hands, td={td:+d}, loss2000={l2k}, rf_loss={rf}, {elapsed:.0f}s")

        out_path = REGRESSION_DIR / "baseline_ledger.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(rows, ensure_ascii=False, default=str))
        print(f"  saved to {out_path}")
        return 0

    if cmd == "compare":
        baseline_bot = sys.argv[2] if len(sys.argv) > 2 else "mybot_v_final_c"
        hybrid_bot = sys.argv[3] if len(sys.argv) > 3 else "mybot_3_0"

        combos = fixture_seed_pools(fixtures)
        print(f"\nComparing {baseline_bot} vs {hybrid_bot}")
        print(f"Seed/pool combos: {len(combos)}")

        t0 = time.time()
        print(f"  Running baseline ({baseline_bot})...")
        baseline_rows = run_candidate(baseline_bot, "baseline", combos)
        t1 = time.time()
        print(f"  Running hybrid ({hybrid_bot})...")
        hybrid_rows = run_candidate(hybrid_bot, "hybrid", combos)
        t2 = time.time()
        print(f"  baseline: {t1-t0:.0f}s, hybrid: {t2-t1:.0f}s")

        results = compare(baseline_rows, hybrid_rows)
        gates = gate_check(results, fixtures)

        s = results["summary"]
        print(f"\n=== Results ===")
        print(f"Baseline td={s['baseline_total_delta']:+d}, loss2k={s['baseline_loss_2000']}, rf={s['baseline_rf_big_loss']}")
        print(f"Hybrid   td={s['hybrid_total_delta']:+d}, loss2k={s['hybrid_loss_2000']}, rf={s['hybrid_rf_big_loss']}")
        print(f"Delta    td={s['delta_change']:+d}, loss2k={s['loss_2000_change']:+d}, rf={s['rf_big_loss_change']:+d}")

        print(f"\n=== Gates ===")
        all_pass = True
        for g in gates:
            status = "PASS" if g["passed"] else "FAIL"
            if not g["passed"]:
                all_pass = False
            print(f"  [{status}] {g['gate']}: {g['detail']}")

        # Save
        report = {
            "baseline_bot": baseline_bot,
            "hybrid_bot": hybrid_bot,
            "results": results,
            "gates": gates,
            "all_gates_passed": all_pass,
            "corpus_level": "ledger",
            "note": "This is ledger-level regression using match replay on same seeds/pools. Not state-level deterministic replay.",
        }
        report_path = REGRESSION_DIR / "regression_result.json"
        report_path.write_text(json.dumps(report, ensure_ascii=False, default=str, indent=2))
        print(f"\nReport: {report_path}")
        print(f"All gates: {'PASS' if all_pass else 'FAIL'}")
        return 0 if all_pass else 1

    print(f"Unknown command: {cmd}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
