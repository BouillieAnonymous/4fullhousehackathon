"""Screening: mybot_4_2 vs 4.1 vs 4.0 head-to-head comparison."""
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
OUT_DIR = BOTS_DIR / "mybot_4_2" / "experiments" / "screening"
STARTING_STACK = 10000
MATCH_TIMEOUT = 180

CANDIDATES = ["mybot_4_2", "mybot_4_1", "mybot_4_0_framework"]
SEEDS = list(range(3906, 3911))  # 5 seeds
ROUNDS = 2
HANDS = 100
TABLE_SIZE = 6

POOLS = [
    ("official_reference", ["mybot_2_1", "shark", "aggressor", "mathematician", "template"]),
    ("strong_mix", ["mybot_v_final_c", "mybot_v5_candidate", "mybot_value_risk_v3", "mybot_2_1", "shark"]),
    ("pav_latest", ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_7", "external_pav_skantbot7_6", "shark"]),
    ("pav_version_stack", ["external_pav_skantbot7_9", "external_pav_skantbot7_8", "external_pav_skantbot7_6", "external_pav_skantbot7_5", "mybot_v_final_c"]),
]


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def validate_bot(name):
    bp = BOTS_DIR / name / "bot.py"
    if not bp.exists():
        return False, "bot.py not found"
    try:
        compile(bp.read_text(encoding="utf-8"), str(bp), "exec")
        return True, "compiled"
    except Exception as e:
        return False, f"compile error: {e}"


def build_pool(candidate, template, all_bots):
    members = []
    for name in template:
        if name == candidate:
            continue
        if name in all_bots:
            members.append(name)
    fallback = [b for b in all_bots if b != candidate and b not in members]
    while len(members) < 5 and fallback:
        members.append(fallback.pop(0))
    return members[:5]


def make_tables(standings, tie_break, ts):
    ordered = sorted(standings, key=lambda b: (standings.get(b, 0), tie_break.get(b, 0)), reverse=True)
    tables = []
    for i in range(0, len(ordered), ts):
        t = ordered[i:i + ts]
        if len(t) >= 2:
            tables.append(t)
    return tables


def ranking_from_cumulative(cum):
    order = sorted(cum.keys(), key=lambda b: cum[b], reverse=True)
    return {bot: i + 1 for i, bot in enumerate(order)}


def run_pool(candidate, pool_name, members, seeds, rounds, hands):
    all_bots = [candidate] + members
    deltas_list = []
    ranks_list = []
    errors_count = 0
    table_rows = []
    ledgers = []

    for seed in seeds:
        import random
        rng = random.Random(seed)
        shuffled = list(all_bots)
        rng.shuffle(shuffled)
        tie = {bot: idx for idx, bot in enumerate(shuffled)}
        cum = {bot: 0 for bot in all_bots}

        for rn in range(1, rounds + 1):
            tables = make_tables(cum, tie, TABLE_SIZE)
            for ti, table in enumerate(tables, start=1):
                ms = seed + rn * 1000 + ti
                mid = f"m42_{candidate}_{pool_name}_{seed}_r{rn}_t{ti}"

                bps = {}
                for bot in table:
                    bd = BOTS_DIR / bot
                    if (bd / "data" / "strategy_atlas.json").exists():
                        bps[bot] = str(bd)
                    else:
                        bps[bot] = str(bd / "bot.py")

                res = run_match_with_timeout(match_id=mid, bot_paths=bps, hands=hands, seed=ms, timeout_s=MATCH_TIMEOUT)
                dlt = {bot: int(d) for bot, d in (res.get("chip_delta") or {}).items()}
                fst = res.get("final_stacks") or {}
                errs = res.get("bot_errors") or {}

                for bot in table:
                    d = dlt.get(bot, 0)
                    cum[bot] = cum.get(bot, 0) + d
                    if bot == candidate:
                        deltas_list.append(d)
                    if errs.get(bot):
                        if bot == candidate:
                            errors_count += 1

                if candidate in table:
                    td = dlt.get(candidate, 0)
                    table_rows.append({
                        "seed": seed, "round": rn, "table_idx": ti,
                        "match_seed": ms, "match_id": mid, "table_bots": list(table),
                        "target_delta": td,
                        "target_final_stack": fst.get(candidate),
                        "target_busted": fst.get(candidate, STARTING_STACK) <= 0 or td <= -10000,
                        "run_error": res.get("run_error"),
                        "timeout": res.get("run_error") in ("match_timeout", "match_worker_no_result"),
                    })
                    ledgers.extend(ledger_rows_for_result(res, candidate, seed, rn, ti, ms, mid, list(table)))

        ranks = ranking_from_cumulative(cum)
        if candidate in ranks:
            ranks_list.append(ranks[candidate])

    nt = len(deltas_list)
    if nt == 0:
        return {"candidate": candidate, "pool": pool_name, "metrics": {"total_delta": 0, "error": "no_tables"}, "n_tables": 0}

    sd = sorted(deltas_list)
    td = sum(deltas_list)
    bust = sum(1 for r in table_rows if r.get("target_busted"))
    collapse = sum(1 for r in table_rows if r.get("target_delta", 0) <= -5000)
    hd = [r["hand_delta"] for r in ledgers]
    mh = min(hd) if hd else 0
    l1k = sum(1 for r in ledgers if r.get("loss_1000"))
    l2k = sum(1 for r in ledgers if r.get("loss_2000"))
    rf = sum(1 for r in ledgers if r.get("raise_fold_big_loss"))
    ai = sum(1 for r in ledgers if r.get("all_in_loss"))
    to = sum(1 for r in table_rows if r.get("timeout"))

    st = defaultdict(int)
    for r in table_rows:
        st[str(r["seed"])] += r.get("target_delta", 0)

    metrics = {
        "total_delta": td, "mean_delta": td / nt, "median_delta": sd[nt // 2],
        "positive_rate": sum(1 for d in deltas_list if d > 0) / nt,
        "bust_count": bust, "collapse_count": collapse,
        "worst_match": min(deltas_list),
        "worst_3_average": sum(sd[:3]) / len(sd[:3]) if sd[:3] else 0,
        "min_hand_delta": mh, "count_loss_1000": l1k, "count_loss_2000": l2k,
        "raise_fold_big_loss_count": rf, "all_in_loss_count": ai,
        "error_count": errors_count, "timeout_count": to,
        "hands_played": len(ledgers),
        "final_rank_mean": sum(ranks_list) / len(ranks_list) if ranks_list else 0,
        "seed_totals": dict(st),
    }
    return {"candidate": candidate, "pool": pool_name, "metrics": metrics, "n_tables": nt}


def main():
    print(f"=== MyBot 4.2 / 4.1 / 4.0 3-Way Screening ===")
    print(f"Candidates: {CANDIDATES}")
    print(f"Seeds: {SEEDS[0]}-{SEEDS[-1]}, Rounds: {ROUNDS}, Hands: {HANDS}")
    print()

    for c in CANDIDATES:
        ok, msg = validate_bot(c)
        if not ok:
            print(f"FATAL: {c}: {msg}")
            return 1
        print(f"  OK {c}")

    all_pool_bots = set()
    for _, tpl in POOLS:
        all_pool_bots.update(tpl)
    available = {}
    for bn in sorted(all_pool_bots):
        ok_b, msg_b = validate_bot(bn)
        available[bn] = ok_b
        if not ok_b:
            print(f"  SKIP {bn}: {msg_b}")

    all_results = []
    t0 = time.time()

    for candidate in CANDIDATES:
        print(f"\n{'='*60}")
        print(f"[{candidate}]")
        print(f"{'='*60}")
        for pn, pt in POOLS:
            pm = build_pool(candidate, pt, set(available.keys()))
            t1 = time.time()
            res = run_pool(candidate, pn, pm, SEEDS, ROUNDS, HANDS)
            elapsed = time.time() - t1
            m = res["metrics"]
            all_results.append(res)
            print(f"  {pn:25s} | {m['total_delta']:+8d} | l2k={m['count_loss_2000']:2d} | rf={m['raise_fold_big_loss_count']:2d} | ai={m['all_in_loss_count']:2d} | bust={m['bust_count']} | col={m['collapse_count']} | mh={m['min_hand_delta']:+d} | rk={m['final_rank_mean']:.1f} | {elapsed:.0f}s")

    total_elapsed = time.time() - t0
    print(f"\nTotal: {total_elapsed:.0f}s ({total_elapsed/60:.1f}m)")

    # Aggregate
    agg = defaultdict(lambda: {"metrics": defaultdict(int), "pools": {}})
    for r in all_results:
        c = r["candidate"]
        agg[c]["pools"][r["pool"]] = r["metrics"]
        for k, v in r["metrics"].items():
            if isinstance(v, (int, float)):
                agg[c]["metrics"][k] += v

    write_json(OUT_DIR / "results.json", {
        "candidates": CANDIDATES, "seeds": SEEDS, "rounds": ROUNDS, "hands": HANDS,
        "results": all_results,
        "aggregate": {c: dict(agg[c]["metrics"]) for c in CANDIDATES},
    })

    # 3-way per-pool table
    print(f"\n{'='*100}")
    print("PER-POOL: 4.2 vs 4.1 vs 4.0")
    print(f"{'='*100}")
    header = f"{'Pool':<25s} | {'4.2 td':>10s} | {'4.1 td':>10s} | {'4.0 td':>10s} | {'4.2 l2k':>8s} | {'4.1 l2k':>8s} | {'4.0 l2k':>8s} | {'4.2 bust':>8s} | {'4.1 bust':>8s}"
    print(header)
    print("-" * len(header))
    for pn, _ in POOLS:
        m42 = agg["mybot_4_2"]["pools"].get(pn, {})
        m41 = agg["mybot_4_1"]["pools"].get(pn, {})
        m40 = agg["mybot_4_0_framework"]["pools"].get(pn, {})
        print(f"  {pn:<23s} | {m42.get('total_delta',0):+10d} | {m41.get('total_delta',0):+10d} | {m40.get('total_delta',0):+10d} | {m42.get('count_loss_2000',0):8d} | {m41.get('count_loss_2000',0):8d} | {m40.get('count_loss_2000',0):8d} | {m42.get('bust_count',0):8d} | {m41.get('bust_count',0):8d}")

    # Aggregate 3-way
    print(f"\n{'='*80}")
    print("AGGREGATE: 4.2 vs 4.1 vs 4.0")
    print(f"{'='*80}")
    print(f"{'Metric':<30s} | {'4.2':>12s} | {'4.1':>12s} | {'4.0':>12s}")
    print("-" * 72)
    for key, label in [
        ("total_delta", "Total Delta"), ("count_loss_2000", "Loss >2000"),
        ("raise_fold_big_loss_count", "RF Big Loss"), ("all_in_loss_count", "All-in Loss"),
        ("bust_count", "Busts"), ("collapse_count", "Collapses"),
        ("error_count", "Errors"), ("timeout_count", "Timeouts"),
        ("hands_played", "Hands"),
    ]:
        v42 = agg["mybot_4_2"]["metrics"].get(key, 0)
        v41 = agg["mybot_4_1"]["metrics"].get(key, 0)
        v40 = agg["mybot_4_0_framework"]["metrics"].get(key, 0)
        print(f"  {label:<30s} | {v42:12d} | {v41:12d} | {v40:12d}")

    print(f"\nOutput: {OUT_DIR / 'results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
