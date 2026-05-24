"""Phase 2: Build real-loss regression corpus from baseline match logs."""
import json, sys, random, time
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ENGINE_DIR = ROOT / "docs" / "official-fullhouse-engine"
BOTS_DIR = ENGINE_DIR / "bots"
MYBOT30_DIR = BOTS_DIR / "mybot_3_0"
REGRESSION_DIR = MYBOT30_DIR / "regression"
FIXTURES_DIR = REGRESSION_DIR / "fixtures"
STARTING_STACK = 10000

from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result, action_name, is_raise_fold_big_loss

CORES = {
    "core_a": "mybot_v_final_c",
    "core_b": "mybot_final_drawdiscipline_v1",
    "core_c": "mybot_v5_candidate",
}

PAV_POOLS = {
    "strong_reference": ["mybot_value_risk_v3", "mybot_v_final", "mybot_stable_v4", "mybot_risk_v2", "mybot_2_1",
                          "external_pav_skantbot7_6", "external_pav_skantbot7", "external_pav_skantbot7_5"],
    "pav_latest": ["external_pav_skantbot7_6", "external_pav_skantbot7", "mybot_risk_v2", "mybot_value_risk_v3", "shark"],
}

SEEDS = [3801, 3802, 3803]
ROUNDS = 1
HANDS = 80


def build_pool_members(candidate, pool_template):
    members = [b for b in pool_template if b != candidate][:5]
    while len(members) < 5:
        members.append("template")
    return members[:5]


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str, indent=2), encoding="utf-8")


def run_core_matches(core_name, bot_name):
    """Run matches for one core bot and return all hand ledger rows."""
    all_rows = []
    for pool_name, pool_template in PAV_POOLS.items():
        opponents = build_pool_members(bot_name, pool_template)
        all_bots = [bot_name] + opponents
        for seed in SEEDS:
            rng = random.Random(seed)
            shuffled = list(all_bots)
            rng.shuffle(shuffled)
            tie_break = {bot: i for i, bot in enumerate(shuffled)}
            cumulative = {bot: 0 for bot in all_bots}
            for rnd in range(1, ROUNDS + 1):
                ranked = sorted(cumulative.keys(), key=lambda b: (cumulative[b], tie_break.get(b, 0)))
                tables = [ranked[i:i + 6] for i in range(0, len(ranked), 6) if len(ranked[i:i + 6]) >= 2]
                for ti, table in enumerate(tables, start=1):
                    match_seed = seed + rnd * 1000 + ti
                    match_id = f"reg_{core_name}_{pool_name}_{seed}_r{rnd}_t{ti}"
                    bot_paths = {b: str(BOTS_DIR / b / "bot.py") for b in table}
                    result = run_match_with_timeout(match_id, bot_paths, HANDS, match_seed, 180)
                    table_bots = list(table)
                    if bot_name in table:
                        rows = ledger_rows_for_result(result, bot_name, seed, rnd, ti, match_seed, match_id, table_bots)
                        for row in rows:
                            row["core"] = core_name
                            row["bot_name"] = bot_name
                            row["pool"] = pool_name
                        all_rows.extend(rows)
    return all_rows


