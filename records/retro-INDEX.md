# retro/ 索引（A-06 迁移后）

> 本目录只保留**轮次运行时真值**，历史轮报与事件已迁独立归档仓。
> 迁移日期：2026-12-03 ｜ 归档仓：`../dev-agent-archive`（tag `archive-2026-12-03`）

## 主仓保留（6 个 + 当轮滚动）

| 文件 | 为什么留 |
|---|---|
| `pitfalls.json` | 坑台账真值（doc-freshness F6、retro-ledger/report、round-gate、verify-closure-commands、case-match） |
| `next-round.md` | 开局检查单（round-gate、retro-report --confirm-next） |
| `repair-plans.json` | `agent/code_task/materials.py:53` 材料装配真读 |
| `cases.json` | 案例库索引；`test_interop` 断言案例库非空真读 |
| `round-<N>-report.md`（当轮） | round-gate retro_artifacts 校验 |
| `round-<N>-candidates.md`（当轮） | 同上 |

## 运行时写入（本地生成，不跟踪）

`retro/` 同时是若干脚本的默认写入目录：

- `approve-patch.py:37` / `fix-apply.py:37` 的 `CASE_DIR`（案例索引）
- `retro-ledger.py --out retro`（台账与事件）
- `case-match.py --out retro` / `cases.json`

这些写入在迁移后变为本地未跟踪状态，功能不受影响；需要入库时 `git add -f`。

## 轮次滚动规则

1. 每轮收官：当轮 `round-<N>-report.md` / `-candidates.md` 用 `git add -f` 入库
2. 下一轮开局：把**上一轮**产物 `git rm --cached` 并同步归档仓
   （否则主仓文件数每轮 +2；详见 `docs/upgrade/a06-dependency-inventory.md` §2）
3. 归档同步：`python scripts/archive-migrate.py --src . --dst ../dev-agent-archive`

## 历史轮报去哪了

`retro/` 下原 743 个历史轮次产物（round-*-report、events-round-*、evidence）
与 13 个 archive 文件均在归档仓同路径可查。
