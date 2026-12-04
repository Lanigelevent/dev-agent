# dev-agent · 文档索引

> **权威范围**：日常文档导航与登记（八份日常 + 公开项目引用台账）。
> **不是权威**：事实正文在各文档与源码；记录原文在 `records/`。

> 唯一导航。回答「读哪份、哪份权威、旧文档去哪了」。
> 维护规则：同一事实只在权威处写正文，其余位置只放指针；失效/被取代的文档直接删除并清引用（本合并版保留原文于 `records/` 以便追溯）。

## 1. 阅读路径

| 你是 | 从这里开始 |
|---|---|
| **要用它** | 根 `README.md` → `docs/USAGE.md` → 卡住查 `docs/TROUBLESHOOTING.md` |
| **要改它** | `docs/ARCHITECTURE.md` → `docs/CONTRIBUTING.md` → `docs/TESTING.md` |
| **要装它** | `docs/OPERATIONS.md` |
| **要评估** | `README.md`（边界）→ `ARCHITECTURE.md` 第 7 节（局限）→ `TESTING.md` 第 2–3 节（口径） |
| **接手** | 本页 → `records/next-round.md` → `records/PROGRESS.md` → session-probe |

## 2. 文档地图与权威范围

| 文件 | 权威范围 | 不管什么 |
|---|---|---|
| `README.md` / `README.en.md` | 门面：定位、十节摘要、入口 | 命令细节、契约全文 |
| `docs/INDEX.md` | 导航、阅读路径、权威映射、取数命令 | 技术事实 |
| `docs/ARCHITECTURE.md` | 定位、能力、术语、分层、组件、数据流、集成、架构局限 | 命令与配置（OPERATIONS） |
| `docs/DECISIONS.md` | 57 条决策索引 + 11 条关键摘要 + 状态规则 | 论证正文（records/DECISIONS.md） |
| `docs/OPERATIONS.md` | 环境、布局、命令风险、配置、发布、CI、归档 | 测试与评测（TESTING） |
| `docs/USAGE.md` | 评审/修复/复盘/SWE-bench 用法、MCP 工具面、退出码 | 环境搭建 |
| `docs/TESTING.md` | 契约测试、评测四类、精度基线、门禁、CI、未覆盖 | 工程纪律（CONTRIBUTING） |
| `docs/CONTRIBUTING.md` | R-001~009、R-101~108、组织架构、扩展 checklist、安全、COC | 技术机制 |
| `docs/TROUBLESHOOTING.md` | 常见故障、台账读法、人工介入与降级语义 | 台账真值（records/pitfalls.json） |
| `docs/THIRD-PARTY.md` | 公开项目引用台账：依赖、评测语料、CI Action 来源与仓库地址 | 上游条款 |

## 3. 查阅型资产（项目根，不参与日常阅读）

| 路径 | 内容 | 纪律 |
|---|---|---|
| `records/CHANGELOG.md` | 逐版变更与诚实边界 | 只增不改 |
| `records/BASELINE-HISTORY.md` | 版本沿革与逐轮证据（223KB） | 冻结层 |
| `records/ROADMAP.md` / `records/ROADMAP-HISTORY.md` | 现行路线与沿革 | 现行卷管方向 |
| `records/PROGRESS.md` | 当前快照（round-255 收官时点） | 时点快照 |
| `records/DECISIONS.md` | 57 条决策完整论证（115KB） | 只追加 |
| `records/next-round.md` | 人工维护的开局检查单与全项目待办 | **待办唯一事实源** |
| `records/pitfalls.json` | 坑台账真值 | 机械维护 |
| `records/round-261-report.md` / `-candidates.md` | 最近轮报与候选 | 生成物 |
| `records/reports-INDEX.md` / `records/retro-INDEX.md` | 运行时真值白名单与归档规则 | — |
| `records/upgrade/` | 升级专项（P/A 阶段、A-06/A-08 结案、历史重写决策） | 只增不改 |
| `reports/`、`retro/`（仓库内） | 运行时真值目录 | 历史证据在归档仓 `../dev-agent-archive` |

## 4. 唯一权威映射（冲突裁决）

