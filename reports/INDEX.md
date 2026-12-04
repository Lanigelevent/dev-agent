# reports/ 索引（A-06 迁移后）

> 本目录在主仓只保留**运行时真值**，历史证据已迁独立归档仓。
> 迁移日期：2026-12-03 ｜ 决策：升级手册 A-06~A-08 路线 A（保 sha 温和迁移）

## 归档仓

| 项 | 值 |
|---|---|
| 位置 | `../dev-agent-archive`（与主仓同级） |
| 快照提交 | `4987a33` ｜ tag `archive-2026-12-03`（当前 HEAD `b88e5f6` 为补充说明提交） |
| 规模 | 1276 文件 / 4.69MB |
| 完整性 | `.archive-manifest.json` 逐文件 sha256；源/归档/清单三方全量复核 0 不一致 |
| 异地副本 | 内网 internal Git service 私有仓 `zcx/dev-agent-archive`（main + tag 已推送，远端克隆 1279 文件校验通过） |
| 离线备份 | `../_backups/dev-agent-archive-2026-12-03.bundle`（1.4MB，`git bundle verify` 通过） |

取回单个历史文件：

```bash
# 方式一：从归档仓复制
cp ../dev-agent-archive/reports/<path> reports/<path>
# 方式二：从主仓 git 历史取（迁移提交之前的版本仍在）
git show 316ff59^:reports/<path> > /tmp/old.md
```

完整性复核（忽略行尾 CRLF，比对 git 历史与归档副本内容）：

```bash
python scripts/archive-verify.py --root . --archive ../dev-agent-archive --rev 50ae3d5
# 期望：checked 1276 / mismatch 0
```

## 主仓保留白名单（7 个）

| 文件 | 为什么留 |
|---|---|
| `deepswe/baseline-v1.44.0.json` | `test_gold_sample` + doc-freshness F8 真读 |
| `release-gate/<当前版本>/gate.json` | 发布签核证据（当前 2.111.0） |
| `swebench/code-review-agent.agent-diagnosis.json` | doc-freshness F7 真值 |
| `swebench/code-review-agent.caliber.json` | F7 回退真值 |
| `swebench/pro-baseline-v1.49.0.json` | `test_gold_sample.TestProLiveBaselines` 真读 |
| `swebench/live-baseline-v1.49.0.json` | 同上 |
| `precision-gate-round65/judge.json` | `test_eval_metrics.JUDGE_ARTIFACT` 真读 |

另有 `retro/` 侧 6 个（见 `retro/INDEX.md`）。合计 13 个白名单文件。

## 新增文件流程

1. 当轮产物（发布闸证据、当轮轮报）需要入库时：`git add -f reports/<path>`
   （`.gitignore` 已整目录忽略，显式 `-f` 即跟踪）
2. 若需长期保留新类目：在 `.gitignore` 白名单加规则，并在本表登记原因
3. 归档仓每轮收官同步一次：`python scripts/archive-migrate.py --src . --dst ../dev-agent-archive`

## 历史报告去哪了

`reports/` 下原 509 个历史文件（轮报、bench、真实语料、宿主臂、A/B 对照等）
均在归档仓同路径下可查。文档中出现的 `reports/xxx` 路径若无对应文件，
按归档仓相对路径解读。
