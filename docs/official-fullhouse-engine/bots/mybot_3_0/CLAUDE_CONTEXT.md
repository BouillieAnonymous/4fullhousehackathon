# MyBot 3.0 完整上下文（给 Claude Code 新会话用）

## 启动方式

在 VS Code 终端输入 `claude`，然后第一句话：

```
读 docs/official-fullhouse-engine/bots/mybot_3_0/CLAUDE_CONTEXT.md，然后读 development-design-log.md 和 README.md，汇报当前状态
```

## 当前状态

- **主线候选**: `mybot_3_0_atlas_c` (Atlas v3, style-aware)
- **Baseline**: mybot_v5_candidate (Core C)
- **路线**: Strategy Atlas — 从 Swiss telemetry 生成数据驱动规则，不是手写 guard
- **已完成**: Phase 1-5.7，4 轮独立验证通过

## Atlas v3 架构

```
baseline C decide(game_state)
↓
atlas guard (加载 data/strategy_atlas.json)
↓
2 条规则:
  1. river raise wbp≥50% multi → downgrade_to_call
  2. turn raise wbp≥20-30% multi → downgrade_to_call (aggressive环境豁免)
```

## 关键文件

| 文件 | 用途 |
|------|------|
| `bots/mybot_3_0_atlas_c/bot.py` | 主线候选 |
| `bots/mybot_3_0_atlas_c/data/strategy_atlas.json` | 图谱数据 |
| `mybot_3_0/development-design-log.md` | 完整设计记录 |
| `mybot_3_0/README.md` | 项目状态 |
| `mybot_3_0/regression/hand_level_fixtures/` | 60 fixtures |
| `scripts/evaluate_mybot_3_0_baselines.py` | Baseline 评估 |
| `scripts/build_hybrid_bots.py` | Veto hybrid 构建 |
| `scripts/build_guarded_bot.py` | Guard bot 构建 |
| `scripts/phase4_10_cross_street_telemetry.py` | Telemetry 采集 |
| `scripts/phase5_1_atlas_patch.py` | Atlas 修补 |
| `scripts/phase5_3_expand_atlas.py` | Atlas 扩展 |
| `scripts/dryrun_pot_escalation_guard.py` | Guard dry-run |
| `scripts/run_regression.py` | Regression runner |
| `scripts/validate_hand_level_fixtures.py` | Fixture 验证 |

## 保护文件（不得修改）

- `bots/mybot_2_1/bot.py`
- `bots/mybot_2_2/bot.py`
- `engine/`
- `sandbox/` (validator.py 的 UTF-8 修复除外)
- 所有 historical baseline bots
- Pav external bots

## 比赛提交格式

- bot.zip = bot.py + data/strategy_atlas.json
- data/ ≤ 200MB, 只读, import 时加载
- 2s/action, 无网络, 无文件写
- Python: `"docs/official-fullhouse-engine/.venv310/Scripts/python.exe"`

## 验证结果汇总

| 轮次 | Seeds | td Δ | loss2k Δ | bust Δ |
|---|---|---|---|---|
| Train (5.1) | 3906-3908 | +54,686 | -1 | -1 |
| Unseen (5.2) | 3916-3920 | +11,032 | -3 | -5 |
| Holdout (5.4) | 3926-3935 | +117,247 | -10 | -6 |
| Adversarial (5.5) | 3931-3935 | +62,947 | -11 | -5 |

## 失败路线（已记录，不要重走）

- Safety veto (Phase 3): 误杀 first-raise, pav 恶化
- Pot-escalation guard (Phase 4.6-4.9): v0.1 太宽(-88% td), v0.2 太窄(无效果)
- Atlas v0 (min_count=5): 含噪声规则

## 比赛运行命令

```bash
# 跑 baseline C vs atlas_c 对比
"docs/official-fullhouse-engine/.venv310/Scripts/python.exe" -c "
import sys, random
sys.path.insert(0, '.')
from scripts.run_mybot_2_2_autotune_campaign import run_match_with_timeout
from scripts.tune_mybot_2_2_params import ledger_rows_for_result

BASE = 'REPO_ROOT/docs/official-fullhouse-engine/bots'
# 使用目录路径让 atlas bot 加载 data/
bp = {}
for b in table:
    if b == 'mybot_3_0_atlas_c':
        bp[b] = f'{BASE}/{b}'  # 目录路径
    else:
        bp[b] = f'{BASE}/{b}/bot.py'  # .py 文件路径
result = run_match_with_timeout(match_id, bp, hands, seed, timeout)
"
```
