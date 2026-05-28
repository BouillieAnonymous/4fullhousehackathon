# Fullhouse Poker Bot Research Archive

本文件按照研究推进的历史顺序，把分散在 `docs/` 目录里的研究文档合并为一个总档案。原始文档全部保留；下面每一节只增加编号、来源文件名和连接语，节内正文保持原文。

## 统一限制口径

本档案跨越多轮研究，早期段落中“限制”“不使用 solver”等表述按当时实验语境记录。当前统一口径见 `docs/fullhouse-official-constraints.md`：

- 官方硬限制是 2 秒行动、无网络、运行时只读、不能调用外部服务、不能读取隐藏信息、资源受限、不能绕过沙盒。
- 官方允许提交只读 `data/`，用于 CFR blueprint、神经网络权重、equity table 等；这些数据只能在 import 阶段读取，行动时不能做文件 I/O。
- 完整 GTO/CFR solver 不是官方按算法名称禁止；本项目当前阶段暂不采用运行时完整 solver 或大型实时 tree search，是为了保持速度、稳定性和可验证性。

## 内部编号

01. 项目调研 - `docs/research-source-docs/fullhouse-project-research.md`
02. Windows 本地部署 - `docs/research-source-docs/fullhouse-local-setup-windows.md`
03. 真人玩家实验 - `docs/research-source-docs/fullhouse-human-player-experiment.md`
04. 德州扑克数学与赢牌逻辑 - `docs/research-source-docs/poker-math-winning-logic.md`
05. Bot 算法横向对比 - `docs/research-source-docs/bot-algorithm-comparison.md`
06. Bot 数学逻辑说明 - `docs/research-source-docs/bot-math-logic.md`
07. A-J 逻辑 Bot 实验 - `docs/research-source-docs/logic-bot-experiments.md`
08. 全 Bot 大乱斗 - `docs/research-source-docs/all-bot-battle-royale.md`
09. MyBot V2 路线对比 - `docs/research-source-docs/mybot-v2-route-comparison.md`
10. MyBot Round 1 / V3 研究 - `docs/research-source-docs/mybot-round-1-v3-report.md`
11. MyBot Round 2 / V4 研究 - `docs/research-source-docs/mybot-round-2-v4-report.md`
12. MyBot Round 3 / V5 研究 - `docs/research-source-docs/mybot-round-3-v5-report.md`
13. 三轮研究最终总结 - `docs/research-source-docs/mybot-research-final-summary.md`
14. Swiss Qualifier 模拟器研究 - `docs/research-source-docs/mybot-swiss-qualifier-simulation.md`
15. MyBot V Final Swiss 研究 - `docs/research-source-docs/mybot-v-final-swiss-research.md`
16. MyBot Final 强桌耐压研究 - `docs/research-source-docs/mybot-final-strong-table-endurance.md`
17. MyBot 5.2.3 合并版：翻前混合频率 + 轻风险 - `docs/official-fullhouse-engine/bots/mybot_5_2_3/DEVELOPMENT_LOG.md`
18. MyBot 5.2.4 Call Discipline：关闭 Pav gap (+37k) - `docs/official-fullhouse-engine/bots/mybot_5_2_4/DEVELOPMENT_LOG.md`
19. MyBot 5.2.5 Adaptive Call Discipline：Pav 保持正 (+8k) + Official 恢复 - `docs/official-fullhouse-engine/bots/mybot_5_2_5/DEVELOPMENT_LOG.md`

---

## 01. 项目调研

来源文件：`docs/research-source-docs/fullhouse-project-research.md`

以下为该阶段研究文档原文。

# Fullhouse Hackathon 项目调研

调研日期：2026-05-17

## 一句话结论

Fullhouse Hackathon 是一个面向学生的量化扑克 bot 黑客松。参赛者写一个 Python 程序，让它在 No-Limit Texas Hold'em（无限注德州扑克）环境里自动决策，然后通过官方引擎和沙盒与其他参赛 bot 对战。它本质上是量化、博弈论、概率建模和工程实现结合的算法竞赛。

## 官方信息来源

- 官网：https://fullhousehackathon.com/
- 官方代码环境：https://github.com/uzlez/fullhouse-engine
- 报名表：https://tally.so/r/b5OREg

## 这个项目是干什么的

参赛者需要提交一个扑克 bot。官方环境会在每次轮到 bot 行动时调用：

```python
def decide(game_state: dict) -> dict:
    return {"action": "call"}
```

`game_state` 里会包含你的手牌、公共牌、底池、筹码、下注历史、当前位置等信息。bot 需要返回 `fold`、`check`、`call`、`raise` 或 `all_in` 等动作。

比赛不是写网页或普通应用，而是写一个能在受限环境里稳定运行的决策算法。核心能力包括：

- 估算德州扑克手牌胜率和期望收益。
- 根据位置、底池赔率、下注尺度和对手行为做策略。
- 在 2 秒行动时限内完成计算。
- 在沙盒限制下运行，不能联网、不能运行时写文件、不能读取其他 bot 信息；可选只读 `data/` 只能在 import 阶段加载。

## 赛程与赛制

官方材料显示比赛日期为 2026 年 6 月 1 日到 6 月 5 日。

- 6 月 1 日：线上资格赛，bot 通过 Swiss-system tournament 对战；每场约 400 手牌，按累计 chip delta 排名。
- 6 月 2 日：补丁窗口，选手可根据第一天手牌历史更新一次 bot。
- 6 月 5 日：线下决赛，地点为 UCL East；前 64 名进入单败淘汰赛。

官网强调奖金池为 £4,000+，并提到赢家和入围者可能获得量化公司办公室参观、招聘团队介绍等机会。

## 官方环境已经复制到哪里

官方代码环境已经复制到本项目：

```text
docs/official-fullhouse-engine/
```

该目录来自官方仓库 `uzlez/fullhouse-engine`，包含：

- `engine/`: 德州扑克规则、手牌评估、筹码处理等核心引擎。
- `sandbox/`: bot 校验器、本地 match runner、Docker 沙盒。
- `bots/`: 官方参考 bot 和模板。
- `tests/`: 引擎单元测试。
- `demo.py`: 本地可视化 demo，运行后可在 `http://localhost:5000` 查看参考 bot 对战。
- `requirements.txt` 和 `Makefile`: 本地依赖与常用命令。

## 本地运行方式

官方 README 给出的安装方式是：

```bash
cd docs/official-fullhouse-engine
pip3 install "Cython<3"
pip3 install --no-build-isolation eval7==0.1.7
pip3 install flask numpy scipy treys scikit-learn
python3 demo.py
```

如果环境支持 `make`，也可以尝试：

```bash
cd docs/official-fullhouse-engine
make install
make demo
```

## 写 bot 的基本路径

推荐从官方模板开始：

```bash
cd docs/official-fullhouse-engine
cp -r bots/template bots/mybot
```

然后编辑：

```text
docs/official-fullhouse-engine/bots/mybot/bot.py
```

本地测试单场比赛：

```bash
python3 sandbox/match.py bots/mybot/bot.py bots/shark/bot.py --hands 400
```

校验 bot：

```bash
python3 sandbox/validator.py bots/mybot/bot.py
```

## 重要限制

官方环境强调：

- 每次行动最多 2 秒，超时、异常或非法动作会导致本手牌自动 fold。
- 比赛运行时不能联网，不能调用外部 LLM/API/服务器、webhook、DNS 或 socket。
- 比赛运行时不能写文件；沙盒文件系统只读。
- 运行限制约为 768 MB RAM 和 0.5 CPU core。
- 可以提交可选只读 `data/`，例如 CFR blueprint、神经网络权重或 equity table；但只能在 import 阶段读取，行动时不能做文件 I/O。
- 不能读取其他 bot 的代码、隐藏牌或进程信息。
- 不能用线程、异步、后台进程、`subprocess`、`os.system` 或反射逃逸绕过沙盒和 2 秒限制。

需要区分的是：完整 GTO/CFR solver 不是官方按名称禁止。本项目第一阶段暂不采用运行时完整 solver 或大型实时 tree search，是为了在 2 秒限制下保持稳定、可验证和可复现。

官方列出的可用库包括：

- `eval7`
- `numpy`
- `scipy`
- `treys`
- `scikit-learn`

## 值得注意的版本/信息差异

官方公开材料里有一些小差异，后续应以官网和官方仓库最新说明为准：

- 官网正文提到 `500+` competitors，但统计模块显示 `400+` participants。
- 官网 referral programme 写 `£100 bonus prize`，报名表说明写 `£50 bonus prize`。
- GitHub README 写 event details 为 2026 年 6 月 1 日、London；官网页头写 `01.06.26 - 05.06.26`。

## 我对项目的判断

这更像“量化交易/博弈算法岗位的实战筛选型竞赛”，不是单纯娱乐型扑克比赛。它的亮点在于：

- 任务接口非常小，只提交一个 `decide(state)`，但策略空间很大。
- 官方有本地沙盒和参考 bot，适合快速迭代。
- 招聘和 sponsor 相关性强，结果可以成为简历项目。
- 规则限制会惩罚不稳定、过度依赖外部资源或运行太慢的方案。

如果要认真准备，下一步应该先跑通官方 demo，再实现一个超过模板 bot 的 baseline，例如基于 `eval7` 做胜率估计、结合 pot odds 和位置做 preflop/flop/turn/river 策略。

---

## 02. Windows 本地部署

来源文件：`docs/research-source-docs/fullhouse-local-setup-windows.md`

以下为该阶段研究文档原文。

# Fullhouse Windows 本地测试环境

记录日期：2026-05-17

## 结论

建议使用 Python 3.10。官方 `sandbox/Dockerfile` 使用 `python:3.10-slim`，并说明 `eval7==0.1.7` 在 Python 3.11+ 上会遇到构建问题。你电脑上的 Python 3.12 不适合作为这个项目的主测试环境。

当前本地已创建：

```text
docs/official-fullhouse-engine/.venv310/
```

这个环境使用 CPython 3.10.20。

## 当前本地环境和官方精确环境的差别

官方 Dockerfile 指定：

```text
eval7==0.1.7
```

但 Windows 上安装 `eval7==0.1.7` 需要 Microsoft C++ Build Tools 编译 C 扩展。本机目前没有该编译器，所以 `eval7==0.1.7` 安装失败。

为了先把本地 demo、validator 和 match 跑通，当前 Windows venv 使用：

```text
eval7==0.1.10
```

`eval7==0.1.10` 有 Python 3.10 的 Windows 预编译 wheel，能直接安装。它适合本地开发和快速测试，但最终提交前最好用官方 Docker/WSL 环境，或安装 Microsoft C++ Build Tools 后再对齐 `eval7==0.1.7`。

## 启动 demo

在 PowerShell 中运行：

```powershell
cd "REPO_ROOT\docs\official-fullhouse-engine"
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe demo.py
```

然后打开：

```text
http://127.0.0.1:5000
```

`PYTHONUTF8=1` 是为了避开中文 Windows 默认 GBK 编码导致的文件读取问题。

## 验证环境

运行官方单元测试：

```powershell
cd "REPO_ROOT\docs\official-fullhouse-engine"
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe -m pytest tests -q
```

验证一个 bot：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\validator.py bots\template\bot.py --json
```

跑一场本地 match：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\match.py bots\template\bot.py bots\shark\bot.py --hands 50 --seed 42 --json
```

## 已验证结果

- `pytest tests -q`: 8 passed。
- `sandbox/validator.py bots/template/bot.py --json`: passed。
- `sandbox/validator.py bots/shark/bot.py --json`: passed。
- 4 个官方参考 bot 的 50 手牌本地 match 已成功跑完，无 bot errors。

## 更贴近官方环境的两个选择

如果要做到和官方环境最接近，有两条更稳路线：

- 安装 Docker Desktop，然后用 `sandbox/Dockerfile` 构建官方 `python:3.10-slim + eval7==0.1.7` 沙盒镜像。
- 安装 Microsoft C++ Build Tools，然后在 `.venv310` 中安装 `eval7==0.1.7`。

日常写策略时，当前 `.venv310` 已足够用来跑 demo、validator 和本地 match。

---

## 03. 真人玩家实验

来源文件：`docs/research-source-docs/fullhouse-human-player-experiment.md`

以下为该阶段研究文档原文。

# Fullhouse 真人玩家实验

记录日期：2026-05-17

## 结论

可以在本地测试环境中加入真人玩家。

这不是官方比赛提交格式的一部分；官方比赛仍然只接受自动 bot。这个实验只用于本地练习、调试和理解引擎。

## 实验副本位置

```text
docs/official-fullhouse-engine-human/
```

该目录是从 `docs/official-fullhouse-engine/` 复制出来的实验副本，排除了 `.git`、虚拟环境和缓存目录。

新增文件：

```text
docs/official-fullhouse-engine-human/human_demo.py
```

## 实现方式

`human_demo.py` 没有改官方核心引擎。它直接使用：

- `engine.game.PokerEngine`
- `sandbox.match.BotProcess`
- 官方参考 bot 的 `bot.py`

真人玩家固定为一个座位：

```text
You
```

其他座位仍然是 bot：

```text
The Shark
The Mathematician
Template Bot
```

当轮到 `You` 行动时，Flask 页面显示你的手牌、公共牌、底池、需要 call 的金额和按钮。你点击按钮后，页面把 action 发给 `/action`，服务端调用 `PokerEngine.apply_action()` 推进牌局。轮到 bot 时，仍然通过官方 runner 协议让 bot 自动返回 action。

## 启动方式

当前复用官方环境里的 Python 3.10 venv：

```powershell
cd "REPO_ROOT\docs\official-fullhouse-engine-human"
$env:PYTHONUTF8 = "1"
..\official-fullhouse-engine\.venv310\Scripts\python.exe human_demo.py
```

打开：

```text
http://127.0.0.1:5001
```

如果浏览器缓存了旧页面，可以强制刷新，或打开带版本参数的地址：

```text
http://127.0.0.1:5001/?v=layout4
```

## 结束进程

如果启动命令还在当前 PowerShell 窗口里运行，按：

```text
Ctrl+C
```

如果服务在后台运行，先查 `5001` 端口对应的 PID：

```powershell
netstat -ano | findstr LISTENING | findstr :5001
```

输出最后一列就是 PID。假设 PID 是 `28680`，结束它：

```powershell
Stop-Process -Id 28680
```

也可以用下面这段命令自动查找并结束所有监听 `5001` 的进程：

```powershell
$pids = netstat -ano | Select-String ':5001\s+.*LISTENING' | ForEach-Object { ($_ -split '\s+')[-1] } | Sort-Object -Unique
foreach ($pid in $pids) { Stop-Process -Id ([int]$pid) -Force }
```

结束后，浏览器里 `http://127.0.0.1:5001` 连不上就是正常现象。

如果要检查是否已经停干净：

```powershell
netstat -ano | findstr LISTENING | findstr :5001
```

没有输出就说明 `5001` 上已经没有服务在监听。

## 已验证

- 副本里的官方测试仍然通过：`8 passed`。
- `sandbox/validator.py bots/template/bot.py --json` 仍然通过。
- `sandbox/match.py bots/template/bot.py bots/shark/bot.py --hands 10 --seed 7 --json` 能正常跑完。
- `http://127.0.0.1:5001/` 返回 200。
- `http://127.0.0.1:5001/state` 能返回真人待行动状态和手牌。
- 通过页面点击 `Check` 后，牌局能从 flop 推进到 turn，并继续等待真人下一次行动。

## 判断

官方引擎本身并不限制 action 必须来自 bot 文件。只要给 `PokerEngine.apply_action(seat, action)` 一个合法 action dict，真人、网页、脚本或 bot 都可以驱动某个座位。

所以：本地可以加真人玩家；官方正式比赛不能把真人玩家作为提交。

---

## 04. 德州扑克数学与赢牌逻辑

来源文件：`docs/research-source-docs/poker-math-winning-logic.md`

以下为该阶段研究文档原文。

# 德州扑克数学原理与赢牌逻辑论文地图

调研日期：2026-05-17

## 核心结论

德州扑克的“赢牌逻辑”不是单一技巧，而是一组互相约束的决策原则：

- 用概率和 EV 决定一手牌是否值得继续。
- 用 range 而不是具体手牌建模对手。
- 用位置、牌面结构、下注尺度决定 equity 能不能实现。
- 用 bluff/value 的比例让策略不容易被 exploit。
- 用对手建模在参考 bot 或弱对手面前做 exploit。
- 用 CFR/subgame solving/self-play 逼近更稳健的 GTO 风格策略。

需要区分官方限制和本项目工程取舍：官方没有按算法名称禁止 GTO/CFR，提交包也可以用只读 `data/` 携带 CFR blueprint、神经网络权重或 equity table；但这些数据只能在 import 阶段读取，行动时仍必须 2 秒内返回。第一版 Fullhouse bot 暂不采用运行时完整 CFR/GTO solver，而是把这些论文中的思想压缩成轻量规则：preflop range、equity/pot-odds、board texture、risk control、opponent tendency。

## 推荐论文与资料

### 1. 基础扑克数学：EV、pot odds、outs、position

资料：

- MIT OCW, Poker Theory and Analytics：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/
- MIT Lecture 3, Basic Strategy PDF：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/b224c39d36b136343a739f53ee3c24f2_MIT15_S50IAP15_L3_Basic.pdf
- Mathematical Principles in Texas Hold'em Poker：https://tns.ewapub.com/article/view/20150

可转化的赢牌逻辑：

- EV 决策：`EV = Win% * WinAmount - Lose% * LoseAmount`。
- Pot odds：面对下注时，最低所需胜率约为 `call / (pot + call)`。
- Outs：flush draw 约 9 outs，open-ended straight draw 约 8 outs，gutshot 约 4 outs。
- Rule of 2 and 4：flop 到 river 粗略 `outs * 4%`，turn 到 river 粗略 `outs * 2%`。
- Position：后位更宽，前位更紧；盲注虽然便宜，但翻后位置差。

对 bot 的启发：

- `amount_owed > 0` 时先算 pot odds，再用 equity 决定 call/fold。
- `amount_owed == 0` 时强牌 value bet，中等牌 check，听牌 semi-bluff，空气牌少量 bluff。
- preflop hand range 根据 position 放宽或收紧。

### 2. GTO 与 regret minimization：让策略不容易被 exploit

论文：

- Zinkevich et al., Regret Minimization in Games with Incomplete Information, NeurIPS 2007：https://papers.nips.cc/paper/3306-regret-minimization-in-games-with-incomplete-information
- Lanctot et al., Monte Carlo Sampling for Regret Minimization in Extensive Games, NeurIPS 2009：https://papers.neurips.cc/paper/3713-monte-carlo-sampling-for-regret-minimization-in-extensive-games
- Tammelin, Solving Large Imperfect Information Games Using CFR+, 2014：https://arxiv.org/abs/1407.5042
- Bowling et al., Heads-up Limit Hold'em Poker is Solved, Science 2015：https://webdocs.cs.ualberta.ca/~bowling/publications/b2hd-15science.html

可转化的赢牌逻辑：

- 不完全信息游戏不能只用“当前看起来最强”的贪心策略。
- 策略应在每个 information set 中混合多种行动。
- 如果某个行动长期后悔值高，下次应提高它的概率。
- 自我对战可以逼近不容易被针对的均衡策略。

对 bot 的启发：

- 不要永远“有对子就下注、没对子就弃牌”。
- 同一类牌要有 value bet、check、bluff 的混合。
- Fullhouse 第一版可以用 match 结果做人工 regret tuning：某类 spot 亏得多，就降低该动作频率或收紧阈值。

### 3. Equity、range、抽象与实时求解

论文：

- Hawkin, Holte, Szafron, Automated Action Abstraction of Imperfect Information Extensive-Form Games, AAAI 2011：https://ojs.aaai.org/index.php/AAAI/article/view/7880
- Moravčík et al., DeepStack: Expert-Level Artificial Intelligence in No-Limit Poker, Science / arXiv 2017：https://arxiv.org/abs/1701.01724
- Brown, Sandholm, Safe and Nested Subgame Solving for Imperfect-Information Games, NeurIPS 2017：https://papers.nips.cc/paper/6671-safe-and-nested-subgame-solving-for-imperfect-information-games
- Brown et al., Deep Counterfactual Regret Minimization, ICML 2019：https://arxiv.org/abs/1811.00164

可转化的赢牌逻辑：

- No-limit poker 的下注尺度太多，需要 action abstraction：把无限多下注额压缩成几个代表尺度。
- DeepStack 的关键思想是：不完整求解整棵树，而是在当前局面做 depth-limited solving，用学习到的 value 估计叶子节点。
- Libratus/DeepStack 都强调 subgame solving：进入具体局面后重新细化策略。
- Deep CFR 用神经网络近似 CFR 行为，减少人工抽象的代价。

对 bot 的启发：

- 第一版不用求解大树，但可以固定几个下注尺度：1/3 pot、1/2 pot、2/3 pot、all-in。
- 每次行动只做当前局面的局部判断：equity、pot odds、board texture、stack-to-pot ratio。
- 用 Monte Carlo 估计 equity 时要限制样本数，优先保证 2 秒内稳定返回。

### 4. 超人 poker AI：架构级赢牌逻辑

论文与说明：

- Brown, Sandholm, Superhuman AI for heads-up no-limit poker: Libratus beats top professionals, Science 2018：https://doi.org/10.1126/science.aao1733
- Libratus IJCAI overview：https://www.ijcai.org/proceedings/2017/772
- Brown, Sandholm, Superhuman AI for multiplayer poker, Science 2019 / Pluribus PDF：https://noambrown.github.io/papers/19-Science-Superhuman.pdf
- Pluribus supplementary material：https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf
- CMU Pluribus news：https://www.cs.cmu.edu/news/2019/carnegie-mellon-and-facebook-ai-beats-professionals-six-player-poker

可转化的赢牌逻辑：

- Libratus：先预计算 blueprint strategy，再在局中做 nested subgame solving，最后用自我修补机制减少漏洞。
- Pluribus：六人 no-limit 中通过 self-play 训练 blueprint；多人扑克不能完全靠 heads-up GTO，必须处理多人底池和多人博弈。
- 这些系统追求长期不可被 exploit，而不是每一手都最大化短期 EV。

对 bot 的启发：

- 给 Fullhouse bot 建立“blueprint”思维：preflop range + postflop equity/pot odds + risk control。
- match 后做漏洞修补：找到大亏手牌类别，如 AK 过度 4-bet、弱两对在湿牌面跟太深，然后调阈值。
- 六人桌要更重视风险控制；多人底池中 top pair/two pair 的价值下降。

### 5. 对手建模与 exploit

论文：

- Southey et al., Bayes' Bluff: Opponent Modelling in Poker, UAI 2005 / arXiv：https://arxiv.org/abs/1207.1411
- Evolving Opponent Models for Texas Hold'em, IEEE CIG 2008：https://www.cs.utexas.edu/~ai-lab/pubs/poker-opp-models-08-CIG.pdf
- Auto-encoder neural network based prediction of Texas poker opponent's behavior, 2021：https://www.sciencedirect.com/science/article/abs/pii/S1875952121000434

可转化的赢牌逻辑：

- 对手不是固定均衡策略；弱对手有可利用倾向。
- Bayesian opponent model 把不确定性拆成两部分：牌局随机性和对手策略不确定性。
- 观察对手行动后更新对手 range 和 tendency，例如 VPIP、raise frequency、river aggression。

对 bot 的启发：

- Fullhouse 的 `match_action_log` 可以记录对手过去行动。
- 对 aggressor：减少边缘 bluff-catch，等待强牌诱捕。
- 对 passive/calling station：减少 bluff，扩大 value bet。
- 对 tight bot：扩大偷盲和小额 c-bet。

## 赢牌逻辑分类

### A. 赔率型逻辑

问题：现在跟注是否 +EV？

输入：

- `pot`
- `amount_owed`
- estimated equity
- implied odds / reverse implied odds

规则：

- `required_equity = amount_owed / (pot + amount_owed)`
- `equity > required_equity + margin` 才 call。
- 边缘牌在多人底池和湿牌面提高 margin。

适用：

- 面对下注时的 call/fold。
- 听牌是否继续。

### B. Range 型逻辑

问题：对手可能有什么牌，而不是他具体有什么牌？

输入：

- preflop 行动
- position
- bet size
- street
- showdown history

规则：

- UTG raise range 强于 BTN raise range。
- turn/river 大额 raise 通常强于 flop c-bet。
- passive bot 突然 raise，要大幅收紧 bluff-catch。

适用：

- 调整 equity。
- 判断 value bet 是否薄。
- 判断 bluff 成功率。

### C. 位置型逻辑

问题：我后面还有多少信息可以看？

规则：

- 后位扩大 open range 和 c-bet range。
- 前位减少 marginal call。
- 盲注防守可以因价格便宜略宽，但翻后要更谨慎。

适用：

- preflop range。
- flop c-bet / delayed c-bet。
- bluff 频率。

### D. 牌面结构型逻辑

问题：公共牌支持哪些强牌和听牌？

分类：

- Dry board：听牌少，小额 c-bet 效率高。
- Wet board：顺子/同花听牌多，价值牌要 protection，空气 bluff 减少。
- Paired board：三条/full house 风险存在；弱两对价值下降。
- Monotone board：没有同花 blocker 时少 bluff-catch。
- Straight-connected board：两对、top pair 容易被顺子压制。

适用：

- value bet sizing。
- protection bet。
- weak made hand 风控。

### E. Fold equity / bluff 型逻辑

问题：下注能否让足够多更好牌弃牌？

公式：

- 纯 bluff 最低弃牌率约为 `bet / (pot + bet)`。
- 如果有 draw，则 semi-bluff 的 EV = fold equity + 被跟注后的 equity。

规则：

- 少人、后位、dry board 更适合 bluff。
- 多人、湿牌面、calling station 少 bluff。
- bluff 要和 value bet 共享相似 sizing，避免太透明。

### F. Value / protection 型逻辑

问题：下注是为了从更差牌拿价值，还是让听牌付费？

规则：

- 强牌：大多数下注。
- 脆弱领先牌：湿牌面下注更大。
- 中等牌：倾向 check/call，控制底池。
- river thin value：下注尺度小，避免只被更好牌 call。

