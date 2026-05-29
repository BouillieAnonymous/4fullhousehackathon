"""Analyze 5.2.2 vs Pav hand histories."""
import json, os
from collections import Counter

out_dir = 'analysis_output_522'
MYBOT = "mybot_5_2_2"
PAV = "pav_7_9"

for fname in sorted(os.listdir(out_dir)):
    if not fname.endswith('.json'):
        continue
    with open(os.path.join(out_dir, fname)) as f:
        m = json.load(f)

    label = fname.replace('.json', '')
    print(f"\n{'='*70}")
    print(f"  {label} | seed={m['seed']} | {m['n_hands']} hands")
    cd = m['chip_delta']
    print(f"  mybot={cd.get(MYBOT, 0):+d}  pav={cd.get(PAV, 0):+d}")

    mybot_acts = Counter()
    pav_acts = Counter()
    clash_pots = []

    for h in m['hands']:
        actions = h.get('action_log', [])
        winners = h.get('winners', [])
        # Build seat map
        seat_map = {}
        for w in winners:
            seat_map[w['seat']] = w['bot_id']
        # Fallback: use SB/BB position
        for a in actions:
            s = a['seat']
            if s not in seat_map:
                if a['action'] == 'small_blind':
                    # Can't know for sure in multiway
                    pass

        mybot_in = False
        pav_in = False
        for a in actions:
            bot = seat_map.get(a['seat'], f"seat{a['seat']}")
            if MYBOT in bot or bot == MYBOT:
                mybot_acts[a['action']] += 1
                mybot_in = True
            elif PAV in bot or bot == PAV:
                pav_acts[a['action']] += 1
                pav_in = True

        if mybot_in and pav_in:
            clash_pots.append((h.get('pot', 0), h, dict(seat_map)))

    # Show action breakdown
    print(f"  MyBot actions: {dict(mybot_acts)}")
    print(f"  Pav actions:   {dict(pav_acts)}")

    if mybot_acts and pav_acts:
        mb_raise = mybot_acts.get('raise', 0) + mybot_acts.get('all_in', 0)
        mb_call = mybot_acts.get('call', 0)
        mb_fold = mybot_acts.get('fold', 0)
        pav_raise = pav_acts.get('raise', 0) + pav_acts.get('all_in', 0)
        pav_call = pav_acts.get('call', 0)
        pav_fold = pav_acts.get('fold', 0)
        mb_total = mb_raise + mb_call + mb_fold
        pav_total = pav_raise + pav_call + pav_fold
        if mb_total > 0 and pav_total > 0:
            print(f"  MyBot raise/call/fold: {mb_raise}/{mb_call}/{mb_fold} "
                  f"({mb_raise/mb_total:.0%}/{mb_call/mb_total:.0%}/{mb_fold/mb_total:.0%})")
            print(f"  Pav   raise/call/fold: {pav_raise}/{pav_call}/{pav_fold} "
                  f"({pav_raise/pav_total:.0%}/{pav_call/pav_total:.0%}/{pav_fold/pav_total:.0%})")

    # Top 5 clash pots
    clash_pots.sort(key=lambda x: x[0], reverse=True)
    print(f"\n  Top 5 clash pots:")
    for pot, h, sm in clash_pots[:5]:
        winners = [w['bot_id'] for w in h.get('winners', [])]
        sd = h.get('showdown', False)
        street = h.get('street', '?')
        community = ' '.join(h.get('community_cards', [])) or '(preflop)'
        print(f"    Pot={pot:5d} | {street:8s} | {'SD' if sd else 'NSD'} | "
              f"winner={','.join(winners[:2])} | [{community}]")
        for a in h.get('action_log', []):
            bot = sm.get(a['seat'], f"s{a['seat']}")
            amt = a.get('amount', 0)
            if amt:
                print(f"      {bot:20s}: {a['action']:12s} {amt}")
            else:
                print(f"      {bot:20s}: {a['action']}")

print("\nDone!")
