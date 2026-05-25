"""Phase 4.10: Cross-street escalation telemetry — observe, don't change."""
import json, sys, random, time, os
from pathlib import Path
from collections import defaultdict, Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
OUT_DIR = MYBOT30_DIR / "experiments" / "phase4_10_cross_street_telemetry"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout

BASELINE = "mybot_v5_candidate"
SEEDS = [3906, 3907, 3908, 3909, 3910]
ROUNDS = 3
HANDS = 100
POOLS = {
    "strong_reference": ["mybot_value_risk_v3","mybot_v_final","mybot_stable_v4","mybot_risk_v2","mybot_2_1",
                          "external_pav_skantbot7_6","external_pav_skantbot7","external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6","external_pav_skantbot7","mybot_risk_v2","mybot_value_risk_v3","shark"],
    "pav_version_stack": ["external_pav_skantbot7_6","external_pav_skantbot7_5","external_pav_skantbot7_4","external_pav_skantbot7_3","mybot_v_final"],
}


def build_observer_bot():
    """Build telemetry observer that wraps baseline C, logs raise decisions."""
    baseline_path = BOTS_DIR / "mybot_v5_candidate" / "bot.py"
    code = baseline_path.read_text(encoding="utf-8")
    # Rename BOT_NAME
    for line in code.split("\n"):
        if line.strip().startswith("BOT_NAME"):
            code = code.replace(line, 'BOT_NAME = "OBSERVER_C"')
            break
    # Rename decide
    code = code.replace(
        "def decide(game_state: dict) -> dict:",
        "def _baseline_decide(game_state: dict) -> dict:",
    )

    observer = '''
# ===== Phase 4.10 Cross-Street Escalation Observer =====
# Does NOT change decisions. Only logs raise/all-in patterns.
import os as _os, json as _json

def decide(game_state: dict) -> dict:
    action = _baseline_decide(game_state)
    _log_raise_decision(game_state, action)
    return action

def _log_raise_decision(state, action):
    action_type = action.get("action", "fold")
    if action_type not in ("raise", "all_in"):
        return
    log_path = _os.environ.get("PHASE410_TELEMETRY_LOG", "")
    if not log_path:
        return
    street = state.get("street", "preflop")
    your_bet_street = state.get("your_bet_this_street", 0)
    your_bet_total = state.get("your_bet_total", 0)
    stack = state.get("your_stack", 10000)
    starting = stack + your_bet_total + your_bet_street
    already_invested = your_bet_total + your_bet_street
    amount = action.get("amount", 0) or 0
    inc = max(0, amount - your_bet_street) if action_type == "raise" else stack
    would_be_invested = already_invested + inc
    would_be_pct = would_be_invested / max(1, starting)
    invested_pct = already_invested / max(1, starting)
    row = {
        "hand_id": state.get("hand_id", ""),
        "hand_num": state.get("hand_num", -1),
        "street": street,
        "action_type": action_type,
        "amount": amount,
        "inc_amount": inc,
        "pot": state.get("pot", 0),
        "owed": state.get("amount_owed", 0),
        "stack": stack,
        "starting": starting,
        "invested_pct": round(invested_pct, 3),
        "would_be_pct": round(would_be_pct, 3),
        "n_raises_this_street": state.get("n_raises_this_street", 0),
        "opponents": state.get("opponents_at_table", 6) - 1,
    }
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(_json.dumps(row, ensure_ascii=False, default=str) + "\\n")
    except Exception:
        pass
'''

    observer_code = code + observer
    observer_dir = BOTS_DIR / "mybot_3_0_observer_c"
    observer_dir.mkdir(parents=True, exist_ok=True)
    (observer_dir / "bot.py").write_text(observer_code, encoding="utf-8")
    return "mybot_3_0_observer_c"


