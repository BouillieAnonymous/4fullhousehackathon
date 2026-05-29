"""MyBot 5.3.0 Comprehensive Benchmark
Usage: cd official-fullhouse-engine && .venv310/Scripts/python.exe bots/mybot_5_3_0/experiments/benchmark_530.py
"""

import subprocess, sys, os, json, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
VENV_PYTHON = os.path.join(ROOT, ".venv310", "Scripts", "python.exe")
MATCH_PY = os.path.join(ROOT, "sandbox", "match.py")
BOT_PATH = os.path.join(ROOT, "bots", "mybot_5_3_0")
BOTS_DIR = os.path.join(ROOT, "bots")

# ── Opponent pools ──────────────────────────────────────────
REFERENCE_BOTS = ["shark", "template", "aggressor", "mathematician"]

STRONG_MIX = [
    "external_pav_skantbot7_9",
    "external_pav_skantbot7_8",
    "gto_approx_v1",
    "logic_balanced", "logic_exploit", "logic_value",
    "logic_pot_odds", "logic_texture", "logic_range",
    "mybot_5_2_8",
    "mybot_5_2_7",
    "mybot_4_3",
    "mybot_anti_balanced_v2",
    "external_toby_master",
]

HANDS = 100
SEEDS = [42, 111, 222]

ENV = {**os.environ, "PYTHONPATH": BOT_PATH}

def find_opp_path(opponent):
    """Resolve opponent path: directory, single .py, or bot.py inside dir."""
    candidates = [
        os.path.join(BOTS_DIR, opponent),
        os.path.join(BOTS_DIR, opponent + ".py"),
        os.path.join(BOTS_DIR, opponent, "bot.py"),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def run_match(opponent, seed, hands=HANDS):
    opp_path = find_opp_path(opponent)
    if not opp_path:
        return None, [f"not_found: {opponent}"]

    cmd = [VENV_PYTHON, MATCH_PY, BOT_PATH, opp_path,
           "--hands", str(hands), "--seed", str(seed)]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=180,
                          env=ENV, cwd=ROOT)
        lines = r.stdout.strip().split("\n")
        our_delta = None
        for line in lines:
            if "mybot_5_3_0" in line.lower():
                parts = line.split()
                if len(parts) >= 3:
                    try:
                        our_delta = int(parts[-1])
                    except ValueError:
                        pass
        errors = []
        if "load_failed" in r.stdout or "load_failed" in r.stderr:
            errors.append("load_failed")
        return our_delta, errors
    except subprocess.TimeoutExpired:
        return None, ["timeout"]
    except Exception as e:
        return None, [str(e)]


def main():
    t0 = time.time()

    for pool_name, opponents in [
        ("reference", REFERENCE_BOTS),
        ("strong_mix", STRONG_MIX),
    ]:
        print(f"\n{'='*60}")
        print(f"Pool: {pool_name}  ({len(opponents)} bots x {len(SEEDS)} seeds x {HANDS}h)")
        print(f"{'='*60}")

        pool_total = 0
        pool_matches = 0
        pool_wins = 0

        for opp in opponents:
            opp_total = 0
            opp_matches = 0
            opp_wins = 0
            for seed in SEEDS:
                delta, errors = run_match(opp, seed, HANDS)
                status = "+" if delta and delta > 0 else "-" if delta is not None else "?"
                if delta is not None:
                    opp_total += delta
                    opp_matches += 1
                    if delta > 0:
                        opp_wins += 1
                if errors:
                    status += f"[{','.join(errors)}]"
                d = f"{delta:+,}" if delta is not None else "FAIL"
                print(f"  {status} {opp:<35} s={seed:<5} {d:>8}")
            if opp_matches > 0:
                avg = opp_total / opp_matches
                wr = opp_wins / opp_matches * 100
                print(f"    {'─'*45} avg={avg:+.0f}  w%={wr:.0f}%")
            pool_total += opp_total
            pool_matches += opp_matches
            pool_wins += opp_wins

        avg = pool_total / pool_matches if pool_matches else 0
        wr = pool_wins / pool_matches * 100 if pool_matches else 0
        print(f"\n  {pool_name}: total={pool_total:+,}  avg={avg:+,.0f}/match  w%={wr:.0f}%")

    print(f"\n{'='*60}")
    total = sum(r[0] for r in [(0, 0)] if False)  # placeholder
    elapsed = time.time() - t0
    print(f"  Total elapsed: {elapsed:.0f}s")


if __name__ == "__main__":
    main()
