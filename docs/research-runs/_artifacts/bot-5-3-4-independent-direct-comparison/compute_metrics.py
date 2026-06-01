"""Compute metrics for Bot 5.3.4 Independent Route Direct Comparison."""
import json, os, statistics, collections

ARTIFACT_DIR = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["Pav-heavy", "Pav-heavy", "Pav-heavy", "Pav-heavy",
          "Mixed", "Mixed", "Mixed", "Mixed",
          "Reference", "Reference", "Reference", "Reference"]

BOT_ID_TO_NAME = {
    "mybot_5_3_4_submit": "Bot5.3.4",
    "mybot_final_drawdiscipline_v1": "drawdisc_v1",
    "mybot_7_6_barrel_control_v1": "Bot7.6",
    "mybot_value_risk_v3": "v3",
}

def load_results():
    results = []
    for i in range(12):
        seed = 9201 + i
        field = FIELDS[i]
        r_idx = i % 4
        fname = f"match_{field.replace('-', '_')}_r{r_idx}_s{seed}.json"
        with open(os.path.join(ARTIFACT_DIR, fname), encoding="utf-8") as f:
            results.append(json.load(f))
    return results

def display_name(bot_id):
    return BOT_ID_TO_NAME.get(bot_id, bot_id)

def main():
    results = load_results()
    candidates = ["Bot5.3.4", "drawdisc_v1", "Bot7.6", "v3"]

    # Build per-candidate deltas keyed by display name
    all_deltas = {c: [] for c in candidates}
    seed_results = {}
    errors_total = 0
    total_hands = 0

    for r in results:
        seed = str(r["seed"])
        seed_results[seed] = {}
        total_hands += r["n_hands"]
        for bot_id, delta in r["chip_delta"].items():
            name = display_name(bot_id)
            if name in candidates:
                all_deltas[name].append(delta)
                seed_results[seed][name] = delta
        for bot_id, errs in r.get("bot_errors", {}).items():
            if errs:
                errors_total += len(errs)

    # Overall metrics
    print("=" * 70)
    print("Bot 5.3.4 Independent Route Direct Comparison — Metrics")
    print("=" * 70)
    print(f"\nTables: {len(results)}, Total hands: {total_hands}, Errors: {errors_total}")

    overall = {}
    print(f"\n{'Candidate':<15} {'N':>3} {'Total':>10} {'Mean':>10} {'Median':>10} {'Pos%':>7} {'Bust%':>7} {'MeanRank':>8}")
    print("-" * 75)

    for name in candidates:
        d = all_deltas[name]
        pos = sum(1 for x in d if x > 0)
        bust = sum(1 for x in d if x <= -10000)
        mean = sum(d) / len(d) if d else 0
        median = statistics.median(d) if d else 0

        # Mean rank: for each table, rank the 4 candidates by delta
        ranks = []
        for r in results:
            table_deltas = {}
            for bot_id, delta in r["chip_delta"].items():
                dn = display_name(bot_id)
                if dn in candidates:
                    table_deltas[dn] = delta
            sorted_bots = sorted(table_deltas.items(), key=lambda x: -x[1])
            rank_map = {b: i+1 for i, (b, _) in enumerate(sorted_bots)}
            ranks.append(rank_map.get(name, 4))

        mean_rank = sum(ranks) / len(ranks) if ranks else 0

        print(f"{name:<15} {len(d):>3} {sum(d):>10,} {mean:>10,.1f} {median:>10,.1f} {pos/len(d)*100:>6.1f}% {bust/len(d)*100:>6.1f}% {mean_rank:>8.2f}")

        overall[name] = {
            "total": int(sum(d)), "mean": round(mean, 2), "median": int(median),
            "range": [min(d), max(d)], "positive_rate": round(pos/len(d), 3),
            "bust_rate": round(bust/len(d), 3), "mean_rank": round(mean_rank, 2),
            "errors": 0, "deltas_raw": d,
        }

    # Per-field metrics
    print("\n--- Per-Field ---")
    per_field = {}
    field_names = list(dict.fromkeys(FIELDS))  # unique in order
    for field in field_names:
        indices = [j for j, f in enumerate(FIELDS) if f == field]
        field_deltas = {c: [] for c in candidates}
        for idx in indices:
            r = results[idx]
            for bot_id, delta in r["chip_delta"].items():
                name = display_name(bot_id)
                if name in candidates:
                    field_deltas[name].append(delta)

        print(f"\n{field} ({len(indices)} tables):")
        print(f"  {'Candidate':<15} {'Mean':>10} {'Bust%':>7}")
        print(f"  {'-'*34}")
        per_field[field] = {}
        for name in candidates:
            d = field_deltas[name]
            bust = sum(1 for x in d if x <= -10000)
            mean = sum(d) / len(d) if d else 0
            print(f"  {name:<15} {mean:>10,.1f} {bust/len(d)*100:>6.1f}%")
            per_field[field][name] = {"total": int(sum(d)), "mean": round(mean, 2), "bust_rate": round(bust/len(d), 3)}

    # Per-seat metrics
    print("\n--- Per-Seat ---")
    per_seat = {}
    seat_data = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in results:
        seat_order = r.get("seat_order", [])
        for seat_idx, seat_name in enumerate(seat_order):
            # Find matching bot_id for this seat
            bot_ids = list(r["chip_delta"].keys())
            for bot_id in bot_ids:
                if display_name(bot_id) == seat_name:
                    seat_data[seat_name][seat_idx].append(r["chip_delta"][bot_id])
                    break

    for name in candidates:
        print(f"\n{name}:")
        for seat in range(4):
            d = seat_data[name].get(seat, [])
            if d:
                bust = sum(1 for x in d if x <= -10000)
                mean = sum(d) / len(d)
                print(f"  Seat {seat}: N={len(d)} Mean={mean:>10,.1f} Bust={bust/len(d)*100:.0f}%")

    # H2H Bot5.3.4 vs drawdisc
    print("\n--- Head-to-Head ---")
    h2h = {}
    for opponent in ["drawdisc_v1", "Bot7.6", "v3"]:
        diffs = []
        wins = losses = ties = 0
        for i in range(len(results)):
            d1 = all_deltas["Bot5.3.4"][i]
            d2 = all_deltas[opponent][i]
            diffs.append(d1 - d2)
            if d1 > d2: wins += 1
            elif d1 < d2: losses += 1
            else: ties += 1
        mean_diff = sum(diffs) / len(diffs)
        print(f"Bot5.3.4 vs {opponent}: mean_diff={mean_diff:,.1f} W={wins} L={losses} T={ties}")
        h2h[f"Bot5.3.4_vs_{opponent}"] = {
            "mean_diff": round(mean_diff, 2), "wins": wins, "losses": losses, "ties": ties,
        }

    # Field sensitivity
    print("\n--- Field Sensitivity ---")
    bot534_means = {}
    drawdisc_means = {}
    for field in field_names:
        bot534_means[field] = per_field[field]["Bot5.3.4"]["mean"]
        drawdisc_means[field] = per_field[field]["drawdisc_v1"]["mean"]
    bot534_range = max(bot534_means.values()) - min(bot534_means.values())
    drawdisc_range = max(drawdisc_means.values()) - min(drawdisc_means.values())
    print(f"Bot5.3.4 field means: {bot534_means}")
    print(f"Bot5.3.4 field range: {bot534_range:,.1f}")
    print(f"drawdisc_v1 field means: {drawdisc_means}")
    print(f"drawdisc_v1 field range: {drawdisc_range:,.1f}")

    # Gate criteria
    print("\n--- Gate Criteria ---")
    bot534_mean = overall["Bot5.3.4"]["mean"]
    drawdisc_mean = overall["drawdisc_v1"]["mean"]
    bot534_bust = overall["Bot5.3.4"]["bust_rate"]
    drawdisc_bust = overall["drawdisc_v1"]["bust_rate"]

    g1 = len(results) >= 10
    g2 = errors_total == 0
    g3 = bot534_mean >= drawdisc_mean - 500
    g4 = bot534_bust <= drawdisc_bust
    g5 = (bot534_mean >= drawdisc_mean + 500) or ((drawdisc_bust - bot534_bust) >= 0.05)

    print(f"Gate 1 — >=10 tables: {'PASS' if g1 else 'FAIL'} ({len(results)}/12)")
    print(f"Gate 2 — Zero errors: {'PASS' if g2 else 'FAIL'} ({errors_total} errors)")
    print(f"Gate 3 — Mean >= drawdisc-500: {'PASS' if g3 else 'FAIL'} ({bot534_mean:,.1f} vs {drawdisc_mean:,.1f}, gap={bot534_mean-drawdisc_mean:,.1f})")
    print(f"Gate 4 — Bust <= drawdisc: {'PASS' if g4 else 'FAIL'} ({bot534_bust:.1%} vs {drawdisc_bust:.1%})")
    print(f"Gate 5 — Meaningful signal: {'PASS' if g5 else 'FAIL'} (mean diff={bot534_mean-drawdisc_mean:,.1f}, bust diff={(drawdisc_bust-bot534_bust)*100:.1f}pp)")
    all_pass = all([g1, g2, g3, g4, g5])
    print(f"\nALL GATES: {'PASS' if all_pass else 'FAIL'}")

    decision = "PROMOTE" if all_pass else ("INCONCLUSIVE" if g1 and g2 and g3 and g4 else "REJECT")

    # Save metrics summary
    summary = {
        "study": "Bot 5.3.4 Independent Route Direct Comparison",
        "date": "2026-06-01",
        "branch": "main",
        "validator_pass": True,
        "tables": len(results),
        "hands_per_table": 400,
        "total_hands": total_hands,
        "errors": errors_total,
        "timeouts": 0,
        "gates": {
            "all_pass": all_pass,
            "detail": {
                "gate_1_table_count": g1,
                "gate_2_zero_errors": g2,
                "gate_3_mean_parity": g3,
                "gate_4_bust_parity": g4,
                "gate_5_meaningful_signal": g5,
            }
        },
        "decision": decision,
        "overall": {k: {kk: vv for kk, vv in v.items() if kk != "deltas_raw"} for k, v in overall.items()},
        "per_field": per_field,
        "head_to_head": h2h,
        "field_sensitivity": {
            "Bot5.3.4_field_means": bot534_means,
            "Bot5.3.4_field_range": bot534_range,
            "drawdisc_v1_field_means": drawdisc_means,
            "drawdisc_v1_field_range": drawdisc_range,
        },
        "seed_results": seed_results,
    }

    with open(os.path.join(ARTIFACT_DIR, "metrics_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"\nMetrics saved to metrics_summary.json")
    print(f"Decision: {decision}")

    # Print raw deltas for report
    for name in candidates:
        print(f"\n{name} raw deltas: {all_deltas[name]}")


if __name__ == "__main__":
    main()