def extract_fixtures(rows, core_name, source):
    """Extract loss hands and positive controls from ledger rows."""
    fixtures = []
    # Big loss hands (delta <= -2000)
    big_losses = [r for r in rows if r["hand_delta"] <= -2000]
    big_losses.sort(key=lambda r: r["hand_delta"])
    for r in big_losses[:10]:
        fixtures.append({
            "fixture_id": f"{core_name}_{source}_bigloss_{r['match_seed']}_{r['hand_num']}",
            "category": "big_loss",
            "subcategory": "loss_2000" if r["hand_delta"] <= -2000 else "loss_1000",
            "source": source,
            "core": core_name,
            "match_id": r.get("match_id", ""),
            "hand_num": r.get("hand_num"),
            "hand_delta": r["hand_delta"],
            "pot": r.get("pot", 0),
            "showdown": r.get("showdown", False),
            "street": r.get("street", ""),
            "pool": r.get("pool", ""),
            "loss_1000": r.get("loss_1000", False),
            "loss_2000": r.get("loss_2000", False),
            "raise_fold_big_loss": r.get("raise_fold_big_loss", False),
            "all_in_loss": r.get("all_in_loss", False),
            "expected_veto_class": "raise_fold_disaster" if r.get("raise_fold_big_loss") else "catastrophic_loss",
            "positive_control": False,
            "baseline_action": "raise" if any(action_name(a) == "raise" for a in r.get("mybot_actions", [])) else "call",
        })

    # Raise-fold big loss hands
    rf_losses = [r for r in rows if r.get("raise_fold_big_loss")]
    rf_losses.sort(key=lambda r: r["hand_delta"])
    for r in rf_losses[:10]:
        fixtures.append({
            "fixture_id": f"{core_name}_{source}_rffold_{r['match_seed']}_{r['hand_num']}",
            "category": "raise_fold_big_loss",
            "subcategory": "preflop_reraise" if r.get("preflop_reraise_fold_loss") else "postflop_raise",
            "source": source,
            "core": core_name,
            "match_id": r.get("match_id", ""),
            "hand_num": r.get("hand_num"),
            "hand_delta": r["hand_delta"],
            "pot": r.get("pot", 0),
            "showdown": r.get("showdown", False),
            "street": r.get("street", ""),
            "pool": r.get("pool", ""),
            "raise_fold_big_loss": True,
            "expected_veto_class": "raise_fold_disaster",
            "positive_control": False,
            "baseline_action": "raise",
        })

    # Positive controls: strong private value hands where bot won >= 1000
    positive = [r for r in rows if r["hand_delta"] >= 1000 and not r.get("showdown", False)]
    positive.sort(key=lambda r: -r["hand_delta"])
    for r in positive[:5]:
        fixtures.append({
            "fixture_id": f"{core_name}_{source}_positive_{r['match_seed']}_{r['hand_num']}",
            "category": "strong_private_value_allow",
            "subcategory": "non_showdown_win",
            "source": source,
            "core": core_name,
            "match_id": r.get("match_id", ""),
            "hand_num": r.get("hand_num"),
            "hand_delta": r["hand_delta"],
            "pot": r.get("pot", 0),
            "showdown": r.get("showdown", False),
            "street": r.get("street", ""),
            "pool": r.get("pool", ""),
            "expected_veto_class": None,
            "expected_action_constraint": "must_allow",
            "positive_control": True,
            "baseline_action": "raise" if any(action_name(a) == "raise" for a in r.get("mybot_actions", [])) else "bet",
        })

    # Showdown wins (strong made hands)
    sd_wins = [r for r in rows if r["hand_delta"] >= 800 and r.get("showdown", False)]
    sd_wins.sort(key=lambda r: -r["hand_delta"])
    for r in sd_wins[:5]:
        fixtures.append({
            "fixture_id": f"{core_name}_{source}_sdwin_{r['match_seed']}_{r['hand_num']}",
            "category": "strong_private_value_allow",
            "subcategory": "showdown_win",
            "source": source,
            "core": core_name,
            "match_id": r.get("match_id", ""),
            "hand_num": r.get("hand_num"),
            "hand_delta": r["hand_delta"],
            "pot": r.get("pot", 0),
            "showdown": True,
            "street": r.get("street", ""),
            "pool": r.get("pool", ""),
            "expected_veto_class": None,
            "expected_action_constraint": "must_allow",
            "positive_control": True,
            "baseline_action": "call" if any(action_name(a) == "call" for a in r.get("mybot_actions", [])) else "raise",
        })

    return fixtures


