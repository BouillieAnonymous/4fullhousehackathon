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