| 事实类别 | 唯一权威 |
|---|---|
| 项目定位、能力、术语 | `docs/ARCHITECTURE.md`（术语以 `records/` 与各 SKILL.md 为准） |
| 智能体主流程 0–10、硬约束、维护红线、组织架构、脚本清单 | 仓库根 `AGENTS.md`（本合并版 `docs/CONTRIBUTING.md` 为读者视图） |
| 固定契约、输出 schema、退出码、评分/闸门/评测/互操作契约 | 仓库根 `BASELINE.md` |
| 决策论证与状态 | `records/DECISIONS.md`（索引见 `docs/DECISIONS.md`） |
| 环境/扩展/发布 | `docs/OPERATIONS.md`（原 DEVELOPMENT 全文仍为权威源） |
| 待办与开局检查单 | `records/next-round.md` |
| 坑的现象/根因/对策 | `records/pitfalls.json` |
| 当前版本/契约数/覆盖率 | 现取命令（见第 5 节），不抄数值 |

## 5. 取数命令（数字现取）

| 量 | 取数命令 |
|---|---|
| 版本 | `.venv/Scripts/python.exe -c "import json;print(json.load(open('.zcode-plugin/plugin.json'))['version'])"` |
| 契约测试数 | `.venv/Scripts/python.exe -m unittest discover -s tests -v 2>&1（取 "^Ran" 行）` |
| 技能/脚本数 | `.venv/Scripts/python.exe -c "from pathlib import Path;print(len([d for d in Path('skills').iterdir() if d.is_dir()]), len(list(Path('skills').glob('*/scripts/*.py'))))"` |
| 台账计数 | `.venv/Scripts/python.exe -c "import json;d=json.load(open('retro/pitfalls.json',encoding='utf-8'));items=d['pitfalls'];from collections import Counter;print(Counter(i['status'] for i in items))"` |
| 覆盖率 | `coverage-gate.py check --root .`（live 实测或 --measured 复用） |
| 最近提交 | `git log --oneline -1` |

## 6. 高频上下文

- 当前版本/轮次：按第 5 节现取，不抄数值。
- 活跃约束：硬约束 9 条 + 维护红线 8 条（`docs/CONTRIBUTING.md` 第 1 节）。
- 每轮开局：先读 `records/next-round.md` + `round-gate.py open`（五项全 PASS 才开工）。
- 每轮收官：bump-version → 文档回填 → close 闸 → 发布闸 → 复盘 → 双提交。

## 7. 取代关系（本次合并）

| 原文档 | 现位置 |
|---|---|
| `docs/01-overview/README.md` | `docs/ARCHITECTURE.md` §1–2 |
| `docs/02-architecture/README.md` | `docs/ARCHITECTURE.md` §4–7 |
| `docs/GLOSSARY.md` | `docs/ARCHITECTURE.md` §3 |
| `docs/RULES.md` | `docs/CONTRIBUTING.md` §1 |
| `docs/06-operations/README.md` + `使用说明与配置.md` | `docs/OPERATIONS.md` + `docs/USAGE.md` |
| `docs/DEVELOPMENT.md` | `docs/OPERATIONS.md`（环境/发布/CI）+ `docs/CONTRIBUTING.md`（扩展）+ `docs/TESTING.md`（测试） |
| `docs/05-troubleshooting/README.md` | `docs/TROUBLESHOOTING.md` |
| `docs/08-memory/INDEX.md` | 本页 §5–6 |
| `docs/INDEX.md` | 本页 |
| `docs/DECISIONS.md` | `docs/DECISIONS.md`（索引）+ `records/DECISIONS.md`（原文） |
| `docs/PROGRESS.md`、`BASELINE-HISTORY.md`、`ROADMAP*.md`、`upgrade/` | `records/` 原文 |

## 8. 文档结构变更提示（本轮合并）

说明性文档由 20+ 份收敛为 8 份日常文档 + `THIRD-PARTY.md`；`AGENTS.md` 与 `BASELINE.md` 仍保留在仓库根作为约束/契约的唯一权威正文，本索引提供读者入口。合并明细见 `MIGRATION.md`。