def main():
    print("=== Phase 4.10: Cross-Street Escalation Telemetry ===")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Build observer
    observer_bot = build_observer_bot()
    print(f"Observer bot: {observer_bot}")

    all_rows = []  # telemetry rows
    hand_results = []  # per-hand results

    t0 = time.time()
    for pool_name in POOLS:
        opps = [b for b in POOLS[pool_name] if b != observer_bot][:5] or ["template"]
        all_bots = [observer_bot] + opps
        for seed in SEEDS:
            rng = random.Random(seed)
            shuf = list(all_bots); rng.shuffle(shuf)
            tb = {b: i for i, b in enumerate(shuf)}
            cum = {b: 0 for b in all_bots}
            for rnd in range(1, ROUNDS + 1):
                ranked = sorted(cum.keys(), key=lambda b: (cum[b], tb.get(b, 0)))
                tl = [ranked[i:i+6] for i in range(0, len(ranked), 6) if len(ranked[i:i+6]) >= 2]
                for ti, table in enumerate(tl, start=1):
                    ms = seed + rnd * 1000 + ti
                    mid = f"p410_{pool_name}_{seed}_r{rnd}_t{ti}"

                    log_path = OUT_DIR / "telemetry_logs" / f"tel_{pool_name}_{seed}_r{rnd}_t{ti}.jsonl"
                    log_path.parent.mkdir(parents=True, exist_ok=True)
                    os.environ["PHASE410_TELEMETRY_LOG"] = str(log_path)

                    bp = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(mid, bp, HANDS, ms, 180)

                    if observer_bot in table:
                        # Read telemetry
                        if log_path.exists():
                            for line in log_path.read_text(encoding="utf-8").strip().split("\n"):
                                if line.strip():
                                    entry = json.loads(line)
                                    entry["pool"] = pool_name
                                    entry["seed"] = seed
                                    entry["round"] = rnd
                                    all_rows.append(entry)

                        # Per-hand results
                        deltas = {b: int(d) for b, d in (result.get("chip_delta") or {}).items()}
                        running = STARTING_STACK
                        for hand in (result.get("hands") or []):
                            fs = hand.get("final_stacks") or {}
                            end = int(fs.get(observer_bot, running))
                            hd = end - running
                            hand_results.append({"hand_delta": hd, "hand_id": hand.get("hand_id", ""), "pool": pool_name, "seed": seed})
                            running = end

    total_elapsed = time.time() - t0
    os.environ.pop("PHASE410_TELEMETRY_LOG", None)

    print(f"Telemetry rows: {len(all_rows)}, hands: {len(hand_results)}, {total_elapsed:.0f}s")

    if not all_rows:
        print("No telemetry collected")
        return 1

    # ── Analysis ──
    # Merge telemetry with hand results
    hand_delta_map = {}
    for h in hand_results:
        key = h["hand_id"]
        hand_delta_map[key] = h["hand_delta"]

    # Attach deltas to telemetry rows
    for row in all_rows:
        row["hand_delta"] = hand_delta_map.get(row.get("hand_id", ""), 0)

    # Split profitable vs losing raises
    profitable = [r for r in all_rows if r["hand_delta"] > 0 and r["action_type"] == "raise"]
    losing = [r for r in all_rows if r["hand_delta"] < 0 and r["action_type"] == "raise"]
    all_ins = [r for r in all_rows if r["action_type"] == "all_in"]

    print(f"Raise events: {len(profitable)} profitable, {len(losing)} losing")
    print(f"All-in events: {len(all_ins)} ({sum(1 for r in all_ins if r['hand_delta']<0)} losing)")

    # Distribution analysis
    def pct_buckets(rows, field, bin_size=0.05):
        buckets = Counter()
        for r in rows:
            v = r.get(field, 0)
            b = int(v / bin_size) * bin_size
            buckets[f"{b:.2f}-{b+bin_size:.2f}"] += 1
        return [(k, buckets[k]) for k in sorted(buckets.keys())]

    # would_be_pct distribution
    print("\n=== would_be_pct distribution: profitable vs losing raises ===")
    print("Bucket          Profitable  Losing")
    all_buckets = set()
    prof_buckets = dict(pct_buckets(profitable, "would_be_pct"))
    loss_buckets = dict(pct_buckets(losing, "would_be_pct"))
    for k in sorted(set(list(prof_buckets.keys()) + list(loss_buckets.keys()))):
        print(f"  {k:12s}  {prof_buckets.get(k,0):10d}  {loss_buckets.get(k,0):6d}")

    # invested_pct distribution
    print("\n=== invested_pct distribution (BEFORE action) ===")
    prof_buckets2 = dict(pct_buckets(profitable, "invested_pct"))
    loss_buckets2 = dict(pct_buckets(losing, "invested_pct"))
    for k in sorted(set(list(prof_buckets2.keys()) + list(loss_buckets2.keys()))):
        print(f"  {k:12s}  {prof_buckets2.get(k,0):10d}  {loss_buckets2.get(k,0):6d}")

    # would_be_pct stats
    if profitable:
        prof_wb = sorted([r["would_be_pct"] for r in profitable])
        print(f"\nProfitable would_be_pct: median={prof_wb[len(prof_wb)//2]:.2f}, p75={prof_wb[int(len(prof_wb)*0.75)]:.2f}, p90={prof_wb[int(len(prof_wb)*0.9)]:.2f}")
    if losing:
        loss_wb = sorted([r["would_be_pct"] for r in losing])
        print(f"Losing would_be_pct:     median={loss_wb[len(loss_wb)//2]:.2f}, p75={loss_wb[int(len(loss_wb)*0.75)]:.2f}, p90={loss_wb[int(len(loss_wb)*0.9)]:.2f}")

    # By street
    for street in ["preflop", "flop", "turn", "river"]:
        st_prof = [r for r in profitable if r["street"] == street]
        st_loss = [r for r in losing if r["street"] == street]
        if st_prof or st_loss:
            print(f"\n{street}: {len(st_prof)} profitable, {len(st_loss)} losing")
            if st_loss:
                med = sorted([r["would_be_pct"] for r in st_loss])[len(st_loss)//2] if st_loss else 0
                print(f"  Losing median would_be_pct: {med:.2f}")

    # All-in analysis
    ai_prof = [r for r in all_ins if r["hand_delta"] > 0]
    ai_loss = [r for r in all_ins if r["hand_delta"] < 0]
    print(f"\nAll-in: {len(ai_prof)} profitable, {len(ai_loss)} losing")
    if ai_loss:
        for r in sorted(ai_loss, key=lambda r: r["hand_delta"])[:5]:
            print(f"  Δ={r['hand_delta']:+d} {r['street']} would_be_pct={r['would_be_pct']:.2f} invested_pct={r['invested_pct']:.2f} pool={r.get('pool','')}")

    # Per-pool loss rate
    for pool in POOLS:
        pool_raises = [r for r in all_rows if r.get("pool") == pool and r["action_type"] == "raise"]
        pool_losses = [r for r in pool_raises if r["hand_delta"] < 0]
        if pool_raises:
            print(f"\n{pool}: {len(pool_losses)}/{len(pool_raises)} raises lose ({len(pool_losses)/max(1,len(pool_raises))*100:.0f}%)")

    # Save
    wj = lambda p, d: (p.parent.mkdir(parents=True, exist_ok=True), p.write_text(json.dumps(d, ensure_ascii=False, default=str, indent=2)))
    wj(OUT_DIR / "telemetry.json", all_rows)
    wj(OUT_DIR / "analysis.json", {
        "total_raises": len(profitable) + len(losing),
        "profitable_raises": len(profitable),
        "losing_raises": len(losing),
        "total_all_ins": len(all_ins),
        "profitable_all_ins": len(ai_prof),
        "losing_all_ins": len(ai_loss),
    })

    print(f"\nOutput: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
