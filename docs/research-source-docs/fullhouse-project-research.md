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