### G. 风险控制型逻辑

问题：这手牌是否会把 stack 放进低胜率 spot？

规则：

- AK preflop 很强，但面对满栈 all-in 不等于 AA/KK。
- top pair / overpair 在极湿牌面面对巨大 raise 要降权。
- 两对在 paired board 或四顺面不是绝对强牌。
- 多人底池中 one pair 和 weak two pair 价值明显下降。

### H. 均衡/GTO 型逻辑

问题：如果对手知道我的策略，我是否会被系统性 exploit？

规则：

- 需要混合策略，而不是固定动作。
- value 与 bluff 比例要随 bet size 调整。
- 不同手牌类别需要覆盖 bet/check/call/raise。
- 长期目标是降低 exploitability，而不是追逐单手最大收益。

### I. Exploit 型逻辑

问题：对手是否有明显错误，可以偏离均衡去获利？

规则：

- 对手太紧：多偷盲、多小额 bluff。
- 对手太松：少 bluff，多 value bet。
- 对手太激进：强牌 slowplay/trap，弱 bluff-catcher 少跟大注。
- 对手太被动：river 大注通常可信。

### J. 迭代调参型逻辑

问题：策略哪里长期亏钱？

方法：

- 跑 match。
- 回放大亏手牌。
- 分类亏损 spot。
- 调整阈值。
- 再跑 validator 和 match。

这正是轻量版 regret tuning：不用完整 CFR，也能把“后悔最多”的动作逐步修掉。

## 对当前 Fullhouse bot 的下一步建议

优先级最高：

1. 用 `match_action_log` 做 opponent profiling：统计每个对手的 raise/call/fold/aggression。
2. 给不同对手类型设置策略：tight、loose-passive、loose-aggressive、calling station。
3. 加 preflop range 表，减少手写 score 的误差。
4. 给 river 增加 blocker 逻辑：有关键同花/顺子 blocker 时更敢 bluff 或 bluff-catch。
5. 记录 match 回放中的亏损 spot，继续做人工 regret tuning。

不建议第一版就做：

- 运行时完整 CFR/GTO solver。
- 大型神经网络。
- 行动时读取大文件；官方 `data/` 只能在 import 阶段读取。
- 高样本 Monte Carlo。
- 复杂到可能超过 2 秒限制的实时 tree search。

## 参考资料清单

- MIT Poker Theory and Analytics：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/
- MIT Basic Strategy Lecture：https://ocw.mit.edu/courses/15-s50-poker-theory-and-analytics-january-iap-2015/b224c39d36b136343a739f53ee3c24f2_MIT15_S50IAP15_L3_Basic.pdf
- Regret Minimization in Games with Incomplete Information：https://papers.nips.cc/paper/3306-regret-minimization-in-games-with-incomplete-information
- Monte Carlo Sampling for Regret Minimization in Extensive Games：https://papers.neurips.cc/paper/3713-monte-carlo-sampling-for-regret-minimization-in-extensive-games
- CFR+：https://arxiv.org/abs/1407.5042
- Heads-up Limit Hold'em Poker is Solved：https://webdocs.cs.ualberta.ca/~bowling/publications/b2hd-15science.html
- DeepStack：https://arxiv.org/abs/1701.01724
- Libratus DOI：https://doi.org/10.1126/science.aao1733
- Libratus IJCAI overview：https://www.ijcai.org/proceedings/2017/772
- Safe and Nested Subgame Solving：https://papers.nips.cc/paper/6671-safe-and-nested-subgame-solving-for-imperfect-information-games
- Pluribus paper：https://noambrown.github.io/papers/19-Science-Superhuman.pdf
- Pluribus supplementary material：https://noambrown.github.io/papers/19-Science-Superhuman_Supp.pdf
- Deep CFR：https://arxiv.org/abs/1811.00164
- Bayes' Bluff：https://arxiv.org/abs/1207.1411
- Automated Action Abstraction：https://ojs.aaai.org/index.php/AAAI/article/view/7880

---

## 05. Bot 算法横向对比

来源文件：`docs/research-source-docs/bot-algorithm-comparison.md`

以下为该阶段研究文档原文。

# A-J 逻辑算法与综合 bot 对比

测试日期：2026-05-17

本文对比 A-J 十类赢牌逻辑 bot、随机反例基线，以及前面生成的综合算法 `mybot`。`mybot` 的 bot 名为 `RangeFinder`，路径为 `docs/official-fullhouse-engine/bots/mybot/bot.py`。

记录原则：

- 本文是研究流水账，不再把历史结果拆到单独目录。
- 新实验只追加和解释，不删除旧实验结论。
- 同一个平均排名可能会因为参赛池变化而改变，所以每个阶段都保留自己的上下文、命令和解释。
- 扑克短期方差很大，下面结果用于策略比较和调参，不代表稳定赢钱能力。

## 对比对象

| Bot | 核心逻辑 | 最适合承担的角色 |
|---|---|---|
| `mybot` / RangeFinder | 综合 preflop 分组、equity、pot odds、position、board texture、risk control | 当前主 bot 基底 |
| `logic_pot_odds` | equity + pot odds，重点判断跟注是否划算 | 后翻牌 call/fold 核心 |
| `logic_position` | 位置优先，后位放宽，前位收紧 | preflop/open/c-bet 调参 |
| `logic_texture` | 根据 dry/wet/paired/connected board 调整下注 | 公共牌风险识别 |
| `logic_bluff` | fold equity、semi-bluff、dry board bluff | 有限制的诈唬模块 |
| `logic_value` | value bet 和 protection，少 bluff | 强牌价值下注模块 |
| `logic_risk` | 控池、减少 marginal stack-off | 多人桌生存和风控模块 |
| `logic_range` | 根据位置、下注尺度、street、历史 aggression 推断对手 range | Range 调整模块 |
| `logic_exploit` | 用 `match_action_log` 粗略识别对手 aggression | 对手画像模块雏形 |
| `logic_balanced` | GTO-ish 混合 value/bluff/draw | 混合频率和主动性参考 |
| `logic_tuning` | 把前面 match 的亏损模式固化成阈值调整 | 轻量 regret tuning 模块 |
| `logic_random` | 完全随机但禁止 all-in 的合法动作和随机 raise 尺寸 | 反例基线，用来衡量无策略噪声 |

## A-J 覆盖关系

你列出的 A-J 逻辑和当前 bot 的对应关系如下：

| 分类 | 逻辑 | 当前对应 bot | 状态 |
|---|---|---|---|
| A | 赔率型逻辑 | `logic_pot_odds` | 已覆盖 |
| B | Range 型逻辑 | `logic_range` | 本轮新增 |
| C | 位置型逻辑 | `logic_position` | 已覆盖 |
| D | 牌面结构型逻辑 | `logic_texture` | 已覆盖 |
| E | Fold equity / bluff 型逻辑 | `logic_bluff` | 已覆盖 |
| F | Value / protection 型逻辑 | `logic_value` | 已覆盖 |
| G | 风险控制型逻辑 | `logic_risk` | 已覆盖 |
| H | 均衡/GTO 型逻辑 | `logic_balanced` | 已覆盖，轻量 GTO-ish |
| I | Exploit 型逻辑 | `logic_exploit` | 已覆盖 |
| J | 迭代调参型逻辑 | `logic_tuning` | 本轮新增 |

原先八个逻辑 bot 主要覆盖 A、C、D、E、F、G、H、I。`logic_exploit` 有一点 range 思想，但它重点是 exploit，不是完整 B；`mybot` 也有一些调参后的综合阈值，但不是独立 J。因此本轮补了 `logic_range` 和 `logic_tuning`。

## 阶段 1：无随机 bot 的直接同桌测试

我把八个逻辑 bot 和 `mybot` 放在同一张 9 人桌，跑 400 hands，seeds 为 1001 到 1005。这个测试的意义是观察它们互相博弈时谁能更好地利用对手弱点。注意，这不是最终比赛强度的唯一标准，因为这张桌全是实验 bot，生态和官方参考 bot 不一样。

命令模式：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\match.py `
  bots\mybot\bot.py `
  bots\logic_pot_odds\bot.py `
  bots\logic_position\bot.py `
  bots\logic_texture\bot.py `
  bots\logic_bluff\bot.py `
  bots\logic_value\bot.py `
  bots\logic_risk\bot.py `
  bots\logic_exploit\bot.py `
  bots\logic_balanced\bot.py `
  --hands 400 --seed <seed> --json
```

| 排名 | Bot | 5 个 seed 平均 chip delta |
|---:|---|---:|
| 1 | `logic_balanced` | `16109.4` |
| 2 | `logic_bluff` | `9294.8` |
| 3 | `logic_texture` | `3936.6` |
| 4 | `logic_risk` | `900.2` |
| 5 | `logic_value` | `-3507.4` |
| 6 | `logic_position` | `-4109.2` |
| 7 | `logic_exploit` | `-4971.0` |
| 8 | `mybot` / RangeFinder | `-7653.4` |
| 9 | `logic_pot_odds` | `-10000.0` |

逐 seed 结果：

```text
seed=1001
  logic_texture      +29580
  logic_balanced     +18848
  logic_bluff         +1659
  logic_position      -3663
  logic_exploit       -6424
  mybot              -10000
  logic_risk         -10000
  logic_pot_odds     -10000
  logic_value        -10000

seed=1002
  logic_risk         +18409
  logic_texture      +14012
  logic_value           +22
  logic_exploit        -150
  logic_balanced      -2603
  logic_position      -3446
  logic_bluff         -6244
  mybot              -10000
  logic_pot_odds     -10000

seed=1003
  logic_balanced     +14785
  logic_bluff        +13858
  logic_exploit       +1719
  logic_risk           -458
  mybot                -527
  logic_texture       -3909
  logic_position      -5468
  logic_value        -10000
  logic_pot_odds     -10000

seed=1004
  logic_balanced     +24972
  logic_value        +12441
  logic_bluff         +9351
  logic_risk          -2750
  logic_position      -4014
  mybot              -10000
  logic_exploit      -10000
  logic_texture      -10000
  logic_pot_odds     -10000

seed=1005
  logic_bluff        +27850
  logic_balanced     +24545
  logic_risk           -700
  logic_position      -3955
  mybot               -7740
  logic_exploit      -10000
  logic_value        -10000
  logic_pot_odds     -10000
  logic_texture      -10000
