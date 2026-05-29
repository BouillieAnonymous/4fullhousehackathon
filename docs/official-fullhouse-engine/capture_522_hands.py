"""Capture detailed hand histories for 5.2.2 vs Pav analysis."""
import json, os, sys
sys.path.insert(0, '.')
from sandbox.match import run_match

out_dir = 'analysis_output_522'
os.makedirs(out_dir, exist_ok=True)

mybot = 'bots/mybot_5_2_2_submit/bot.py'
pav = 'bots/external_pav_skantbot7_9/bot.py'
shark = 'bots/shark/bot.py'
agg = 'bots/aggressor/bot.py'
math = 'bots/mathematician/bot.py'
ref = 'bots/ref_bot_2/bot.py'

for seed in [42, 888, 555]:
    print(f'HU seed={seed}...')
    r = run_match(f'hu522_{seed}', {'mybot_5_2_2': mybot, 'pav_7_9': pav}, n_hands=200, seed=seed)
    out = {'seed': seed, 'final_stacks': r['final_stacks'], 'chip_delta': r['chip_delta'],
           'n_hands': r['n_hands'], 'hands': r['hands']}
    with open(f'{out_dir}/hu_seed{seed}.json', 'w') as f:
        json.dump(out, f, indent=2)
    print(f'  {r["n_hands"]} hands, mybot={r["chip_delta"].get("mybot_5_2_2",0):+d}')

for seed in [42, 300, 500]:
    print(f'6p seed={seed}...')
    bots = {'mybot_5_2_2': mybot, 'pav_7_9': pav, 'aggressor': agg,
            'shark': shark, 'mathematician': math, 'ref_bot_2': ref}
    r = run_match(f'6p522_{seed}', bots, n_hands=200, seed=seed)
    out = {'seed': seed, 'final_stacks': r['final_stacks'], 'chip_delta': r['chip_delta'],
           'n_hands': r['n_hands'], 'hands': r['hands']}
    with open(f'{out_dir}/6p_seed{seed}.json', 'w') as f:
        json.dump(out, f, indent=2)
    print(f'  {r["n_hands"]} hands, mybot={r["chip_delta"].get("mybot_5_2_2",0):+d}, pav={r["chip_delta"].get("pav_7_9",0):+d}')

print('Done!')
