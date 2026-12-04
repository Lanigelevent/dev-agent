# A-06~A-08 全迁移依赖清单（round-260 实测）

> 实测时点：2026-12-03 00:20，HEAD `adb6357`（分支 `upgrade/phase-a`）。
> 目的：回答「全迁移要做哪些事、会碰到哪些依赖、能不能达到手册验收」。
> 本文只做清单与判断，**不改任何代码**。

## 0. 三条硬结论（先看这个）

1. **真正入库的体量远小于目录体积**：`reports/` + `retro/` 共 **1275 个跟踪文件、4.68MB**；
   `reports/_work/` 的 67MB **从未入库**（`.gitignore:15` 已忽略），不构成迁移对象。
2. **手册 A-08 的 clone < 3MB 对本项目不可达**（实测修正）：跟踪内容本体
   **4.69MB** > 3MB；全量 clone 9.9MB、浅克隆 7.3MB、浅克隆 `.git` 1.8MB。
   即使 `filter-repo` 重写历史（代价：全部 sha 变、tag 失效、公开仓强推），
   总目录也只能降到约 6MB，**仍达不到 3MB**。→ 应改口径，详见
   [history-rewrite-decision.md](history-rewrite-decision.md)。
3. **文件数目标是 < 300，实测差 16~17**：按下方白名单保留 9 个文件（本文随文档保留则 10 个），
   迁移后 `git ls-files` = **316~317**。再迁 16~17 个非运行时文件即可达标，
   或把目标改成 < 320。

## 1. 不可迁白名单（运行时真值，迁了必断）

| # | 路径 | 体积 | 谁在读 |
|---|---|---|---|
| 1 | `retro/pitfalls.json` | 304KB | doc-freshness F6、retro-ledger、retro-report、round-gate、verify-closure-commands、case-match |
| 2 | `retro/next-round.md` | 176KB | round-gate（开局检查单）、retro-report（--confirm-next 护栏） |
| 3 | `retro/round-<N>-report.md`（**当轮**） | 每轮 1 个 | round-gate `retro_artifacts` 校验 |
| 4 | `retro/round-<N>-candidates.md`（**当轮**） | 每轮 1 个 | 同上 |
| 5 | `reports/swebench/code-review-agent.agent-diagnosis.json` | 小 | doc-freshness F7（agent 侧口径真值） |
| 6 | `reports/swebench/code-review-agent.caliber.json` | 小 | doc-freshness F7 回退真值 |
| 7 | `reports/deepswe/baseline-v1.44.0.json` | 7.7KB | `test_gold_sample`（:748）**与 doc-freshness F8**（:123）真读 |
| 8 | `reports/release-gate/<当前版本>/gate.json` | 每版 1 个 | 发布签核证据（`--out` 约定路径；当前 `2.111.0/gate.json`） |
| 9 | `retro/repair-plans.json` | 12KB | `agent/code_task/materials.py:53` 真读（材料装配） |

> 另：`retro/` 还是若干脚本的**运行时写入目录**（`approve-patch.py:37`、`fix-apply.py:37`
> 的 `CASE_DIR`；`retro-ledger` 的 `--out`）。gitignore 后这些写入变成本地未跟踪状态，
> 功能不受影响，但需在 `.gitignore` 里放行白名单 4 个 retro 文件。

> 注：`skills/self-iteration/coverage-baseline.json` 不在 reports/retro 内，不受影响。
> 覆盖率门禁默认基线就在 skills/ 下（`DEFAULT_BASELINE`），无需迁移。

## 2. 可迁清单（纯历史，代码不读）

| 目录/类别 | 文件数 | 体积 | 说明 |
|---|---|---|---|
| `reports/` 历史轮次产物（`*-round*`、`*-r<NN>`） | 180 | 1.18MB | 轮报、bench、A/B 对照 |
| `retro/round-*-report.md` / `events-round-*.json` 历史 | 743 | 1.02MB | 除当轮外的轮次产物 |
| `reports/release-gate/` 除当前版本 | 约 138 | 0.64MB | 旧版本发布证据 |
| `reports/swebench/` 除 F7 两个真值文件 | 60 | 0.47MB | 历史 run / 合并审计 |
| `reports/real-corpus-*` | 23 | 0.35MB | 真实语料实验 |
| `reports/host-arm-*` / `host-swr-*` | 9 | 0.29MB | 宿主臂实证 |
| `reports/` 其他（cost-demo / ledger-demo / review-* / aci-* 等） | 91 | 0.28MB | 各类实验产物 |
| `retro/archive/`（案例库本地档案） | 13 | 18KB | 链接型索引可留，正文可迁 |
| `retro/cases.json`（案例库索引，可重建） | 1 | 7.8KB | 可迁 |

