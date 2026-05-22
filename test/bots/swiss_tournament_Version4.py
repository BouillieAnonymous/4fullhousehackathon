import os
import random
import math

def list_bots(bot_dir='bot'):
    """
    只返回 bot 目录下所有有 bot.py 的子文件夹的名字，这些名字即参赛 bot 名。
    """
    bots = []
    for name in os.listdir(bot_dir):
        bot_path = os.path.join(bot_dir, name)
        if os.path.isdir(bot_path) and os.path.isfile(os.path.join(bot_path, 'bot.py')):
            bots.append(name)
    return bots

def run_match(bot1, bot2):
    # 请在此替换为实际对弈调用，这里为随机胜者
    winner = random.choice([bot1, bot2])
    return winner

def swiss_pairing(players, played_pairs, scores):
    players_sorted = sorted(players, key=lambda b: (-scores[b], b))
    used = set()
    pairings = []
    for i, bot in enumerate(players_sorted):
        if bot in used:
            continue
        for opp in players_sorted[i+1:]:
            if opp not in used and (bot, opp) not in played_pairs and (opp, bot) not in played_pairs:
                pairings.append((bot, opp))
                used.add(bot)
                used.add(opp)
                break
    unpaired = [b for b in players_sorted if b not in used]
    if unpaired:
        pairings.append((unpaired[0], None))
    return pairings

def run_swiss_tournament(bots, rounds):
    scores = {bot: 0 for bot in bots}
    played_pairs = set()
    for round_num in range(1, rounds + 1):
        pairings = swiss_pairing(bots, played_pairs, scores)
        print(f'\n第 {round_num} 轮：')
        for bot1, bot2 in pairings:
            if bot2 is None:
                print(f"{bot1} 轮空 +1分")
                scores[bot1] += 1
            else:
                winner = run_match(bot1, bot2)
                print(f"{bot1} vs {bot2} → 胜者: {winner}")
                scores[winner] += 1
                played_pairs.add((bot1, bot2))
        print("当前积分:", scores)
    print('\n最终积分（降序）：')
    for bot, score in sorted(scores.items(), key=lambda x: -x[1]):
        print(f"{bot}: {score}")

if __name__ == "__main__":
    bots = list_bots('bot')
    if len(bots) < 2:
        print("参赛bot数量不足2个!")
    else:
        rounds = math.ceil(math.log2(len(bots))) + 1
        print(f"检测到bot: {bots}\n总轮次: {rounds}")
        run_swiss_tournament(bots, rounds)