def load_forensics_fixtures():
    """Load existing big loss hands from MyBot 2.2 forensics."""
    forensics_dir = BOTS_DIR / "mybot_2_2" / "tuning" / "autotune_campaign_2201" / "forensics"
    fixtures = []
    for fname in ["big_loss_hands.json", "raise_fold_loss_hands.json"]:
        path = forensics_dir / fname
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for r in data[:8]:
            cat = "big_loss" if "big_loss" in fname else "raise_fold_big_loss"
            fixtures.append({
                "fixture_id": f"2_2_holdout_{cat}_{r.get('match_seed','')}_{r.get('hand_num','')}",
                "category": cat,
                "subcategory": r.get("subcategory", ""),
                "source": "mybot_2_2_holdout",
                "core": "mybot_2_2",
                "match_id": r.get("match_id", ""),
                "hand_num": r.get("hand_num"),
                "hand_delta": r.get("hand_delta", 0),
                "pot": r.get("pot", 0),
                "showdown": r.get("showdown", False),
                "street": r.get("street", ""),
                "pool": r.get("pool_name", ""),
                "raise_fold_big_loss": r.get("raise_fold_big_loss", False),
                "expected_veto_class": "raise_fold_disaster" if r.get("raise_fold_big_loss") else "catastrophic_loss",
                "positive_control": False,
                "baseline_action": "raise",
            })
    return fixtures


def main():
    print("=== Phase 2: Build Regression Corpus ===")
    all_fixtures = []
    all_ledger = []

    # Load MyBot 2.2 forensics fixtures
    f22_fixtures = load_forensics_fixtures()
    all_fixtures.extend(f22_fixtures)
    print(f"MyBot 2.2 holdout fixtures: {len(f22_fixtures)}")

    # Run each core against pav pools
    for core_name, bot_name in CORES.items():
        print(f"\nRunning {core_name} ({bot_name})...")
        t0 = time.time()
        rows = run_core_matches(core_name, bot_name)
        elapsed = time.time() - t0
        total_d = sum(r["hand_delta"] for r in rows)
        loss2k = sum(1 for r in rows if r["hand_delta"] <= -2000)
        print(f"  {len(rows)} hands, td={total_d:+d}, loss2000={loss2k}, {elapsed:.0f}s")

        all_ledger.extend(rows)
        fixtures = extract_fixtures(rows, core_name, "core_replay")
        all_fixtures.extend(fixtures)
        print(f"  fixtures extracted: {len(fixtures)}")

    # Deduplicate and organize
    seen = set()
    unique = []
    for f in all_fixtures:
        key = f["fixture_id"]
        if key not in seen:
            seen.add(key)
            unique.append(f)
    all_fixtures = unique

    # Write outputs
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

    # Split by category
    categories = defaultdict(list)
    for f in all_fixtures:
        categories[f["category"]].append(f)

    for cat, items in categories.items():
        write_json(FIXTURES_DIR / f"{cat}.json", items)
        print(f"  {cat}: {len(items)} fixtures")

    write_json(FIXTURES_DIR / "all_fixtures.json", all_fixtures)
    write_json(REGRESSION_DIR / "source_ledger.json", all_ledger)

    # Build manifest
    manifest = {
        "total_fixtures": len(all_fixtures),
        "by_category": {cat: len(items) for cat, items in categories.items()},
        "positive_controls": sum(1 for f in all_fixtures if f.get("positive_control")),
        "negative_fixtures": sum(1 for f in all_fixtures if not f.get("positive_control")),
        "sources": {
            "mybot_2_2_holdout": sum(1 for f in all_fixtures if f["source"] == "mybot_2_2_holdout"),
            "core_a_replay": sum(1 for f in all_fixtures if f["source"] == "core_replay" and f["core"] == "core_a"),
            "core_b_replay": sum(1 for f in all_fixtures if f["source"] == "core_replay" and f["core"] == "core_b"),
            "core_c_replay": sum(1 for f in all_fixtures if f["source"] == "core_replay" and f["core"] == "core_c"),
        },
        "covered_categories": list(categories.keys()),
        "missing_categories": [c for c in ["raise_fold_big_loss", "large_non_showdown_loss", "river_large_bet_call_loss", "all_in_call_loss", "shared_board_overplay", "strong_private_value_allow", "baseline_value_raise_allow"] if c not in categories],
    }
    write_json(REGRESSION_DIR / "corpus_manifest.json", manifest)

    # Report
    print(f"\n=== Corpus Summary ===")
    print(f"Total fixtures: {len(all_fixtures)}")
    print(f"Positive controls: {manifest['positive_controls']}")
    print(f"Categories: {list(categories.keys())}")
    if manifest["missing_categories"]:
        print(f"Missing: {manifest['missing_categories']}")
    print(f"\nOutput: {REGRESSION_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
