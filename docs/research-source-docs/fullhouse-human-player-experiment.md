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
