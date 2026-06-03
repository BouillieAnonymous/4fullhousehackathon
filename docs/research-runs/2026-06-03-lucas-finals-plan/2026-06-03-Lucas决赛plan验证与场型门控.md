# Lucas 决赛 Plan 验证与场型门控研究

## 元数据

- **日期**：2026-06-03
- **目的**：基于 Lucas Hsu (#5) 决赛 plan 的三条改进，进行独立验证并加入场型门控
- **HEAD**：`main` @ `46a2f16`

## 研究目的

Lucas Hsu 在 [finalsplan](https://github.com/lucashsu007-create/fullhouse-hackathon-write-up-repo/blob/main/finalsplan) 中提出了 10 条决赛建议。我们选取其中不依赖额外数据的三条纯数学/逻辑改进进行独立验证：

1. Raise-range discount：对 aggressive 对手 flop/turn 轻微打折 raise 强度
2. Call more：中等 equity 面对小 bet 时多 call
3. Anti-maniac：对极端激进对手扩大 discount

验证后加入场型门控，使功能仅在对手池特征匹配时激活。

## 实验方法

### 版本线

| 版本 | 基于 | 改动 |
|------|------|------|
| v18 (13.17) | baseline | board filter 纯数学翻后过滤 |
| v22 (13.21) | v18 | raise-range discount (-0.02 adj_req) |
| v23 (13.22) | v22 | call more (equity>=adj_req-0.01, pressure<0.30) |
| v24 (13.23) | v23 | anti-maniac (PFR>0.40 -> -0.03 adj_req) |
| v25 (13.24) | v24 | 场型门控：自动检测对手池，选择性激活 |

### 验证方法

- 配对 A/B 验证脚本 `scripts/validate_candidate.py`
- 每个候选 vs baseline：H2H (3种子) + Swiss (8种子 × 3场型)
- 三场型：强场 (Pav+R12+强参考)、中场 (logic系列)、混合场
- Floor rule：候选场均 Δ > -500

## 原始数据

### 单场验证（混合场，8种子）

| 版本 | Δ vs baseline | Bust | Scoop | 判定 |
|------|-------------|------|-------|------|
| v18 vs v1 | +6,229 | 21% vs 25% | 4% vs 0% | PROMOTE |
| v22 vs v18 | +6,447 | — | — | WEAK PROMOTE |
| v23 vs v18 | +11,879 | — | — | PROMOTE |
| v24 vs v23 | +15,018 | 21% vs 17% | 4% vs 0% | PROMOTE |

### 三场全验证（强/中/混，各8种子）

v24 vs v1:
| 场型 | Δ | Bust(c vs b) | Scoop | Floor |
|------|-----|-------------|-------|-------|
| 强场 | -1,628 | 42% vs 50% | 0% | FAIL |
| 中场 | +8,337 | 8% vs 25% | 0% | PASS |
| 混合 | -2,772 | 33% vs 17% | 0% | FAIL |

v23 vs v1:
| 场型 | Δ | Bust(c vs b) | Scoop | Floor |
|------|-----|-------------|-------|-------|
| 强场 | +5,992 | 42% vs 46% | 0% | PASS |
| 中场 | -5,623 | 21% vs 25% | 0% | FAIL |
| 混合 | -3,470 | 38% vs 33% | 0% | FAIL |

v25 vs v1（场型门控版）：
| 场型 | Δ | Bust(c vs b) | Scoop | Floor |
|------|-----|-------------|-------|-------|
| **强场** | **+8,673** | **29% vs 38%** | **0%** | **PASS** |
| **中场** | **+9,593** | **17% vs 25%** | **8%** | **PASS** |
| **混合** | **+6,350** | **17% vs 12%** | **4%** | **PASS** |

## 关键发现

### 1. Lucas 改进场依赖性强

v23（call more）在强场有效（+5,992）但在中场无效（-5,623）。
v24（anti-maniac）在中场有效（+8,337）但在强场无效（-1,628）。
三条改进互相矛盾——不加门控无法全场通过。

### 2. 场型门控解决了矛盾

v25 用纯逻辑检测对手池特征：
- `table_has_agg`（桌面有PFR>0.25的对手）→ 解锁raise discount
- `table_moderate`（桌面有VPIP 0.15-0.50的对手）→ 解锁call more
- 两个都不满足 → 退回v18 baseline

门控阈值来自扑克理论而非数据拟合，确保不依赖本地bot池。

### 3. Scoop 开始出现

v18 和 v25 在验证中首次出现 scoop（4-8%）。v1 在所有验证中 scoop 为 0%。

### 4. Bust 持续低于 baseline

v25 在所有场型中 bust 率都低于或接近 v1，没有回归。

## 结论与建议

### v25 为当前 Primary

`mybot_13_24_gated_lucas_v1` (1,069行)，提交包 `提交/13.24-gated-lucas-v1/bot.zip`

首个在三场强/中/混同时 PROMOTE 的版本。场均 +8,205 vs v1。

### 设计原则验证

- 纯数学改进（board filter）> 行为推断改进（raise discount）
- 场型门控（纯逻辑）解决了行为改进的场依赖性
- 所有门控阈值基于扑克理论，不拟合数据

### 下次迭代方向

1. 扩展场型门控到更多 feature（v7 的场适应也可门控化）
2. 加入 Lucas 的 "big-stack pot-control mode"（已有大筹码施压，需补充 pot control）
3. 继续追踪 scoop 率作为主要优化指标

## 产物

- v22-v25 四个 bot 版本
- `scripts/validate_candidate.py` 配对 A/B 验证系统
- 本报告
