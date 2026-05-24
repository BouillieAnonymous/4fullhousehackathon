"""Stage A failure forensics: extract hand-level data from saved full match logs."""
import json, csv, sys
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parent.parent
TUNING_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots" / "mybot_2_2" / "tuning"
CAMPAIGN_DIR = TUNING_DIR / "autotune_campaign_2201"
LOGS_DIR = CAMPAIGN_DIR / "holdout_full_logs"
OUT_DIR = CAMPAIGN_DIR / "forensics"
STARTING_STACK = 10000

# Candidate identities (must match validation_only run order)
CANDIDATES = {
    "f_0001": {"source_trial_id": "c0_0024", "cluster_label": "safety_baseline_like"},
    "f_0002": {"source_trial_id": "c1_0001", "cluster_label": "independent_region"},
}


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, default=str), encoding="utf-8")


def write_csv(path, rows):
    if not rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def action_name(action):
    action_type = (action.get("action") or "").lower()
    if action_type in {"fold", "call", "check", "raise", "all_in", "post", "bet"}:
        return action_type
    return action_type or "unknown"


def count_raises(actions, street):
    return sum(1 for a in actions if action_name(a) == "raise" and a.get("street") == street)


def is_raise_fold_big_loss(delta, actions, showdown):
    if delta > -700 or showdown:
        return False
    seen_raise = False
    for action in actions:
        name = action_name(action)
        if name == "raise":
            seen_raise = True
        if name == "fold" and seen_raise:
            return True
    return False


def find_target_bot(match_json):
    """Find the temp trial bot name in the match."""
    for bot in (match_json.get("chip_delta") or {}).keys():
        if "_tmp_mybot_2_2_trial_" in bot:
            return bot
    for bot in (match_json.get("final_stacks") or {}).keys():
        if "_tmp_mybot_2_2_trial_" in bot:
            return bot
    return None


def ledger_rows_for_match(match_json, outer_seed, round_number, table_index, match_seed, match_id, table_bots, pool_name):
    target_bot = find_target_bot(match_json)
    if not target_bot:
        return []
    rows = []
    start_stack = STARTING_STACK
    for hand in match_json.get("hands", []) or []:
        final_stacks = hand.get("final_stacks") if isinstance(hand.get("final_stacks"), dict) else {}
        end_stack = int(final_stacks.get(target_bot, start_stack))
        actions = []
        for evt in hand.get("events", []) or []:
            if evt.get("type") == "action" and evt.get("bot_id") == target_bot:
                actions.append({
                    "street": evt.get("street"),
                    "action": evt.get("action"),
                    "amount": evt.get("amount"),
                    "stack_before": evt.get("stack_before"),
                    "stack_after": evt.get("stack_after"),
                })
        names = [action_name(a) for a in actions]
        delta = end_stack - start_stack
        row = {
            "pool_name": pool_name,
            "outer_swiss_seed": outer_seed,
            "round": round_number,
            "table_index": table_index,
            "match_seed": match_seed,
            "match_id": match_id,
            "hand_num": hand.get("hand_num"),
            "hand_id": hand.get("hand_id"),
            "table_bots": table_bots,
            "start_stack": start_stack,
            "end_stack": end_stack,
            "hand_delta": delta,
            "pot": int(hand.get("pot") or 0),
            "showdown": bool(hand.get("showdown")),
            "street": hand.get("street"),
            "mybot_actions": actions,
            "mybot_all_in": any(n == "all_in" for n in names) or any(a.get("stack_after") == 0 for a in actions),
            "mybot_folded": any(n == "fold" for n in names),
            "loss_1000": delta <= -1000,
            "loss_2000": delta <= -2000,
            "win_1000": delta >= 1000,
            "win_2000": delta >= 2000,
            "all_in_loss": (any(n == "all_in" for n in names) or any(a.get("stack_after") == 0 for a in actions)) and delta < 0,
            "bust_hand": end_stack <= 0,
            "raise_fold_big_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))),
            "preflop_reraise_fold_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))) and count_raises(actions, "preflop") >= 1,
            "postflop_raise_fold_loss": is_raise_fold_big_loss(delta, actions, bool(hand.get("showdown"))) and any(action_name(a) == "raise" and a.get("street") != "preflop" for a in actions),
        }
        start_stack = end_stack
        rows.append(row)
    return rows


