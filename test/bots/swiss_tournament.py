import os
import random
import math

BOT_DIR = "bot"

def list_bots(bot_dir=BOT_DIR):
    """获取bot目录下所有bot的文件名（不含扩展名）"""
    bots = []
    for file in os.listdir(bot_dir):
        if file.endswith('.py') and not file.startswith('__'):
            bots.append(os.path.splitext(file)[0])
    return bots

def run_match(bot1, bot2):
    # 这里请替换为你的真实bo1对战逻辑，目前为随机决定胜负
    winner = random.choice([bot1, bot2])
    return winner

def swiss_pairing(players, played_pairs, scores):
    """生成一轮瑞士轮配对，每对bot只遇到一次"""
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
    # 处理轮空情况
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
    bots = list_bots()
    if len(bots) < 2:
        print("参赛bot数量不足2个!")
    else:
        rounds = math.ceil(math.log2(len(bots))) + 1
        print(f"检测到bot: {bots}\n总轮次: {rounds}")
        run_swiss_tournament(bots, rounds)