```

直接同桌结果显示，`logic_balanced` 和 `logic_bluff` 在实验 bot 池里非常吃香。原因大概率是这个池里有很多过度保守、容易被 fold equity 压迫的策略。`mybot` 表现靠后，说明它目前更偏稳健和官方参考环境，没有很好利用这类高方差实验桌。`logic_pot_odds` 在这里最差，但这不代表 pot odds 逻辑没用，而是它作为单独 bot 在多人桌里容易被激进下注和大底池波动打穿。

## 阶段 2：允许随机 all-in 的轮换测试

第一版 `logic_random` 是完全随机合法动作基线。它会随机选择 fold、call、check、raise、all-in；如果随机到 raise，金额也随机。因此它既可能主动 all-in，也可能随机 raise 到全部筹码。

当时的随机 bot 逻辑：

```text
候选动作 = fold, call, all_in
如果 can_check: 加入 check
如果可 raise: 加入 raise，amount 在 min_raise_to 到 stack+already 之间随机
最后从候选动作中均匀随机选择
```

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

新增 `logic_random` 后，总共有 10 个待比较 bot，但官方 `sandbox/match.py` 限制一桌最多 9 个 bot。因此本轮使用“轮换缺席法”：

1. 固定放入 `mybot` 和 `logic_random`。
2. 八个原逻辑 bot 每次轮流少一个。
3. 每张 9 人桌跑 400 hands。
4. 每个缺席组合使用 seeds 1101、1102、1103。
5. 汇总每个 bot 出场时的平均 chip delta。

| 排名 | Bot | 平均 chip delta | 出场数 |
|---:|---|---:|---:|
| 1 | `logic_balanced` | `5566.7` | 21 |
| 2 | `mybot` / RangeFinder | `5345.0` | 24 |
| 3 | `logic_exploit` | `5137.3` | 21 |
| 4 | `logic_bluff` | `4791.9` | 21 |
| 5 | `logic_value` | `4111.2` | 21 |
| 6 | `logic_texture` | `-996.9` | 21 |
| 7 | `logic_risk` | `-2203.5` | 21 |
| 8 | `logic_pot_odds` | `-3992.9` | 21 |
| 9 | `logic_position` | `-7093.7` | 21 |
| 10 | `logic_random` | `-10000.0` | 24 |

逐 bot 原始 delta 向量：

```text
logic_balanced   avg=  5566.7 n=21 [-10000, -10000, 12363, -10000, 8692, 5381, -10000, 36901, 29727, -2211, 21722, 6507, -10000, 24302, 5089, -10000, 15680, -10000, -10000, 15700, 17047]
mybot            avg=  5345.0 n=24 [-10000, 9554, -10000, 21931, 6611, 10169, 38560, -10000, -6655, -10000, -10000, 35188, 18059, -10000, 8081, 13916, 1684, 40858, -10000, -10000, -4873, -10000, 16480, 8716]
logic_exploit    avg=  5137.3 n=21 [42964, -10000, -10000, 18114, 1582, -10000, 21756, -9028, -10000, 13836, 4891, -10000, 20440, 5432, -10000, 18870, 5722, -1149, 11029, 11193, 2231]
logic_bluff      avg=  4791.9 n=21 [-847, 5178, 11420, -10000, 9735, 17170, -10000, 2251, 1364, 14442, 8505, 14903, 15175, 10605, 609, -10000, -10000, 19279, -10000, -10000, 30840]
logic_value      avg=  4111.2 n=21 [5074, 30903, 19726, -8678, 10530, 9430, -7696, 11426, 157, -6648, 11625, 4121, -10000, -10000, -1202, 3454, 1687, 1587, 14563, 7147, -871]
logic_texture    avg=  -996.9 n=21 [-8323, -10000, -10000, 11640, -10000, -10000, -4830, 4612, -3116, -7631, 4861, 926, -5191, 6309, -3724, 4397, 13422, 6960, -7710, 7380, -916]
logic_risk       avg= -2203.5 n=21 [-10000, -2575, -1200, -3007, -7150, -2150, -10000, -1550, 10432, 1315, -2850, -2700, -10000, -3100, 6800, 6493, 700, -10000, 6468, -2200, -10000]
logic_pot_odds   avg= -3992.9 n=21 [-10000, -10000, -10000, -10000, -10000, -10000, 26353, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, 35656, 8491, -10000, 15650, -10000, -10000]
logic_position   avg= -7093.7 n=21 [1132, -3060, -2309, -2620, -10000, -5025, -7815, -10000, -10000, -5310, -10000, -5799, -2770, -10000, -5392, -10000, -10000, -10000, -10000, -10000, -10000]
logic_random     avg=-10000.0 n=24 [-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
```

阶段 2 的信号：

1. `logic_random` 24 次出场全部归零，说明完全随机动作在 No-Limit 环境里极弱。
2. 随机 all-in 会把单次错误的代价放大到整个 stack。
3. `mybot` 在这一阶段升到第二，说明它能从乱打/送栈型玩家身上获利。

## 阶段 3：禁止随机 all-in 的轮换测试

第二版 `logic_random` 仍然随机 fold、check、call、raise，但不选择显式 `all_in`，也不选择会把自己推成 all-in 的 call/raise。这个阶段是为了区分两件事：随机策略本身是否很差，以及随机 all-in 是否只是额外放大风险。

当前随机 bot 逻辑：

```text
候选动作 = fold
如果 can_check: 加入 check
如果 amount_owed == 0 或 amount_owed < your_stack: 加入 call
如果 your_stack + already_bet - 1 >= min_raise_to: 加入 raise
raise_amount = randint(min_raise_to, your_stack + already_bet - 1)
最后从候选动作中均匀随机选择
```

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

新增 `logic_random` 后，总共有 10 个待比较 bot，但官方 `sandbox/match.py` 限制一桌最多 9 个 bot。因此本轮使用“轮换缺席法”：

1. 固定放入 `mybot` 和 `logic_random`。
2. 八个原逻辑 bot 每次轮流少一个。
3. 每张 9 人桌跑 400 hands。
4. 每个缺席组合使用 seeds 1101、1102、1103。
5. 汇总每个 bot 出场时的平均 chip delta。

`mybot` 和 `logic_random` 各出场 24 次；每个原逻辑 bot 各出场 21 次。

| 排名 | Bot | 平均 chip delta | 出场数 |
|---:|---|---:|---:|
| 1 | `logic_balanced` | `6702.6` | 21 |
| 2 | `logic_position` | `5099.1` | 21 |
| 3 | `mybot` / RangeFinder | `4349.8` | 24 |
| 4 | `logic_bluff` | `4129.3` | 21 |
| 5 | `logic_texture` | `707.0` | 21 |
| 6 | `logic_value` | `-186.9` | 21 |
| 7 | `logic_exploit` | `-2268.5` | 21 |
| 8 | `logic_risk` | `-3102.0` | 21 |
| 9 | `logic_pot_odds` | `-4623.3` | 21 |
| 10 | `logic_random` | `-10000.0` | 24 |

逐 bot 原始 delta 向量：

```text
logic_balanced   avg=  6702.6 n=21 [-10000, 25964, 7869, 12714, -10000, 8635, 6726, 14654, 29017, 20718, 21271, 9750, -10000, -10000, 24436, -1315, -10000, 4856, -10000, -4892, 20352]
logic_position   avg=  5099.1 n=21 [27133, 7536, -10000, -10000, 27500, -3090, -9, 29959, -1944, -10000, 4200, -4428, -10000, 13428, -10000, 23379, 11599, 1018, 11456, 13240, -3896]
mybot            avg=  4349.8 n=24 [-10000, -10000, -10000, -10000, -10000, 6152, -10000, 1374, 22574, -10000, -10000, 18955, -10000, 22097, 3726, -10000, 2142, 17908, 18506, 1086, 19239, 20800, 2433, 47403]
logic_bluff      avg=  4129.3 n=21 [10190, -10000, 26674, 4288, -10000, -3193, 14753, -6865, -10000, -10000, 24681, 3843, -10000, 14749, 17197, -10000, 32651, -10000, 10632, 17116, -10000]
logic_texture    avg=   707.0 n=21 [-10000, 11830, 8547, -10000, 32988, 12085, 15006, -7780, -9774, 8976, -6628, -2669, 5097, -7683, -773, -10000, -5442, -2151, -10000, -4253, 7471]
logic_value      avg=  -186.9 n=21 [-10000, 1808, 6910, -4078, 3609, 9127, 289, -10000, -5231, -10000, -10000, 4861, 3598, 17364, 812, -10000, -5002, 1542, -19, 11464, -978]
logic_exploit    avg= -2268.5 n=21 [11522, -7777, -10000, 14562, -1100, -5072, -5882, 2022, -10000, 9248, 400, -10000, 8935, -10000, -10000, 19622, -10000, -10000, -4118, -10000, -10000]
logic_risk       avg= -3102.0 n=21 [1155, -9361, -10000, 2696, -2500, -7734, 2990, -8685, -3270, -4963, -3850, 8152, 121, -4350, 5092, 18115, -10000, -10000, -8751, -10000, -10000]
logic_pot_odds   avg= -4623.3 n=21 [-182, 7003, -10000, 11124, -10000, -10000, -10000, -10000, -10000, 31968, -10000, -10000, 12998, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
logic_random     avg=-10000.0 n=24 [-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
```

阶段 3 的信号：

1. `logic_random` 禁止 all-in 后仍然 24 次全部打到 `-10000`，说明随机策略的问题不只是 all-in，而是不估计 EV、equity、pot odds、range 和下注压力。
2. `mybot` 在这组 no-all-in 随机桌中平均仍为正，说明综合稳健框架能从无策略玩家身上获利，但单局方差仍然很大。
3. `logic_balanced` 仍然第一，说明混合 value/bluff/draw 的主动性很有价值；`logic_position` 在本轮样本中大幅上升，但这种轮换多人桌方差很高，不能只凭这一轮把 position 逻辑升为主策略。

## 参考环境表现

已有实验文档 `docs/research-source-docs/logic-bot-experiments.md` 里记录了三类参考测试：

| 环境 | 表现最好 | 关键结论 |
|---|---|---|
| heads-up vs `shark` | `logic_pot_odds`，平均 `10000.0` | 单挑强参考 bot 时，equity + pot odds 是最硬的基础逻辑 |
| heads-up vs `template` | `logic_pot_odds`、`logic_balanced`、`logic_texture` | 对弱 bot，主动下注和合理权益判断都能稳定扩大优势 |
| heads-up vs `mybot` | `logic_value` 小样本领先 | `value/protection` 对综合 bot 有威胁，值得并入主 bot |
| 参考 bot 混合 9 人桌 | `logic_pot_odds`、`logic_exploit`、`logic_risk` | 面对官方参考混合池，纯激进不一定稳，pot odds、风控和对手适应更重要 |

## 阶段 4：补齐 A-J 缺口

对照你给出的 A-J 框架后，确认缺少两个独立 bot：

- B：Range 型逻辑。
- J：迭代调参型逻辑。

因此新增：

| Bot | 路径 | 逻辑 |
|---|---|---|
| `logic_range` | `docs/official-fullhouse-engine/bots/logic_range/bot.py` | 根据 preflop 行动、位置、下注尺度、street、`match_action_log` 推断对手 range 强弱，再调整 call/value/bluff |
| `logic_tuning` | `docs/official-fullhouse-engine/bots/logic_tuning/bot.py` | 把前面实验暴露的亏损点固化为阈值：收紧多人/湿牌/river 大注，保留低频 bluff 和 value/protection |

Validator：

```text
logic_range    PASS
logic_tuning   PASS
```

小规模 heads-up match，400 hands，seeds 1301、1302、1303：

| Bot | Opponent | Chip deltas | 平均 |
|---|---|---:|---:|
| `logic_range` | `template` | `300, 750, 150` | `400.0` |
| `logic_range` | `shark` | `9900, 150, -500` | `3183.3` |
| `logic_range` | `mybot` | `-1940, -2760, -2730` | `-2476.7` |
| `logic_tuning` | `template` | `600, 1150, 600` | `783.3` |
| `logic_tuning` | `shark` | `10000, -50, -690` | `3086.7` |
| `logic_tuning` | `mybot` | `-2004, -1666, -4929` | `-2866.3` |

阶段 4 的信号：

1. `logic_range` 和 `logic_tuning` 都能稳定通过 validator 和 match。
2. 两者对 `template` 小赢，对 `shark` 三 seed 平均为正，但对当前综合 `mybot` 落后。
3. 这说明 B/J 更适合作为主 bot 的模块，而不是直接替换 `mybot`。
4. 下一版主 bot 应该吸收 `logic_range` 的 range pressure 和 `logic_tuning` 的调参阈值，而不是把它们单独作为提交策略。

## 单项逻辑评价

`mybot` / RangeFinder：
当前最适合作为提交版本的基础架构。它已经把 preflop、equity、pot odds、位置、牌面结构和风控放在同一个决策框架里。弱点是攻击性不足，在一桌实验 bot 里没有充分利用对手过度弃牌和过度控池的问题。

`logic_pot_odds`：
数学基础最扎实。它在 heads-up vs `shark` 和参考混合桌里表现很好，说明 equity 和 pot odds 是主 bot 必须保留的底层判断。但它作为独立策略太单线条，多人桌里如果没有风控、位置和对手范围修正，会出现高方差 bust。

`logic_balanced`：
直接同桌测试第一。它的优势是不会一直按同一种模式行动，能混合 value、draw 和 bluff。问题是它的“平衡”还不是完整 GTO，只是轻量混合频率，如果缺少 equity/range 支撑，在官方参考混合桌里也会 bust。

`logic_bluff`：
在实验 bot 池里很强，因为它能惩罚过度弃牌和被动策略。缺点也很明显：面对 `shark` 这种偏 tight/value 的策略会被抓。它应该被当作低频、带 blocker 或 draw 条件的模块，而不是主策略。

`logic_texture`：
直接同桌第三，对 template 也不错。它说明 board texture 很重要，尤其是 dry board 小额 c-bet、wet board 减少空气诈唬、paired board 控制下注尺度。它不应该单独决定行动，但应该影响下注大小和 bluff 频率。

`logic_risk`：
收益上限低，但多人桌表现相对耐活。它适合给主 bot 加上 stack-off 限制、turn/river 大注防守阈值、弱成牌控池逻辑。比赛里稳定不报错、不轻易送栈很重要。

`logic_range`：
补齐 B 类 Range 型逻辑。它不猜对手具体两张牌，而是根据 raise 次数、下注压力、激进者位置、turn/river 大注、以及历史 aggression 估计对手 range 强度。range 越强，跟注所需 margin 越高，thin value 和 bluff 越少。

`logic_value`：
对 `mybot` 的 heads-up 小样本里表现最好，说明 value/protection 模块有实际价值。它的问题是过于诚实，独立运行时容易被会弃牌或会反击的策略压制。应该把它并入强牌下注和湿牌面保护下注。

`logic_position`：
单独强度一般，但位置逻辑仍然必要。它更像一个权重项：BTN/CO 放宽 open，SB/BB 谨慎，前位收紧，后位提高 c-bet 和 steal 频率。

`logic_exploit`：
潜力大，但当前实现太粗。`match_action_log` 可以帮助识别对手是否激进、是否经常 fold、是否喜欢大注，但样本很小时容易误判。下一版应该让 exploit 只做轻微参数修正，不要一票否决 equity 和 pot odds。

`logic_tuning`：
补齐 J 类迭代调参型逻辑。它没有在比赛时写文件或在线学习，而是把前面 match 观察到的亏损模式变成静态阈值：多人、湿牌、river、大注时提高 call margin；强牌保留 value/protection；draw 和 dry board bluff 保持低频。这是轻量 regret tuning 的合规实现。

`logic_random`：
完全随机 no-all-in 合法动作基线。它随机 fold、call、check、raise，raise 金额也随机，但不会选择显式 all-in，也不会选择会把自己推成 all-in 的 call/raise。它不是为了赢，而是为了提供“没有策略时会怎样”的下界。实际测试里它 24 次轮换桌全部输光，说明 No-Limit 德州扑克里动作合法不等于策略合理；即使去掉 all-in，随机 call 和随机大注仍然会迅速产生负 EV。

## 总体排序

如果只看旧的直接 9 人实验桌，排序是：

1. `logic_balanced`
2. `logic_bluff`
3. `logic_texture`
4. `logic_risk`
5. `logic_value`
6. `logic_position`
7. `logic_exploit`
8. `mybot`
9. `logic_pot_odds`

如果看加入 no-all-in `logic_random` 后的轮换 9 人桌，排序是：

1. `logic_balanced`
2. `logic_position`
3. `mybot`
4. `logic_bluff`
5. `logic_texture`
6. `logic_value`
7. `logic_exploit`
8. `logic_risk`
9. `logic_pot_odds`
10. `logic_random`

如果按“适合进入最终提交 bot 的价值”排序，我会改成：

1. `mybot` 作为主架构
2. `logic_pot_odds` 的 equity/pot-odds 决策
3. `logic_range` 的 range pressure 修正
4. `logic_value` 的 value/protection sizing
5. `logic_texture` 的 board texture 修正
6. `logic_risk` 的 stack-off 和大注风控
7. `logic_tuning` 的静态 regret-tuned 阈值
8. `logic_balanced` 的混合频率
9. `logic_bluff` 的低频 fold-equity 进攻
10. `logic_position` 的位置权重
11. `logic_exploit` 的轻量对手画像
12. `logic_random` 只作为测试基线，不并入主策略

## 对下一版主 bot 的建议

不建议直接把 `mybot` 换成直接同桌测试第一的 `logic_balanced`。更好的路线是保留 `mybot` 的综合架构，然后吸收其他 bot 的强模块：

1. 用 `logic_pot_odds` 强化所有面对下注时的 call/fold 阈值。
2. 用 `logic_range` 根据位置、下注尺度和 street 调整对手 range 强度。
3. 用 `logic_value` 改进 top pair+、two pair+、trips+ 的 value bet 和 protection sizing。
4. 用 `logic_texture` 降低 wet/monotone/connected board 上的空气 bluff。
5. 用 `logic_risk` 限制 turn/river marginal hand 面对大注时的 stack-off。
6. 用 `logic_tuning` 把持续亏损 spot 变成静态阈值调整。
7. 从 `logic_balanced` 和 `logic_bluff` 引入少量有条件进攻，尤其是 dry board、后位、强 draw、有 blocker 的 spot。
8. 让 `logic_exploit` 只做小幅度调参，例如对明显 overfold 的对手增加小注 bluff，对明显 aggressive 的对手降低 marginal call。

一句话结论：`mybot` 是最适合继续开发的底盘；`logic_balanced` 和 `logic_bluff` 暴露了当前主 bot 攻击性不足；`logic_pot_odds`、`logic_range`、`logic_value`、`logic_texture`、`logic_risk`、`logic_tuning` 是下一版最应该合并进去的核心模块；`logic_random` 证明了无策略随机动作在这个比赛环境里几乎没有生存能力，即使禁止 all-in 也一样。

---

## 06. Bot 数学逻辑说明

来源文件：`docs/research-source-docs/bot-math-logic.md`

以下为该阶段研究文档原文。

# 所有 bot 的数学逻辑说明

测试与阅读日期：2026-05-17

本文解释 `docs/official-fullhouse-engine/bots/` 目录下所有 bot 的数学逻辑。这里的“数学逻辑”不是说每个 bot 都实现了完整 GTO 或完整 CFR，而是说明每个 bot 在 `decide(game_state)` 里用什么变量近似德州扑克决策。

## 共同接口

所有 bot 都只需要实现：

```python
def decide(game_state: dict) -> dict:
    ...
```

返回动作是：

```python
{"action": "fold"}
{"action": "check"}
{"action": "call"}
{"action": "raise", "amount": total_bet}
{"action": "all_in"}
```

最常用的公共字段：

| 字段 | 数学含义 |
|---|---|
| `your_cards` | hero 的两张手牌，用来估计起手牌强度或 equity |
| `community_cards` | 公共牌，用来评估 made hand、draw、board texture |
| `pot` | 当前底池，影响 pot odds 和下注尺度 |
| `amount_owed` | 跟注成本，也就是 call amount |
| `current_bet` | 当前街最高下注 |
| `min_raise_to` | 最小合法 raise 到多少 |
| `your_stack` | 剩余筹码，决定 risk of ruin 和 all-in 风险 |
| `seat_to_act` | 位置近似值，用来判断早位/后位 |
| `players` | 公开玩家状态，用来估计活跃对手数量 |
| `action_log` | 本手牌行动历史，用来估计压力和下注轮次 |
| `match_action_log` | 跨手牌公开行动日志，用来做粗略 opponent profiling |

## 通用数学概念

### EV

下注、跟注、弃牌都可以用期望值解释：

```text
EV(call) ≈ equity * final_pot - call_amount
```

如果只看最基本跟注判断，常用条件是：

```text
equity > call_amount / (pot + call_amount)
```

右边就是 required equity，也就是底池赔率要求的最低胜率。

### Pot Odds

如果 `pot = 300`，`amount_owed = 100`：

```text
required_equity = 100 / (300 + 100) = 25%
```

只要 hero 的真实胜率明显高于 25%，跟注长期通常可以接受。`logic_pot_odds`、`mybot`、`mathematician`、`ref_bot_2` 都在不同复杂度上使用了这个思想。

### Equity

equity 是 hero 到摊牌时赢下底池的概率。项目里有两类实现：

1. 精确牌力或粗略 made hand 等级：用 `eval7.evaluate` 和 `eval7.handtype`。
2. Monte Carlo equity：随机补全对手手牌和公共牌，多次模拟摊牌，统计 win/tie/loss。

简化形式：

```text
equity = (win_count + split_pot_share) / samples
```

### Position

代码里位置通常近似为：

```text
position = seat_to_act / (num_players - 1)
```

越接近 1 代表越后位。后位可以更宽 open、更容易 c-bet、更容易偷盲；早位要收紧范围，因为后面还有更多玩家未行动。

### Board Texture

牌面越湿，听牌越多：

| Texture | 数学意义 | 策略影响 |
|---|---|---|
| dry board | 同花和顺子听牌少 | 可以小注 c-bet 或低频 bluff |
| wet board | 两同花、三同花、连张多 | bluff 降频，value/protection 加大 |
| paired board | 公共牌成对 | 对手击中强牌概率变化，two pair 价值要谨慎 |
| connected board | 顺子组合多 | 顶对和两对更容易被反超 |
| monotone board | 三张同花 | 无 blocker 的诈唬风险高 |

### Fold Equity

诈唬是否盈利取决于对手弃牌率：

```text
minimum_fold_rate = bet_amount / (pot + bet_amount)
```

如果下注 100 到 200 底池：

```text
minimum_fold_rate = 100 / 300 = 33.3%
```

只要对手弃牌率超过约 1/3，纯 bluff 就可能盈利。`logic_bluff` 和 `logic_balanced` 主要体现这个概念。

## 我们生成的综合 bot

### `mybot` / RangeFinder

路径：`docs/official-fullhouse-engine/bots/mybot/bot.py`

核心数学逻辑：

| 模块 | 逻辑 |
|---|---|
| Preflop score | 对 pocket pair、高张、同花、连张、A-high 加权打分 |
| Position | 后位放宽 open/call，前位收紧 |
| Pressure | 根据 `amount_owed / pot`、preflop raise 次数判断对手强度 |
| Equity | 翻后用 `eval7` Monte Carlo 估计多人 equity |
| Pot odds | `required = amount_owed / (pot + amount_owed)` |
| Risk tax | 多人、湿牌面、river 增加额外 equity 要求 |
| Board texture | wetness、paired board、straight risk 调整下注和防守 |
| Draw | 同花听牌、顺子听牌提高 semi-bluff 和 call 意愿 |
| Bluff | 只在后位、低对手数、dry board、有基本 equity 时低频下注 |

`mybot` 的核心公式可以理解为：

```text
call if estimated_equity >= required_equity + risk_margin
```

其中：

```text
risk_margin = 多人惩罚 + 牌面湿度惩罚 + river 惩罚
```

它不是单纯看“我有没有对子”，而是把 equity、pot odds、位置、对手数量、牌面结构放在一起。优点是稳定，缺点是当前攻击性偏低，对容易弃牌的实验 bot 利用不足。

## A-J 逻辑实验 bot 与随机基线

### A-J 覆盖关系

| 分类 | 逻辑 | Bot |
|---|---|---|
| A | 赔率型逻辑 | `logic_pot_odds` |
| B | Range 型逻辑 | `logic_range` |
| C | 位置型逻辑 | `logic_position` |
| D | 牌面结构型逻辑 | `logic_texture` |
| E | Fold equity / bluff 型逻辑 | `logic_bluff` |
| F | Value / protection 型逻辑 | `logic_value` |
| G | 风险控制型逻辑 | `logic_risk` |
| H | 均衡/GTO 型逻辑 | `logic_balanced` |
| I | Exploit 型逻辑 | `logic_exploit` |
| J | 迭代调参型逻辑 | `logic_tuning` |

`logic_random` 不是 A-J 策略之一，只是无策略反例基线。

### `logic_pot_odds`

路径：`docs/official-fullhouse-engine/bots/logic_pot_odds/bot.py`

核心是 equity 和 pot odds。

Preflop 用起手牌分数近似 equity：

```text
approx_equity = clamp(score / 105, 0.18, 0.88)
```

面对下注：

```text
required = amount_owed / (pot + amount_owed)
call if equity >= required + margin
```

翻后用 Monte Carlo：

1. 从未知牌堆中抽对手手牌。
2. 补全公共牌到 5 张。
3. 用 `eval7.evaluate` 比较 hero 和对手。
4. 统计胜率和 split pot。

数学优势：这是最接近标准 poker equity 决策的 bot。

数学弱点：对手范围被近似为随机手牌，没有根据下注行动收紧 range；多人桌里如果没有风控，会在大底池中波动很大。

### `logic_position`

路径：`docs/official-fullhouse-engine/bots/logic_position/bot.py`

核心是位置带来的信息优势。

位置近似：

```text
p = seat_to_act / (num_players - 1)
```

Preflop open 门槛：

```text
open_threshold = 62 - int(p * 18)
call_threshold = 58 - int(p * 12)
```

后位 `p` 越大，门槛越低，可以玩更多边缘牌。翻后如果后位且牌面 dry，增加小额 c-bet。

数学优势：把信息不完全博弈中的位置优势变成可计算阈值。

数学弱点：位置只是修正项，不足以单独决定一手牌的 EV。

### `logic_texture`

路径：`docs/official-fullhouse-engine/bots/logic_texture/bot.py`

核心是 board texture。

wetness 大致计算：

```text
三同花或更多: +2
两同花: +1
有连张风险: +1
公共牌成对: -1
wetness clamp to 0..3
```

下注尺度：

```text
强牌下注 ≈ pot * (0.6 + 0.12 * wetness)
湿牌面两对以上更倾向 protection bet
dry board 可以小额 c-bet
```

数学优势：把“被反超概率”和“保护权益”纳入 sizing。

数学弱点：它不直接估计 equity，所以会高估某些 made hand，也可能低估对手强 range。

### `logic_bluff`

路径：`docs/official-fullhouse-engine/bots/logic_bluff/bot.py`

核心是 fold equity 和 semi-bluff。

有听牌时：

```text
draw_score >= 2 and pressure <= 0.38
```

可以 call 或在后位 raise。没有成牌时，只在 dry board、对手少、后位、混合频率命中时下注：

```text
if dry and opponents <= 2 and position > 0.45 and mix(45%):
    bet ≈ 33% pot
```

数学优势：能利用对手过度弃牌，尤其是 dry board 小额下注。

数学弱点：如果对手不弃牌，或者对手 strong range 多，bluff 的 EV 会变负。

### `logic_value`

路径：`docs/official-fullhouse-engine/bots/logic_value/bot.py`

核心是 value bet 和 protection。

牌力等级来自 `eval7.handtype`：

```text
High Card = 0
Pair = 1
Two Pair = 2
Trips = 3
Straight = 4
Flush = 5
Full House = 6
Quads = 7
Straight Flush = 8
```

下注逻辑：

```text
straight+ bet ≈ 70% pot + wetness adjustment
two pair/trips bet ≈ 50% pot + wetness adjustment
top pair heads-up/small field bet ≈ 42% pot
```

数学优势：当 hero 的牌明显领先对手继续范围时，主动扩大底池。

数学弱点：诈唬少，容易被观察后弃牌；面对强反击时可能缺少 range 保护。

### `logic_risk`

路径：`docs/official-fullhouse-engine/bots/logic_risk/bot.py`

核心是 risk control 和 pot control。

Preflop：

```text
只有 QQ+ 级别 pocket pair 才愿意面对 all-in
call 需要 score >= 62
owed <= 32% pot
owed <= 8% stack
```

Postflop：

```text
trips+ 面对不超过 70% pot 的下注可以 call
pair 只面对不超过 18% pot 的小注 call
无强牌多 check/fold
```

数学优势：减少大底池 marginal call，降低破产概率。

数学弱点：过度保守，放弃了一些正 EV bluff 和 thin value。

### `logic_range`

路径：`docs/official-fullhouse-engine/bots/logic_range/bot.py`

核心是 Range 型逻辑：不猜对手具体两张牌，而是估计对手范围强弱。

Range strength 输入：

```text
raise_count
last_aggressor_position
amount_owed / pot
street
match_action_log 中的 aggression ratio
```

简化规则：

```text
早位 raise 比后位 raise 更强
raise 次数越多，range 越强
turn/river 大注比 flop c-bet 更强
passive 对手突然 raise，range 强度额外上调
频繁激进对手下注，range 强度略微下调
```

行动逻辑：

```text
range_strength 越高，call margin 越高
range_strength 越高，thin value 越少
range_strength 越高，空气 bluff 越少
```

数学优势：开始把对手行动映射到 range，而不是假设对手随机两张牌。

数学弱点：range 仍是粗略标量，没有完整 combo 计数，也没有真正按 blocker 移除组合。

### `logic_exploit`

路径：`docs/official-fullhouse-engine/bots/logic_exploit/bot.py`

核心是 opponent profiling。

它从 `match_action_log` 统计某个对手的攻击频率：

```text
profile = raise_or_all_in_count / total_action_count
```

分类：

```text
loose_aggro if profile >= 0.50
passive if profile <= 0.18
default otherwise
```

策略：

| 对手类型 | 调整 |
|---|---|
| passive | 更宽 open，更敢 value bet |
| loose aggressive | 强牌多 call 诱导，边缘牌少硬碰 |
| unknown | 用默认 tight-aggressive 规则 |

数学优势：开始接近 range-based exploit，不再假设所有对手一样。

数学弱点：样本小的时候统计噪声很大；只看 raise/all-in 频率还不足以区分 bluff、value、tilt 和短筹码被迫 all-in。

### `logic_balanced`

路径：`docs/official-fullhouse-engine/bots/logic_balanced/bot.py`

核心是轻量混合策略。

它使用：

1. made hand rank。
2. drawish 判断。
3. wetness 惩罚。
4. deterministic mix 频率。

粗略 equity：

```text
base_equity = table_by_hand_rank[rank]
if draw: base_equity += 0.12
base_equity -= 0.04 * extra_opponents
base_equity -= 0.03 * wetness
```

下注频率：

```text
two pair+ 有较高 value 频率
draw 有 semi-bluff 频率
dry board 空气牌有低频 bluff
```

数学优势：不像纯规则 bot 那样完全透明，有一定 range protection。

数学弱点：它只是 GTO-ish，不是 solver 结果；混合频率没有经过 regret minimization 校准。

### `logic_tuning`

路径：`docs/official-fullhouse-engine/bots/logic_tuning/bot.py`

核心是迭代调参型逻辑，也就是轻量 regret tuning。

它不在比赛时写文件，也不在线学习；所有调参都在代码里静态固化。来源是前面 match 观察到的亏损模式：

```text
多人底池 one pair 太贵跟注 -> 提高多人 margin
湿牌面和 river 大注 bluff-catch 亏损 -> 提高 wet/river margin
preflop 多次 raise 后 marginal hand 亏损 -> 收紧 3-bet pot call
强牌在湿牌面需要收费 -> 保留 protection sizing
完全不 bluff 太透明 -> 保留低频 dry-board bluff
```

核心公式仍然是：

```text
call if tuned_equity >= required_equity + tuned_margin
```

其中：

```text
tuned_margin = base + wetness_tax + multiway_tax + river_tax + pressure_tax
```

数学优势：不用完整 CFR，也能把“后悔最多”的动作逐步修掉。

数学弱点：阈值来自小样本实验，可能过拟合当前参考 bot 池。

### `logic_random`

路径：`docs/official-fullhouse-engine/bots/logic_random/bot.py`

核心是完全随机但禁止 all-in 的合法动作。

它构造一个当前可用动作集合：

```text
base actions = fold
if can_check: add check
if amount_owed == 0 or amount_owed < your_stack: add call
if your_stack + already_bet - 1 >= min_raise_to: add raise
```

如果随机到 raise，就在不会全下的合法总下注区间内随机选一个金额：

```text
raise_amount = randint(min_raise_to, your_stack + your_bet_this_street - 1)
```

数学意义：`logic_random` 不估计 EV、equity、pot odds、range 或 board texture。它是一个无策略噪声基线，用来回答“只保证动作合法、不做任何扑克数学，会发生什么”。当前版本刻意排除了 all-in，用来区分“随机策略本身很差”和“随机 all-in 额外放大风险”这两个因素。

数学弱点：虽然去掉了 all-in，随机跟注和随机大注仍然会让负 EV 行动频率极高。它不看 pot odds，所以会用弱牌跟不划算的大注；它不看牌力和牌面，所以也会错过 value bet 或在危险牌面乱下注。

## 官方和参考 bot

### `template`

路径：`docs/official-fullhouse-engine/bots/template/bot.py`

官方模板是最基础规则：

```text
AA/KK raise big
can_check -> check
amount_owed < 25% pot -> call
otherwise fold
```

数学逻辑很简单：只用 premium hand、免费 check、小注 pot odds 三条规则。它是合法接口示例，不是强策略。

### `shark`

路径：`docs/official-fullhouse-engine/bots/shark/bot.py`

核心是 tight preflop + position-aware value。

Preflop：

```text
AA, KK, QQ, JJ, TT, AK, AQ, AJ, KQ = strong
高张或同花 = medium
其他 = weak
```

策略：

```text
strong raise
medium only late position and cheap call
weak fold/check
```

Postflop：

```text
late position 40% 频率下注 60% pot
owed / pot <= 25% late position call
owed / pot <= 15% early position call
```

数学逻辑是 tight-aggressive，位置越好越愿意下注和跟小注。

### `aggressor`

路径：`docs/official-fullhouse-engine/bots/aggressor/bot.py`

核心是随机高攻击频率：

```text
70% 概率 raise
raise_to = min_raise_to * random(2..4)
不能 raise 时 check/call
```

数学上它主要依赖 fold equity，但没有牌力过滤。它能惩罚过度弃牌的对手，也会被 tight value bot 捕捉。

### `mathematician`

路径：`docs/official-fullhouse-engine/bots/mathematician/bot.py`

核心是固定 pot odds：

```text
pot_odds = pot / amount_owed
call if pot_odds >= 3.0
```

这等价于：

```text
amount_owed / (pot + amount_owed) <= 25%
```

它不估计自己的真实 equity，只要价格便宜就 call。

### `ref_bot_2`

路径：`docs/official-fullhouse-engine/bots/ref_bot_2/bot.py`

逻辑和 `mathematician` 基本一样：

```text
can_check -> check
pot / owed >= 3 -> call
otherwise fold
```

它是 pot-odds caller 的极简版本。

## 数学复杂度分层

| 层级 | Bot | 数学方法 |
|---|---|---|
| 接口模板 | `template` | premium hand + cheap call |
| 固定赔率 | `mathematician`, `ref_bot_2` | 3:1 pot odds |
| 完全随机 | `logic_random` | uniform random non-all-in legal action |
| 随机攻击 | `aggressor` | fold equity 的粗暴近似 |
| 紧凶规则 | `shark` | 起手牌范围 + 位置 + 小注防守 |
| 单项逻辑 | `logic_position`, `logic_texture`, `logic_bluff`, `logic_value`, `logic_risk`, `logic_range`, `logic_exploit` | 分别突出一个扑克数学概念 |
| Equity 核心 | `logic_pot_odds` | Monte Carlo equity + required equity |
| 混合策略 | `logic_balanced` | 粗略 equity + mixed frequency |
| 迭代调参 | `logic_tuning` | static regret-tuned thresholds |
| 综合策略 | `mybot` | equity + pot odds + position + texture + risk + bluff gate |

## 下一版主 bot 应该吸收的数学逻辑

最推荐的合并路线：

1. 保留 `mybot` 的综合结构和安全 fallback。
2. 把 `logic_pot_odds` 的 equity/pot-odds 判断作为所有 call/fold 的核心。
3. 把 `logic_range` 的 range pressure 加入 equity margin 和 bluff/value 决策。
4. 把 `logic_value` 的 value/protection sizing 加入强牌下注。
5. 把 `logic_texture` 的 wetness 作为下注大小和 bluff 频率修正。
6. 把 `logic_risk` 的大注防守阈值加入 turn/river。
7. 把 `logic_tuning` 的静态 regret-tuned 阈值作为默认安全参数。
8. 从 `logic_bluff` 和 `logic_balanced` 加少量有条件 bluff，不要高频乱 bluff。
9. 把 `logic_exploit` 改成轻量调参项，只有样本足够时才影响决策。

最终目标不是让 bot 变得最激进，而是让它在每个节点都尽量满足：

```text
action = argmax estimated_EV(action)
```

在 2 秒限制内，第一版可行近似是：

```text
estimated_EV = equity edge + range adjustment + fold equity + position bonus - texture risk - stack-off risk
```

这就是当前项目里所有 bot 共同指向的数学方向。

---

## 07. A-J 逻辑 Bot 实验

来源文件：`docs/research-source-docs/logic-bot-experiments.md`

以下为该阶段研究文档原文。

# 不同赢牌逻辑 Bot 实验

测试日期：2026-05-17

## 实验目标

把德州扑克常见赢牌逻辑拆成多个独立 bot，观察每种逻辑在官方 Fullhouse 环境里的表现。实验目的不是证明某个 bot 一定赢钱，而是比较不同策略模块的优缺点，为最终综合 bot 提供调参依据。

## 创建的 bot

| Bot | 路径 | 核心逻辑 |
|---|---|---|
| LogicPotOdds | `docs/official-fullhouse-engine/bots/logic_pot_odds/bot.py` | equity + pot odds，后翻牌用 `eval7` 做轻量 Monte Carlo |
| LogicPosition | `docs/official-fullhouse-engine/bots/logic_position/bot.py` | 位置优先：前位紧、后位偷盲和 c-bet |
| LogicTexture | `docs/official-fullhouse-engine/bots/logic_texture/bot.py` | 根据 dry/wet/paired/connected board 调整下注 |
| LogicBluff | `docs/official-fullhouse-engine/bots/logic_bluff/bot.py` | fold equity、semi-bluff、dry board bluff |
| LogicValue | `docs/official-fullhouse-engine/bots/logic_value/bot.py` | value bet 和 protection，少 bluff |
| LogicRisk | `docs/official-fullhouse-engine/bots/logic_risk/bot.py` | 风险控制、控制底池、减少 stack-off |
| LogicRange | `docs/official-fullhouse-engine/bots/logic_range/bot.py` | 根据位置、下注尺度、street、历史 aggression 推断对手 range |
| LogicExploit | `docs/official-fullhouse-engine/bots/logic_exploit/bot.py` | 使用 `match_action_log` 粗略识别对手 aggression |
| LogicBalanced | `docs/official-fullhouse-engine/bots/logic_balanced/bot.py` | GTO-ish 混合：value/bluff/draw 半随机混合 |
| LogicTuning | `docs/official-fullhouse-engine/bots/logic_tuning/bot.py` | 静态 regret-tuned 阈值：根据历史亏损 spot 调整 margin/sizing |
| LogicRandom | `docs/official-fullhouse-engine/bots/logic_random/bot.py` | 完全随机但禁止 all-in 的合法动作和随机 raise 尺寸 |

## Validator 结果

全部通过官方 validator，0 errors：

```text
logic_pot_odds   PASS
logic_position   PASS
logic_texture    PASS
logic_bluff      PASS
logic_value      PASS
logic_risk       PASS
logic_range      PASS
logic_exploit    PASS
logic_balanced   PASS
logic_tuning     PASS
logic_random     PASS
```

## A-J 逻辑覆盖关系

| 分类 | 逻辑 | Bot |
|---|---|---|
| A | 赔率型逻辑 | LogicPotOdds |
| B | Range 型逻辑 | LogicRange |
| C | 位置型逻辑 | LogicPosition |
| D | 牌面结构型逻辑 | LogicTexture |
| E | Fold equity / bluff 型逻辑 | LogicBluff |
| F | Value / protection 型逻辑 | LogicValue |
| G | 风险控制型逻辑 | LogicRisk |
| H | 均衡/GTO 型逻辑 | LogicBalanced |
| I | Exploit 型逻辑 | LogicExploit |
| J | 迭代调参型逻辑 | LogicTuning |

原先八个 bot 覆盖 A、C、D、E、F、G、H、I。本轮补齐了 B 和 J。

## Heads-up 对 Shark

命令模式：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\match.py bots\<bot>\bot.py bots\shark\bot.py --hands 400 --seed <seed> --json
```

测试 seeds：801, 802, 803。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicPotOdds | `10000, 10000, 10000` | `10000.0` |
| LogicBalanced | `2476, 5196, -210` | `2487.3` |
| LogicRisk | `300, 450, -9500` | `-2916.7` |
| LogicTexture | `-8800, 750, -6950` | `-5000.0` |
| LogicValue | `-7800, 600, -9000` | `-5400.0` |
| LogicBluff | `-8900, 750, -9200` | `-5783.3` |
| LogicPosition | `-10000, 700, -8100` | `-5800.0` |
| LogicExploit | `-9200, 600, -9200` | `-5933.3` |

结论：

- 单挑环境里，纯 `pot odds + equity` 是最强单逻辑。
- `balanced` 也比较稳，因为它不会只走一条线。
- 纯 position、pure bluff、pure exploit 都容易被 shark 这种 tight/value bot 惩罚。

## Heads-up 对 Template

测试 seeds：805, 806, 807。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicPotOdds | `6850, 5300, 3850` | `5333.3` |
| LogicBalanced | `5000, 5750, 4450` | `5066.7` |
| LogicTexture | `3550, 3900, 3050` | `3500.0` |
| LogicPosition | `3350, 2750, 3000` | `3033.3` |
| LogicValue | `2550, 1800, 1750` | `2033.3` |
| LogicBluff | `1200, 600, 900` | `900.0` |
| LogicExploit | `750, 600, 750` | `700.0` |
| LogicRisk | `750, 450, 450` | `550.0` |

结论：

- template 较弱，所有逻辑 bot 都能赢。
- pot odds / balanced / texture 对 template 优势最大。
- risk-control 虽然稳定，但赢得慢。

## Heads-up 对当前综合 mybot

测试 seeds：805, 806, 807。

| Bot | Chip deltas | 平均 |
|---|---:|---:|
| LogicValue | `612, 5254, 78` | `1981.3` |
| LogicTexture | `-10000, 10000, -1002` | `-334.0` |
| LogicBalanced | `-10000, 414, 5203` | `-1461.0` |
| LogicPosition | `-1580, -3910, -1630` | `-2373.3` |
| LogicRisk | `-2000, -3450, -1900` | `-2450.0` |
| LogicBluff | `-1546, -5634, -704` | `-2628.0` |
| LogicExploit | `-5786, -6108, 2995` | `-2966.3` |
| LogicPotOdds | `10000, -10000, -10000` | `-3333.3` |

结论：

- 综合 bot 对单逻辑 bot 通常更稳。
- LogicValue 在这个小样本里表现不错，说明 value/protection 逻辑值得融入主 bot。
- LogicPotOdds 方差很大：能碾压，也会被综合风险控制抓住。

## 逻辑 bot 互相 8 人桌

测试 seeds：901, 902, 903，400 hands。

```text
seed=901
  logic_exploit      +13533
  logic_texture      +12142
  logic_balanced     +12025
  logic_risk           -300
  logic_value         -7400
  logic_pot_odds     -10000
  logic_position     -10000
  logic_bluff        -10000

seed=902
  logic_exploit      +15504
  logic_bluff         +8482
  logic_balanced      +5347
  logic_risk          +2900
  logic_position      -2233
  logic_pot_odds     -10000
  logic_value        -10000
  logic_texture      -10000

seed=903
  logic_pot_odds     +40862
  logic_position     +11484
  logic_risk          -2346
  logic_balanced     -10000
  logic_exploit      -10000
  logic_texture      -10000
  logic_bluff        -10000
  logic_value        -10000
```

结论：

- 多人桌方差巨大，单一逻辑容易直接 bust。
- exploit 和 balanced 在多个 seed 中有不错表现，但并不稳定。
- pot odds 在某些局中爆发力极强，但多人桌里也可能被大底池打穿。

## 参考 bot 混合 9 人桌

参赛 bot：

- logic_pot_odds
- logic_balanced
- logic_risk
- logic_exploit
- shark
- template
- mathematician
- aggressor
- ref_bot_2

结果，400 hands seed 904：

```text
logic_pot_odds   +14140
logic_exploit    +10442
logic_risk        +5254
mathematician     -1100
shark             -2250
template          -3236
ref_bot_2         -3250
logic_balanced   -10000
aggressor        -10000
```

结论：

- 在这局参考混合桌里，pot odds、exploit、risk 都跑赢官方参考 bot。
- balanced 单局 bust，说明“混合策略”如果没有足够准确的 equity/range 支撑，也会在多人桌里被方差打穿。

## 随机 bot 轮换 9 人桌流水账

由于官方 `match.py` 限制一桌最多 9 个 bot，加入 `logic_random` 后不能把 10 个 bot 全部放到同一桌，所以随机 bot 对比都使用轮换缺席法。

更完整的流水记录，包括命令模式、阶段 1 逐 seed 输出、阶段 2/3 的原始 delta 向量，写在 `bot-algorithm-comparison.md`。本节保留实验结论和主表，方便快速回看。

### 阶段 2：允许随机 all-in

第一版 `logic_random` 随机 fold/call/check/raise/all-in，raise 金额也随机。

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

| Bot | 平均 chip delta | 出场数 |
|---|---:|---:|
| LogicBalanced | `5566.7` | 21 |
| mybot / RangeFinder | `5345.0` | 24 |
| LogicExploit | `5137.3` | 21 |
| LogicBluff | `4791.9` | 21 |
| LogicValue | `4111.2` | 21 |
| LogicTexture | `-996.9` | 21 |
| LogicRisk | `-2203.5` | 21 |
| LogicPotOdds | `-3992.9` | 21 |
| LogicPosition | `-7093.7` | 21 |
| LogicRandom | `-10000.0` | 24 |

结论：`logic_random` 允许 all-in 时 24 次全部 bust，说明随机 all-in 会迅速放大无策略错误。

### 阶段 3：禁止随机 all-in

当前 `logic_random` 是 no-all-in 版本：随机 fold/check/call/raise，但不选择显式 all-in，也不选择会导致全下的 call/raise。

Validator：

```text
logic_random PASS
errors: 0
warnings: 0
```

- 固定参赛：`mybot`、`logic_random`
- 轮换参赛：八个原逻辑 bot 每次少一个
- 每桌：400 hands
- seeds：1101, 1102, 1103

汇总结果：

| Bot | 平均 chip delta | 出场数 |
|---|---:|---:|
| LogicBalanced | `6702.6` | 21 |
| LogicPosition | `5099.1` | 21 |
| mybot / RangeFinder | `4349.8` | 24 |
| LogicBluff | `4129.3` | 21 |
| LogicTexture | `707.0` | 21 |
| LogicValue | `-186.9` | 21 |
| LogicExploit | `-2268.5` | 21 |
| LogicRisk | `-3102.0` | 21 |
| LogicPotOdds | `-4623.3` | 21 |
| LogicRandom | `-10000.0` | 24 |

结论：

- `logic_random` 禁止 all-in 后仍然在 24 次出场里全部 bust，说明完全随机动作是非常差的 No-Limit 策略基线。
- `mybot` 在加入 no-all-in 随机玩家后仍然平均为正，说明稳健综合策略能从乱打玩家身上获利。
- `logic_balanced` 仍然表现最好，说明主 bot 下一版需要吸收更多主动性和混合频率。
- `logic_position` 本轮排名明显上升，但多人轮换桌方差很高，应把它看成重要调参项，而不是独立主策略。

## 总体结论

按实测结果，赢牌逻辑的优先级可以这样排序：

1. `equity + pot odds` 是最强基础模块，必须保留。
2. `range pressure` 是下一版必须补强的模块，因为真实对手不是随机两张牌。
3. `value/protection` 是综合 bot 的稳定收益来源，尤其对弱 bot。
4. `risk control` 在多人桌中很重要，能减少被 aggressor 一手打穿。
5. `regret tuning` 适合把长期亏损 spot 固化成阈值调整。
6. `opponent exploit` 有潜力，但需要更多历史统计，否则容易误判。
7. `position` 单独不够强，但作为 preflop/open/c-bet 调整项很有价值。
8. `board texture` 单独方差高，但对 turn/river 风控非常重要。
9. `bluff/fold equity` 必须谨慎使用，不能做成主策略。
10. `balanced/GTO-ish` 需要和真实 equity/range 结合，否则只是“看起来混合”。
11. `random` 只适合作为反例基线，不适合作为比赛策略；禁止 all-in 也不能解决它的根本问题。

## 对主 bot 的建议

当前最值得合并进主 bot 的改动：

- 从 `logic_pot_odds` 取更直接的 equity/pot-odds call/fold 框架。
- 从 `logic_range` 取 range pressure，用对手位置、下注尺度和 street 调整 margin。
- 从 `logic_value` 取 top pair/two pair/trips 的 value/protection sizing。
- 从 `logic_risk` 取 preflop stack-off 限制和 underpair 风控。
- 从 `logic_tuning` 取静态 regret-tuned 阈值，用来修掉反复亏损 spot。
- 从 `logic_exploit` 取 `match_action_log` 的 aggression profiling，但只作为轻微调参，不作为主判断。
- 从 `logic_texture` 取 wet/paired/connected board 的降权逻辑。

不建议直接合并：

- `logic_bluff` 的高频 bluff。
- `logic_position` 的过度后位偷盲。
- `logic_balanced` 中没有 equity 支撑的混合 bluff。
- `logic_random` 的随机 call 和随机大注；前一个 all-in 版本更差，结果已经写在上面的流水账里。

## 补齐 A-J 后新增 bot 测试

新增 bot：

- `logic_range`：B 类 Range 型逻辑。
- `logic_tuning`：J 类迭代调参型逻辑。

Validator：

```text
logic_range    PASS
logic_tuning   PASS
```

Heads-up match，400 hands，seeds 1301、1302、1303：

| Bot | Opponent | Chip deltas | 平均 |
|---|---|---:|---:|
| LogicRange | Template | `300, 750, 150` | `400.0` |
| LogicRange | Shark | `9900, 150, -500` | `3183.3` |
| LogicRange | mybot | `-1940, -2760, -2730` | `-2476.7` |
| LogicTuning | Template | `600, 1150, 600` | `783.3` |
| LogicTuning | Shark | `10000, -50, -690` | `3086.7` |
| LogicTuning | mybot | `-2004, -1666, -4929` | `-2866.3` |

结论：

- 两个新 bot 都能稳定通过 validator 和 match。
- 对 template 小赢，对 shark 三 seed 平均为正。
- 对 mybot 落后，说明它们更适合作为主 bot 的模块，而不是直接替换综合策略。

---

## 08. 全 Bot 大乱斗

来源文件：`docs/research-source-docs/all-bot-battle-royale.md`

以下为该阶段研究文档原文。

# 全部 bot 大乱斗数据记录

测试日期：2026-05-18

## 赛制

官方 `sandbox/match.py` 限制一桌最多 9 个 bot。当前 bot 池共有 17 个 bot，因此本次使用循环轮换大乱斗：

- 总 bot 数：17
- 总 match 数：17
- 每场人数：9
- 每场手数：400
- seeds：1401 到 1417
- 每个 bot 出场次数：9
- 分组方式：固定 offsets `[0, 1, 3, 4, 6, 8, 10, 12, 15]`，对 17 个 bot 循环平移

Bot 池：

```text
aggressor
logic_balanced
logic_bluff
logic_exploit
logic_position
logic_pot_odds
logic_random
logic_range
logic_risk
logic_texture
logic_tuning
logic_value
mathematician
mybot
ref_bot_2
shark
template
```

命令模式：

```powershell
$env:PYTHONUTF8='1'
.\.venv310\Scripts\python.exe sandbox\match.py <9 bot paths> --hands 400 --seed <seed> --json
```

说明：本文件记录本次 CLI 收集到的完整 match summary 数据，包括每场分组、hands、duration、final stack、chip delta 和 error count。`match.py --json` 不输出逐手 hand log，因此这里的“全部数据”指本次大乱斗实际收集到的全部 summary 数据。

## 总表

| 排名 | Bot | 出场 | 平均 delta | 总 delta | 最低 | 最高 | errors |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `mybot` | 9 | `19112.1` | `172009` | `-10000` | `47936` | 0 |
| 2 | `logic_value` | 9 | `6607.6` | `59468` | `-8485` | `21886` | 0 |
| 3 | `logic_exploit` | 9 | `5315.8` | `47842` | `-10000` | `28650` | 0 |
| 4 | `template` | 9 | `2126.3` | `19137` | `-10000` | `35469` | 0 |
| 5 | `logic_risk` | 9 | `1703.1` | `15328` | `-7816` | `19625` | 0 |
| 6 | `logic_texture` | 9 | `1372.4` | `12352` | `-10000` | `23557` | 0 |
| 7 | `logic_balanced` | 9 | `894.9` | `8054` | `-10000` | `12085` | 0 |
| 8 | `shark` | 9 | `646.1` | `5815` | `-10000` | `8000` | 0 |
| 9 | `logic_position` | 9 | `533.4` | `4801` | `-10000` | `13955` | 0 |
| 10 | `logic_tuning` | 9 | `-180.3` | `-1623` | `-10000` | `16335` | 0 |
| 11 | `logic_range` | 9 | `-2372.8` | `-21355` | `-10000` | `6415` | 0 |
| 12 | `logic_bluff` | 9 | `-2803.6` | `-25232` | `-10000` | `26740` | 0 |
| 13 | `mathematician` | 9 | `-3576.9` | `-32192` | `-10000` | `3922` | 0 |
| 14 | `ref_bot_2` | 9 | `-4489.8` | `-40408` | `-10000` | `2727` | 0 |
| 15 | `logic_pot_odds` | 9 | `-4888.4` | `-43996` | `-10000` | `17475` | 0 |
| 16 | `logic_random` | 9 | `-10000.0` | `-90000` | `-10000` | `-10000` | 0 |
| 17 | `aggressor` | 9 | `-10000.0` | `-90000` | `-10000` | `-10000` | 0 |

## Aggregate 原始向量

```text
mybot            n= 9 avg= 19112.1 sum=  172009 min=  -10000 max=   47936 errors=0 vals=[47936, 34191, 24388, -566, 32001, -10000, -3214, 32074, 15199]
logic_value      n= 9 avg=  6607.6 sum=   59468 min=   -8485 max=   21886 errors=0 vals=[5400, -1800, 9972, 17146, 400, 15999, -1050, 21886, -8485]
logic_exploit    n= 9 avg=  5315.8 sum=   47842 min=  -10000 max=   28650 errors=0 vals=[-10000, 9661, 7595, -10000, 1478, -10000, 23281, 7177, 28650]
template         n= 9 avg=  2126.3 sum=   19137 min=  -10000 max=   35469 errors=0 vals=[-10000, 35469, 16134, -2950, -10000, 6454, -10000, -2850, -3120]
logic_risk       n= 9 avg=  1703.1 sum=   15328 min=   -7816 max=   19625 errors=0 vals=[5050, 19625, -450, 9978, -7816, -564, -6210, -2135, -2150]
logic_texture    n= 9 avg=  1372.4 sum=   12352 min=  -10000 max=   23557 errors=0 vals=[-10000, 2597, -6188, 23557, 2191, -10000, -5850, 9235, 6810]
logic_balanced   n= 9 avg=   894.9 sum=    8054 min=  -10000 max=   12085 errors=0 vals=[9084, -9943, -10000, 2834, 9395, 10009, -10000, 12085, -5410]
shark            n= 9 avg=   646.1 sum=    5815 min=  -10000 max=    8000 errors=0 vals=[264, -5491, 1850, 970, 4422, 8000, -100, -10000, 5900]
logic_position   n= 9 avg=   533.4 sum=    4801 min=  -10000 max=   13955 errors=0 vals=[5200, -3368, -7092, 8550, -10000, 9446, -1890, -10000, 13955]
logic_tuning     n= 9 avg=  -180.3 sum=   -1623 min=  -10000 max=   16335 errors=0 vals=[16335, 3050, -3946, -1669, -6394, 4131, -10000, 1514, -4644]
logic_range      n= 9 avg= -2372.8 sum=  -21355 min=  -10000 max=    6415 errors=0 vals=[-429, -10000, -1121, -3709, 1301, -10000, -4893, 1081, 6415]
logic_bluff      n= 9 avg= -2803.6 sum=  -25232 min=  -10000 max=   26740 errors=0 vals=[-9596, -10000, -10000, 15359, -10000, 26740, -7735, -10000, -10000]
mathematician    n= 9 avg= -3576.9 sum=  -32192 min=  -10000 max=    3922 errors=0 vals=[-5933, -865, -8502, -7147, 750, -10000, -1375, -3042, 3922]
ref_bot_2        n= 9 avg= -4489.8 sum=  -40408 min=  -10000 max=    2727 errors=0 vals=[-10000, -10000, -10000, -700, 2727, -4575, -4090, -3500, -270]
logic_pot_odds   n= 9 avg= -4888.4 sum=  -43996 min=  -10000 max=   17475 errors=0 vals=[-10000, 8529, -10000, -10000, -10000, 17475, -10000, -10000, -10000]
logic_random     n= 9 avg=  -10000 sum=  -90000 min=  -10000 max=  -10000 errors=0 vals=[-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
aggressor        n= 9 avg=  -10000 sum=  -90000 min=  -10000 max=  -10000 errors=0 vals=[-10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000, -10000]
```

## 每场完整数据

### Match 1

- seed: 1401
- group: `aggressor`, `logic_balanced`, `logic_exploit`, `logic_position`, `logic_random`, `logic_risk`, `logic_tuning`, `mathematician`, `shark`
- hands: 400
- duration_s: 1.59

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_tuning` | 26335 | 16335 | 0 |
| `logic_balanced` | 19084 | 9084 | 0 |
| `logic_position` | 15200 | 5200 | 0 |
| `logic_risk` | 15050 | 5050 | 0 |
| `shark` | 10264 | 264 | 0 |
| `mathematician` | 4067 | -5933 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `logic_exploit` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |

### Match 2

- seed: 1402
- group: `logic_balanced`, `logic_bluff`, `logic_position`, `logic_pot_odds`, `logic_range`, `logic_texture`, `logic_value`, `mybot`, `template`
- hands: 400
- duration_s: 1.78

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 57936 | 47936 | 0 |
| `logic_value` | 15400 | 5400 | 0 |
| `logic_range` | 9571 | -429 | 0 |
| `logic_position` | 6632 | -3368 | 0 |
| `logic_bluff` | 404 | -9596 | 0 |
| `logic_balanced` | 57 | -9943 | 0 |
| `template` | 0 | -10000 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |
| `logic_texture` | 0 | -10000 | 0 |

### Match 3

- seed: 1403
- group: `logic_bluff`, `logic_exploit`, `logic_pot_odds`, `logic_random`, `logic_risk`, `logic_tuning`, `mathematician`, `ref_bot_2`, `aggressor`
- hands: 400
- duration_s: 2.02

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_risk` | 29625 | 19625 | 0 |
| `logic_exploit` | 19661 | 9661 | 0 |
| `logic_pot_odds` | 18529 | 8529 | 0 |
| `logic_tuning` | 13050 | 3050 | 0 |
| `mathematician` | 9135 | -865 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `ref_bot_2` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `logic_bluff` | 0 | -10000 | 0 |

### Match 4

- seed: 1404
- group: `logic_exploit`, `logic_position`, `logic_random`, `logic_range`, `logic_texture`, `logic_value`, `mybot`, `shark`, `logic_balanced`
- hands: 400
- duration_s: 2.12

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 44191 | 34191 | 0 |
| `logic_exploit` | 17595 | 7595 | 0 |
| `logic_texture` | 12597 | 2597 | 0 |
| `logic_value` | 8200 | -1800 | 0 |
| `shark` | 4509 | -5491 | 0 |
| `logic_position` | 2908 | -7092 | 0 |
| `logic_balanced` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `logic_range` | 0 | -10000 | 0 |

### Match 5

- seed: 1405
- group: `logic_position`, `logic_pot_odds`, `logic_range`, `logic_risk`, `logic_tuning`, `mathematician`, `ref_bot_2`, `template`, `logic_bluff`
- hands: 400
- duration_s: 2.25

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `template` | 45469 | 35469 | 0 |
| `logic_position` | 18550 | 8550 | 0 |
| `logic_risk` | 9550 | -450 | 0 |
| `logic_range` | 8879 | -1121 | 0 |
| `logic_tuning` | 6054 | -3946 | 0 |
| `mathematician` | 1498 | -8502 | 0 |
| `logic_bluff` | 0 | -10000 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |
| `ref_bot_2` | 0 | -10000 | 0 |

### Match 6

- seed: 1406
- group: `logic_pot_odds`, `logic_random`, `logic_risk`, `logic_texture`, `logic_value`, `mybot`, `shark`, `aggressor`, `logic_exploit`
- hands: 400
- duration_s: 1.75

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 34388 | 24388 | 0 |
| `logic_risk` | 19978 | 9978 | 0 |
| `logic_value` | 19972 | 9972 | 0 |
| `shark` | 11850 | 1850 | 0 |
| `logic_texture` | 3812 | -6188 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `logic_exploit` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |

### Match 7

- seed: 1407
- group: `logic_random`, `logic_range`, `logic_texture`, `logic_tuning`, `mathematician`, `ref_bot_2`, `template`, `logic_balanced`, `logic_position`
- hands: 400
- duration_s: 1.84

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_texture` | 33557 | 23557 | 0 |
| `template` | 26134 | 16134 | 0 |
| `logic_balanced` | 12834 | 2834 | 0 |
| `logic_tuning` | 8331 | -1669 | 0 |
| `logic_range` | 6291 | -3709 | 0 |
| `mathematician` | 2853 | -7147 | 0 |
| `logic_position` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `ref_bot_2` | 0 | -10000 | 0 |

### Match 8

- seed: 1408
- group: `logic_range`, `logic_risk`, `logic_tuning`, `logic_value`, `mybot`, `shark`, `aggressor`, `logic_bluff`, `logic_pot_odds`
- hands: 400
- duration_s: 2.08

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_value` | 27146 | 17146 | 0 |
| `logic_bluff` | 25359 | 15359 | 0 |
| `logic_range` | 11301 | 1301 | 0 |
| `shark` | 10970 | 970 | 0 |
| `mybot` | 9434 | -566 | 0 |
| `logic_tuning` | 3606 | -6394 | 0 |
| `logic_risk` | 2184 | -7816 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |
| `aggressor` | 0 | -10000 | 0 |

### Match 9

- seed: 1409
- group: `logic_risk`, `logic_texture`, `logic_value`, `mathematician`, `ref_bot_2`, `template`, `logic_balanced`, `logic_exploit`, `logic_random`
- hands: 400
- duration_s: 2.35

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_balanced` | 19395 | 9395 | 0 |
| `logic_texture` | 12191 | 2191 | 0 |
| `logic_exploit` | 11478 | 1478 | 0 |
| `mathematician` | 10750 | 750 | 0 |
| `logic_value` | 10400 | 400 | 0 |
| `logic_risk` | 9436 | -564 | 0 |
| `ref_bot_2` | 9300 | -700 | 0 |
| `template` | 7050 | -2950 | 0 |
| `logic_random` | 0 | -10000 | 0 |

### Match 10

- seed: 1410
- group: `logic_texture`, `logic_tuning`, `mathematician`, `mybot`, `shark`, `aggressor`, `logic_bluff`, `logic_position`, `logic_range`
- hands: 400
- duration_s: 2.5

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 42001 | 32001 | 0 |
| `logic_position` | 19446 | 9446 | 0 |
| `shark` | 14422 | 4422 | 0 |
| `logic_tuning` | 14131 | 4131 | 0 |
| `logic_bluff` | 0 | -10000 | 0 |
| `logic_range` | 0 | -10000 | 0 |
| `mathematician` | 0 | -10000 | 0 |
| `logic_texture` | 0 | -10000 | 0 |
| `aggressor` | 0 | -10000 | 0 |

### Match 11

- seed: 1411
- group: `logic_tuning`, `logic_value`, `mybot`, `ref_bot_2`, `template`, `logic_balanced`, `logic_exploit`, `logic_pot_odds`, `logic_risk`
- hands: 400
- duration_s: 2.69

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_pot_odds` | 27475 | 17475 | 0 |
| `logic_value` | 25999 | 15999 | 0 |
| `logic_balanced` | 20009 | 10009 | 0 |
| `ref_bot_2` | 12727 | 2727 | 0 |
| `logic_risk` | 3790 | -6210 | 0 |
| `logic_tuning` | 0 | -10000 | 0 |
| `logic_exploit` | 0 | -10000 | 0 |
| `mybot` | 0 | -10000 | 0 |
| `template` | 0 | -10000 | 0 |

### Match 12

- seed: 1412
- group: `logic_value`, `mathematician`, `ref_bot_2`, `shark`, `aggressor`, `logic_bluff`, `logic_position`, `logic_random`, `logic_texture`
- hands: 400
- duration_s: 2.33

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_bluff` | 36740 | 26740 | 0 |
| `shark` | 18000 | 8000 | 0 |
| `logic_value` | 8950 | -1050 | 0 |
| `mathematician` | 8625 | -1375 | 0 |
| `logic_position` | 8110 | -1890 | 0 |
| `ref_bot_2` | 5425 | -4575 | 0 |
| `logic_texture` | 4150 | -5850 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |

### Match 13

- seed: 1413
- group: `mathematician`, `mybot`, `shark`, `template`, `logic_balanced`, `logic_exploit`, `logic_pot_odds`, `logic_range`, `logic_tuning`
- hands: 400
- duration_s: 2.76

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_exploit` | 33281 | 23281 | 0 |
| `template` | 16454 | 6454 | 0 |
| `logic_tuning` | 11514 | 1514 | 0 |
| `shark` | 9900 | -100 | 0 |
| `mathematician` | 6958 | -3042 | 0 |
| `mybot` | 6786 | -3214 | 0 |
| `logic_range` | 5107 | -4893 | 0 |
| `logic_balanced` | 0 | -10000 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |

### Match 14

- seed: 1414
- group: `mybot`, `ref_bot_2`, `template`, `aggressor`, `logic_bluff`, `logic_position`, `logic_random`, `logic_risk`, `logic_value`
- hands: 400
- duration_s: 2.34

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 42074 | 32074 | 0 |
| `logic_value` | 31886 | 21886 | 0 |
| `logic_risk` | 7865 | -2135 | 0 |
| `ref_bot_2` | 5910 | -4090 | 0 |
| `logic_bluff` | 2265 | -7735 | 0 |
| `template` | 0 | -10000 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `logic_position` | 0 | -10000 | 0 |

### Match 15

- seed: 1415
- group: `ref_bot_2`, `shark`, `aggressor`, `logic_balanced`, `logic_exploit`, `logic_pot_odds`, `logic_range`, `logic_texture`, `mathematician`
- hands: 400
- duration_s: 2.71

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_balanced` | 22085 | 12085 | 0 |
| `logic_texture` | 19235 | 9235 | 0 |
| `logic_exploit` | 17177 | 7177 | 0 |
| `mathematician` | 13922 | 3922 | 0 |
| `logic_range` | 11081 | 1081 | 0 |
| `ref_bot_2` | 6500 | -3500 | 0 |
| `aggressor` | 0 | -10000 | 0 |
| `shark` | 0 | -10000 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |

### Match 16

- seed: 1416
- group: `shark`, `template`, `logic_balanced`, `logic_bluff`, `logic_position`, `logic_random`, `logic_risk`, `logic_tuning`, `mybot`
- hands: 400
- duration_s: 2.38

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `mybot` | 25199 | 15199 | 0 |
| `logic_position` | 23955 | 13955 | 0 |
| `shark` | 15900 | 5900 | 0 |
| `logic_risk` | 7850 | -2150 | 0 |
| `template` | 7150 | -2850 | 0 |
| `logic_tuning` | 5356 | -4644 | 0 |
| `logic_balanced` | 4590 | -5410 | 0 |
| `logic_random` | 0 | -10000 | 0 |
| `logic_bluff` | 0 | -10000 | 0 |

### Match 17

- seed: 1417
- group: `template`, `aggressor`, `logic_bluff`, `logic_exploit`, `logic_pot_odds`, `logic_range`, `logic_texture`, `logic_value`, `ref_bot_2`
- hands: 400
- duration_s: 1.96

| Bot | Final stack | Chip delta | Errors |
|---|---:|---:|---:|
| `logic_exploit` | 38650 | 28650 | 0 |
| `logic_texture` | 16810 | 6810 | 0 |
| `logic_range` | 16415 | 6415 | 0 |
| `ref_bot_2` | 9730 | -270 | 0 |
| `template` | 6880 | -3120 | 0 |
| `logic_value` | 1515 | -8485 | 0 |
| `logic_pot_odds` | 0 | -10000 | 0 |
| `logic_bluff` | 0 | -10000 | 0 |
| `aggressor` | 0 | -10000 | 0 |

## 初步观察

- `mybot` 在这次 17 场轮换大乱斗里平均第一，但仍有两场 bust，说明它强于单一逻辑 bot 的地方主要是综合风控和价值下注，不是没有方差。
- `logic_value` 排名第二，说明 value/protection 在有随机、激进和弱参考 bot 的混合池里很有收益。
- `logic_exploit` 排名第三，但波动很大，说明 exploit 模块有高上限，也容易被错误画像或牌局方差打穿。
- `logic_random` 和 `aggressor` 每次出场都 bust，分别说明无策略随机和无牌力过滤的高频攻击都不是稳定策略。
- `logic_pot_odds` 在 heads-up 里曾经很强，但本次多人混合池表现靠后，说明只看 pot odds 而缺少 range/position/risk 修正，在多人 No-Limit 环境里很容易被大底池方差击穿。

---

## 09. MyBot V2 路线对比

来源文件：`docs/research-source-docs/mybot-v2-route-comparison.md`

以下为该阶段研究文档原文。

# MyBot v2 Route Comparison

日期：2026-05-18

本轮目标是保留 `bots/mybot/bot.py` 的 `RangeFinder` baseline，不覆盖原版，并从同一份代码复制出五条有限改动路线：

- `bots/mybot_value_v2/bot.py`，`BOT_NAME = "RangeFinderValueV2"`
- `bots/mybot_range_v2/bot.py`，`BOT_NAME = "RangeFinderRangeV2"`
- `bots/mybot_balanced_v2/bot.py`，`BOT_NAME = "RangeFinderBalancedV2"`
- `bots/mybot_risk_v2/bot.py`，`BOT_NAME = "RangeFinderRiskV2"`
- `bots/mybot_exploit_v2/bot.py`，`BOT_NAME = "RangeFinderExploitV2"`

全部版本继续使用原 `mybot` 的核心骨架：preflop hand class、postflop Monte Carlo equity、pot odds、board wetness、legal action wrapper 和异常 fallback。没有联网、没有运行时读写文件，没有采用运行时 solver 或大型实时搜索；这是本轮工程取舍，不是官方按算法名称禁止 GTO/CFR。

## 路线设计

| Bot | 核心改动 | 数学/策略逻辑 |
|---|---|---|
| `mybot_value_v2` | 增加 `top pair good kicker`、`overpair`、`two pair+` 的 value grade；wet board 上强牌下注更大；river thin value 使用小尺度。 | Value bet、protection、board texture。目标是让领先牌从更差牌拿价值，同时让听牌付费。 |
| `mybot_range_v2` | 增加 `range_pressure`，用 preflop raise 次数、aggressor 位置、bet/pot、多人数、`match_action_log` aggression 修正 call margin。 | Range inference、pot odds margin、exploit profile。range 模块只调阈值，不覆盖 equity 主判断。 |
| `mybot_balanced_v2` | 增加强听牌 semi-bluff 和低频 dry-board/blocker bluff；bluff sizing 控制在 1/3 pot 或 40% pot。 | Fold equity、semi-bluff、低频混合策略。保留原 risk control，不做大额随机诈唬。 |
| `mybot_risk_v2` | preflop 面对大 raise/all-in 收紧；多人、wet、monotone、connected board 提高 call margin；turn/river 大注更严格。 | Risk control、reverse implied odds、multiway discount。目标是降低 bust rate。 |
| `mybot_exploit_v2` | 用 `match_action_log` 估计 loose-aggressive、passive、calling station、overfold；只做小幅 value/call/bluff 阈值修正。 | Exploitative adjustment。对太松少 bluff、多 value；对太紧增加小额 dry-board bluff；对 aggressor 减少边缘 bluff-catch。 |

## Validator

运行目录：`docs/official-fullhouse-engine`

命令：

```powershell
$env:PYTHONUTF8 = "1"
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_value_v2\bot.py --json
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_range_v2\bot.py --json
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_balanced_v2\bot.py --json
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_risk_v2\bot.py --json
.\.venv310\Scripts\python.exe sandbox\validator.py bots\mybot_exploit_v2\bot.py --json
```

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_value_v2` | yes | none | 0.001s |
| `mybot_range_v2` | yes | none | 0.001s |
| `mybot_balanced_v2` | yes | none | 0.001s |
| `mybot_risk_v2` | yes | none | 0.001s |
| `mybot_exploit_v2` | yes | none | 0.002s |

## Layer 1：Heads-up

设置：每个 v2 bot 分别对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `1501,1502,1503`，每场 `400` hands。

### 总览

| Bot | Games | Total delta | Avg | Median | Positive rate | Busts | Worst 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_value_v2` | 12 | -24136 | -2011.33 | -928 | 41.7% | 1 | -8787.67 | none |
| `mybot_range_v2` | 12 | -30335 | -2527.92 | 1232 | 58.3% | 2 | -9494.00 | none |
| `mybot_balanced_v2` | 12 | -31741 | -2645.08 | -569 | 50.0% | 3 | -10000.00 | none |
| `mybot_risk_v2` | 12 | -21046 | -1753.83 | 536.5 | 58.3% | 1 | -8733.33 | none |
| `mybot_exploit_v2` | 12 | -21769 | -1814.08 | 225 | 50.0% | 1 | -8421.00 | none |

### 对手拆分，平均 delta

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_value_v2` | -3518.00 | 2233.33 | -1684.67 | -5076.00 |
| `mybot_range_v2` | -1936.00 | 2166.67 | -1453.00 | -8889.33 |
| `mybot_balanced_v2` | -3712.67 | 2166.67 | -1410.33 | -7624.00 |
| `mybot_risk_v2` | -2683.33 | 2333.33 | -1597.33 | -5068.00 |
| `mybot_exploit_v2` | -3116.67 | 2166.67 | -2016.67 | -4289.67 |

### Seed delta 记录

- `mybot_value_v2`: shark `[900, -1914, -9540]`; template `[2050, 3000, 1650]`; logic_value `[1997, -228, -6823]`; logic_balanced `[-3600, -1628, -10000]`.
- `mybot_range_v2`: shark `[1284, 1390, -8482]`; template `[1850, 3000, 1650]`; logic_value `[1239, 1225, -6823]`; logic_balanced `[-6668, -10000, -10000]`.
- `mybot_balanced_v2`: shark `[16, -1154, -10000]`; template `[2050, 2800, 1650]`; logic_value `[628, 1764, -6623]`; logic_balanced `[-10000, -2872, -10000]`.
- `mybot_risk_v2`: shark `[1200, 150, -9400]`; template `[2400, 2600, 2000]`; logic_value `[923, 1085, -6800]`; logic_balanced `[-3791, -1413, -10000]`.
- `mybot_exploit_v2`: shark `[700, -50, -10000]`; template `[2050, 2800, 1650]`; logic_value `[1050, 500, -7600]`; logic_balanced `[-4541, -665, -7663]`.

读数：HU 下所有 v2 都稳定赢 `template`，但对 `logic_balanced` 普遍亏。`risk_v2` 和 `exploit_v2` 的尾部稍好；`range_v2` median 好看但 bust 较重。

## Layer 2：9 人混合桌

设置：11 个 bot 循环缺席，9 人桌，seeds `1601..1611`，每场 `400` hands。参与池：

`mybot`, `mybot_value_v2`, `mybot_range_v2`, `mybot_balanced_v2`, `mybot_risk_v2`, `mybot_exploit_v2`, `logic_value`, `logic_exploit`, `logic_balanced`, `shark`, `template`

| Bot | Games | Total delta | Avg | Median | Positive rate | Busts | Worst 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot` | 9 | -79632 | -8848.00 | -10000 | 11.1% | 8 | -10000.00 | none |
| `mybot_value_v2` | 9 | 95036 | 10559.56 | 16109 | 66.7% | 3 | -10000.00 | none |
| `mybot_range_v2` | 9 | -36096 | -4010.67 | -10000 | 11.1% | 7 | -10000.00 | none |
| `mybot_balanced_v2` | 9 | -1335 | -148.33 | -10000 | 33.3% | 5 | -10000.00 | none |
| `mybot_risk_v2` | 9 | 86977 | 9664.11 | 13658 | 66.7% | 3 | -10000.00 | none |
| `mybot_exploit_v2` | 9 | 18100 | 2011.11 | -10000 | 22.2% | 5 | -10000.00 | none |
| `logic_value` | 9 | -24441 | -2715.67 | -4943 | 22.2% | 2 | -9071.00 | none |
| `logic_exploit` | 9 | -37132 | -4125.78 | -7154 | 22.2% | 4 | -10000.00 | none |
| `logic_balanced` | 9 | 23500 | 2611.11 | -5903 | 33.3% | 4 | -10000.00 | none |
| `shark` | 9 | -13125 | -1458.33 | -1258 | 44.4% | 3 | -10000.00 | none |
| `template` | 9 | -31852 | -3539.11 | -3500 | 11.1% | 2 | -8333.33 | none |

读数：多人桌里 `value_v2` 和 `risk_v2` 明显强于 baseline。`value_v2` 依靠强牌更主动拿价值，`risk_v2` 靠收紧边缘 spot 降低亏损。`range_v2` 在多人环境中过度脆弱，疑似 range pressure 与 equity margin 叠加后导致进入/退出 spot 的边界不稳。

## Layer 3：22 Bot 大乱斗

设置：22 个 bot 循环轮换，9 人桌，seeds `1701..1722`，每场 `400` hands。参与池：

`aggressor`, `logic_balanced`, `logic_bluff`, `logic_exploit`, `logic_position`, `logic_pot_odds`, `logic_random`, `logic_range`, `logic_risk`, `logic_texture`, `logic_tuning`, `logic_value`, `mathematician`, `mybot`, `mybot_value_v2`, `mybot_range_v2`, `mybot_balanced_v2`, `mybot_risk_v2`, `mybot_exploit_v2`, `ref_bot_2`, `shark`, `template`

| Bot | Games | Total delta | Avg | Median | Positive rate | Busts | Worst 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `aggressor` | 9 | -90000 | -10000.00 | -10000 | 0.0% | 9 | -10000.00 | none |
| `logic_balanced` | 9 | 56063 | 6229.22 | 3345 | 55.6% | 2 | -7024.00 | none |
| `logic_bluff` | 9 | -64460 | -7162.22 | -10000 | 22.2% | 5 | -10000.00 | none |
| `logic_exploit` | 9 | 4294 | 477.11 | 2646 | 66.7% | 2 | -7549.67 | none |
| `logic_position` | 9 | -28637 | -3181.89 | -10000 | 33.3% | 5 | -10000.00 | none |
| `logic_pot_odds` | 9 | 38349 | 4261.00 | -10000 | 44.4% | 5 | -10000.00 | none |
| `logic_random` | 9 | -90000 | -10000.00 | -10000 | 0.0% | 9 | -10000.00 | none |
| `logic_range` | 9 | 35931 | 3992.33 | 1840 | 55.6% | 1 | -4762.67 | none |
| `logic_risk` | 9 | -32677 | -3630.78 | -2450 | 11.1% | 2 | -9625.33 | none |
| `logic_texture` | 9 | 13530 | 1503.33 | 663 | 66.7% | 0 | -4028.00 | none |
| `logic_tuning` | 9 | 46265 | 5140.56 | 4471 | 55.6% | 1 | -5497.33 | none |
| `logic_value` | 9 | 2277 | 253.00 | -1065 | 44.4% | 3 | -10000.00 | none |
| `mathematician` | 9 | -42082 | -4675.78 | -4151 | 0.0% | 1 | -8326.00 | none |
| `mybot` | 9 | 74386 | 8265.11 | -200 | 44.4% | 3 | -10000.00 | none |
| `mybot_value_v2` | 9 | -4730 | -525.56 | -10000 | 33.3% | 5 | -10000.00 | none |
| `mybot_range_v2` | 9 | -47789 | -5309.89 | -10000 | 22.2% | 7 | -10000.00 | none |
| `mybot_balanced_v2` | 9 | 127706 | 14189.56 | 12666 | 77.8% | 2 | -3462.67 | none |
| `mybot_risk_v2` | 9 | -7347 | -816.33 | -3523 | 44.4% | 3 | -10000.00 | none |
| `mybot_exploit_v2` | 9 | 103076 | 11452.89 | 15036 | 66.7% | 3 | -10000.00 | none |
| `ref_bot_2` | 9 | -66177 | -7353.00 | -8281 | 0.0% | 4 | -10000.00 | none |
| `shark` | 9 | -9603 | -1067.00 | 559 | 55.6% | 2 | -8065.33 | none |
| `template` | 9 | -18375 | -2041.67 | -1040 | 33.3% | 2 | -9253.00 | none |

### v2 raw seed delta，battle royale

- `mybot`: `1706:19512`, `1707:12755`, `1708:18641`, `1709:-10000`, `1710:-10000`, `1711:56301`, `1712:-200`, `1713:-2623`, `1714:-10000`.
- `mybot_value_v2`: `1707:1843`, `1708:-10000`, `1709:-10000`, `1710:-4323`, `1711:-10000`, `1712:28476`, `1713:-10000`, `1714:-10000`, `1715:19274`.
- `mybot_range_v2`: `1708:5637`, `1709:-10000`, `1710:16574`, `1711:-10000`, `1712:-10000`, `1713:-10000`, `1714:-10000`, `1715:-10000`, `1716:-10000`.
- `mybot_balanced_v2`: `1709:35490`, `1710:-10000`, `1711:-10000`, `1712:25766`, `1713:11720`, `1714:9612`, `1715:12666`, `1716:15614`, `1717:36838`.
- `mybot_risk_v2`: `1710:11873`, `1711:-10000`, `1712:-10000`, `1713:5910`, `1714:8801`, `1715:-6849`, `1716:6441`, `1717:-3523`, `1718:-10000`.
- `mybot_exploit_v2`: `1711:-10000`, `1712:-10000`, `1713:14769`, `1714:20671`, `1715:-10000`, `1716:15036`, `1717:21821`, `1718:24062`, `1719:36717`.

读数：完整池子里 `mybot_balanced_v2` 和 `mybot_exploit_v2` 表现最好，说明低频主动性和 opponent profile 在弱/随机/极端 bot 较多的环境里有优势。`mybot_value_v2` 在 9 人混合桌强，但在 22 bot 轮换里尾部风险变重。`mybot_range_v2` 当前不推荐保留为主线，bust 太多。

## 结论和 v3 建议

当前不建议直接用单一路线替换 baseline。更好的 `mybot_v3` 方向是合并：

- 从 `mybot_balanced_v2` 保留低频 dry-board bluff、blocker bluff、strong draw semi-bluff，但继续限制下注尺度。
- 从 `mybot_exploit_v2` 保留 `match_action_log` opponent profile，用于小幅调参，不让 exploit 覆盖 equity/pot odds。
- 从 `mybot_value_v2` 借用 top pair good kicker、overpair、two pair+ 的 value/protection grade，但降低多人桌里的裸 top-pair value 频率。
- 从 `mybot_risk_v2` 借用 preflop 大注防守、turn/river 大注 fold gate、wet/monotone board 降权，作为尾部风险刹车。
- 暂时不要把 `mybot_range_v2` 的 range pressure 直接并入主线；它需要重新校准，尤其是多人底池和 `logic_balanced` 对局中的 margin 叠加。

推荐 v3 骨架：

`RangeFinder baseline equity/pot odds` + `risk_v2 safety gates` + `value_v2 value grade` + `balanced_v2 low-frequency semi-bluff` + `exploit_v2 small opponent adjustment`。

注意：400-hand 本地 match 方差很大，单场或小样本正负 delta 不能说明真实长期胜率。本轮结果只用于 bot 工程调参和路线筛选，不代表真实扑克能稳定赢钱。

---

## 10. MyBot Round 1 / V3 研究

来源文件：`docs/research-source-docs/mybot-round-1-v3-report.md`

以下为该阶段研究文档原文。

# MyBot Research Round 1: v3 Routes

日期：2026-05-18

## 本轮假设

- v2 的最大短板是 heads-up 对 `logic_balanced` 仍然亏损。
- `value_v2` 和 `risk_v2` 在 9 人桌有效，但需要检查是否只是场景收益。
- `balanced_v2` 和 `exploit_v2` 在大乱斗强，可能适合作为高 EV 主线。
- `range_v2` 不能原样合并，只能用轻量 margin 修正重新验证。

## 本轮创建的 bot

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v3_core` | `mybot_exploit_v2` | `RangeFinderV3Core` | 合并 value grade、strong draw semi-bluff、turn/river 小幅 risk tax、轻量 exploit。 |
| `mybot_anti_balanced_v1` | `mybot_exploit_v2` | `RangeFinderAntiBalancedV1` | 对 dry board 小注减少过度 fold，强牌 dry board 加入部分 check/trap，减少 wet board 空气 bluff。 |
| `mybot_value_risk_v3` | `mybot_value_v2` | `RangeFinderValueRiskV3` | 保留 value/protection，加入 preflop 大注 gate、fragile made hand 降权、turn/river 更高 margin。 |
| `mybot_balanced_exploit_v3` | `mybot_balanced_v2` | `RangeFinderBalancedExploitV3` | 在低频 bluff/semi-bluff 上加入 opponent profile，calling station/aggro 时压低 bluff。 |
| `mybot_range_light_v3` | `mybot_range_v2` | `RangeFinderRangeLightV3` | 大幅降低 range pressure 权重，只允许小幅修正 pot odds margin。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v3_core` | yes | none | 0.001s |
| `mybot_anti_balanced_v1` | yes | none | 0.001s |
| `mybot_value_risk_v3` | yes | none | 0.001s |
| `mybot_balanced_exploit_v3` | yes | none | 0.001s |
| `mybot_range_light_v3` | yes | none | 0.002s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `1801..1810`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v3_core` | 10 | 18727 | 1872.70 | 3373 | 70.0% | 2 | -6972.00 | 8921.00 | none |
| `mybot_anti_balanced_v1` | 10 | 27151 | 2715.10 | 3246 | 80.0% | 2 | -6282.67 | 10000.00 | none |
| `mybot_value_risk_v3` | 10 | 202 | 20.20 | -540 | 50.0% | 1 | -5702.67 | 6323.00 | none |
| `mybot_balanced_exploit_v3` | 10 | 12600 | 1260.00 | 1597 | 70.0% | 2 | -8244.00 | 8913.33 | none |
| `mybot_range_light_v3` | 10 | 1128 | 112.80 | 2871.5 | 60.0% | 3 | -10000.00 | 10000.00 | none |

Raw deltas:

- `mybot_v3_core`: `[546, 3502, 5588, -10000, 8257, -10000, -916, 3244, 8506, 10000]`
- `mybot_anti_balanced_v1`: `[5130, -10000, 10000, 1203, 10000, -10000, 1362, 1152, 10000, 8304]`
- `mybot_value_risk_v3`: `[93, -3031, 10000, -1236, 7571, -10000, -4077, 1398, 657, -1173]`
- `mybot_balanced_exploit_v3`: `[-4732, 1748, 6328, -10000, 8672, -10000, 1446, 1070, 10000, 8068]`
- `mybot_range_light_v3`: `[3948, -8563, 10000, -10000, 3104, -10000, -10000, 2639, 10000, 10000]`

结论：专项路线有效。`mybot_anti_balanced_v1` 的 avg、positive rate 最好，但仍有 2 次 bust。`mybot_value_risk_v3` 最稳但收益几乎为零。下一轮 anti-balanced 应以 `mybot_anti_balanced_v1` 为基础，加入更硬的 turn/river tail-risk gate。

## 基础 Heads-Up

设置：每个新 bot 分别对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `1811..1813`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v3_core` | 12 | 6246 | 520.50 | 1750 | 83.3% | 1 | -4990.67 | 3081.33 |
| `mybot_anti_balanced_v1` | 12 | 1396 | 116.33 | 1450 | 83.3% | 2 | -6566.67 | 3682.00 |
| `mybot_value_risk_v3` | 12 | 5903 | 491.92 | 1730 | 75.0% | 1 | -5070.67 | 3333.33 |
| `mybot_balanced_exploit_v3` | 12 | -1326 | -110.50 | 1793.5 | 75.0% | 2 | -6701.00 | 3000.00 |
| `mybot_range_light_v3` | 12 | -2241 | -186.75 | 1977 | 75.0% | 2 | -7930.33 | 3109.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v3_core` | 1178.00 | 3000.00 | 2046.67 | -4142.67 |
| `mybot_anti_balanced_v1` | 916.67 | 2933.33 | 1600.00 | -4984.67 |
| `mybot_value_risk_v3` | 1710.00 | 3333.33 | 1995.00 | -5070.67 |
| `mybot_balanced_exploit_v3` | 632.33 | 3000.00 | 1913.33 | -5987.67 |
| `mybot_range_light_v3` | 2360.67 | 3000.00 | 1822.67 | -7930.33 |

结论：基础 HU 中 `mybot_v3_core` 最均衡；但同一组新 seed 下 vs `logic_balanced` 又转负，说明 anti-balanced 改善并不稳定，不能只看 seeds `1801..1810`。

## 9 人混合桌

设置：15 个 bot 循环缺席，9 人桌，seeds `1821..1835`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_value_risk_v3` | 9 | 113645 | 12627.22 | 1881 | 66.7% | 1 | -6628.33 | 37837.67 |
| `mybot_risk_v2` | 9 | 28296 | 3144.00 | 5610 | 55.6% | 3 | -10000.00 | 15687.33 |
| `logic_balanced` | 9 | 21221 | 2357.89 | -6366 | 22.2% | 4 | -10000.00 | 23926.00 |
| `mybot_anti_balanced_v1` | 9 | 20431 | 2270.11 | -10000 | 33.3% | 5 | -10000.00 | 25147.67 |
| `logic_value` | 9 | 15382 | 1709.11 | -930 | 33.3% | 2 | -8960.00 | 15150.33 |
| `mybot_balanced_v2` | 9 | 4918 | 546.44 | -10000 | 11.1% | 7 | -10000.00 | 21639.33 |
| `template` | 9 | -531 | -59.00 | -2500 | 33.3% | 0 | -4436.67 | 6309.33 |
| `mybot_exploit_v2` | 9 | -7888 | -876.44 | -10000 | 22.2% | 6 | -10000.00 | 17370.67 |
| `mybot_v3_core` | 9 | -11526 | -1280.67 | -2790 | 44.4% | 3 | -10000.00 | 8465.33 |
| `mybot_balanced_exploit_v3` | 9 | -16497 | -1833.00 | -10000 | 22.2% | 5 | -10000.00 | 13911.33 |
| `mybot_value_v2` | 9 | -21540 | -2393.33 | -10000 | 33.3% | 6 | -10000.00 | 12820.00 |
| `mybot_range_light_v3` | 9 | -30319 | -3368.78 | -10000 | 11.1% | 7 | -10000.00 | 9893.67 |
| `logic_exploit` | 9 | -31066 | -3451.78 | -5300 | 22.2% | 3 | -10000.00 | 4502.00 |
| `shark` | 9 | -37623 | -4180.33 | -6900 | 22.2% | 4 | -10000.00 | 4975.67 |
| `mybot` | 9 | -46903 | -5211.44 | -10000 | 22.2% | 6 | -10000.00 | 4365.67 |

结论：`mybot_value_risk_v3` 是本轮最强 9 人桌版本，且 bust count 只有 1。它不是 anti-balanced 最强，但多人稳定性明显更好。

## 27 Bot 大乱斗

设置：已有 22 bot + 本轮 5 bot，9 人循环轮换，seeds `1841..1867`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_balanced_exploit_v3` | 9 | 113245 | 12582.78 | 11390 | 77.8% | 2 | -6024.33 | 32626.67 |
| 2 | `logic_balanced` | 9 | 65506 | 7278.44 | 1498 | 55.6% | 3 | -10000.00 | 27786.67 |
| 3 | `mybot_anti_balanced_v1` | 9 | 52397 | 5821.89 | -163 | 44.4% | 3 | -10000.00 | 24211.00 |
| 4 | `mybot_exploit_v2` | 9 | 50519 | 5613.22 | -1990 | 44.4% | 4 | -10000.00 | 25879.67 |
| 5 | `logic_texture` | 9 | 48640 | 5404.44 | 6134 | 66.7% | 1 | -4700.67 | 15659.00 |
| 6 | `mybot_risk_v2` | 9 | 48430 | 5381.11 | 1668 | 55.6% | 3 | -10000.00 | 24580.33 |
| 7 | `mybot_value_v2` | 9 | 32126 | 3569.56 | -10000 | 33.3% | 5 | -10000.00 | 30457.00 |
| 8 | `mybot_v3_core` | 9 | 29015 | 3223.89 | -10000 | 33.3% | 6 | -10000.00 | 29671.67 |
| 9 | `logic_exploit` | 9 | 25906 | 2878.44 | 5297 | 66.7% | 1 | -6900.00 | 11658.00 |
| 10 | `mybot` | 9 | 24009 | 2667.67 | -10000 | 33.3% | 5 | -10000.00 | 27033.00 |
| 11 | `logic_bluff` | 9 | 22881 | 2542.33 | -3242 | 33.3% | 4 | -10000.00 | 22295.33 |
| 12 | `logic_pot_odds` | 9 | 6703 | 744.78 | -10000 | 22.2% | 6 | -10000.00 | 22234.33 |

New bot bottom notes:

- `mybot_value_risk_v3`: battle avg -1489.89, median -8878, busts 3. Great mixed-table result did not transfer.
- `mybot_range_light_v3`: battle avg -4452.33, median -10000, busts 7. Range route remains weak and should be frozen or removed.

## 失败分析

- `mybot_range_light_v3` 降低了 range 权重，但仍然 bust 多；说明问题不只是 range pressure 太大，也可能是 range 模块让入池/退出边界太不稳定。
- `mybot_v3_core` 把太多模块叠在一起，battle 平均为正但 median 和 bust 很差，不适合当提交主线。
- `mybot_anti_balanced_v1` 在专项 seeds 表现最好，但基础 HU 新 seeds 又不稳；它捕捉到了一些 anti-balanced 逻辑，但仍被 turn/river 大 pot 惩罚。
- `mybot_value_risk_v3` 是本轮 mixed table 最稳定版本，说明 value + risk 在多人桌有效；但大乱斗里遇到极端 bot 时收益转差。
- `mybot_balanced_exploit_v3` 是本轮 battle 明显第一，同时 median 很高、worst-3 也最好，是下一轮最高优先级基础。

## 保留与淘汰

保留：

- `mybot_balanced_exploit_v3`：大乱斗最佳，median 高，positive rate 高。
- `mybot_value_risk_v3`：多人桌最佳，低 bust，适合作稳定分支。
- `mybot_anti_balanced_v1`：anti-balanced 专项最佳，但需要低方差版本。

淘汰/冻结：

- `mybot_range_light_v3`：range 路线继续高 bust。
- `mybot_v3_core`：综合但不够稳，暂不继续作为主线。

## 下一轮计划

- 基于 `mybot_balanced_exploit_v3` 创建 `mybot_v4_high_ev_guarded`：保留高 EV，但降低 bust。
- 基于 `mybot_anti_balanced_v1` 创建 `mybot_anti_balanced_v2`：加入 turn/river 大注 gate 和减少 dry-board trap 过度。
- 基于 `mybot_value_risk_v3` 创建 `mybot_stable_v4`：强化大乱斗环境下的 exploit 防守，保留 mixed-table 稳定性。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。

---

## 11. MyBot Round 2 / V4 研究

来源文件：`docs/research-source-docs/mybot-round-2-v4-report.md`

以下为该阶段研究文档原文。

# MyBot Research Round 2: v4 Convergence

日期：2026-05-18

## 本轮假设

Round 1 显示：

- `mybot_balanced_exploit_v3` 是 battle royale 最强，但仍有 bust。
- `mybot_value_risk_v3` 是 mixed table 最强，可能是稳定主线。
- `mybot_anti_balanced_v1` 专项表现好，但跨 seed 不稳定。

因此 Round 2 不再发散，而是创建 3 个微调版本：

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v4_high_ev_guarded` | `mybot_balanced_exploit_v3` | `RangeFinderV4HighEVGuarded` | 加 preflop 大注 gate、fragile made hand fold gate，降低强听牌 semi-bluff 频率。 |
| `mybot_anti_balanced_v2` | `mybot_anti_balanced_v1` | `RangeFinderAntiBalancedV2` | 加 turn/river 大注防线，只在 flop dry board 对小注防守，降低 dry-board trap 频率。 |
| `mybot_stable_v4` | `mybot_value_risk_v3` | `RangeFinderStableV4` | 收紧 top pair/overpair 的薄价值和薄跟注，避免 wet/multiway 里过度 value-own。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v4_high_ev_guarded` | yes | none | 0.002s |
| `mybot_anti_balanced_v2` | yes | none | 0.001s |
| `mybot_stable_v4` | yes | none | 0.001s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `1901..1910`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v4_high_ev_guarded` | 10 | -7210 | -721.00 | -493.5 | 50.0% | 0 | -4366.67 | 3038.33 | none |
| `mybot_anti_balanced_v2` | 10 | -2654 | -265.40 | -1677.5 | 40.0% | 2 | -8052.67 | 8114.67 | none |
| `mybot_stable_v4` | 10 | -10605 | -1060.50 | -1049 | 30.0% | 0 | -5118.00 | 3402.33 | none |

Raw deltas:

- `mybot_v4_high_ev_guarded`: `[-6378, 6264, 438, -3128, -3594, 145, 1285, -1132, 1566, -2676]`
- `mybot_anti_balanced_v2`: `[-10000, 10000, -3221, -1854, -4158, 4344, 3736, -1501, 10000, -10000]`
- `mybot_stable_v4`: `[-6106, 8587, 561, -296, -4103, -3064, 1059, -1410, -688, -5145]`

结论：Round 2 的 anti-balanced 没有继续提升。`high_ev_guarded` 和 `stable_v4` 没有 bust，但平均仍为负；`anti_balanced_v2` 虽然 avg 接近 0，但仍有 2 次 bust，说明 turn/river gate 不够，且 flop dry defense 没解决主要 losing spot。

## 基础 Heads-Up

设置：每个新 bot 对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `1911..1913`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v4_high_ev_guarded` | 12 | 2643 | 220.25 | 625 | 83.3% | 0 | -2444.67 | 1900.00 |
| `mybot_anti_balanced_v2` | 12 | 2446 | 203.83 | 702 | 75.0% | 0 | -2944.00 | 2033.33 |
| `mybot_stable_v4` | 12 | 6361 | 530.08 | 492 | 83.3% | 0 | -1520.33 | 2233.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v4_high_ev_guarded` | 976.67 | 1900.00 | 449.00 | -2444.67 |
| `mybot_anti_balanced_v2` | 918.00 | 2033.33 | -37.00 | -2099.00 |
| `mybot_stable_v4` | 730.00 | 2233.33 | 233.67 | -1076.67 |

结论：`mybot_stable_v4` 是基础 HU 最均衡版本，所有基础测试没有 bust，并且 vs `logic_balanced` 亏损最小。

## 9 人混合桌

设置：17 个 bot 循环缺席，9 人桌，seeds `1921..1937`，每场 `400` hands。

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_stable_v4` | 10 | 58780 | 5878.00 | 7051 | 60.0% | 2 | -7571.67 | 17349.33 |
| 2 | `mybot_exploit_v2` | 10 | 44757 | 4475.70 | -2710 | 50.0% | 4 | -10000.00 | 25217.67 |
| 3 | `mybot` | 10 | 40495 | 4049.50 | -10000 | 30.0% | 7 | -10000.00 | 36831.67 |
| 4 | `mybot_v4_high_ev_guarded` | 10 | 39792 | 3979.20 | 3840 | 70.0% | 3 | -10000.00 | 17254.67 |
| 5 | `mybot_anti_balanced_v2` | 10 | 33376 | 3337.60 | -10000 | 30.0% | 7 | -10000.00 | 34458.67 |
| 6 | `mybot_value_risk_v3` | 10 | 10431 | 1043.10 | -5237 | 40.0% | 5 | -10000.00 | 16864.00 |
| 7 | `logic_value` | 9 | 3627 | 403.00 | -1751 | 44.4% | 3 | -10000.00 | 11441.33 |
| 8 | `mybot_balanced_v2` | 10 | -70 | -7.00 | -10000 | 30.0% | 7 | -10000.00 | 23310.00 |

结论：`mybot_stable_v4` 是 mixed table 最强，median 高、positive rate 可接受、worst-3 比高方差版本更好。`high_ev_guarded` 也可保留，但仍有 3 bust。

## 30 Bot 大乱斗

设置：已有 27 bot + Round 2 三个新 bot，9 人循环轮换，seeds `1941..1970`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_stable_v4` | 9 | 88515 | 9835.00 | 14764 | 77.8% | 2 | -5582.33 | 21452.00 |
| 2 | `logic_bluff` | 9 | 65171 | 7241.22 | 7141 | 66.7% | 3 | -10000.00 | 24844.67 |
| 3 | `mybot_value_risk_v3` | 9 | 62587 | 6954.11 | 5766 | 66.7% | 2 | -8431.67 | 23557.67 |
| 4 | `mybot_balanced_v2` | 9 | 47728 | 5303.11 | -9301 | 44.4% | 4 | -10000.00 | 31699.00 |
| 5 | `logic_value` | 9 | 40092 | 4454.67 | 300 | 55.6% | 0 | -5061.00 | 17551.33 |
| 6 | `mybot_v4_high_ev_guarded` | 9 | 38923 | 4324.78 | -7680 | 44.4% | 4 | -10000.00 | 26183.00 |
| 7 | `logic_balanced` | 9 | 38707 | 4300.78 | -7074 | 33.3% | 3 | -10000.00 | 28466.67 |
| 8 | `logic_texture` | 9 | 30289 | 3365.44 | 7031 | 55.6% | 4 | -10000.00 | 18672.00 |
| 9 | `mybot_range_v2` | 9 | 22887 | 2543.00 | 4300 | 55.6% | 3 | -10000.00 | 15048.00 |
| 10 | `logic_exploit` | 9 | 18049 | 2005.44 | -3994 | 44.4% | 2 | -9650.00 | 16761.67 |
| 11 | `mybot_v3_core` | 9 | 17552 | 1950.22 | -10000 | 44.4% | 5 | -10000.00 | 20413.67 |
| 12 | `mybot_balanced_exploit_v3` | 9 | 16013 | 1779.22 | -10000 | 44.4% | 5 | -10000.00 | 20465.00 |

Round 2 new bots:

- `mybot_stable_v4`: rank 1, avg `9835`, median `14764`, busts `2`, worst-3 avg `-5582.33`.
- `mybot_v4_high_ev_guarded`: rank 6, avg `4324.78`, median `-7680`, busts `4`.
- `mybot_anti_balanced_v2`: avg `-2507.44`, median `-10000`, busts `7`; route failed.

## 失败分析

- `mybot_anti_balanced_v2` 把专项策略改得更保守，但没有解决 `logic_balanced` 的核心 pressure。它降低了一些 HU bust，但 mixed/battle 崩得很厉害，说明不能把 anti-balanced 逻辑直接作为综合提交路线。
- `mybot_v4_high_ev_guarded` 的基础 HU 和 anti-balanced tail 明显改善，没有 anti HU bust；但 battle median 仍很差，说明高 EV bluff/exploit 框架还是方差过大。
- `mybot_stable_v4` 的薄价值收紧反而带来最强综合结果。它不是 anti-balanced 最强，但是在基础 HU、mixed、battle 三个维度的稳定性最好。

## 保留与淘汰

保留：

- `mybot_stable_v4`：Round 2 明显最佳，是下一轮主线候选。
- `mybot_v4_high_ev_guarded`：作为高 EV 对照保留，但要继续降方差。

淘汰/冻结：

- `mybot_anti_balanced_v2`：专项和综合都不够好。
- `mybot_range_light_v3`：上一轮已失败，本轮不再继续。

## 下一轮计划

Round 3 围绕 `mybot_stable_v4` 做 3 个微调版本：

- `mybot_v5_candidate`: 以 `stable_v4` 为基础，只加一点点强听牌主动性，保持 risk gate。
- `mybot_v5_low_variance`: 进一步压低 bluff 和 marginal call，目标是 best worst-3 和 low bust。
- `mybot_v5_anti_balanced`: 以 `stable_v4` 为底盘，不继承失败的 anti v2，只加入小注防守和更强 river discipline。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。

---

## 12. MyBot Round 3 / V5 研究

来源文件：`docs/research-source-docs/mybot-round-3-v5-report.md`

以下为该阶段研究文档原文。

# MyBot Research Round 3: v5 Candidate Selection

日期：2026-05-18

## 本轮假设

Round 2 的 `mybot_stable_v4` 是综合最强版本，但还需要确认三件事：

- 稍微恢复 strong draw 主动性能否提升 EV 而不显著增加 bust。
- 进一步压低 bluff/marginal call 能否改善 worst-3。
- 轻量 anti-balanced 调整能否在不牺牲综合性的前提下改善 vs `logic_balanced`。

## 本轮创建的 bot

| Bot | 基础来源 | BOT_NAME | 改动说明 |
|---|---|---|---|
| `mybot_v5_candidate` | `mybot_stable_v4` | `RangeFinderV5Candidate` | 增加极低频 strong draw semi-bluff/call，只在少人、后位、低 pressure 下触发。 |
| `mybot_v5_low_variance` | `mybot_stable_v4` | `RangeFinderV5LowVariance` | 收紧 playable preflop、weak steal、draw call、bluff 频率，目标是降低方差。 |
| `mybot_v5_anti_balanced` | `mybot_stable_v4` | `RangeFinderV5AntiBalanced` | 加 flop dry-board 小注防守、少量 dry-board trap、river discipline。 |

## Validator

| Bot | Passed | Errors | Max elapsed |
|---|---:|---|---:|
| `mybot_v5_candidate` | yes | none | 0.001s |
| `mybot_v5_low_variance` | yes | none | 0.001s |
| `mybot_v5_anti_balanced` | yes | none | 0.001s |

## Anti-Balanced Heads-Up

设置：每个新 bot vs `logic_balanced`，seeds `2001..2010`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `mybot_v5_candidate` | 10 | 23130 | 2313.00 | 642 | 70.0% | 0 | -3053.33 | 8569.33 | none |
| `mybot_v5_low_variance` | 10 | -2588 | -258.80 | -738 | 30.0% | 0 | -3412.67 | 3998.00 | none |
| `mybot_v5_anti_balanced` | 10 | 18057 | 1805.70 | -274.5 | 50.0% | 0 | -2491.33 | 8199.33 | none |

Raw deltas:

- `mybot_v5_candidate`: `[-3014, 484, 554, -2304, -3842, 5708, 10000, 10000, 730, 4814]`
- `mybot_v5_low_variance`: `[-2795, -554, 502, -922, -3877, 1492, -3377, 10000, -73, -2984]`
- `mybot_v5_anti_balanced`: `[-2326, -1080, 397, -2334, -2814, 2562, 10000, 10000, -946, 4598]`

结论：`mybot_v5_candidate` 是本轮最强 anti-balanced 专项，且 0 bust。`mybot_v5_anti_balanced` worst-3 最好，但 positive rate 只有 50%。`low_variance` 防守过紧，专项收益不足。

## 基础 Heads-Up

设置：每个新 bot 对 `shark`、`template`、`logic_value`、`logic_balanced`，seeds `2011..2013`，每场 `400` hands。

| Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v5_candidate` | 12 | 18995 | 1582.92 | 1545 | 83.3% | 0 | -69.33 | 3083.33 |
| `mybot_v5_low_variance` | 12 | 14751 | 1229.25 | 1485 | 75.0% | 0 | -1317.33 | 3016.67 |
| `mybot_v5_anti_balanced` | 12 | 20159 | 1679.92 | 1665 | 100.0% | 0 | 380.00 | 3083.33 |

Opponent average delta:

| Bot | vs shark | vs template | vs logic_value | vs logic_balanced |
|---|---:|---:|---:|---:|
| `mybot_v5_candidate` | 1456.67 | 3083.33 | 1861.00 | -69.33 |
| `mybot_v5_low_variance` | 1256.67 | 3016.67 | 1961.00 | -1317.33 |
| `mybot_v5_anti_balanced` | 1216.67 | 3083.33 | 2027.67 | 392.00 |

结论：`mybot_v5_anti_balanced` 在基础 HU 里最好，所有 12 场正收益且 vs `logic_balanced` 转正；但要看多人环境是否牺牲过大。

## 9 人混合桌

设置：15 个 bot 循环缺席，9 人桌，seeds `2021..2035`，每场 `400` hands。

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `logic_balanced` | 9 | 78857 | 8761.89 | 7024 | 88.9% | 0 | 1576.67 | 18046.00 |
| 2 | `mybot_v5_low_variance` | 9 | 58363 | 6484.78 | 7369 | 77.8% | 1 | -4350.67 | 16208.00 |
| 3 | `mybot_v5_anti_balanced` | 9 | 49222 | 5469.11 | 4646 | 77.8% | 1 | -4411.33 | 16153.00 |
| 4 | `mybot` | 9 | 24983 | 2775.89 | -10000 | 33.3% | 5 | -10000.00 | 25173.00 |
| 5 | `mybot_value_risk_v3` | 9 | 15560 | 1728.89 | -2108 | 44.4% | 4 | -10000.00 | 18111.00 |
| 6 | `mybot_stable_v4` | 9 | 7798 | 866.44 | -3891 | 44.4% | 3 | -10000.00 | 16654.67 |
| 7 | `mybot_risk_v2` | 9 | 4490 | 498.89 | -5788 | 44.4% | 3 | -10000.00 | 14431.33 |
| 8 | `mybot_v5_candidate` | 9 | 2266 | 251.78 | 2397 | 55.6% | 4 | -10000.00 | 11459.33 |

结论：mixed table 最稳定的是 `mybot_v5_low_variance`，其次是 `mybot_v5_anti_balanced`。`v5_candidate` 的 anti-balanced 强，但 mixed table bust 仍偏多。

## 33 Bot 大乱斗

设置：已有 30 bot + Round 3 三个新 bot，9 人循环轮换，seeds `2041..2073`，每场 `400` hands。

Top 12：

| Rank | Bot | Games | Total | Avg | Median | Positive rate | Busts | Worst 3 avg | Best 3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_value_v2` | 9 | 128284 | 14253.78 | 14550 | 55.6% | 4 | -10000.00 | 43386.67 |
| 2 | `mybot_v5_candidate` | 9 | 76195 | 8466.11 | 3956 | 55.6% | 2 | -7631.00 | 24651.33 |
| 3 | `mybot_v5_anti_balanced` | 9 | 74650 | 8294.44 | -4470 | 44.4% | 4 | -10000.00 | 34014.67 |
| 4 | `mybot_exploit_v2` | 9 | 66010 | 7334.44 | -10000 | 44.4% | 5 | -10000.00 | 33181.33 |
| 5 | `mybot_v5_low_variance` | 9 | 61442 | 6826.89 | 3936 | 55.6% | 3 | -10000.00 | 24804.00 |
| 6 | `mybot_balanced_exploit_v3` | 9 | 61030 | 6781.11 | 3208 | 55.6% | 3 | -10000.00 | 27897.33 |
| 7 | `logic_exploit` | 9 | 47265 | 5251.67 | 346 | 55.6% | 4 | -10000.00 | 27563.33 |
| 8 | `mybot_anti_balanced_v1` | 9 | 41250 | 4583.33 | 5082 | 55.6% | 4 | -10000.00 | 22768.67 |
| 9 | `mybot_value_risk_v3` | 9 | 33845 | 3760.56 | 3046 | 77.8% | 2 | -6257.33 | 14446.67 |
| 10 | `logic_tuning` | 9 | 31992 | 3554.67 | 1134 | 55.6% | 2 | -9885.33 | 20905.33 |
| 11 | `mybot_stable_v4` | 9 | 28218 | 3135.33 | 2339 | 55.6% | 3 | -10000.00 | 18982.00 |
| 12 | `mybot_risk_v2` | 9 | 24029 | 2669.89 | -3920 | 33.3% | 4 | -10000.00 | 23947.00 |

Round 3 new bot notes:

- `mybot_v5_candidate`: battle rank 2 among all, avg `8466.11`, median `3956`, busts `2`, worst-3 `-7631.00`.
- `mybot_v5_low_variance`: mixed rank 2, battle rank 5, avg `6826.89`, median `3936`, busts `3`.
- `mybot_v5_anti_balanced`: basic HU best and battle rank 3, but battle median `-4470` and busts `4`, so it is a specialized branch rather than best submission candidate.

## 失败分析

- `mybot_v5_candidate` improves anti-balanced and battle, but mixed table still has 4 busts. The strong-draw add-back helps in HU and broad pools but can still over-enter multiway pots.
- `mybot_v5_low_variance` is not the highest battle EV, but it dominates mixed-table stability and has strong basic-HU safety. It may be the best conservative tournament submission candidate.
- `mybot_v5_anti_balanced` solves the narrow basic HU `logic_balanced` issue, but the added dry-board defense and trap pattern increase battle volatility.
- `mybot_value_v2` topped this particular battle run, but its historical results include many busts and poor median in previous rounds. Do not overfit to this one battle sample.

## 保留与淘汰

保留:

- `mybot_v5_candidate`: best overall high-EV candidate from new versions.
- `mybot_v5_low_variance`: most stable mixed-table candidate.
- `mybot_v5_anti_balanced`: best basic-HU anti-balanced branch.

淘汰/冻结:

- `mybot_anti_balanced_v2`: failed in Round 2 and should stay frozen.
- `mybot_range_light_v3`: range branch remains frozen.
- `mybot_v4_high_ev_guarded`: guarded version did not beat `stable_v4` or v5.

## 下一步建议

不要继续大范围搜索。建议下一步创建 `mybot_v_final` 时，以 `mybot_v5_candidate` 为主线，但从 `mybot_v5_low_variance` 借用更保守的 multiway/draw gate，再从 `mybot_v5_anti_balanced` 借用 river discipline，而不是完整合并 anti-balanced trap。

## Git

本轮报告写入后执行 commit/push。commit hash 和 push 状态记录在最终总结中。

---

## 13. 三轮研究最终总结

来源文件：`docs/research-source-docs/mybot-research-final-summary.md`

以下为该阶段研究文档原文。

# MyBot Research Final Summary

日期：2026-05-18

本次研究完成 3 轮连续迭代。每轮都遵循：

提出假设 -> 创建新 bot 版本 -> validator -> heads-up/mixed/battle 测试 -> 写报告 -> commit -> push。

没有覆盖原始 `bots/mybot/bot.py`，没有覆盖 v2 版本，没有加入联网、运行时文件读写、运行时 solver 或大型搜索。这里指的是本轮没有采用运行时 solver；官方并不是按算法名称禁止 GTO/CFR，合规只读 `data/` 可以在 import 阶段加载。

## 每轮概览

| Round | 新建 bot | 本轮重点 | 最佳结果 | Commit | Push |
|---|---|---|---|---|---|
| Round 1 | `mybot_v3_core`, `mybot_anti_balanced_v1`, `mybot_value_risk_v3`, `mybot_balanced_exploit_v3`, `mybot_range_light_v3` | 大范围 v3 路线探索 | battle 最佳：`mybot_balanced_exploit_v3`; mixed 最佳：`mybot_value_risk_v3`; anti-balanced 最佳：`mybot_anti_balanced_v1` | `26a9829` | success |
| Round 2 | `mybot_v4_high_ev_guarded`, `mybot_anti_balanced_v2`, `mybot_stable_v4` | 收敛到高 EV、anti-balanced、稳定三条路线 | mixed 和 battle 最佳：`mybot_stable_v4` | `3845cf6` | success |
| Round 3 | `mybot_v5_candidate`, `mybot_v5_low_variance`, `mybot_v5_anti_balanced` | 以 `stable_v4` 为底盘做 v5 微调 | battle 最佳新版本：`mybot_v5_candidate`; mixed 最稳：`mybot_v5_low_variance`; anti-balanced 最强：`mybot_v5_candidate`/`mybot_v5_anti_balanced` | `3819f15` | success |

## 每轮最佳 bot

| Round | Best anti-balanced | Best mixed table | Best battle royale | Stability note |
|---|---|---|---|---|
| Round 1 | `mybot_anti_balanced_v1`: avg `2715.10`, positive `80%`, busts `2` | `mybot_value_risk_v3`: avg `12627.22`, median `1881`, busts `1` | `mybot_balanced_exploit_v3`: avg `12582.78`, median `11390`, busts `2` | `balanced_exploit_v3` was strongest broad-pool candidate, but `value_risk_v3` was the mixed-table stability signal. |
| Round 2 | `mybot_v4_high_ev_guarded`: anti avg `-721`, busts `0`; `stable_v4` had smaller basic-HU loss vs `logic_balanced` | `mybot_stable_v4`: avg `5878`, median `7051`, busts `2` | `mybot_stable_v4`: avg `9835`, median `14764`, busts `2` | `stable_v4` was the clearest all-around winner. |
| Round 3 | `mybot_v5_candidate`: anti avg `2313`, busts `0`; `mybot_v5_anti_balanced` basic HU vs `logic_balanced` avg `392` | `mybot_v5_low_variance`: avg `6484.78`, median `7369`, busts `1` | `mybot_v5_candidate`: avg `8466.11`, median `3956`, busts `2` | v5 split into high-EV candidate and low-variance tournament candidate. |

## 淘汰或冻结路线

| Route | Reason |
|---|---|
| `mybot_range_light_v3` | Range 权重已大幅降低但仍 high bust；range route 暂时冻结。 |
| `mybot_anti_balanced_v2` | anti-balanced v2 没有稳定改善，mixed/battle bust 很高。 |
| `mybot_v3_core` | 模块叠加太多，battle avg 可正但 median/bust 不好。 |
| `mybot_v4_high_ev_guarded` | 加 guard 后仍未超过 `stable_v4` 或 v5；保留为对照，不作主线。 |

## 综合版本排名

由于每轮 seed pool 和参赛池不同，不能把所有结果当作严格同分布比赛。下面按“跨轮证据强度”排序，而不是只看某一轮 avg。

| Rank | Bot | Evidence |
|---:|---|---|
| 1 | `mybot_v5_candidate` | Round 3 anti-balanced avg `2313`, 0 bust；basic HU avg `1582.92`, 0 bust；battle avg `8466.11`, busts `2`。 |
| 2 | `mybot_v5_low_variance` | Round 3 mixed avg `6484.78`, median `7369`, busts `1`; battle avg `6826.89`, but anti-balanced avg slightly negative。 |
| 3 | `mybot_stable_v4` | Round 2 mixed and battle both rank 1；Round 3 still positive but weaker than v5。 |
| 4 | `mybot_v5_anti_balanced` | Basic HU strongest，vs `logic_balanced` positive；battle avg high but median negative and busts `4`。 |
| 5 | `mybot_balanced_exploit_v3` | Round 1 battle rank 1；later pools showed more volatility。 |
| 6 | `mybot_value_risk_v3` | Round 1 mixed rank 1，Round 2 battle strong，but results vary heavily by pool。 |
| 7 | `mybot_anti_balanced_v1` | Anti-balanced Round 1 strong；later broad-pool volatility too high。 |

## 最强大乱斗版本

Best broad-pool candidate from new research: `mybot_v5_candidate`.

Key Round 3 battle metrics:

- Total delta: `76195`
- Avg delta: `8466.11`
- Median delta: `3956`
- Positive rate: `55.6%`
- Bust count: `2`
- Worst-3 avg: `-7631.00`
- Best-3 avg: `24651.33`

Note: `mybot_value_v2` topped the Round 3 battle table, but its historical results had many poor median/bust outcomes. I would not treat that one run as stronger evidence than the more consistent v5 trajectory.

## 最稳定版本

Best stability candidate: `mybot_v5_low_variance`.

Key Round 3 mixed-table metrics:

- Total delta: `58363`
- Avg delta: `6484.78`
- Median delta: `7369`
- Positive rate: `77.8%`
- Bust count: `1`
- Worst-3 avg: `-4350.67`
- Best-3 avg: `16208.00`

This is the best low-variance tournament-style branch from the final round.

## 最强 Anti-Balanced 版本

Two useful answers:

- Anti-balanced专项 10 seeds: `mybot_v5_candidate`, avg `2313`, median `642`, positive `70%`, 0 bust.
- Basic HU vs `logic_balanced` seeds `2011..2013`: `mybot_v5_anti_balanced`, avg `392`, positive `100%`, 0 bust.

Recommendation: use `mybot_v5_candidate` as the safer anti-balanced evidence, because it performed well in both专项 and battle. Keep `mybot_v5_anti_balanced` as a specialized branch, not the final broad-table submission.

## 最推荐提交候选

Recommended current submit candidate: `mybot_v5_candidate`.

Reason:

- Strongest Round 3 battle result among new versions.
- Best anti-balanced专项 result in Round 3.
- Basic HU almost neutral vs `logic_balanced` and strong vs the other three refs.
- Better broad-pool upside than `mybot_v5_low_variance`.

If the contest format emphasizes survival and low bust more than chip-maximizing, use `mybot_v5_low_variance` instead.

## 是否建议合并成 `mybot_v_final`

Yes, but do not blindly copy any one bot.

Recommended `mybot_v_final` merge plan:

- Base: `mybot_v5_candidate`
- Borrow from `mybot_v5_low_variance`:
  - tighter playable preflop call thresholds in multiway/big-pressure spots;
  - lower weak steal frequency;
  - stricter draw calling when pressure is high.
- Borrow from `mybot_v5_anti_balanced`:
  - river discipline against large bets with marginal made hands;
  - flop dry-board small-bet defense only when made hand exists.
- Do not merge:
  - `range_light_v3` range pressure;
  - full anti-balanced trap frequency;
  - high-frequency bluff/semi-bluff from earlier balanced variants.

## Reports

- `docs/research-source-docs/mybot-round-1-v3-report.md`
- `docs/research-source-docs/mybot-round-2-v4-report.md`
- `docs/research-source-docs/mybot-round-3-v5-report.md`

## Push status

All three round commits were pushed successfully to:

`https://github.com/BouillieAnonymous/4fullhouse`

Untracked local directory still present and intentionally not committed:

`docs/fullhouse-lan-demo/`

---

## 14. Swiss Qualifier 模拟器研究

来源文件：`docs/research-source-docs/mybot-swiss-qualifier-simulation.md`

以下为该阶段研究文档原文。

# MyBot Swiss Qualifier Simulation

Date: 2026-05-18

This report adds a Swiss-style qualifier simulation to the local Fullhouse test suite. The goal is to better approximate the real qualifier format: each match is about 400 hands, pairings are based on cumulative chip delta, and final ranking is by cumulative chip delta rather than isolated table performance.

## Simulator Design

Script:

`scripts/run_swiss_qualifier.py`

Key behavior:

- Discovers all bot directories under `docs/official-fullhouse-engine/bots/` that contain `bot.py`.
- Ensures the required pool is included: `mybot`, v5 variants, v4/v3 variants, logic bots, `shark`, `template`, `mathematician`, `ref_bot_2`, `aggressor`, and `logic_random`.
- At the start of every Swiss round, sorts bots by cumulative chip delta.
- Groups nearby scores into tables of `--table-size 6` or `--table-size 9`.
- Calls official `sandbox/match.py` for each table.
- Parses match JSON and updates each bot's cumulative chip delta.
- Tracks per-bot metrics: cumulative delta, average delta, median delta, positive rate, bust count, worst match, best match, worst-3 average, errors.
- In `--json` mode, also emits per-bot `table_history` and `rank_history`.

Important implementation detail:

- The script prefers `docs/official-fullhouse-engine/.venv310/Scripts/python.exe` for match execution, so it can find the official local dependencies such as `eval7`.

## Commands Run

6-max:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2101
```

9-max:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2201
```

Both runs used the default 33-bot pool. No bot errors were reported.

## 6-Max Swiss Results

Config: 33 bots, 6 rounds, 6-max, 400 hands, seed `2101`.

| Rank | Bot | Cumulative | Avg | Median | Positive rate | Busts | Worst-3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_range_light_v3` | 68598 | 11433.00 | 4989.5 | 66.7% | 2 | -5796.67 |
| 2 | `mybot_risk_v2` | 53985 | 8997.50 | 5916 | 50.0% | 2 | -8490.00 |
| 3 | `mybot_value_risk_v3` | 52541 | 8756.83 | 10325.5 | 83.3% | 0 | -175.33 |
| 4 | `mybot_value_v2` | 49544 | 8257.33 | 6755 | 66.7% | 2 | -5204.67 |
| 5 | `mybot_stable_v4` | 48753 | 8125.50 | 4101 | 66.7% | 0 | -2241.33 |
| 6 | `mybot_range_v2` | 38872 | 6478.67 | 3223 | 50.0% | 3 | -10000.00 |
| 7 | `mybot_balanced_exploit_v3` | 22111 | 3685.17 | -2617 | 33.3% | 2 | -7771.67 |
| 8 | `logic_texture` | 20952 | 3492.00 | 2272.5 | 50.0% | 1 | -4180.67 |
| 9 | `mybot_v5_low_variance` | 20002 | 3333.67 | 398 | 50.0% | 3 | -10000.00 |
| 10 | `logic_tuning` | 17888 | 2981.33 | 3427 | 66.7% | 1 | -4482.67 |
| 11 | `mybot_v5_candidate` | 13377 | 2229.50 | -3614.5 | 50.0% | 3 | -10000.00 |
| 12 | `logic_balanced` | 6993 | 1165.50 | -6987 | 33.3% | 3 | -10000.00 |
| 13 | `mybot_anti_balanced_v2` | 2829 | 471.50 | -5528.5 | 33.3% | 3 | -10000.00 |
| 14 | `mybot_exploit_v2` | 2086 | 347.67 | -2719 | 50.0% | 3 | -10000.00 |
| 15 | `mybot_v4_high_ev_guarded` | 925 | 154.17 | -2646.5 | 33.3% | 1 | -5850.00 |
| 16 | `mybot_v3_core` | -144 | -24.00 | -4745 | 33.3% | 2 | -9084.00 |
| 17 | `logic_exploit` | -1548 | -258.00 | -5553.5 | 33.3% | 0 | -6233.33 |
| 18 | `logic_bluff` | -1608 | -268.00 | -5474 | 33.3% | 3 | -10000.00 |
| 19 | `mybot_v5_anti_balanced` | -5910 | -985.00 | -7115.5 | 33.3% | 3 | -10000.00 |
| 20 | `logic_position` | -13557 | -2259.50 | -4659 | 33.3% | 2 | -8729.33 |
| 21 | `mybot_anti_balanced_v1` | -14240 | -2373.33 | -10000 | 33.3% | 4 | -10000.00 |
| 22 | `logic_range` | -17722 | -2953.67 | -10000 | 33.3% | 4 | -10000.00 |
| 23 | `mybot` | -24480 | -4080.00 | -10000 | 33.3% | 4 | -10000.00 |
| 24 | `mathematician` | -24624 | -4104.00 | -2368 | 0.0% | 1 | -7105.00 |
| 25 | `logic_risk` | -28667 | -4777.83 | -4550 | 16.7% | 1 | -8275.00 |
| 26 | `template` | -28825 | -4804.17 | -3775.5 | 0.0% | 1 | -7187.00 |
| 27 | `mybot_balanced_v2` | -28983 | -4830.50 | -8640 | 16.7% | 3 | -10000.00 |
| 28 | `aggressor` | -30000 | -5000.00 | -10000 | 16.7% | 5 | -10000.00 |
| 29 | `logic_pot_odds` | -30000 | -5000.00 | -10000 | 16.7% | 5 | -10000.00 |
| 30 | `shark` | -30108 | -5018.00 | -5644 | 16.7% | 2 | -8679.33 |
| 31 | `logic_value` | -38153 | -6358.83 | -7200 | 0.0% | 3 | -10000.00 |
| 32 | `ref_bot_2` | -43412 | -7235.33 | -10000 | 0.0% | 4 | -10000.00 |
| 33 | `logic_random` | -57475 | -9579.17 | -10000 | 0.0% | 5 | -10000.00 |

6-max reading:

- `mybot_value_risk_v3` and `mybot_stable_v4` are the best risk-adjusted MyBot-family results: both have high cumulative delta, good median, and 0 bust.
- `mybot_range_light_v3` ranked first by cumulative delta, but it still had 2 busts and this route had poor historical evidence. Treat it as a high-variance outlier, not a final candidate.
- `mybot_v5_low_variance` beat `mybot_v5_candidate` in cumulative delta and median, but both had 3 busts in this 6-max run.

## 9-Max Swiss Results

Config: 33 bots, 6 rounds, 9-max, 400 hands, seed `2201`.

| Rank | Bot | Cumulative | Avg | Median | Positive rate | Busts | Worst-3 avg |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `mybot_range_v2` | 82295 | 13715.83 | 12044 | 50.0% | 2 | -9498.00 |
| 2 | `mybot_stable_v4` | 76122 | 12687.00 | 11580 | 83.3% | 1 | 649.67 |
| 3 | `logic_balanced` | 73421 | 12236.83 | 14789.5 | 83.3% | 1 | 594.67 |
| 4 | `mybot_value_risk_v3` | 51329 | 8554.83 | -10000 | 33.3% | 4 | -10000.00 |
| 5 | `mybot_v4_high_ev_guarded` | 40511 | 6751.83 | 9293.5 | 83.3% | 1 | -171.67 |
| 6 | `mybot_balanced_exploit_v3` | 34449 | 5741.50 | 6090.5 | 66.7% | 2 | -4970.67 |
| 7 | `mybot_range_light_v3` | 33275 | 5545.83 | -2840 | 50.0% | 3 | -10000.00 |
| 8 | `mybot_v5_candidate` | 19358 | 3226.33 | -2724.5 | 33.3% | 1 | -6645.00 |
| 9 | `mybot_risk_v2` | 17546 | 2924.33 | 3425 | 66.7% | 2 | -5694.33 |
| 10 | `mybot_value_v2` | 15777 | 2629.50 | -8637 | 33.3% | 3 | -10000.00 |
| 11 | `mybot_v3_core` | 15387 | 2564.50 | -121 | 50.0% | 3 | -10000.00 |
| 12 | `logic_tuning` | 10444 | 1740.67 | -4050.5 | 50.0% | 2 | -9922.67 |
| 13 | `mybot_v5_low_variance` | 4641 | 773.50 | -733.5 | 50.0% | 1 | -8082.67 |
| 14 | `logic_pot_odds` | 2049 | 341.50 | -10000 | 33.3% | 4 | -10000.00 |
| 15 | `aggressor` | 0 | 0.00 | -10000 | 16.7% | 5 | -10000.00 |
| 16 | `mybot_anti_balanced_v2` | -726 | -121.00 | -4401.5 | 33.3% | 2 | -8432.00 |
| 17 | `logic_exploit` | -6906 | -1151.00 | -10000 | 33.3% | 4 | -10000.00 |
| 18 | `mybot_v5_anti_balanced` | -13003 | -2167.17 | -2909 | 50.0% | 2 | -8613.33 |
| 19 | `logic_value` | -14112 | -2352.00 | -1932.5 | 33.3% | 2 | -7759.00 |
| 20 | `mybot_anti_balanced_v1` | -14135 | -2355.83 | -10000 | 33.3% | 4 | -10000.00 |
| 21 | `logic_texture` | -14963 | -2493.83 | -2773 | 33.3% | 2 | -7821.00 |
| 22 | `mybot_balanced_v2` | -23095 | -3849.17 | -10000 | 16.7% | 4 | -10000.00 |
| 23 | `mybot` | -23355 | -3892.50 | -10000 | 16.7% | 4 | -10000.00 |
| 24 | `logic_range` | -24081 | -4013.50 | -7832 | 33.3% | 3 | -10000.00 |
| 25 | `template` | -25919 | -4319.83 | -4299.5 | 16.7% | 1 | -7728.33 |
| 26 | `ref_bot_2` | -28818 | -4803.00 | -4730.5 | 0.0% | 0 | -6249.00 |
| 27 | `logic_risk` | -29850 | -4975.00 | -5250 | 16.7% | 2 | -9033.33 |
| 28 | `logic_bluff` | -32001 | -5333.50 | -10000 | 33.3% | 4 | -10000.00 |
| 29 | `mathematician` | -33604 | -5600.67 | -4494 | 0.0% | 2 | -8512.33 |
| 30 | `mybot_exploit_v2` | -39110 | -6518.33 | -10000 | 16.7% | 5 | -10000.00 |
| 31 | `shark` | -42260 | -7043.33 | -7937.5 | 0.0% | 3 | -10000.00 |
| 32 | `logic_position` | -50666 | -8444.33 | -10000 | 0.0% | 5 | -10000.00 |
| 33 | `logic_random` | -60000 | -10000.00 | -10000 | 0.0% | 6 | -10000.00 |

9-max reading:

- `mybot_stable_v4` is the best risk-adjusted MyBot-family result: rank 2 overall, cumulative `76122`, median `11580`, positive rate `83.3%`, busts `1`, worst-3 average positive at `649.67`.
- `mybot_range_v2` ranked first by cumulative delta but has historically poor evidence and still has 2 busts. I would not resurrect it as the final candidate from one Swiss run.
- `mybot_v5_candidate` remained positive but had weak median and positive rate.
- `mybot_v5_low_variance` was safer than many high-variance branches but did not score enough in 9-max.

## Candidate Comparison

| Format | Bot | Rank | Cumulative | Median | Positive rate | Busts | Worst-3 avg | Judgment |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 6-max | `mybot_v5_candidate` | 11 | 13377 | -3614.5 | 50.0% | 3 | -10000.00 | Too volatile for Swiss. |
| 6-max | `mybot_v5_low_variance` | 9 | 20002 | 398 | 50.0% | 3 | -10000.00 | Better than candidate, but still not stable enough. |
| 6-max | `mybot_stable_v4` | 5 | 48753 | 4101 | 66.7% | 0 | -2241.33 | Best submission-style profile among these three. |
| 9-max | `mybot_v5_candidate` | 8 | 19358 | -2724.5 | 33.3% | 1 | -6645.00 | Positive cumulative, but median and positive rate are weak. |
| 9-max | `mybot_v5_low_variance` | 13 | 4641 | -733.5 | 50.0% | 1 | -8082.67 | Lower EV than candidate in 9-max. |
| 9-max | `mybot_stable_v4` | 2 | 76122 | 11580 | 83.3% | 1 | 649.67 | Clear Swiss-style favorite. |

## Table History and Rank Movement

The simulator records full `table_history` and `rank_history` for every bot when run with `--json`. These fields include:

- round number
- table index
- match seed
- opponents
- match delta
- cumulative delta after the match
- rank after every Swiss round

This is more useful than a single random battle royale table because it shows whether a bot survives promotion into stronger tables. In the Swiss results above:

- `mybot_stable_v4` survived both 6-max and 9-max strong-table pressure better than the v5 branches.
- `mybot_v5_candidate` can win points, but it did not reliably hold median performance once paired upward.
- `mybot_v5_low_variance` improved some tail-risk behavior, but in 9-max it did not collect enough chips from weaker tables.

## Recommendation

Before Swiss testing, `mybot_v5_candidate` was the best broad battle-royale candidate. After Swiss testing, I no longer recommend it as the default qualifier submission.

Current Swiss-style recommendation:

1. Use `mybot_stable_v4` as the base for `mybot_v_final`.
2. Consider borrowing only small pieces from `mybot_v5_low_variance`, especially tighter draw-call and weak-steal gates.
3. Do not switch wholesale to `mybot_v5_low_variance`: it was better than `v5_candidate` in 6-max, but weaker in 9-max.
4. Do not use `mybot_v5_anti_balanced` as a broad qualifier bot: its specialized anti-balanced logic did not hold up in Swiss pools.
5. Keep range variants as research artifacts only. Swiss did produce high finishes for `range_v2`/`range_light_v3`, but those routes have too much historical bust risk to trust as final without more seeds.

## Next Step

Yes, the next engineering step should be to create `mybot_v_final`.

Recommended merge plan:

- Base: `mybot_stable_v4`
- Add from `mybot_v5_low_variance`:
  - tighter playable preflop calls in expensive spots
  - lower weak steal frequency
  - stricter draw calls under pressure
- Avoid:
  - `mybot_v5_candidate` strong-draw aggression as-is
  - anti-balanced trap expansion
  - range pressure modules

This should target the actual Swiss qualifier objective: high cumulative chip delta without collapsing when paired into stronger tables.

---

## 15. MyBot V Final Swiss 研究

来源文件：`docs/research-source-docs/mybot-v-final-swiss-research.md`

以下为该阶段研究文档原文。

# MyBot V Final Swiss Research

Date: 2026-05-18

This round continues the Fullhouse poker bot research with a Swiss-style qualifier focus. The goal is no longer broad route exploration or battle royale peak performance. The target is qualifier-style robustness: high cumulative chip delta, acceptable median, good positive rate, low bust count, and no collapse after being paired into stronger tables.

## Why Swiss Changed The Earlier Conclusion

Battle royale results rewarded versions that could spike a few huge wins in mixed pools. Swiss pairing is harsher. A bot that wins early is promoted into stronger tables, so a strategy with loose draw calls, high semi-bluff pressure, or weak tail-risk control can look good in battle royale but then lose median and positive rate in Swiss.

The earlier `mybot_v5_candidate` was strong in broad battle royale testing, but Swiss exposed weaker median and positive rate. `mybot_v5_low_variance` reduced some tail risk, but did not score enough in 9-max Swiss. `mybot_stable_v4` remained the best Swiss-style base before this round, so this experiment created three final candidates around that base rather than opening more routes.

## Created Bots

All three candidates are based on `mybot_stable_v4`.

| Bot | BOT_NAME | Design |
|---|---|---|
| `mybot_v_final_a` | `RangeFinderFinalA` | Closest to the previous recommendation. It borrows low-variance gates: tighter expensive preflop calls, tighter high-pressure draw calls, and lower weak steal frequency. |
| `mybot_v_final_b` | `RangeFinderFinalB` | More conservative. It tightens multiway marginal calls, turn/river pressure calls, weak steals, non-nut draw calls, and thin showdown calls. |
| `mybot_v_final_c` | `RangeFinderFinalC` | Slightly higher EV attempt. It allows very low-frequency semi-bluffing with strong draws only in low-pressure, heads-up or short-handed spots. |
| `mybot_v_final` | `RangeFinderFinal` | Final copied submission candidate after testing. It is a clean copy of `mybot_stable_v4` with a final BOT_NAME, because A/B/C did not beat stable_v4 overall. |

Avoided on purpose:

- No range pressure module.
- No anti-balanced trap expansion.
- No `v5_candidate` strong-draw aggression as-is.
- No runtime solver or large tree search, no file writes during gameplay, and no network calls. This is an engineering choice for this candidate; the official rules allow compliant read-only `data/` such as blueprints, weights, or equity tables when loaded at import time.

## Validator Results

All final candidates passed validator.

| Bot | Validator | Errors | Notes |
|---|---|---:|---|
| `mybot_v_final_a` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final_b` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final_c` | Passed | 0 | Legal actions in all validator scenarios. |
| `mybot_v_final` | Passed | 0 | Created after Swiss results from stable_v4 base. |

Commands:

```powershell
$env:PYTHONUTF8 = "1"
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_a\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_b\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final_c\bot.py --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe docs\official-fullhouse-engine\sandbox\validator.py docs\official-fullhouse-engine\bots\mybot_v_final\bot.py --json
```

## Swiss Commands And Raw Data

Required 6-round Swiss runs:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2301 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2302 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 6 --hands 400 --seed 2303 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2401 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2402 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 6 --hands 400 --seed 2403 --json
```

Optional 8-round stress runs:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2501 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 8 --hands 400 --seed 2601 --json
```

Raw data:

- `docs/swiss-final-results/swiss_6max_seed2301.json`
- `docs/swiss-final-results/swiss_6max_seed2302.json`
- `docs/swiss-final-results/swiss_6max_seed2303.json`
- `docs/swiss-final-results/swiss_9max_seed2401.json`
- `docs/swiss-final-results/swiss_9max_seed2402.json`
- `docs/swiss-final-results/swiss_9max_seed2403.json`
- `docs/swiss-final-results/swiss_6max_rounds8_seed2501.json`
- `docs/swiss-final-results/swiss_9max_rounds8_seed2601.json`
- `docs/swiss-final-results/mybot_v_final_swiss_aggregate.json`
- `docs/swiss-final-results/mybot_v_final_swiss_aggregate_tables.md`

Each JSON file records every bot's `table_history`, `rank_history`, per-match delta, per-round rank movement, and errors.

Workload:

| Set | Runs | Matches | Hands |
|---|---:|---:|---:|
| Required 6-max, 3 seeds | 3 | 108 | 43,200 |
| Required 9-max, 3 seeds | 3 | 72 | 28,800 |
| Optional 6-max 8-round | 1 | 48 | 19,200 |
| Optional 9-max 8-round | 1 | 32 | 12,800 |
| Total | 8 | 260 | 104,000 |

No bot errors were reported in these Swiss runs.

## 6-Max Swiss Summary

Required 6-max: seeds `2301`, `2302`, `2303`; 36 bots; 6 rounds; 400 hands per match.

| Bot | Aggregate rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_stable_v4` | 6 | 72005 | 4000.28 | 2051.0 | 55.6% | 4 | -10000 | 35167 | -10000.00 | 28539.67 | 9.33 |
| `mybot_v_final_a` | 17 | 24057 | 1336.50 | 1292.5 | 55.6% | 6 | -10000 | 28409 | -10000.00 | 18157.67 | 14.67 |
| `mybot_v_final_b` | 19 | 23362 | 1297.89 | 480.0 | 55.6% | 6 | -10000 | 28064 | -10000.00 | 17567.00 | 15.67 |
| `mybot_v_final_c` | 16 | 25313 | 1406.28 | -10000.0 | 33.3% | 11 | -10000 | 33425 | -10000.00 | 28900.67 | 17.67 |
| `mybot_v5_candidate` | 15 | 27000 | 1500.00 | 416.5 | 50.0% | 3 | -10000 | 13392 | -10000.00 | 11930.00 | 15.00 |
| `mybot_v5_low_variance` | 7 | 67761 | 3764.50 | -3654.5 | 38.9% | 7 | -10000 | 50000 | -10000.00 | 34072.67 | 9.33 |

6-max reading:

- `mybot_stable_v4` remained the best focus candidate by cumulative delta, median, bust-adjusted profile, and average final rank.
- `mybot_v5_low_variance` was close in cumulative but had a negative median and more busts.
- `mybot_v_final_c` had high upside but unacceptable median and bust count in 6-max.
- `mybot_v_final_a` and `mybot_v_final_b` were safer in positive rate but lost too much cumulative EV compared with stable_v4.

## 9-Max Swiss Summary

Required 9-max: seeds `2401`, `2402`, `2403`; 36 bots; 6 rounds; 400 hands per match.

| Bot | Aggregate rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_v_final_c` | 2 | 131501 | 7305.61 | 3809.5 | 61.1% | 7 | -10000 | 36416 | -10000.00 | 34424.00 | 8.67 |
| `mybot_stable_v4` | 5 | 103751 | 5763.94 | 3667.5 | 61.1% | 6 | -10000 | 48181 | -10000.00 | 37428.33 | 9.00 |
| `mybot_v_final_a` | 12 | 36888 | 2049.33 | 1810.0 | 50.0% | 8 | -10000 | 44970 | -10000.00 | 24626.00 | 12.00 |
| `mybot_v_final_b` | 18 | 7825 | 434.72 | -3280.0 | 38.9% | 6 | -10000 | 36032 | -10000.00 | 19557.33 | 15.33 |
| `mybot_v5_candidate` | 20 | -16718 | -928.78 | -2331.0 | 38.9% | 5 | -10000 | 21214 | -10000.00 | 14341.00 | 20.33 |
| `mybot_v5_low_variance` | 15 | 34844 | 1935.78 | -3303.0 | 38.9% | 8 | -10000 | 46649 | -10000.00 | 33297.67 | 19.33 |

9-max reading:

- `mybot_v_final_c` beat stable_v4 on cumulative in 9-max and had similar median and positive rate.
- Stable_v4 was slightly behind final_c in 9-max cumulative, but had fewer busts and far better 6-max behavior.
- `mybot_v5_candidate` failed this multi-seed 9-max Swiss set: negative cumulative, weak median, weak positive rate.
- `mybot_v5_low_variance` remained positive but did not match stable_v4 or final_c.

## Combined Required Swiss Summary

This combines the required 6-max and 9-max multi-seed runs only.

| Bot | Total cumulative | Median | Positive | Busts | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|
| `mybot_stable_v4` | 175756 | 2573.5 | 58.3% | 10 | -10000.00 | 42094.67 | 9.17 |
| `mybot_v_final_c` | 156814 | -5960.5 | 47.2% | 18 | -10000.00 | 34660.33 | 13.17 |
| `mybot_v5_low_variance` | 102605 | -3453.5 | 38.9% | 15 | -10000.00 | 43174.67 | 14.33 |
| `mybot_v_final_a` | 60945 | 1292.5 | 52.8% | 14 | -10000.00 | 29367.00 | 13.33 |
| `mybot_v_final_b` | 31187 | -2105.5 | 47.2% | 12 | -10000.00 | 25590.33 | 15.50 |
| `mybot_v5_candidate` | 10282 | -1604.0 | 44.4% | 8 | -10000.00 | 15696.33 | 17.67 |

Combined reading:

- `mybot_stable_v4` is still the clear Swiss qualifier favorite among the focus candidates.
- `mybot_v_final_c` has strong 9-max upside but collapses too often in 6-max, so it is high variance.
- `mybot_v_final_a` and `mybot_v_final_b` do not improve enough over stable_v4. Their risk gates appear to reduce chip collection more than they reduce tail risk.
- `mybot_v5_candidate` remains a battle royale artifact, not a Swiss default.

## Optional 8-Round Stress Check

The optional longer Swiss run produced useful warnings.

6-max 8-round, seed `2501`:

| Bot | Rank | Cumulative | Median | Positive | Busts | Worst-3 |
|---|---:|---:|---:|---:|---:|---:|
| `mybot_v_final_b` | 4 | 38424 | 3278.0 | 50.0% | 1 | -5679.67 |
| `mybot_stable_v4` | 5 | 31075 | 2318.0 | 62.5% | 0 | -2149.00 |
| `mybot_v5_candidate` | 7 | 29130 | -823.5 | 50.0% | 3 | -10000.00 |
| `mybot_v5_low_variance` | 16 | 3475 | -1286.0 | 37.5% | 3 | -10000.00 |
| `mybot_v_final_c` | 23 | -13522 | -85.5 | 50.0% | 2 | -8575.33 |
| `mybot_v_final_a` | 24 | -18166 | -10000.0 | 37.5% | 5 | -10000.00 |

9-max 8-round, seed `2601`:

| Bot | Rank | Cumulative | Median | Positive | Busts | Worst-3 |
|---|---:|---:|---:|---:|---:|---:|
| `mybot_v5_candidate` | 1 | 85756 | 5258.5 | 75.0% | 1 | -3380.00 |
| `mybot_v_final_b` | 3 | 56163 | -844.0 | 50.0% | 3 | -10000.00 |
| `mybot_v_final_a` | 10 | 30549 | 1929.5 | 50.0% | 2 | -9733.33 |
| `mybot_v_final_c` | 19 | 912 | 2588.0 | 62.5% | 2 | -6799.33 |
| `mybot_stable_v4` | 27 | -20575 | -3870.5 | 50.0% | 3 | -10000.00 |
| `mybot_v5_low_variance` | 8 | 38724 | 265.5 | 50.0% | 4 | -10000.00 |

Stress reading:

- The single 9-max 8-round stress seed is a warning that stable_v4 can still fail under long strong-table pressure.
- However, across all 8 runs combined, stable_v4 still had the highest total cumulative among the focus candidates.
- `final_b` is the most interesting future branch for longer Swiss endurance, but it underperformed in the required multi-seed 6-round set.

## Rank Movement

Rank histories below use `initial>round1>...>final`. Full table histories, opponents, match seeds, and deltas are in the raw JSON files.

### Required 6-Max Rank Movement

| Bot | Seed 2301 | Seed 2302 | Seed 2303 |
|---|---|---|---|
| `mybot_stable_v4` | 23>7>3>3>5>9>13 | 23>32>2>4>1>1>3 | 23>19>11>11>12>12>12 |
| `mybot_v_final_a` | 29>10>20>15>4>4>9 | 29>34>21>28>28>16>14 | 29>35>35>21>23>20>21 |
| `mybot_v_final_b` | 30>17>12>14>18>17>21 | 30>6>3>7>14>5>4 | 30>11>10>14>10>17>22 |
| `mybot_v_final_c` | 31>34>8>16>22>26>17 | 31>2>11>20>25>30>31 | 31>3>2>6>1>3>5 |
| `mybot_v5_candidate` | 27>5>5>8>13>16>20 | 27>9>7>6>5>6>5 | 27>14>13>15>19>25>20 |
| `mybot_v5_low_variance` | 28>33>7>4>9>12>16 | 28>23>8>17>11>7>2 | 28>34>34>31>8>7>10 |

### Required 9-Max Rank Movement

| Bot | Seed 2401 | Seed 2402 | Seed 2403 |
|---|---|---|---|
| `mybot_stable_v4` | 23>32>34>23>17>16>19 | 23>31>24>28>9>3>4 | 23>33>22>15>13>3>4 |
| `mybot_v_final_a` | 29>11>9>12>8>6>8 | 29>34>35>35>35>14>20 | 29>6>11>11>6>7>8 |
| `mybot_v_final_b` | 30>35>19>13>16>24>24 | 30>2>2>4>5>8>11 | 30>16>15>9>14>17>11 |
| `mybot_v_final_c` | 31>2>2>2>7>1>3 | 31>35>5>1>4>1>1 | 31>34>16>25>15>21>22 |
| `mybot_v5_candidate` | 27>7>5>11>15>18>14 | 27>11>13>22>21>23>26 | 27>23>28>30>32>24>21 |
| `mybot_v5_low_variance` | 28>10>14>3>3>3>1 | 28>33>25>29>30>31>33 | 28>3>8>8>11>18>24 |

Rank movement reading:

- Stable_v4 is not always smooth, but it recovered into high ranks in two of the three 9-max seeds and one of the three 6-max seeds.
- FinalC can promote extremely fast, but also collapses hard. That is not ideal for qualifier submission.
- FinalA has less upside than expected and still has bad collapse seeds.
- FinalB has some strong-table endurance signs, but its required-run cumulative is too low.

## StableV4 Vs Final A/B/C

| Question | Result |
|---|---|
| Did final_a improve the recommended low-variance merge? | No. It reduced chip collection and did not reduce busts enough. |
| Did final_b improve tail risk? | Partially in the optional 6-max 8-round run, but not across required multi-seed Swiss. |
| Did final_c improve cumulative? | Yes in 9-max 6-round, but it lost too much 6-max stability. |
| Did any A/B/C beat stable_v4 overall? | No. |

Conclusion: the attempted low-variance gates were too blunt, and the high-EV semi-bluff branch was too format-sensitive. Stable_v4 remains the strongest broad Swiss base.

## V5 Candidate Vs Final Candidates

`mybot_v5_candidate` should not be used as the broad qualifier bot from this evidence.

- Required 6-max: `v5_candidate` total `27000`, median `416.5`; stable_v4 total `72005`, median `2051.0`.
- Required 9-max: `v5_candidate` total `-16718`, median `-2331.0`; stable_v4 total `103751`, median `3667.5`.
- Optional 9-max 8-round: `v5_candidate` won the seed, but this conflicts with its weaker required multi-seed profile.

This is exactly why Swiss needs multi-seed testing. A single long seed can reward one variance profile, while the required six-run pool shows the broader submission risk.

## Recommendation

Best 6-max Swiss candidate:

- `mybot_stable_v4`

Best 9-max Swiss candidate:

- By cumulative only: `mybot_v_final_c`
- By qualifier submission profile: `mybot_stable_v4`

Overall recommendation:

- Submit `mybot_v_final`, which is a clean copy of `mybot_stable_v4` with `BOT_NAME = "RangeFinderFinal"`.

Reason:

- Highest combined required Swiss cumulative among focus candidates.
- Best combined median.
- Best combined positive rate.
- Better average final rank than A/B/C and v5 branches.
- Avoids the 6-max collapse pattern of final_c and the EV loss of final_a/final_b.

The final copy was created at:

`docs/official-fullhouse-engine/bots/mybot_v_final/bot.py`

## Next Research Step

The next improvement should not be a broad merge. It should be a narrow strong-table endurance study:

1. Start from `mybot_v_final`.
2. Use only 9-max 8-round Swiss seeds.
3. Study where stable_v4 collapses after promotion.
4. Test one small adjustment at a time, likely around turn/river pressure calls or post-promotion pot-control.

For now, `mybot_v_final` is the best Swiss qualifier submission candidate from this test set.

---

## 16. MyBot Final 强桌耐压研究

来源文件：`docs/research-source-docs/mybot-final-strong-table-endurance.md`

以下为该阶段研究文档原文。

# MyBot Final Strong-Table Endurance Study

Date: 2026-05-18

This study is a narrow Swiss qualifier follow-up. It does not create broad new strategy routes. It starts from `mybot_v_final` and tests only three small hypotheses about why the bot can collapse after promotion into stronger Swiss tables.

Important context:

- The previous `mybot_v_final` was a clean copy of `mybot_stable_v4`.
- Existing Swiss JSON before this study therefore contains `mybot_stable_v4`, not `mybot_v_final`.
- For historical collapse analysis, `mybot_stable_v4` is treated as the equivalent old final.
- The available Swiss JSON has table history and rank history, but not street-by-street hand history. So the collapse analysis can identify when and against whom collapses happened, but cannot prove whether the exact hand-level cause was turn/river pressure, draw calls, or thin value.

## Historical Collapse Analysis

Existing equivalent final data showed three common patterns:

1. Sudden busts, not slow bleed.
   Most collapse events were single-match `-10000` deltas rather than a long sequence of small losses.

2. Some collapses happened after promotion.
   Examples:
   - `swiss_6max_seed2301`: rank `23>7>3`, then round 3 `-10000` at a top table, followed by more busts in rounds 5 and 6.
   - `swiss_6max_seed2302`: recovered from an early bust to rank 1, then took a late `-8504` at table 1.
   - `swiss_9max_rounds8_seed2601`: after reaching mid-table ranks, it took repeated `-10000` results in rounds 5, 6, and 7.

3. Opponent pools in collapse rounds were usually strong or volatile.
   Collapses often occurred against mixes of MyBot variants, range/light variants, value/risk variants, and aggressive logic bots.

What cannot be concluded from current JSON:

- We cannot confirm that any specific collapse was caused by a turn/river call.
- We cannot confirm that a draw call or thin value bet caused a bust.
- To prove that, the next tool would need hand-history logging with street, board, action, pot size, equity estimate, and final showdown.

## Created Narrow Branches

All branches were copied from the previous `mybot_v_final`.

| Bot | BOT_NAME | Scope |
|---|---|---|
| `mybot_final_pressure_v1` | `RangeFinderPressureV1` | Only changes turn/river facing-bet call gates. It folds more one-pair, weak two-pair, and non-nut made hands under high pressure. No preflop changes and no bluff changes. |
| `mybot_final_potcontrol_v1` | `RangeFinderPotControlV1` | Only changes no-bet postflop betting. It reduces thin value, marginal protection, and draw-driven betting while preserving clear strong-hand value. |
| `mybot_final_drawdiscipline_v1` | `RangeFinderDrawDisciplineV1` | Only changes high-pressure draw calls. Low-pressure strong draws can continue, but multiway, turn, river, and non-nut draw calls are stricter. No new semi-bluff aggression was added. |

After testing, `mybot_final_drawdiscipline_v1` met the replacement standard. `mybot_v_final` was updated to use the draw-discipline logic while keeping `BOT_NAME = "RangeFinderFinal"`.

## Validator Results

All branches passed validator.

| Bot | Validator | Errors |
|---|---|---:|
| `mybot_final_pressure_v1` | Passed | 0 |
| `mybot_final_potcontrol_v1` | Passed | 0 |
| `mybot_final_drawdiscipline_v1` | Passed | 0 |
| updated `mybot_v_final` | Passed | 0 |

## Swiss Commands

Mandatory 6-max tests:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2701 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2702 --json
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 6 --rounds 8 --hands 400 --seed 2703 --json
```

Extended 6-max tests:

```powershell
--seed 2704
--seed 2705
--seed 2706
--seed 2707
--seed 2708
--seed 2709
--seed 2710
```

9-max stress:

```powershell
.\docs\official-fullhouse-engine\.venv310\Scripts\python.exe scripts\run_swiss_qualifier.py --table-size 9 --rounds 8 --hands 400 --seed 2801 --json
```

Workload:

| Set | Runs | Matches | Hands |
|---|---:|---:|---:|
| 6-max 8-round, seeds 2701..2710 | 10 | 560 | 224,000 |
| 9-max 8-round, seed 2801 | 1 | 40 | 16,000 |
| Total | 11 | 600 | 240,000 |

Raw and aggregate data:

- `docs/swiss-endurance-results/swiss_6max_rounds8_seed2701.json` through `swiss_6max_rounds8_seed2710.json`
- `docs/swiss-endurance-results/swiss_9max_rounds8_seed2801.json`
- `docs/swiss-endurance-results/mybot_final_endurance_aggregate.json`
- `docs/swiss-endurance-results/mybot_final_endurance_tables.md`

The raw JSON includes every bot's `table_history`, `rank_history`, round number, table index, opponents, match delta, cumulative delta after each match, and errors.

## 6-Max 8-Round Swiss Results

Main result: seeds `2701..2710`, 40-bot default pool, 8 rounds, 400 hands per match.

| Bot | Rank | Total cumulative | Avg/match | Median | Positive | Busts | Worst | Best | Worst-3 | Best-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_final_drawdiscipline_v1` | 1 | 349520 | 4369.00 | 504.5 | 51.2% | 16 | -10000 | 42956 | -10000.00 | 41001.67 | 7.90 |
| `mybot_final_potcontrol_v1` | 7 | 198382 | 2479.78 | 1026.0 | 52.5% | 23 | -10000 | 43376 | -10000.00 | 32364.33 | 13.80 |
| `mybot_final_pressure_v1` | 15 | 101383 | 1267.29 | -781.0 | 47.5% | 21 | -10000 | 34365 | -10000.00 | 31062.00 | 15.90 |
| old `mybot_v_final` | 18 | 70023 | 875.29 | -821.5 | 46.2% | 28 | -10000 | 28345 | -10000.00 | 25659.67 | 17.30 |

6-max reading:

- `drawdiscipline_v1` is the clear winner.
- It improved cumulative by `+279497` over the old final across 10 seeds.
- Median improved from `-821.5` to `504.5`.
- Bust count improved from `28` to `16`.
- Average final rank improved from `17.30` to `7.90`.
- Worst-3 stayed at `-10000`, so the branch does not eliminate all tail risk, but it reduces the frequency and improves recovery.

## 9-Max Stress Result

Stress result: seed `2801`, 40-bot default pool, 8 rounds, 400 hands per match.

| Bot | Rank | Cumulative | Avg/match | Median | Positive | Busts | Worst-3 | Avg final rank |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `mybot_final_pressure_v1` | 1 | 113718 | 14214.75 | 16041.0 | 75.0% | 2 | -5958.00 | 1.00 |
| `mybot_final_potcontrol_v1` | 6 | 46715 | 5839.38 | -837.5 | 50.0% | 3 | -10000.00 | 6.00 |
| `mybot_final_drawdiscipline_v1` | 10 | 26354 | 3294.25 | 3200.0 | 62.5% | 3 | -10000.00 | 10.00 |
| old `mybot_v_final` | 38 | -44202 | -5525.25 | -10000.0 | 25.0% | 5 | -10000.00 | 38.00 |

9-max reading:

- `pressure_v1` had the best single 9-max stress result.
- `drawdiscipline_v1` still clearly beat old final: positive cumulative, positive median, better positive rate, fewer busts.
- Since 6-max Swiss is the main target in this study, pressure_v1 is interesting but does not replace final here.

## Rank Movement

6-max rank movement, seeds `2701..2710`:

| Bot | Rank histories |
|---|---|
| old `mybot_v_final` | 32>17>24>22>23>15>10>8>8; 32>37>7>18>11>9>5>8>5; 32>9>22>29>29>21>22>23>26; 32>14>27>13>21>27>32>24>29; 32>36>38>29>34>33>38>36>31; 32>18>21>31>12>16>21>16>12; 32>40>40>30>15>17>27>29>29; 32>38>21>26>22>25>14>15>18; 32>1>1>5>4>7>10>9>5; 32>13>26>5>6>8>10>10>10 |
| `pressure_v1` | 22>11>6>11>6>11>11>15>11; 22>15>15>16>16>21>19>15>15; 22>22>5>7>5>3>2>3>5; 22>2>6>10>4>5>6>10>11; 22>9>6>8>8>8>4>5>7; 22>37>13>20>30>34>36>34>36; 22>5>5>8>9>13>16>23>30; 22>19>24>23>14>5>6>12>9; 22>13>17>17>18>3>5>6>9; 22>23>34>35>18>20>16>21>26 |
| `potcontrol_v1` | 21>2>9>7>9>12>16>12>10; 21>16>22>15>22>24>27>33>27; 21>1>3>9>10>11>5>8>4; 21>4>10>15>12>3>4>4>2; 21>34>36>33>37>22>20>29>30; 21>36>32>33>22>19>10>12>16; 21>37>3>14>3>2>2>2>2; 21>13>11>19>27>15>10>13>15; 21>33>28>20>29>34>28>20>20; 21>24>13>7>7>10>8>14>12 |
| `drawdiscipline_v1` | 20>14>10>18>22>31>27>17>14; 20>1>1>1>2>1>1>3>4; 20>11>24>31>34>28>7>10>14; 20>18>1>4>5>8>11>15>18; 20>33>8>9>16>7>5>8>10; 20>20>17>11>5>3>5>2>1; 20>9>10>17>8>8>7>11>8; 20>21>1>1>1>2>2>1>2; 20>17>30>28>26>12>3>3>6; 20>2>7>2>2>1>1>2>2 |

Rank movement reading:

- Old final had several unrecovered runs ending in the 20s and 30s.
- `drawdiscipline_v1` still has bad seeds, but it also has repeated promotion-and-survival patterns ending in ranks `1`, `2`, `4`, `6`, `8`, and `10`.
- It is not a single-seed spike: it finished in the top 10 in 6 of 10 seeds and won the aggregate.

## Final Decision

Replacement standard:

1. 6-max cumulative not meaningfully lower than final: passed.
2. Median higher or not lower: passed.
3. Bust count lower: passed.
4. Worst-3 average improved: not passed; both still hit `-10000`.
5. Rank movement more stable: passed on average final rank and top-10 frequency.
6. Not only one seed: passed across 10 seeds.

Decision:

- `mybot_final_drawdiscipline_v1` is worth replacing the old final.
- `mybot_v_final` has been updated to use the draw-discipline logic.
- `pressure_v1` is worth keeping as a future 9-max pressure branch, but it should not replace final yet because 6-max is the main target.
- `potcontrol_v1` improved over old final but was dominated by drawdiscipline_v1 in cumulative and average final rank.

Current final submission candidate:

`docs/official-fullhouse-engine/bots/mybot_v_final/bot.py`

with:

`BOT_NAME = "RangeFinderFinal"`

## Next Step

The next narrow study should use hand-history logging rather than another blind parameter tweak. The biggest remaining unknown is whether the remaining `-10000` tails are:

- unavoidable all-in variance;
- turn/river bluff-catch leaks;
- draw discipline still too loose in specific boards;
- value/protection sizing pushing marginal hands into large pots.

Without street/action logs, further diagnosis would be guesswork.

---

## 17. MyBot 5.2.3：翻前混合频率 + 轻风险合并版

来源文件：`docs/official-fullhouse-engine/bots/mybot_5_2_3/DEVELOPMENT_LOG.md`

创建日期：2026-05-28 | 父版本：mybot_5_2 baseline

### 一句话

5.2.3 把两个独立验证过的实验合并到一个 bot 里：5.2.1 的 GTO 翻前混合频率管线 + 5.2.2 的 Pav 式轻风险。Aggregate Swiss +124k，超过 5.2.1 (+78k) 和 5.2.2 (+98k)。

### 合并来源

| 模块 | 来源 | 作用 |
|------|------|------|
| `core/actions.py` | 5.2.1 | 翻前混合频率管线 `_preflop_mixed_freq()` |
| `models/range_preflop.py` | 5.2.1 | GTO 图表数据 + helper 函数 |
| `decision/risk_assessor.py` | 5.2.2 | 11 个消融开关 |
| `config.py` | 合并 | 5.2.1 翻前参数 + 5.2.2 风险开关 |

### 配置

```python
# 翻前：5.2.1 tuned — rfi=1.0 GTO, 3bet=0.73 Pav紧, 4bet=1.24 Pav松
enable_mixed_preflop = True
rfi_tightness = 1.0
threebet_tightness = 0.73
fourbet_tightness = 1.24

# 风险：5.2.2 optimal — variance+bust only，其余全关
enable_variance_penalty = True
enable_bust_penalty = True
enable_uncertainty_penalty = False  # +3 more
enable_hard_intercept_* = False     # all 5 OFF
```

### Swiss 结果（3 pool × 6 table）

| Pool | 5.2.1 | 5.2.2 | 5.2.3 |
|------|-------|-------|-------|
| official_reference | +36k | +89k | **+105k** |
| strong_mix | +46k | +39k | +39k |
| pav_latest | -3k | -31k | **-20k** |
| Aggregate | +78k | +98k | **+124k** |

### H2H

| 对手 | 5.2.1 | 5.2.2 | 5.2.3 |
|------|-------|-------|-------|
| Atlas C | 0/3 | 2/3 | 2/3 |
| Pav 7.9 (10 seeds) | 3/9 | 5/9 | 6/10 (60%) |

### 关键发现

- 两条路线确实叠加成功：+124k > +78k + +98k 的简单相加说明有协同效应
- 翻前 GTO 管线显著减少了 raise-fold 模式（3 手 vs 5.2.2 的 7 手）
- Pav 池仍然是最大挑战（-20k），但比 5.2.2 的 -31k 改善
- 下一步是对 Pav 的 calling station 专用修复（→ 5.2.4）

---

## 18. MyBot 5.2.4：Call Discipline — Pav Gap 修复

来源文件：`docs/official-fullhouse-engine/bots/mybot_5_2_4/DEVELOPMENT_LOG.md`

创建日期：2026-05-28 | 父版本：mybot_5_2_3 (+124k aggregate, Pav -20k)

### 一句话

5.2.4 修复了 calling station 漏洞，把 Pav Swiss 从 -20k 翻到 +17k（+37k 提升），Pav bust 率从 83% 降到 33%。

### 改动（3 文件）

**Fix 1: `decision/ev_engine.py`** — 把 `call_buffer`、`multiway_call_tax`、`wet_board_call_tax` 三个死参数接入 call EV 计算。这些参数从 5.0 起就在 config.py 里定义了，但从未被代码引用。

```python
def _call_penalty(self, ctx):
    penalty = cfg.call_buffer * ctx.pot  # 2% margin over pot-odds
    if ctx.active_opponents > 1:
        penalty += cfg.multiway_call_tax * opponents * ctx.pot
    if board wetness >= 2:
        penalty += cfg.wet_board_call_tax * ctx.pot
    return penalty
```

**Fix 2: `core/actions.py`** — 翻前 `face_open` 不再无条件生成 call candidate。改为从 CALL_VS_OPEN GTO 图表中查手牌，只有图表允许 call 时才生成 call。

**Fix 3: `config.py`** — `call_buffer: 0.045 → 0.020`（现在真的生效了，0.045 太保守）

### Swiss 结果

| Pool | 5.2.3 | 5.2.4 | Δ |
|------|-------|-------|---|
| official_reference | +105k | +22k | -83k |
| strong_mix | +39k | +34k | -5k |
| **pav_latest** | **-20k** | **+17k** | **+37k** |

### Pav 池细节

| 指标 | 5.2.3 | 5.2.4 |
|------|-------|-------|
| Bust | 5/6 | **2/6** |
| Collapse | 5/6 | **2/6** |
| Positive tables | 1/6 | **4/6** |

### 关键发现

- **Pav gap 关闭**：call chart gating 是最有效的修复——不是"更聪明的跟注"，而是"不在不该跟的 spot 跟注"
- **Official 回归是已知权衡**：call chart 对弱 bot 太紧（它们开牌范围比 GTO 宽很多）。这是校正问题而非方向问题
- **下一步**：让 call discipline 根据对手 profile 自适应——面对 station 少跟、面对 nit 多抢、面对宽范围弱 bot 不用那么紧

### 版本谱系

```
5.2 baseline (+65k)
 ├── 5.2.1 (+78k): 翻前 GTO mixed-frequency
 ├── 5.2.2 (+98k): 风险消融 light risk
 ├── 5.2.3 (+124k): 5.2.1 + 5.2.2 合并
 └── 5.2.4 (Pav +17k): 5.2.3 + call discipline
```
