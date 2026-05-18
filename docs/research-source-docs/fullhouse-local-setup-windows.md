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
