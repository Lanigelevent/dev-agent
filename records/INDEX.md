# records · 追加型记录（原文保留）

本目录保存**只增不改**的历史、进度、决策与运行时真值清单。内容未改写，仅从原仓库迁移；引用方一律以本目录文件为准。

| 文件 | 原路径 | 内容 |
|---|---|---|
| `CHANGELOG.md` | `CHANGELOG.md` | 逐版变更与诚实边界 |
| `BASELINE-HISTORY.md` | `docs/BASELINE-HISTORY.md` | 版本沿革与逐轮证据（223KB，冻结层） |
| `ROADMAP.md` | `docs/ROADMAP.md` | 现行路线阶段与方向 |
| `ROADMAP-HISTORY.md` | `docs/ROADMAP-HISTORY.md` | 路线沿革（只增不改） |
| `PROGRESS.md` | `docs/PROGRESS.md` | 当前快照（round-255 收官时点） |
| `DECISIONS.md` | `docs/DECISIONS.md` | 57 条决策完整论证（115KB） |
| `next-round.md` | `retro/next-round.md` | 人工维护的开局检查单与全项目待办（唯一事实源） |
| `pitfalls.json` | `retro/pitfalls.json` | 坑台账真值（机械维护） |
| `round-261-report.md` / `round-261-candidates.md` | `retro/` | 最近轮报与机器候选 |
| `reports-INDEX.md` | `reports/INDEX.md` | 运行时真值白名单与归档规则 |
| `retro-INDEX.md` | `retro/INDEX.md` | 台账/轮报保留口径与归档规则 |
| `upgrade/` | `docs/upgrade/` | 升级专项：P/A 阶段状态、A-06 依赖清单、A-06~A-08 结案、历史重写决策 |

## 纪律

- 只追加、不回改历史条目；被取代的内容不删除，状态改为「已被替代/已废止」。
- 历史快照仅用于追溯，**不得据其推断当前行为**；当前事实见 `../docs/`。
- 轮报由 `retro-report.py` 生成，不手工编辑；`next-round.md` 由人工维护，轮报不写它。
- `reports/`、`retro/` 整目录已 gitignore（A-06），历史证据在归档仓 `../dev-agent-archive`（tag `archive-2026-12-03`）。