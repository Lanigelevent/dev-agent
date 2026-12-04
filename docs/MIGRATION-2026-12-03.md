# MIGRATION · dev-agent 文档合并记录

> **文件性质**：本次合并时点记录（非现行权威）；现行结构以 `docs/INDEX.md` 为准；后续已追加 `THIRD-PARTY.md` 与 `records/` 双件（开发日志/待办）。

日期：2026-12-03
规范：项目维护手册中的 DOC-STANDARD.md（仓外资产）
原仓库：`repos/internal Git service/dev-agent`（只读，未改动）
产出：`docs-optimized/dev-agent/`

## 1. 合并策略

- **说明性文档**合并为 8 份：README（已有）+ INDEX + ARCHITECTURE + DECISIONS + OPERATIONS + USAGE + TESTING + CONTRIBUTING + TROUBLESHOOTING。
- **权威正文保留**：`AGENTS.md`（约束/流程/组织）与 `BASELINE.md`（固定契约）复制到包根，作为唯一权威源；合并版文档只做读者视图与指针，不复制契约全文。
- **追加型记录**（CHANGELOG / BASELINE-HISTORY / ROADMAP / ROADMAP-HISTORY / PROGRESS / DECISIONS 全文 / upgrade / retro 台账与轮报）**原文复制**到 `records/`。
- 文档数量：说明性 20+ 份 → 8 份日常文档；`skills/*/SKILL.md`（组件契约）保留原位不合并。

## 2. 文件级映射

| 原文件 | 新位置 | 处理 |
|---|---|---|
| `docs/01-overview/README.md` | `docs/ARCHITECTURE.md` §1–2 | 合并，能力总览保留 |
| `docs/02-architecture/README.md` | `docs/ARCHITECTURE.md` §4–7 | 合并，组件表/数据流/局限保留 |
| `docs/GLOSSARY.md` | `docs/ARCHITECTURE.md` §3 | 四组术语全部保留 |
| `docs/03-decisions/README.md` + `docs/DECISIONS.md` | `docs/DECISIONS.md`（索引+摘要）+ `records/DECISIONS.md`（原文） | 57 条索引 + 11 条关键摘要 |
| `docs/06-operations/README.md` | `docs/OPERATIONS.md` §3、§8 | 命令风险表、事件账本保留 |
| `docs/06-operations/使用说明与配置.md` | `docs/OPERATIONS.md` §4 + `docs/USAGE.md` §1–5 | 拆分：配置进 OPERATIONS，用法进 USAGE |
| `docs/06-operations/开源依赖与上游跟踪.md` | 保留原位（仓库内） | 未复制；README 指向 |
| `docs/DEVELOPMENT.md` | `docs/OPERATIONS.md` §1–2、§5–6 + `docs/CONTRIBUTING.md` §3 + `docs/TESTING.md` §1、§5 | 环境/布局/发布/CI 拆入三份 |
| `docs/05-troubleshooting/README.md` | `docs/TROUBLESHOOTING.md` | 常见问题与台账读法保留 |
| `docs/08-memory/INDEX.md` | `docs/INDEX.md` §5–6 | 取数命令与高频上下文保留 |
| `docs/INDEX.md` | `docs/INDEX.md` | 重写导航 + 权威映射 + 取代关系 |
| `docs/RULES.md` | `docs/CONTRIBUTING.md` §1 | R-001~009、R-101~108 全部保留 |
| `CONTRIBUTING.md` / `SECURITY.md` / `CODE_OF_CONDUCT.md` | `docs/CONTRIBUTING.md` §4–6 | 合并 |
| `AGENTS.md` / `BASELINE.md` | 包根原文复制 | 唯一权威正文，不重写 |
| `README.md` 使用/测试/限制节 | `docs/USAGE.md` / `docs/TESTING.md` / `docs/ARCHITECTURE.md` §7 | 抽取 + README 保留摘要 |
| `CHANGELOG.md`、`docs/BASELINE-HISTORY.md`、`docs/ROADMAP*.md`、`docs/PROGRESS.md`、`docs/upgrade/` | `records/` | 原文复制 |
| `retro/next-round.md`、`pitfalls.json`、`round-261-*`、`reports/INDEX.md`、`retro/INDEX.md` | `records/` | 原文复制（两个 INDEX 改名为 reports-INDEX / retro-INDEX） |

## 3. 删除的重复内容（均可在原文中找回）

- 每份文档的元信息块（创建日期/状态/权威范围/复核期限/主导模式）。
- 各「类入口 README」的导航说明（01/02/03/04/05/06/07/08）：由 INDEX 统一承担。
- 各文档末尾「相关文档」表。
- README 与 docs 重复的能力清单、命令清单：README 保留摘要，细节在 docs。
- `docs/08-memory/INDEX.md` 的指针表与 `docs/INDEX.md` 的唯一权威映射：合并为一份。

## 4. 待确认项

1. **快照数值**：ARCHITECTURE 能力总览中的 Ruff 973/482/250、ast-grep 29/2、MCP 16 工具、13 技能 × 90+ 脚本均为当前快照；升级后须以矩阵文件与 `TOOLS` 为准。
2. **PROGRESS 时点**：`records/PROGRESS.md` 为 round-255 收官快照；当前 HEAD 已在其后多次提交，需确认是否以最新轮报为准。
3. **DECISIONS 缺号**：D-055..D-180 未逐条立条（正文散在 BASELINE-HISTORY 与 AGENTS），合并版保持原状并在索引中注明。
4. **开源依赖跟踪文档**：`docs/06-operations/开源依赖与上游跟踪.md` 未进合并包（保留在原仓），README/OPERATIONS 指向原路径；若交付包需要自包含，应复制到 `docs/`。
5. **swebench CRLF 补丁**：属环境操作步骤，原文在 DEVELOPMENT §10；合并版在 TESTING/USAGE 保留要点，完整命令仍需看原仓 `.venv` 补丁位置。

## 5. 验证

- 结构：8 份日常文档 H1 唯一、H2 分层。
- 链接：全包 Markdown 相对链接 37 个，0 断链（含包根 AGENTS/BASELINE 与 CI 文件）。
- 内容：命令、退出码、约束编号、契约数值、评测口径、决策编号逐条保留；未新增原文没有的功能或命令。

## 6. 回滚

删除 `docs-optimized/dev-agent/` 即可；原仓库未改动。