**合计可迁 1266 个文件 / 4.19MB**（reports 509 + retro 757）。
迁移后主仓保留 316~317 个跟踪文件（含下方 9 个白名单文件；本文归属见 §0 第 3 条）。

> 明细分类互有重叠（如旧 release-gate 证据也含轮次号），故明细之和与实测 1266 有差，
> 以实测合计为准。

**⚠️ 当轮产物会持续增长**：白名单 #3/#4 每轮新增 2 个文件（report + candidates）。
若不处置，主仓文件数每轮 +2，一年约 +100。**必须在每轮收官时把上一轮产物移入归档仓**
（或改为「只留当轮 + 上轮」，其余滚动归档），否则 317 会缓慢回涨。

## 3. 依赖点全表

### 3.1 代码真读（迁移必须改）

| 文件:行 | 依赖 | 处置 |
|---|---|---|
| `skills/self-iteration/scripts/doc-freshness.py:62` | `PITFALLS = Path("retro")/"pitfalls.json"` | 白名单保留，**不改** |
| `skills/self-iteration/scripts/doc-freshness.py:123` | `reports/deepswe/baseline-v1.44.0.json`（F8） | 白名单保留，**不改** |
| `skills/self-iteration/scripts/doc-freshness.py:240-242` | `reports/swebench/code-review-agent.*.json` | 白名单保留，**不改** |
| `skills/self-iteration/scripts/round-gate.py:413-416,430-433,454-458` | next-round + pitfalls + 当轮三产物 | 白名单保留，**不改** |
| `skills/director/scripts/org-scorecard.py:123` | 默认扫 `["retro","runs"]` | 改默认根（如 `["state","runs"]`）或保留 retro 空壳 |
| `agent/code_task/materials.py:53` | `AGENT_ROOT/"retro"/"repair-plans.json"` | 白名单保留，**不改** |
| `skills/approval/scripts/approve-patch.py:37` + `skills/repair/scripts/fix-apply.py:37` | `CASE_DIR = ROOT/"retro"`（写案例索引） | gitignore 后本地生成，**不改** |
| `agent/trace.py:53` | `trace_dir="reports/traces"`（写 trace） | gitignore 后本地生成，**不改** |
| `scripts/verify-closure-commands.py:110` | `DEFAULT_LEDGER="retro/pitfalls.json"` | 白名单保留，**不改** |
| `tests/test_gold_sample.py:748` | `ROOT/"reports"/"deepswe"/"baseline-v1.44.0.json"` | 白名单保留，**不改** |

> 其余 `grep` 命中均为 docstring 用法示例或 `argv` 传入路径，**不构成硬依赖**。

### 3.2 CI（`.github/workflows/self-check.yml`）

| 行 | 依赖 | 处置 |
|---|---|---|
| 104-105 | `reports/_work/latency-ci.json` | 产物目录，已 ignore，**不改** |
| 118,123-124 | `reports/_work/mcp-scan-nightly.json` | 同上，**不改** |

CI 不读取任何历史 reports 内容 → 迁移对 CI 零影响（唯一例外是 release-gate 证据目录，见 3.1）。

### 3.3 测试（9 文件 16 处命中，真读 4 处）

| 文件:行 | 性质 | 处置 |
|---|---|---|
| `test_gold_sample.py:742/748` | 真读 baseline | 白名单保留 |
| `test_director.py:303` | `--local-ref retro/round-1-report.md` 仅存字符串（case-archive 不校验存在） | 不改；语义上指向归档仓 |
| `test_director.py:156/283/325` | `--from-ledger retro/pitfalls.json` 真读 | 白名单保留 |
| `test_agent.py:135/1914/2815`、`test_scripts_gates.py:534/540`、`test_retro.py:330`、`_scripts_common.py:33/256`、`test_env_guard.py:36`、`test_memory_pipeline.py:16` | 注释 / docstring / 文案 | 不改 |

