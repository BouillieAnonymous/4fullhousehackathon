# MyBot 6.0 Gamma 开发文档

> 创建: 2026-05-30 | 父版本: [6.0 Beta](../mybot_6_0_beta/DEVELOPMENT_LOG.md)
> 架构: anti_balanced_v1 剥削引擎 + GTO 翻前图表 + 动态强度

---

## 演化总览

| Step | 内容 | 12-bot Swiss | vs 上一步 | 结论 |
|------|------|------------|-----------|------|
| — | Alpha 基线 | -23,500 | — | GTO优先, 0爆冷 |
| — | Beta | -24,450 | -950 | 内联剥削, 0爆冷 |
| S2 | 扫描统计 | **-19,600** | **+4,850** | **最优版本** |
| S3 | 求解器校准 | -25,450 | -5,850 | GTO频率≠混合池最优, 回滚 |
| S4 | intensity | -17,800 | +1,800 | 200手中效果有限 |
| S5 | 翻前自适应 | -21,900 | -4,100 | 翻后剥削不够强, 回滚 |

**最优版本: Gamma Step 2 (-19,600, 1,784行, 0爆冷, 0错误)**

## Step 1: GTO 图表选型

测试了三种图表在 Beta 框架下的表现：

| 图表 | 相比 original | 结论 |
|------|-------------|------|
| original (5.2.7 混合频率) | 基线 | 保留 |
| PokerCoaching (Pav 纯策略) | -4,200 | 差异在噪声内 |
| Hybrid (Pav 范围 + 0.75 混合) | -3,000 | 差异在噪声内 |

**结论: 翻前图表不是瓶颈。** 保留 original。

## Step 2: 扫描统计骨架

**改动**: `models/opponent.py` 重写为 anti_balanced_v1 风格——每决策重扫 match_action_log，无持久化。

| 文件 | 改动 | 行数变化 |
|------|------|---------|
| models/opponent.py | 重写 | 220→120 |
| bot.py | 轻改 | 删除 OpponentModel 持久化 |
| gto_preflop.py | 轻改 | 删除 chart_source 切换 |
| config.py | 改名 | BETA→GAMMA |

**结果**: -19,600（比 Alpha +3,900，比 Beta +4,850），1,784 行，0 错误。

## Step 3: 求解器校准翻后

运行 TexasSolver 13 场景（30.9 分钟），提取 GTO 频率：

| 牌面 | GTO cbet | GTO call vs 50% |
|------|---------|----------------|
| dry | 20% | 63% |
| medium | 15% | 68% |
| wet | 34% | 61% |
| paired | 17% | 70% |
| monotone | 17% | 65% |

**应用后**: -25,450（退步 -5,850）。**GTO 平衡频率是为 GTO 对手设计的——少 cbet、多 check 在弱对手面前白白放弃 +EV。** 回滚 cbet/IP 改动。唯一保留: 跟注门槛 0.035 被求解器确认正确。

## Step 4: intensity 动态强度

```python
intensity = min(1.0, opponent.total / 40.0)
call_margin_delta *= intensity
value_bonus *= intensity
```

**结果**: -17,800（+1,800，噪声内）。200 手比赛中对手很快达到 40 次行动，intensity 大部分时间 ≈ 1.0。

## Step 5: 翻前自适应紧度

```python
def adaptive_tightness(opponent):
    if opponent.is_calling_station: return 1.30  # 跟注站→偷更多
    if opponent.is_passive:        return 1.25  # 被动→开更宽
    if opponent.is_overfolder:     return 1.20  # 过度弃→偷盲
    return 1.0  # 未知/松凶→GTO
```

**结果**: -21,900（退步 -4,100）。翻前开更宽意味着更多边缘牌进翻后——但 Gamma 的翻后剥削不够强，这些边缘牌变成了负担。

## 核心教训

1. **anti_balanced_v1 的翻前公式和翻后剥削是配套的。** GTO 图表 + anti_balanced_v1 翻后 = 不匹配。公式更灵活，支持的边缘牌更多。

2. **求解器 GTO 频率是给 GTO 对手用的。** 混合池中更多激进 = 更多 +EV。

3. **intensity 在短局中意义不大。** 数据收得很快。

4. **Gamma 的最优形态是 Step 2**——简单扫描、内联剥削、GTO 图表、0 爆冷。再往上需要翻后剥削深度的大幅提升，而不是参数微调。

## Step 6: exploit 全局缩放

测试 1.0x/1.5x/2.0x：**全部相同 (-27,000)**。剥削 delta 太小（相对基线 0.25-0.35 的权益门槛），即使翻倍也不改变决策。参数调优到天花板。

## Step 7: 双模式翻前

弱对手→anti_balanced_v1 翻前公式，强对手→GTO 图表。**结果: -30,525（退步）**。回滚。

公式翻前打开更多边缘牌，但翻后剥削不够强，这些边缘牌变成负担。**GTO 图表 + anti_balanced_v1 翻后是结构性不匹配。** 回滚到 Step 2。

## 七步总结

```
S2 (扫描):  -19,600 ← 最优
S3 (求解器): -25,450 (回滚)
S4 (intensity): -17,800 (噪声内)
S5 (自适应紧度): -21,900 (退步)
S6 (放大): 无效果 (回滚)
S7 (双模式): -30,525 (回滚)
```

**天花板: ~-18,000。** 当前架构（GTO 图表 + anti_balanced_v1 翻后）已到极限。突破需要结构性改动，不是参数调优。

## 后续方向

两个选项:

**A) 全身而退——全盘用 anti_balanced_v1 架构**: 公式翻前 + 公式翻后。已验证 #1 (+155k 弱场, #5 强场)。风险: 有爆冷率。

**B) 重建翻后——为 GTO 图表开发匹配的翻后系统**: 用求解器从零生成翻后策略表，覆盖干燥/湿润/成对等牌面类型。风险: 开发周期长(数周)，不确定能否追上公式架构。
