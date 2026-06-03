# f2r + BigStack + Scoop 迭代研究报告

## 元数据

- **日期**：2026-06-03
- **目的**：从 v25 (场型门控 Lucas) 出发，实现 fold-to-raise 追踪 (#3)、big-stack pot-control (#1)、scoop 专项 (#2)
- **HEAD**：`main` @ `444b85b`

## 研究目的

基于 v25（首个三场全过版本）继续迭代以下改进：
1. **Fold-to-raise 追踪 (f2r)**：在对手画像中加入"面对 raise 时的 fold 率"，用于翻前偷盲和翻后诈唬决策
2. **Big-stack pot-control**：Lucas "best finals idea"——大筹码时减少薄价值 raise，保护领先
3. **Scoop 专项**：大筹码 + 被动桌面时扩大 all-in 窗口，提高 scoop 率

## 实验方法

### 版本线

| 版本 | 基于 | 改动 |
|------|------|------|
| v25 (13.24) | baseline | 场型门控 Lucas 三项 |
| v26 (13.25) | v25 | f2r 追踪（新增对手统计维度） |
| v27 (13.26) | v26 | big-stack pot-control（无门控） |
| v28 (13.27) | v27 | scoop 专项（大筹码 all-in 阈值扩大） |
| v29 (13.28) | v26 | 门控 pot-control + scoop（回到 v26 base 再合并） |

### 验证方法

双链 A/B 验证：
- 增量链：candidate vs direct parent
- 绝对链：candidate vs v1
- 三场型：强 (Pav+R12)、中 (logic 系列)、混合
- 8 种子 × 3 轮 Swiss

## 原始数据

### v26 vs v1（三场绝对链）

| 场型 | Δ | Bust(c vs b) | Scoop | Floor |
|------|-----|-------------|-------|-------|
| 强场 | +1,444 | 33% vs 25% | 0% vs 4% | PASS |
| 中场 | +9,514 | 12% vs 29% | 8% vs 0% | PASS |
| 混合 | +2,590 | 17% vs 25% | 0% | PASS |
| **Avg** | **+4,516** | — | — | **3/3** |

v26 vs v25（增量链）：mix +18,026 PROMOTE, scoop 4%

### v27 vs v1（三场，pot-control 无门控）

| 场型 | Δ | Bust(c vs b) | Floor |
|------|-----|-------------|-------|
| 强场 | -8,922 | 50% vs 50% | FAIL |
| 中场 | -2,112 | 12% vs 12% | FAIL |
| 混合 | -6,773 | 17% vs 25% | FAIL |
| **Avg** | **-5,936** | — | **0/3 REJECT** |

### v28 vs v1（三场，scoop 无门控）

| 场型 | Δ | Bust(c vs b) | Scoop | Floor |
|------|-----|-------------|-------|-------|
| 强场 | +2,514 | 21% vs 21% | 0% vs 4% | PASS |
| 中场 | -19,102 | 12% vs 17% | 0% vs 4% | FAIL |
| 混合 | +7,172 | 25% vs 29% | 0% vs 4% | PASS |
| **Avg** | **-3,138** | — | — | **2/3 REJECT** |

### v29 vs v1（三场，门控 pot-control + scoop）

| 场型 | Δ | Bust(c vs b) | Floor |
|------|-----|-------------|-------|
| 强场 | -7,911 | 25% vs 46% | FAIL |
| 中场 | +3,591 | 21% vs 29% | PASS |
| 混合 | +9,280 | 25% vs 29% | PASS |
| **Avg** | **+1,653** | — | **2/3 WEAK** |

## 关键发现

### 1. f2r 是最有价值的对手统计扩展

v26（f2r）是唯一在三场全过的版本，且在增量链和绝对链都 PROMOTE。
f2r 是一个"高频"统计——match_action_log 中有大量 raise-fold 序列，样本充足，统计稳定。

### 2. Big-stack 功能需要更精细的门控

v27（无门控 pot-control）直接 0/3 REJECT——太被动。
v29（门控版）提高到 2/3 WEAK，但强场仍然 FAIL。
当前门控使用 `table_has_agg`（PFR>0.25）作为阈值，但可能 PFR 阈值需要根据场型调整——强场 PFR>0.25 太宽，导致 pot-control 过度激活。

### 3. Scoop 专项中场不稳定

v28 在中场 -19k——scoop all-in 在中等对手面前风险大于收益。中等对手不会只 fold，他们会 call/fight back。
这解释了为什么 scoop 率 20-36% 的赢家都配合了其他机制（薄价值 raise、更好的 equity 估计）。

### 4. 双链验证发现种子波动

多次出现"增量链 PROMOTE + 绝对链 REJECT"的情况（v26 mix-only, v27, v29）。
根因：Swiss 配对随机性 + 不同种子集。需要在验证框架中固定种子集用于跨比较。

## 结论与建议

### v26 = 当前 Primary

`mybot_13_25_fold_to_raise_v1`，提交包 `提交/13.25-fold-to-raise-v1/bot.zip`

f2r 是本次迭代唯一稳定通过三场的改进。v27-v29 的 big-stack/scoop 方向正确但门控精度不够。

### 下次迭代建议

1. **更细粒度的 f2r 应用**：按街道拆分的 f2r（翻前/翻后分别统计）
2. **Big-stack gate 用 VP 范围而非 PFR 阈值**：PFR>0.25 在强场太宽
3. **Scoop 仅在高置信 passive 桌面启用**：需要多个对手确认 f2r>0.65 才激活 scoop 模式

## 产物

- v26-v29 四个 bot 版本
- 本报告
- 双链验证脚本 v2
