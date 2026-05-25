"""Phase 5.3: Expand telemetry, generate atlas_v2, compare with v1."""
import json, sys, random, time, os
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BOTS_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
ATLAS_DIR = MYBOT30_DIR / "experiments" / "phase5_atlas"
OBSERVER = "mybot_3_0_observer_c"

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout

POOLS = {
    "strong_reference": ["mybot_value_risk_v3","mybot_v_final","mybot_stable_v4","mybot_risk_v2","mybot_2_1","external_pav_skantbot7_6","external_pav_skantbot7","external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6","external_pav_skantbot7","mybot_risk_v2","mybot_value_risk_v3","shark"],
    "pav_version_stack": ["external_pav_skantbot7_6","external_pav_skantbot7_5","external_pav_skantbot7_4","external_pav_skantbot7_3","mybot_v_final"],
}


def wbp_bucket(v):
    if v < 0.10: return 0
    if v < 0.20: return 1
    if v < 0.30: return 2
    if v < 0.50: return 3
    return 4


def build_atlas(rows, min_count):
    actions = [r for r in rows if r.get("action_type") in ("raise", "all_in")]
    atlas = defaultdict(lambda: {"count": 0, "total_delta": 0, "neg": 0, "pos": 0})
    for r in actions:
        street = r.get("street", "?")
        act = r.get("action_type", "?")
        wb = wbp_bucket(r.get("would_be_pct", 0))
        opp = "multi" if r.get("opponents", 2) >= 3 else ("hu" if r.get("opponents", 2) <= 1 else "3way")
        key = f"{street}|{act}|wbp_{wb}|{opp}"
        atlas[key]["count"] += 1
        atlas[key]["total_delta"] += r.get("hand_delta", 0)
        if r.get("hand_delta", 0) > 0: atlas[key]["pos"] += 1
        if r.get("hand_delta", 0) < 0: atlas[key]["neg"] += 1
    rules = []
    for key, s in sorted(atlas.items()):
        if s["count"] < min_count:
            continue
        street, act, wbp_str, opp = key.split("|")
        wb = int(wbp_str.split("_")[1])
        avg = s["total_delta"] / s["count"]
        neg_rate = s["neg"] / s["count"] if s["count"] else 0
        if avg < -800 and neg_rate > 0.40:
            decision = "block"
        elif avg < -300 and neg_rate > 0.30:
            decision = "downgrade_to_call"
        elif avg < 0 and street in ("turn", "river") and wb >= 2:
            decision = "downgrade_to_call"
        else:
            decision = "allow"
        rules.append({
            "key": key, "street": street, "action": act, "wbp_bucket": wb, "opp": opp,
            "count": s["count"], "avg_delta": round(avg, 1),
            "neg_rate": round(neg_rate, 2), "decision": decision,
        })
    return rules


def main():
    # Expand telemetry on seeds 3921-3925
    TRAIN_EXPAND = list(range(3921, 3926))
    print(f"Expanding telemetry: seeds {TRAIN_EXPAND[0]}-{TRAIN_EXPAND[-1]}")
    new_rows = []
    t0 = time.time()
    for pool_name in POOLS:
        opps = [b for b in POOLS[pool_name] if b != OBSERVER][:5] or ["template"]
        for seed in TRAIN_EXPAND:
            rng = random.Random(seed)
            shuf = list([OBSERVER] + opps)
            rng.shuffle(shuf)
            tb = {b: i for i, b in enumerate(shuf)}
            cum = {b: 0 for b in shuf}
            for rnd in range(1, 4):
                ranked = sorted(cum.keys(), key=lambda b: (cum[b], tb.get(b, 0)))
                tl = [ranked[i:i+6] for i in range(0, len(ranked), 6) if len(ranked[i:i+6]) >= 2]
                for ti, table in enumerate(tl, start=1):
                    ms = seed + rnd * 1000 + ti
                    mid = f"p53_{pool_name}_{seed}_r{rnd}_t{ti}"
                    log_path = ATLAS_DIR / "telemetry_logs" / f"tel53_{pool_name}_{seed}_r{rnd}_t{ti}.jsonl"
                    log_path.parent.mkdir(parents=True, exist_ok=True)
                    os.environ["PHASE410_TELEMETRY_LOG"] = str(log_path)
                    bp = {}
                    for b in table:
                        if b == OBSERVER:
                            bp[b] = str(BOTS_DIR / b)
                        else:
                            bp[b] = str(BOTS_DIR / b / "bot.py")
                    result = run_match_with_timeout(mid, bp, 100, ms, 180)
                    if OBSERVER in table and log_path.exists():
                        for line in log_path.read_text(encoding="utf-8").strip().split("\n"):
                            if line.strip():
                                entry = json.loads(line)
                                entry["pool"] = pool_name
                                entry["seed"] = seed
                                entry["round"] = rnd
                                new_rows.append(entry)
    os.environ.pop("PHASE410_TELEMETRY_LOG", None)
    print(f"New telemetry: {len(new_rows)} rows, {time.time()-t0:.0f}s")

    # Load existing
    with open(ATLAS_DIR / "combined_telemetry.json", encoding="utf-8") as f:
        old_rows = json.load(f)
    all_rows = old_rows + new_rows
    print(f"Combined: {len(all_rows)} total rows (was {len(old_rows)})")

    # Train split
    train_seeds = set(range(3906, 3926))
    train_rows = [r for r in all_rows if r.get("seed", 0) in train_seeds]
    print(f"Train rows: {len(train_rows)}")

    # Build atlases
    for name, min_c in [("v1", 15), ("v2_strict", 20), ("v2_wide", 10)]:
        rules = build_atlas(train_rows, min_c)
        non = [r for r in rules if r["decision"] != "allow"]
        print(f"\n{name} (min={min_c}): {len(non)} non-allow of {len(rules)} rules")
        for r in non:
            print(f"  [{r['decision']:20s}] {r['street']:8s} {r['action']:6s} wbp={r['wbp_bucket']} {r['opp']:5s} | n={r['count']:3d} avg={r['avg_delta']:+7.1f} neg={r['neg_rate']:.0%}")

    # Use v1 (min=15) as the stable version — same 2 rules with more data
    v1_rules = build_atlas(train_rows, 15)
    atlas_data = {
        "version": "atlas_v2", "train_seeds": "3906-3925",
        "min_count": 15, "num_train_rows": len(train_rows), "rules": v1_rules,
    }
    with open(ATLAS_DIR / "strategy_atlas.json", "w", encoding="utf-8") as f:
        json.dump(atlas_data, f, indent=2, ensure_ascii=False)
    with open(ATLAS_DIR / "combined_telemetry.json", "w", encoding="utf-8") as f:
        json.dump(all_rows, f, ensure_ascii=False)

    # Copy to bot
    import shutil
    DATA_DIR = BOTS_DIR / "mybot_3_0_atlas_c" / "data"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(ATLAS_DIR / "strategy_atlas.json", DATA_DIR / "strategy_atlas.json")

    non = [r for r in v1_rules if r["decision"] != "allow"]
    print(f"\nAtlas v2 saved: {len(non)} non-allow rules, {len(train_rows)} train rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
