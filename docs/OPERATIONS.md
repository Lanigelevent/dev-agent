# dev-agent · 安装、配置与运维

> 权威范围：环境搭建、仓库布局、命令与风险、配置（agent.json / LLM / 环境变量）、发布流程、Git 与 CI、产物归档。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：机制见 `ARCHITECTURE.md`；测试与评测细节见 `TESTING.md`；纪律见 `CONTRIBUTING.md`。

## 1. 环境搭建

| 层 | 要求 | 说明 |
|---|---|---|
| 治理壳（skills/*/scripts、llm/、mcp/） | Python ≥ 3.11，纯标准库 | 零依赖可直接跑，任何机器可分发 |
| 引擎层（engines/、agent/） | 项目根 `.venv`（Python 3.12） | 白名单第三方：ruff、libcst、tree-sitter 系、ast-grep-py、hypothesis |
| isolated 层（LGPL） | 按需安装 | semgrep、pynguin 仅 subprocess 隔离调用，禁 import |

```bash
# 创建/重建 .venv（uv 走清华镜像，见 pyproject.toml [tool.uv]）
uv sync
# LGPL 基线对照组件（可选，不进运行时 import 链）
uv sync --extra isolated
```

- 开局自检：`python skills/self-iteration/scripts/session-probe.py --root .`（含 doc-drift 15 问、死代码扫描、视角反向验证；退出码 0=全绿）。
- 引擎与编码循环脚本用 `.venv/Scripts/python`（Windows）或 `.venv/bin/python` 运行；治理壳用全局 `python`。全量测试会 import 引擎层（tree-sitter），必须用 .venv 的解释器，否则出现 14 例 `ModuleNotFoundError: tree_sitter_python`——那是环境错，不是代码回归。

## 2. 仓库布局

```text
skills/              治理壳主体：13 个技能，每技能 SKILL.md + scripts/
  approval/            审核人（闸 1 范围裁定 / 闸 2 补丁准出）
  code-review/         ZCode 总入口技能
  director/            总监（org-route / case-match / research-brief / org-scorecard / case-archive）
  eval-harness/        评测（synth 基准 / 真实语料 / SWE-bench 桥 / DeepSWE / 精度报告 / 指纹）
  git-change-analysis/ 预检门 / 边界形态 / 代码图缓存
  multi-agent-review/  硬规则 / 污点流 / 派发计划 / 材料校验 / 覆盖度 / 发现校验
  orchestrator/        runner.py（0-10 步编排）/ pr-kit / pr-publish
  production-guardrails/ 审计 / 断点 / 人工门 / 报告与 schema 校验 / 误报库 / args / 事件账本
  prompt-enhancement/  意图解析
  repair/              修复团队（fix-plan / fix-patch / fix-apply 唯一落盘口）
  retro/               迭代官（坑台账 / 轮报 / 记忆检索与压缩）
  risk-scoring/        三维风险评分
  self-iteration/      开局探针 / 文档漂移 / 死代码 / 收敛判定 / 端到端
engines/             引擎适配层：ruff_adapter / libcst_adapter / astgrep_adapter / testgen + 三份矩阵 JSON
agent/               编码循环：repo_map / edit_formats / code-task / trace / swe_run
llm/                 provider.py：openai 兼容后端 + host 宿主文件协议
mcp/review_mcp.py    MCP stdio 服务器（16 工具，JSON-RPC 2.0 / 2025-06-18）
commands/            ZCode 命令定义（/code-review）
.zcode-plugin/       ZCode 插件清单（版本唯一事实源）
interop/             DeepSeek Harness 接线示例
scripts/             评测与运维脚本（镜像探测、归档同步、发布管道等）
tests/               契约级断言集（unittest，含临时 git 仓库端到端与反向验证）
reports/ retro/      运行时真值目录（历史证据在归档仓，见各自 INDEX.md）
datasets/ runs/ logs/ corpus/  评测与运行产物（.gitignore，不入库）
```

## 3. 命令与风险

| 命令 | 风险档 |
|---|---|
| `runner.py --repo <仓库> --range A..B` | 只读评审 |
| `docker-mirror-probe.py --image <owner/repo>` | 只读探测（硬约束 8 前置） |
| `session-probe.py` / `doc-drift.py` / `doc-freshness.py` / `round-gate.py open` | 只读自检 |
| `release-gate.py` | 只读（不打 tag；`--out` 证据除外） |
| `round-gate.py close --round N` | 只读校验 |
| `bump-version.py --apply` | 有副作用（六处版本+计数落盘；失败零写入） |
| `retro-ledger.py`（无 --close/--archive） | 有副作用（台账追加） |
| `fix-apply.py --apply` | 不可逆级（受治理写仓库；任一闸失败自动回滚） |
| `fix-apply.py --undo` | 不可逆级（撤修复分支） |
| `pr-publish.py` | 有副作用（只创建 PR 不合并；token 只走环境变量） |
| `round-gate.py close --round N --round-type light` | 只读校验（轻量收官：零代码轮单跑 run1 全绿即可） |
| `review-quality-gate.py check --findings <f.json>` | 只读校验（D-053 门禁：全 [] 批次须附 batch_note；evidence 覆盖 / unparsed 率） |
| `mutation-sampler.py run --target <m.py> --tests <t.py> --max-mutants N` | 有副作用（临时翻转 target 后 finally 恢复） |
| `swrenbench-import.py review --batch-note <text>` | 有副作用（写 findings.json；全 [] 批次无 batch_note 时 judge rc=1 拦截） |
| `pip-audit -l`（.venv 内） | 只读探测（OSV CVE 扫描；nightly 已固化） |

## 4. 配置

### 运行参数

`agent.json` 的 `args`（超时、预算、轮数、评测配置）；脚本经 `manifest_args.py` 真读，未显式传 `--config/--agent-json` 时按「CWD → 项目根」定位。

### LLM 接入（可选，缺失自动降级为纯确定性评审）

```bash
# OpenAI 兼容端点
export REVIEW_LLM_BASE_URL=https://<端点>/v1
export REVIEW_LLM_API_KEY=<密钥>
export REVIEW_LLM_MODEL=<模型名>

# 或桌面宿主模型协议（零 API key，会话内推荐）
export CRA_LLM_PROVIDER=host
```

| 变量 | 作用 | 默认 |
|---|---|---|
| `CRA_LLM_PROVIDER` | `host` / `openai` / `none` | 未显式时：配置了 BASE_URL+MODEL → openai，否则 none |
| `REVIEW_LLM_BASE_URL` | OpenAI 兼容端点（仅公网 https 或本地回环） | 空 |
| `REVIEW_LLM_API_KEY` | 端点密钥，只走环境变量，不进产物 | 空 |
| `REVIEW_LLM_MODEL` | 模型名 | 空 |
| `REVIEW_LLM_JSON_MODE` | 请求 JSON response format（`1` 开启） | 关闭 |
| `CRA_MEMORY_FILE` | few-shot 记忆文件 | 关闭 |
| `CRA_TEST_IMAGE` | 容器档测试镜像 | 未设置则跳过真机用例 |
| `PYTHONUTF8` / `PYTHONIOENCODING` | Windows 解码基线 | 跑套件时置空 |

未配置时评审以确定性规则照常运行（WAIT_HOST_LLM 语义与降级规则见仓库根 BASELINE「LLM 提供者契约」）。

### host 宿主协议

1. `complete()` 计算 id = sha256(system+"\0"+user)[:12]，写 `<run_dir>/llm-tasks/<id>.prompt.md` + `.meta.json`（status=waiting）后抛 `HostLLMPending`（退出码 1，回执含 llm_task / llm_response 路径）。
2. 宿主模型填写 `<id>.response.md`（仅 JSON 数组，可带代码栅栏）。
3. `--resume` 续跑：同材料 → 同 id → 幂等命中既有 response。

LLM 输出仍须过 findings-check / 证据锚定才可采纳；响应文件留档 run 目录供审计。

## 5. 发布流程

1. 版本唯一事实源是 `.zcode-plugin/plugin.json` 的 `version`；同步六处版本 + 计数一律跑 `python skills/self-iteration/scripts/bump-version.py --root . --set X.Y.Z [--apply] [--sync-counts]`（`pyproject.toml` / `mcp/review_mcp.py SERVER_INFO` / README 头条 / 本文发布口径 / PROGRESS 版本行；缺省干跑，`--apply` 落盘、校验失败零写入）。
2. 在 `records/BASELINE-HISTORY.md` 末尾追加版本沿革条目（做了什么、清单数、MCP 工具数）。
3. 版本/计数改完跑 `python skills/self-iteration/scripts/doc-freshness.py --root .`，`drift_count=0` 才算传播完成。
4. 改 `AGENTS.md` / `skills/` / `agent.json` args 后指纹必变——属预期；依赖指纹的评测要在新指纹下重跑基线。
5. 发布：`python skills/self-iteration/scripts/release-gate.py --root . --tag v<version> --run-suite` 七项全绿才可人工打附注 tag（不自动 push）；证据落 `reports/release-gate/<version>/`（D-035）。

## 6. Git 与 CI

- 主干 `main`，远端 `origin = ssh://git@<内网 Gitea 主机>:222/zcx/dev-agent.git`（Gitea 私有）。
- 公开仓：`github = https://github.com/Lanigelevent/dev-agent.git`（URL 不含凭据，token 只走 secrets 文件）。**禁止裸 push 真源**——同步一律走 `python scripts/sync-public.py`（先 `--dry-run`，再 `--apply --message`；脱敏+反向验证经 Git Data API 推送）。核对入口：`python scripts/sync-public.py --check-remote`。
- **统一发布管道（R-009 唯一入口）**：`python scripts/publish-pipeline.py --expect-head <sha> [--message "..."]`。串起预检（干净 + HEAD 绑定 + 分支/领先落后）→ 5 道本地门禁 → push origin → Gitea CI 终态 success → 脱敏同步 → GitHub check-runs 全 success → 单 JSON 报告；任一失败即停。只读巡检 `--status`；演练 `--dry-run`；publish 模式受 `agent.json args.auto_push_on_green_ci` 开关控制，须显式 `--expect-head`。
- CI（`.github/workflows/self-check.yml`，ubuntu+windows × py3.11/3.12/3.13）：unittest（CI/PR=smoke 清单，nightly=全量）→ session-probe → dead-code-scan → doc-freshness → trigger-audit → forward-bench → fingerprint → 覆盖率对账（仅 windows-latest × 3.12 单格）→ secret-scan → license-check。
- 仓库内不入库：`.venv/`、`datasets/`、`runs/`、`logs/`、`corpus/`、`reports/_work/`、`retro/archive-repo/`、`.workbuddy/`。

## 7. 产物归档（A-06，2026-12-03）

- `reports/`、`retro/` 整目录 gitignore，仅白名单运行时真值入跟踪（见各自的 INDEX）。
- 历史证据（1276 文件 4.69MB）在独立归档仓 `../dev-agent-archive`（tag `archive-2026-12-03`，逐文件 sha256 清单）。
- 新增文件用 `git add -f` 显式入库，并在对应 INDEX 登记；每轮收官把上一轮轮报移入归档仓。

## 8. 事件账本哈希链

轮收官后向 `runs/rounds-ledger/ledger.jsonl` 追加一条轮摘要（append-only + sha256 哈希链，任一篡改 verify 即断）：

```bash
python skills/production-guardrails/scripts/event-ledger.py record \
  --dir runs/rounds-ledger --actor iterator --action round-summary \
  --kind note --replay opaque \
  --argv-json '["round-<N>"]' \
  --observation-json '{"round": <N>, "version": "X.Y.Z", "outcome": "closed"}'
python skills/production-guardrails/scripts/event-ledger.py verify \
  --ledger runs/rounds-ledger/ledger.jsonl
```

风险档：有副作用（append-only 追加；不重写不改历史行）。

## 9. 文档结构变更提示（本轮合并）

原 `docs/06-operations/README.md`、`使用说明与配置.md` 与 `docs/DEVELOPMENT.md` 的 §1–2、§8–9 合并进本文件；命令风险表、环境变量、发布六处同步、CI 步骤均保留。开发流程与扩展 checklist 见 `CONTRIBUTING.md` 与 `TESTING.md`。