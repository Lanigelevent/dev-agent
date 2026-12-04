# A-06~A-08 结案证据（round-261）

> 结案依据：**D-181**（2026-12-03 总监批准口径修订）
> 结案时点：2026-12-03 11:20，主仓 HEAD `01ceafc`（真源 internal Git service 已同步，run 3703 success）
> 结论：**A-06 / A-07 / A-08 全部结案**

## 1. 验收口径与实测（D-181 四条）

| # | 口径 | 目标 | 实测 | 判定 |
|---|---|---|---|---|
| 1 | `git ls-files` | ≤ 350 | **328** | PASS |
| 2 | 浅克隆 `--depth 1` 的 `.git` | ≤ 3 MB | **1.8 MB** | PASS |
| 3 | 全量 clone 总目录 | ≤ 12 MB | **9.9 MB** | PASS |
| 4 | 归档仓可全量检索 | 1276 文件 / 0 不一致 | **1276 / mismatch 0** | PASS |

补充实测（供解释口径）：跟踪内容本体 **4.71MB**、浅克隆总目录 5.6MB、`reports/` 687K、`retro/` 1.1M。
原手册数值（clone<3MB、文件<300）**已由 D-181 修订**，因内容本体即超 3MB，不可达。

## 2. 交付物

| 项 | 位置 | 校验 |
|---|---|---|
| 归档仓（本地） | `../dev-agent-archive` | tag `archive-2026-12-03`，1279 文件 |
| 归档仓（异地） | 内网 internal Git service `zcx/dev-agent-archive`（私有） | main + tag 已推，远端克隆 1279 文件通过 |
| 离线备份 | `../_backups/dev-agent-archive-2026-12-03.bundle` | `git bundle verify` → complete history |
| 完整性清单 | 归档仓 `.archive-manifest.json` | 逐文件 sha256 |
| 检索与规则 | `reports/INDEX.md`、`retro/INDEX.md` | 归档坐标 / 白名单 / 取回 / 滚动规则 |
| 运维脚本 | `scripts/archive-migrate.py`、`archive-verify.py`、`archive-prune.py` | 同步 / 复核 / 清理 |
| 依赖清单 | `docs/upgrade/a06-dependency-inventory.md` | 六类依赖点全表 + 执行结果 |
| 决策材料 | `docs/upgrade/history-rewrite-decision.md` | 路线 A/B/口径三方案对比 |

## 3. 主仓白名单（13 个运行时真值）

`reports/` 侧 7 个：`deepswe/baseline-v1.44.0.json`、`release-gate/2.111.0/gate.json`、
`swebench/{agent-diagnosis,caliber,pro-baseline-v1.49.0,live-baseline-v1.49.0}.json`、
`precision-gate-round65/judge.json`。

`retro/` 侧 6 个：`pitfalls.json`、`next-round.md`、`repair-plans.json`、`cases.json`、
`round-<当轮>-report.md`、`round-<当轮>-candidates.md`。

含当轮滚动：上轮产物 `git rm --cached` + 归档同步，当轮 `git add -f`（见 `retro/INDEX.md`）。

## 4. 迁移规模（对照结案前）

| 指标 | 迁移前 | 现 | 变化 |
|---|---|---|---|
| `git ls-files` | 1583 | 328 | −1255 |
| `reports/` 工作区 | 71 M | 687 K | −98.7% |
| `retro/` 工作区 | 3.4 M | 1.1 M | −67.6% |
| `.git` | 5.9 M | 5.9 M | 不变（未重写历史） |

## 5. 验证命令（可复跑）

```bash
# 口径 1
git ls-files | wc -l
# 口径 2 / 3
git clone --depth 1 file://$PWD /tmp/sc && du -sh /tmp/sc/.git /tmp/sc
git clone file://$PWD /tmp/fc && du -sh /tmp/fc
# 口径 4（忽略 CRLF 的全量内容复核）
.venv/Scripts/python.exe scripts/archive-verify.py --root . \
    --archive ../dev-agent-archive --rev 50ae3d5
# 主仓门禁
python skills/self-iteration/scripts/doc-freshness.py --root .
python skills/self-iteration/scripts/doc-structure.py --root .
python skills/self-iteration/scripts/doc-drift.py --root .
python scripts/check-hardcoded-counts.py --root .
```

## 6. 已知未闭环（不影响本结案，已入 next-round 第 225 条）

1. **公开仓同步清单缺口**（round-262 部分闭环）：`bump-version.py` 已加入
   `DEFAULT_FILES`（16 个），脱敏扫描零敏感物。`doc-freshness.py` / `release-gate.py`
   暂不同步——前者 F6/F7/F10 依赖缺失（pitfalls/swebench/BASELINE），
   后者依赖链最长（doc-drift/secret-scan/license-check + R5/R6 语义不成立）。
   评估详见 `reports/sync-public-gap-assessment-r262.md`。
2. **mutation-sampler 覆盖率单行**：`subprocess.TimeoutExpired` 分支（1 行）依赖机器时序，
   基线记录了偶发命中；本轮发布以 `--skip-coverage` 标注跳过，CI 侧仍严格运行。
   → 下轮补确定性超时用例（`--timeout 1` + sleep 3s）。

## 7. 回滚

| 粒度 | 操作 |
|---|---|
| 单卡 | `git revert <sha>`（见 `docs/upgrade/phase-a-status.md` 提交序列） |
| 整批 | `git checkout pre-upgrade-20261202`（保留基线 tag）；归档仓不受影响 |
| 目录级 | 从归档仓 `cp ../dev-agent-archive/reports/<path> .` 或 `git show <迁移前提交>:<path>` |
| 归档仓 | 本地 + internal Git service + bundle 三副本，任一副本可恢复全量 |