def action_summary(actions):
    if not actions:
        return "no_action"
    names = [action_name(a) for a in actions]
    streets = [a.get("street", "") for a in actions]
    summary_parts = []
    for s, n in zip(streets, names):
        summary_parts.append(f"{s}:{n}")
    return " | ".join(summary_parts)


def main():
    if not LOGS_DIR.exists():
        print(f"ERROR: logs dir {LOGS_DIR} not found", file=sys.stderr)
        return 1

    all_hands = []
    candidate_hands = defaultdict(list)

    for cand_dir in sorted(LOGS_DIR.iterdir()):
        if not cand_dir.is_dir():
            continue
        cand_key = cand_dir.name
        cand_info = CANDIDATES.get(cand_key, {})
        for pool_dir in sorted(cand_dir.iterdir()):
            if not pool_dir.is_dir():
                continue
            pool_name = pool_dir.name
            raw_dir = pool_dir / "raw"
            if not raw_dir.is_dir():
                continue
            for match_file in sorted(raw_dir.glob("full_match_seed_*.json")):
                try:
                    match = json.loads(match_file.read_text(encoding="utf-8"))
                except Exception:
                    continue
                parts = match_file.stem.split("_")
                outer_seed = None
                round_number = None
                table_index = None
                match_seed = None
                for i, p in enumerate(parts):
                    if p == "seed" and i + 1 < len(parts):
                        outer_seed = int(parts[i + 1])
                    elif p == "round" and i + 1 < len(parts):
                        round_number = int(parts[i + 1])
                    elif p == "table" and i + 1 < len(parts):
                        table_index = int(parts[i + 1])
                    elif p == "seed" and i + 3 < len(parts) and parts[i + 1].isdigit() and parts[i - 1] == "match":
                        match_seed = int(parts[i + 1])
                table_bots = list((match.get("chip_delta") or {}).keys())
                rows = ledger_rows_for_match(
                    match,
                    outer_seed, round_number, table_index, match_seed,
                    match.get("match_id", ""),
                    table_bots, pool_name,
                )
                for row in rows:
                    row["candidate"] = cand_key
                    row["source_trial_id"] = cand_info.get("source_trial_id", cand_key)
                    row["cluster_label"] = cand_info.get("cluster_label", "")
                    row["action_summary"] = action_summary(row.get("mybot_actions", []))
                all_hands.extend(rows)
                candidate_hands[cand_key].extend(rows)

    print(f"Total hands extracted: {len(all_hands)}")
    for ck, rows in candidate_hands.items():
        print(f"  {ck} ({CANDIDATES.get(ck, {}).get('source_trial_id', ck)}): {len(rows)} hands")

    # Save full hand ledger
    write_json(OUT_DIR / "hand_ledger.json", all_hands)
    slim_rows = [{k: v for k, v in row.items() if k != "mybot_actions"} for row in all_hands]
    write_csv(OUT_DIR / "hand_ledger.csv", slim_rows)

    # Big loss hands (delta <= -2000)
    big_loss = [row for row in all_hands if row["hand_delta"] <= -2000]
    big_loss.sort(key=lambda r: r["hand_delta"])
    write_json(OUT_DIR / "big_loss_hands.json", big_loss)
    write_csv(OUT_DIR / "big_loss_hands.csv", [{k: v for k, v in row.items() if k != "mybot_actions"} for row in big_loss])

    # Raise-fold loss hands
    rf_loss = [row for row in all_hands if row["raise_fold_big_loss"]]
    rf_loss.sort(key=lambda r: r["hand_delta"])
    write_json(OUT_DIR / "raise_fold_loss_hands.json", rf_loss)
    write_csv(OUT_DIR / "raise_fold_loss_hands.csv", [{k: v for k, v in row.items() if k != "mybot_actions"} for row in rf_loss])

    # --- Forensics report ---
    lines = [
        "# Stage A Failure Forensics Report",
        "",
        "## 1. Data Summary",
        "",
        f"- Total hands analyzed: {len(all_hands)}",
        f"- Candidates: {len(candidate_hands)}",
    ]
    for ck, rows in candidate_hands.items():
        info = CANDIDATES.get(ck, {})
        lines.append(f"  - {ck} ({info.get('source_trial_id', ck)}, {info.get('cluster_label', '')}): {len(rows)} hands")

    lines.extend([
        "",
        "## 2. Loss Distribution",
        "",
        "| candidate | source | total_hands | loss_1000 | loss_2000 | raise_fold_big_loss | all_in_loss | total_delta | mean_delta | min_hand_delta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        info = CANDIDATES.get(ck, {})
        total_d = sum(r["hand_delta"] for r in rows)
        mean_d = total_d / len(rows) if rows else 0
        min_d = min((r["hand_delta"] for r in rows), default=0)
        lines.append(
            f"| {ck} | {info.get('source_trial_id', ck)} | {len(rows)} | {sum(1 for r in rows if r['loss_1000'])} | {sum(1 for r in rows if r['loss_2000'])} | {sum(1 for r in rows if r['raise_fold_big_loss'])} | {sum(1 for r in rows if r['all_in_loss'])} | {total_d} | {mean_d:.1f} | {min_d} |"
        )

    lines.extend([
        "",
        "## 3. Loss Distribution by Pool and Candidate",
        "",
        "| candidate | pool | total_hands | loss_1000 | loss_2000 | raise_fold_big_loss | total_delta | min_hand_delta |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        for pool in sorted(set(r["pool_name"] for r in rows)):
            prows = [r for r in rows if r["pool_name"] == pool]
            lines.append(
                f"| {ck} | {pool} | {len(prows)} | {sum(1 for r in prows if r['loss_1000'])} | {sum(1 for r in prows if r['loss_2000'])} | {sum(1 for r in prows if r['raise_fold_big_loss'])} | {sum(r['hand_delta'] for r in prows)} | {min((r['hand_delta'] for r in prows), default=0)} |"
            )

    lines.extend([
        "",
        "## 4. Loss by Street (when mybot folded)",
        "",
        "| candidate | street | count | total_delta | avg_delta |",
        "|---|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        folded = [r for r in rows if r["mybot_folded"] and r["hand_delta"] < 0]
        by_street = defaultdict(lambda: {"count": 0, "total_delta": 0})
        for r in folded:
            st = r.get("street", "unknown")
            by_street[st]["count"] += 1
            by_street[st]["total_delta"] += r["hand_delta"]
        for st in ["preflop", "flop", "turn", "river"]:
            if st in by_street:
                d = by_street[st]
                lines.append(f"| {ck} | {st} | {d['count']} | {d['total_delta']} | {d['total_delta']/d['count']:.1f} |")

    lines.extend([
        "",
        "## 5. Top 20 Biggest Single-Hand Losses",
        "",
        "| rank | candidate | pool | seed | round | hand_delta | pot | showdown | street | action_summary |",
        "|---|---:|---|---:|---:|---:|---:|---:|---|",
    ])
    top20 = sorted(all_hands, key=lambda r: r["hand_delta"])[:20]
    for i, row in enumerate(top20, 1):
        lines.append(
            f"| {i} | {row['source_trial_id']} | {row['pool_name']} | {row['outer_swiss_seed']} | {row['round']} | {row['hand_delta']} | {row['pot']} | {row['showdown']} | {row.get('street','')} | {row['action_summary'][:100]} |"
        )

    lines.extend([
        "",
        "## 6. Raise-Fold Big Loss Analysis",
        "",
        f"Total raise-fold big loss hands: {len(rf_loss)}",
        "",
        "| candidate | pool | count | total_delta | avg_delta | worst |",
        "|---|---:|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        rf = [r for r in rows if r["raise_fold_big_loss"]]
        for pool in sorted(set(r["pool_name"] for r in rf)):
            rfp = [r for r in rf if r["pool_name"] == pool]
            if rfp:
                lines.append(
                    f"| {ck} | {pool} | {len(rfp)} | {sum(r['hand_delta'] for r in rfp)} | {sum(r['hand_delta'] for r in rfp)/len(rfp):.1f} | {min(r['hand_delta'] for r in rfp)} |"
                )

    lines.extend([
        "",
        "## 7. Raise-Fold Loss by Street",
        "",
        "| candidate | preflop_reraise_fold | postflop_raise_fold |",
        "|---|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        rf = [r for r in rows if r["raise_fold_big_loss"]]
        pre = sum(1 for r in rf if r["preflop_reraise_fold_loss"])
        post = sum(1 for r in rf if r["postflop_raise_fold_loss"])
        lines.append(f"| {ck} | {pre} | {post} |")

    lines.extend([
        "",
        "## 8. Win/Loss by Hand Strength Category",
        "",
        "| candidate | category | hands | total_delta | mean_delta |",
        "|---|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        # Categorize: showdown vs non-showdown, loss vs win
        cats = {
            "showdown_loss": [r for r in rows if r["showdown"] and r["hand_delta"] < 0],
            "showdown_win": [r for r in rows if r["showdown"] and r["hand_delta"] > 0],
            "non_showdown_loss": [r for r in rows if not r["showdown"] and r["hand_delta"] < 0],
            "non_showdown_win": [r for r in rows if not r["showdown"] and r["hand_delta"] > 0],
            "all_in_loss": [r for r in rows if r["all_in_loss"]],
            "raise_fold_loss": [r for r in rows if r["raise_fold_big_loss"]],
        }
        for cat, crows in cats.items():
            if crows:
                lines.append(f"| {ck} | {cat} | {len(crows)} | {sum(r['hand_delta'] for r in crows)} | {sum(r['hand_delta'] for r in crows)/len(crows):.1f} |")

    lines.extend([
        "",
        "## 9. Seed-Level Summary for Big Losses",
        "",
        "| candidate | seed | pool | loss_1000 | loss_2000 | raise_fold_big_loss | total_delta |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for ck, rows in candidate_hands.items():
        by_seed_pool = defaultdict(lambda: {"loss_1000": 0, "loss_2000": 0, "raise_fold_big_loss": 0, "total_delta": 0})
        for r in rows:
            key = (r["outer_swiss_seed"], r["pool_name"])
            by_seed_pool[key]["loss_1000"] += 1 if r["loss_1000"] else 0
            by_seed_pool[key]["loss_2000"] += 1 if r["loss_2000"] else 0
            by_seed_pool[key]["raise_fold_big_loss"] += 1 if r["raise_fold_big_loss"] else 0
            by_seed_pool[key]["total_delta"] += r["hand_delta"]
        for (seed, pool), d in sorted(by_seed_pool.items()):
            lines.append(f"| {ck} | {seed} | {pool} | {d['loss_1000']} | {d['loss_2000']} | {d['raise_fold_big_loss']} | {d['total_delta']} |")

    lines.extend([
        "",
        "## 10. Primary Failure Modes (Qualitative)",
        "",
        "Based on hand-level data, the dominant loss categories are:",
        "",
    ])
    for ck, rows in candidate_hands.items():
        info = CANDIDATES.get(ck, {})
        total_loss = sum(r["hand_delta"] for r in rows if r["hand_delta"] < 0)
        rf_total = sum(r["hand_delta"] for r in rows if r["raise_fold_big_loss"])
        sd_loss = sum(r["hand_delta"] for r in rows if r["showdown"] and r["hand_delta"] < 0)
        ns_loss = sum(r["hand_delta"] for r in rows if not r["showdown"] and r["hand_delta"] < 0)
        ali_loss = sum(r["hand_delta"] for r in rows if r["all_in_loss"])
        lines.append(f"### {ck} ({info.get('source_trial_id')})")
        lines.append(f"- Total negative delta: {total_loss}")
        lines.append(f"- Showdown losses: {sd_loss} ({sd_loss/total_loss*100:.1f}% of all negative delta)" if total_loss else "")
        lines.append(f"- Non-showdown (folded) losses: {ns_loss} ({ns_loss/total_loss*100:.1f}% of all negative delta)" if total_loss else "")
        lines.append(f"- Raise-fold big losses: {rf_total} ({rf_total/total_loss*100:.1f}% of all negative delta)" if total_loss else "")
        lines.append(f"- All-in losses: {ali_loss}")
        lines.append("")

    report_path = OUT_DIR / "stage-a-failure-forensics-report.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nForensics report written to: {report_path}")
    print(f"Outputs in: {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
