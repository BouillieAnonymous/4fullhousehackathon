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