### 3.4 文档（406 处引用，仅 1 处 md 链接）

| 文档 | 引用数 | 形式 |
|---|---|---|
| `docs/ROADMAP-HISTORY.md` | 170 | 纯文本路径 |
| `docs/BASELINE-HISTORY.md` | 114 | 纯文本 |
| `docs/DECISIONS.md` | 68 | 纯文本 |
| `docs/DEVELOPMENT.md` | 10 | 纯文本 |
| `docs/PROGRESS.md` / `GLOSSARY.md` / `BASELINE.md` / `README.md` / `docs/INDEX.md` / `AGENTS.md` | 共 30 | 纯文本（README 有 1 处 md 链接） |

**迁移后不需要批量改链接语法**（405/406 是纯文本），只需在 `docs/INDEX.md` 与 README 文档地图
加一句「历史证据见归档仓 `<url>`，路径前缀 `reports/`、`retro/` 可平移到归档仓根」。

### 3.5 管道

| 文件:行 | 依赖 | 处置 |
|---|---|---|
| `scripts/sync-public.py:59` | 注释说明「文档类不进机械清单」 | 迁移后需确认公开仓同步不搬归档仓内容，**清单不变** |
| `scripts/publish-pipeline.py` | 不直接读 reports | **不改** |

### 3.6 `.gitignore` 现状

```
runs/                 (已忽略)
reports/_work/        (已忽略)
retro/agent-memory.jsonl (已忽略)
```

迁移后新增：`reports/*` 与 `retro/*` 忽略，再按白名单 `!` 逐条放行 9 个文件。

> gitignore 注意：父目录被忽略后子项 `!` 不生效，需先 `!reports/`、`!retro/`，
> 再用 `reports/*` + 逐条 `!` 放行；或用 `git ls-files` 精确管理跟踪集。

## 4. 迁移后必须同步的改动（共 4 类）

1. **代码 1 处**：`org-scorecard.py:123` 默认扫描根（若 retro 变空壳需改）。
2. **测试 0–1 处**：仅当 `test_director` 的 `local-ref` 语义要求本地存在才需改（当前不要求）。
3. **文档 3 处**：README 文档地图、`docs/INDEX.md`、`docs/DEVELOPMENT.md` 目录树说明加归档仓指针。
4. **仓库配置 1 处**：`.gitignore` 白名单规则 + `reports/INDEX.md` / `retro/INDEX.md` 检索页。

## 5. 风险与验收

| 风险 | 影响 | 缓解 |
|---|---|---|
| **历史重写** | 所有 commit sha 变、`pre-upgrade-20261202` 与既有 tag 全部失效、公开仓需强推 | 只在私仓做；公开仓另建；或改验收为浅克隆 |
| 归档仓不可达 | 离线/无网时查不到历史证据 | 归档仓同步到内网 internal Git service 镜像；本地保留 git bundle |
| CI 拉取归档仓 | 发布闸证据路径变化 | 当前版本证据留主仓（白名单 #8） |
| 回滚成本 | 白名单误判导致门禁断 | 先 dry-run：`git rm --cached` 后跑全量门禁验证 |
| 证据可追溯性 | 文档引用的路径在主仓 404 | 406 处纯文本引用统一说明「归档仓相对路径」（仅 1 处 md 链接需改写） |

**验收命令（手册 A-08，实测值）**：
- `git ls-files | wc -l` < 300 → 白名单 9 文件方案迁移后 **316~317**，距目标差 **16~17**
- clone / `.git` 体积 < 3MB → 当前 `size-pack 4.51MiB`，**必须重写历史或浅克隆**，单靠迁移不达标
- 全量门禁绿 → 需先清存量红（`tree_sitter_go` 等 63 错，见 `logs/suite-upgrade-phase-a-run1.log`）

## 6. 两种执行路线

### 路线 A：温和迁移（保 sha，推荐先做）
- 迁 1266 个纯历史文件，保留白名单 9 个文件（本文随文档保留）
- 结果：1583 → **316~317 文件**（未达 300，差 16~17）；`.git` 包不变，clone 仍 4.5MB
- **配套**：每轮收官把上一轮 report/candidates 移入归档仓（否则每轮 +2 回涨）
- 优点：零历史风险、零 tag 失效、可逐目录 revert
- 缺点：A-08 两项验收均不达标，只能做到「主仓只留运行时」

