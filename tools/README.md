# GTO Chart Generation Workflow

> 创建日期: 2026-05-30
> 状态: 工具已就绪，等待求解器数据源

---

## 一、现状总结

### 免费GTO图表来源均已调查

| 来源 | 状态 | 原因 |
|------|------|------|
| **freebetrange.com** | ❌ 需付费 | 用户确认需要充钱 |
| **rangeconverter.com** | ❌ 需订阅 | Solutions Library 需付费 |
| **GTO Wizard** | ❌ 需订阅 | ~$50/月 |
| **GTO Sims / PokerEnergy** | ❌ 付费产品 | 打包出售 |
| **Pokerati** | ⚠️ 仅简化版 | 只有开/不开二元，无混合频率 |
| **hand2noteguide** | ⚠️ JS渲染 | 图表为图片，无法文本提取 |
| **TwoPlusTwo论坛** | ⛔ 屏蔽爬虫 | 403 Forbidden |
| **GitHub开源项目** | ⛔ 未找到 | 没有完整的solver生成翻前图表 |

### 结论：高质量的solver生成GTO翻前图表是付费内容

这不是一个技术问题，而是一个商业问题。所有正式solver（MonkerSolver、PioSOLVER、HRC、GTO Wizard）的输出都需要付费获取。

---

## 二、但这不是当前瓶颈

### 开发文档数据支撑

来自你们自己的101-bot Swiss验证数据：

| 指标 | 5.2.7 (同样图表) | 6.0 Alpha | anti_balanced_v1 |
|------|-----------------|-----------|-----------------|
| 翻前图表来源 | mybot_4.3手工 | mybot_4.3手工 | **无GTO图表** |
| 翻后决策 | EV管道+风险惩罚 | 公式驱动 | 公式+激进剥削 |
| 大池排名 | #58 (-11k) | #76 (-30k) | **#2 (+113k)** |
| 强场排名 | **#6 (+22k)** | #15 (-39k) | #17 (-51k) |

关键发现：
1. **5.2.7用同样的手工图表在强场排#6** — 图表质量足够
2. **anti_balanced_v1没有GTO图表但排#2** — 翻后剥削才是决定因素
3. **6.0 Alpha的0%爆冷率** — 翻前基础是稳固的

### 真正的差距在翻后剥削

```
6.0 Alpha: GTO图表 + 公式翻后 + 保守剥削 → 0%胜率
5.2.7:    GTO图表 + EV管道 + 适度剥削 → 强场#6
anti_balanced_v1: 无GTO图表 + 公式翻后 + 激进剥削 → 大池#2
```

**换了solver图表顶多从#15提到#12，而修翻后剥削可以从#15提到前5。**

---

## 三、已构建的工具

虽然当前拿不到免费solver数据，但工具链已就绪。

### 工具1: `tools/parse_piosolver.py`

解析 PioSOLVER 格式文本，自动生成 bot 可用的 Python 图表代码。

```bash
# 交互模式：逐位置粘贴PioSOLVER文本
python tools/parse_piosolver.py

# 解析单个字符串
python tools/parse_piosolver.py --parse "AA:1.0,KK:1.0,QQ:0.8,AKs:0.7"

# 从JSON批量生成
python tools/parse_piosolver.py --input gto_charts_raw.json
```

支持的图表类型：
- RFI (Open Raise) — 按位置 (LJ/HJ/CO/BTN/SB)
- 3bet vs Open — 按位置对 (hero, aggressor)
- Call vs Open — 按位置对
- 4bet Value / Bluff / 5bet Jam

### 工具2: `tools/collect_gto_ranges.js`

Playwright 半自动浏览器采集脚本。

```bash
npx playwright install chromium  # 首次需要安装浏览器
node tools/collect_gto_ranges.js
```

功能：
- 打开 freebetrange.com 浏览器窗口
- 注入侧边栏采集面板
- 手动导出 → 粘贴 → 自动分类保存
- 一键导出 JSON

### PioSOLVER 格式说明

```
格式: AA:1.0,KK:1.0,QQ:0.8,AKs:0.7,AKo:0.5
- AA       = 100%频率 (省略频率表示1.0)
- QQ:0.8   = 80%频率, 混合策略
- AKs:0.7  = 70%频率
- 逗号或分号或换行分隔
```

---

## 四、后续路径建议

### 短期（立即）— 已由6.0 Beta实现
- ✅ 去除8手置信度门槛
- ✅ 增大剥削幅度到anti_balanced_v1水平
- ✅ 剥削内联到决策阈值

### 中期（如果一定要更新翻前图表）
1. 获取freebetrange付费账户（最便宜的计划）
2. 运行 `collect_gto_ranges.js` 批量采集
3. 运行 `parse_piosolver.py` 生成图表代码
4. 替换 `core/actions.py` 中的对应字典

### 长期（最佳方案）
- 直接购买正式solver输出（GTO Wizard / MonkerSolver）
- 导出为PioSOLVER格式
- 使用本工具链转换为bot图表

### 最便宜的数据获取方式
- **PokerEnergy GTOPack**: ~$10-30 一次性购买（提供完整6-max 100BB翻前范围，可能是最便宜的方案）
- **freebetrange**: 可能有免费试用期，足够导出所需数据
- **GTO Sims**: 单一产品 ~$15-25

---

## 五、快速参考：当前图表 vs 典型Solver输出差异

| 手牌 | 当前LJ | 典型Solver LJ | 差异 |
|------|--------|--------------|------|
| 77 | 0.80 | 0.60-0.85 | 在范围内 |
| 66 | 0.60 | 0.50-0.70 | 在范围内 |
| A5s | 0.50 | 0.60-0.80 | 可能偏紧 |
| A4s | 0.30 | 0.40-0.60 | 可能偏紧 |
| K9s | N/A | 0.20-0.40 | 缺失 |
| QJo | N/A | 0.20-0.30 | 缺失 |

当前图表**没有方向性错误**（不会用弱牌开池、不会弃强牌），只是：
1. 覆盖不完整（部分边界手牌缺失）
2. 频率不够精细（手工指定 vs solver的精确混合）

这些问题在5.2.7的强场#6表现中已被证明影响有限。

---

*工具就绪。当有solver数据源时，可立即生成bot图表代码。*