### 路线 B：彻底迁移（重写历史，达标准）
- 路线 A + `git filter-repo --path reports --path retro --invert-paths --force`
- 结果：文件 316~317（再迁 16~17 个可达 <300）、历史包预计降到源码本体量级，clone < 3MB 可达成
- 代价：全部 sha 变、tag 重建、公开仓强推、所有外部引用（issue/PR/文档外链）失联
- 前置：必须先完成路线 A 并让历史证据在归档仓可查，再重写

## 7. 建议

**先做路线 A**，把「主仓只留运行时真值」这个结构性问题解决（可逆、零风险）；
`filter-repo` 重写历史建议延后到「归档仓稳定运行 ≥1 个月」且「外部引用已迁移」之后，
或直接把 A-08 验收改为「浅克隆 < 3MB」。这样既解决仓库臃肿，又不付出 sha 全变的代价。

## 8. 实际执行结果（2026-12-03 路线 A 落地）

### 8.1 执行链

| 步骤 | 结果 |
|---|---|
| 归档仓建立 | `../dev-agent-archive`，提交 `4987a33`，tag `archive-2026-12-03`，1276 文件 / 4.69MB |
| 完整性 | `.archive-manifest.json` 逐文件 sha256；源/归档/清单三方**全量复核 1276 文件 0 不一致** |
| 主仓取消跟踪 | `git rm -r --cached reports retro`，1265 文件移出 |
| 白名单 | **实际 13 个**（比预估 9 个多 4 个测试真值，见 8.2） |
| 工作区瘦身 | 删除 1265 个已归档文件 + 5 个 coverage 临时目录（66MB） |
| 体积 | `reports/` 67M → **819K**；`retro/` 3.4M → **1001K**；跟踪 1583 → **327** |

### 8.2 预判漏项（被测试抓出，已修正）

初次白名单 9 个，删完工作区后 `test_gold_sample` 与 `test_eval_metrics` 红：

| 漏项 | 谁读 | 处置 |
|---|---|---|
| `reports/swebench/pro-baseline-v1.49.0.json` | `test_gold_sample.TestProLiveBaselines` | 从归档仓恢复 + 白名单 |
| `reports/swebench/live-baseline-v1.49.0.json` | 同上 | 同上 |
| `reports/precision-gate-round65/judge.json` | `test_eval_metrics.JUDGE_ARTIFACT` | 同上 |
| `retro/cases.json` | `test_interop.test_director_tool_route_and_match` 断言案例库非空（全量测试才暴露） | 从归档仓恢复 + 白名单 |

**教训**：白名单必须由「**全量**测试全绿」反推，不能只靠 grep 代码路径，也不能只跑相关子集——
三个基线是模块级常量（`BASELINE`/`JUDGE_ARTIFACT`）被 `_load(name)` 间接引用；
`cases.json` 只被 interop 的端到端断言间接依赖，单跑 retro/director 子集不会发现。

### 8.3 未达成的手册验收

| 验收（D-181 修订后） | 目标 | 实测 | 结论 |
|---|---|---|---|
| `git ls-files` | ≤ 350 | 328 | **PASS** |
| 浅克隆 `.git` | ≤ 3MB | 1.8MB | **PASS** |
| 全量 clone 总目录 | ≤ 12MB | 9.9MB | **PASS** |
| 归档仓可检索 | 1276 / 0 不一致 | 通过 | **PASS** |

原手册口径（<300 文件 / <3MB clone）已被 **D-181** 修订：内容本体 4.69MB 即超 3MB，
任何方案不可达。结案见 [a06-a08-closure.md](a06-a08-closure.md)。

### 8.4 后续维护

- 每轮收官：上一轮 report/candidates `git rm --cached` + 归档同步（否则每轮 +2）
- 归档同步命令：`python scripts/archive-migrate.py --src . --dst ../dev-agent-archive`
- 白名单新增：`git add -f` + `.gitignore` 放行 + `reports/INDEX.md` 登记原因
