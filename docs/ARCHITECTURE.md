# dev-agent · 架构与定位

> 权威范围：定位与边界、能力总览、术语、分层组件、数据流、集成点、架构性局限。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：固定契约见 `records/` 中的 BASELINE 沿革与仓库根 `BASELINE.md`；命令与风险见 `OPERATIONS.md`；决策论证见 `DECISIONS.md` 与 `records/DECISIONS.md`。

## 1. 定位与边界

**dev-agent** 是一个对 Git 变更做全流程治理的代码智能体：评审（0–10 步主流程，确定性规则 + LLM 双意见）→ 修复（工单-补丁-批准书链路）→ 落盘（五道闸）→ 复盘（坑台账与轮报），并带合成语料 / 真实 CVE 语料 / SWE-bench 三环评测。

设计前提：**治理先行、产物可溯、失败如实**——补丁任何变动即作废重审，降级与 NEED_HUMAN 如实上报，评测分母只用有效样本、双指标（recall 与 precision）缺一即不合格。

**能力边界（务必先读）**：本项目负责**评审、修复建议与受治理的落盘**，**不替代人工决策**——修复分支永不自动合并，是否采纳由人工决定。三条不可违反的产品约束：

| 约束 | 含义 |
|---|---|
| 写被审仓库的唯一入口是五道闸 | 机械补丁、引擎修复、编码循环编辑全部经 `fix-apply.py` 落盘；任一闸失败自动回滚 |
| 凭据零明文 | 命中密钥形态的 snippet 一律脱敏 `<redacted>`；凭据类发现不出补丁，一律转人工 |
| 修复与审核分立 | RACI 固定签字权（A 唯一），任何一方不得自审自批 |

## 2. 能力总览

| 能力 | 说明 | 入口 |
|---|---|---|
| 代码评审 | 意图解析 → 一次取数 → 风险评分 → 并行审查（7 维度）→ 流式核验 → 高风险多轮查证 → 反向验证 → 结构化报告 | `runner.py` / MCP `code_review_run` |
| 修复 | 工单-补丁-批准书链路 + 五道闸落盘，失败自动回滚 | `fix-plan/fix-patch/fix-apply.py` / MCP `code_review_fix` |
| 引擎修复 | Ruff（973 规则 / 482 可修复 / 250 safe）+ LibCST 重构 codemod + ast-grep 多语言 AST 模式引擎（JS/TS+Python 29 规则 / 2 可修复），均经 subprocess+JSON 接入修复链 | `engines/ruff_adapter.py`、`engines/libcst_adapter.py`、`engines/astgrep_adapter.py` |
| 测试生成 | 确定性骨架（loop/hypothesis 两风格）、宿主 LLM 真用例、pytest 验收闸、新文件补丁 | `engines/testgen.py` / MCP `code_review_testgen` |
| 编码循环 | repo 符号地图 + SEARCH/REPLACE 唯一命中编辑 + worktree 内改代码 + 多候选补丁快照收集与回归过滤投票排序 + 稳定前缀/输出外置/历史压缩 + stderr 流式进度帧，补丁走修复链落盘 | `agent/code-task.py` / MCP `code_review_coding` |
| SWE-bench 评测 | 单实例编排 prepare/build/eval/report 四阶段，CRLF 补丁机器自检，docker 三级发现 | `agent/swe_run.py` |
| SWE-bench 口径 | gold 口径（验管线）与 agent 侧口径（验编码循环产出的补丁）双驱动，共用 harness 与台账；Pro/Live 另设独立驱动与 key（不折算） | `skills/eval-harness/scripts/gold-sample.py`、`agent-sample.py`、`pro-sample.py`、`live-sample.py` |
| DeepSWE 评测 | Harbor 格式 113 任务（5 语言）解析为 JSONL 索引 + clone/checkout/编码循环/Docker 验证/台账单命令；gate 语料不入库 | `skills/eval-harness/scripts/deepswe-fetch.py`、`deepswe-sample.py` |
| 编码记忆 | 记忆检索（TF-IDF + cosine）few-shot 注入 + 相似条目聚类合并与冷记忆老化；读写默认关闭 | `skills/retro/scripts/memory_retrieval.py`、`compact-memory.py` |
| 评测 | 合成语料、真实 CVE 语料、SWE-bench 官方 harness、DeepSWE 四类基准 | `skills/eval-harness/` |
| 治理 | 科层制组织（总监/评审/修复/审核/迭代官）、RACI 签字权、SRE 错误预算、复盘台账 | `skills/director/`、`skills/retro/` |

## 3. 术语表（权威定义见 `records/` 与各 SKILL.md）

### 治理与流程

| 术语 | 定义 | 权威源 |
|---|---|---|
| 治理壳 | 只用 Python 标准库、零依赖可分发的一层（`skills/*/scripts`、`llm/`、`mcp/`） | AGENTS.md 硬约束 1；DEVELOPMENT §3 |
| 引擎层 | 允许白名单第三方依赖的一层（`engines/`、`agent/`），与治理壳只经 subprocess+JSON 通信 | 同上 |
| 五道闸 | 写被审仓库前必须全过的五道检查：批准书 / 工作树干净 / HEAD 与 base_sha 一致 / `git apply` 预检 / 行为回归；任一失败自动回滚 | AGENTS.md 硬约束 7 |
| 批准书 | 审核人闸 2 签发的 `approval.json`，以 sha256 绑定补丁字节；补丁任何变动即作废重审 | `skills/approval/scripts/approve-patch.py` |
| 工单 | 审核人闸 1 签发的 `work-order.json`，修复团队只吃工单施工 | `skills/approval/scripts/approve-plan.py` |
| 自审自批 | 同一方既产出又批准；本项目明令禁止（RACI 中 A 唯一） | AGENTS.md 组织架构 |
| RACI / 签字权 | 每类交付物固定 R=执行 / A=唯一签字人 / C=咨询 / I=知会 | `skills/director/org.json` |
| SRE 错误预算 | 各团队可量化的超限阈值（修复回滚率、审核拒绝数、未结坑数、无链接案例数） | `skills/director/org.json`；`org-scorecard.py` |
| 整改冻结 | 某团队预算 EXCEEDED 后只修质量、不扩功能的状态 | `org-scorecard.py` 输出 `freeze_teams` |
| NEED_HUMAN | 退出码 1 的一种语义：流程无法自行收敛，转人工决策 | AGENTS.md 硬约束 3 |
| WAIT_HOST_LLM | LLM 未配置/不可用时的降级语义：确定性链路照常，LLM 意见缺席并如实标注 | BASELINE「LLM 提供者契约」 |
| 已证事实 | `deterministic-rules.py` 输出的确定性发现，与 LLM 意见分源标注 | `skills/multi-agent-review/scripts/deterministic-rules.py` |

### 评测与口径

| 术语 | 定义 | 权威源 |
|---|---|---|
| 口径（caliber） | 一个指标「怎么算」的固定约定：分母、样本范围、逐例选取规则、归档位置；口径不许人工累加 | `reports/swebench/*.caliber.json` |
| gold 口径 | 用官方 gold 补丁跑 harness，只验证评测管线正确性，不代表 agent 能力 | `skills/eval-harness/scripts/gold-sample.py` |
| agent 侧口径 | 用编码循环产出的补丁送官方 harness 判定；逐例取最近一次判定，来源跑次可复算 | `agent-sample.py` |
| 严格首跑 | 模型只见 issue 文本、不见 gold/test patch 的首次尝试 | DEVELOPMENT §10 |
| 有效样本 | 能进入分母的样本（补丁可应用、基线可用等）；分母只用有效样本 | BASELINE「评测双指标契约」 |
| F2P / P2P | fail-to-pass（修复前失败、修复后应通过）与 pass-to-pass（不得回归）测试 | SWE-bench harness 术语 |
| F2P_MISSED | 归因：补丁可应用且无回归，但目标测试仍未通过（语义未对齐） | `agent-sample.py` 归因 |
| PATCH_APPLY_FAILED | 归因：补丁无法应用到目标基线 | 同上 |
| PATCH_BROKE_MODULE | 归因：补丁使原本可导入的模块不可导入 | `agent/code-task.py` 补丁自检 |
| REGRESSION | 归因：P2P 测试被补丁破坏 | agent-diagnosis 文件 |
| PLAN_FAILED | 归因：编码循环未能产出可用补丁计划 | 同上 |
| 合成基线 | `forward-bench.py synth` 生成的确定性语料基准；clean 误报 0、precision/recall 1.0 是回归下限 | DEVELOPMENT §7 |
| ReviewBench | 真实 Python PR 评审基准（12 例语料），跑确定性规则与宿主 LLM 双口径 recall/precision | `reviewbench-*.py` |
| DeepSWE | 113 任务的原创 SWE 基准（Harbor 目录格式，5 语言）；gate 语料不入库，只入索引与基线 | `deepswe-fetch.py` |
| canary GUID | 评测语料中的防污染标记，用于识别数据是否混入训练语料 | DeepSWE 数据说明 |
| 项目指纹 | 对源码树内容计算的指纹；改 AGENTS/skills/agent.json args 任一内容必变 | `skills/eval-harness/scripts/fingerprint.py` |

### 编码循环与材料

| 术语 | 定义 | 权威源 |
|---|---|---|
| 材料包 | 派发给审查/编码角色的上下文集合：区域等级、评分、代码窗口、邻近测试、修复计划参考 | AGENTS.md 步骤 4 |
| 邻近测试三路 | 找模块相关测试的三条映射：同名 → django 路径段 → 内容提及（C 路，已改「引用形状」谓词） | `agent/repo_map.py`；D-005 |
| C 路 | 邻近测试的「内容提及」路：要求完整点分路径或 `from 包 import 模块`，裸词提及不算 | 同上 |
| 候选补丁 | 编码循环每次成功 edit+测试后保存的补丁快照；收束时按四档排序择优交付 | `agent/code-task.py`；D-009 |
| provenance | 产物来源与可复算理由（候选排序依据、补丁来源、镜像降级原因等） | `agent/code-task.py` manifest |
| stale_patch | 收集器发现「最新版补丁为空」时打的标记：拒绝静默评旧版 | `agent-sample.py` |
| 稳定前缀 / 工具输出外置 / 历史压缩 | 上下文工程三件套：前缀循环外算一次、超长工具输出落盘只留摘要、history 超阈值压缩旧条目 | `agent/code-task.py` |
| 记忆层 | `memory_retrieval.py`（TF-IDF+cosine few-shot）与 `compact-memory.py`（聚类合并+老化）；默认关闭 | `skills/retro/scripts/`；D-011 |
| 逐 span 埋点 | `agent/trace.py` 输出的 Langfuse 兼容 JSONL（trace/observation/session id + 耗时与 token） | `agent/trace.py` |

### 复盘与文档

| 术语 | 定义 | 权威源 |
|---|---|---|
| 坑台账 | `retro/pitfalls.json`：每条坑的编号、类别、现象、根因、对策、来源、状态、结案口径 | `skills/retro/scripts/retro-ledger.py` |
| 轮报 | 每轮生成的 `retro/round-<N>-report.md`：完成项、结案证据、未结明细、候选 | `retro-report.py` |
| 候选清单 | `round-<N>-candidates.md`：机器排序的下一轮改进候选 | 同上 |
| 结案三分类 | machine_checkable / human_conclusion / weak_closure | `verify-closure-commands.py` |
| 数字现取 | 会变的数值必须写获取方式，禁止手抄 | `doc-freshness.py` |
| 单一权威源 | 同一事实只在一处定义，其他位置只放指针 | `INDEX.md` |
| 双向验证 | 证明新实现生效且能复现旧问题/证明行为差异 | AGENTS.md 维护红线 8 |
| 变异体 | 故意改坏实现以验证测试/检查器真的会转红的反例 | AGENTS.md 维护红线 6 |
| 假设三键 | intent-parse 的 `ambiguity` / `assumptions` / `confirmations` | `intent-parse.py` |
| 开局探针 | `session-probe.py` 的固定问题集；全绿=开工条件 | AGENTS.md 步骤 0 |
| 轮次闸 | `round-gate.py` open/close 两门 | `skills/self-iteration/scripts/round-gate.py` |
| smoke 清单 | CI/PR 预注册测试子集；发布闸与 nightly 跑全量 | `tests/smoke-manifest.json` |
| host 协议（模型轴） | `CRA_LLM_PROVIDER=host` 的提示词文件进出协议（prompt.md 写入→宿主填 response.md→--resume 幂等续跑） | `llm/provider.py` |
| f2p_passed / f2p-only | 部分判分口径：F2P 全过即记 f2p_passed，P2P 未全跑不折算 resolved | BASELINE「评测双指标契约」 |
| 分卷 | append-only 文档的沿革剥离：现行卷留真值+指针，沿革卷只增不改 | `records/` 各 INDEX |
| worktree 绝对路径 | `git worktree add` 的路径解析以 `-C` 目录为 cwd——一律用绝对路径，防嵌套进 repo | `pitfalls.json`（round-94 坑） |

## 4. 分层与组件

```text
┌─ 治理壳（纯标准库，可分发）────────────────────────────┐
│ skills/ 13 个技能 × 90+ 脚本（评审/修复/审核/迭代/总监）│
│ mcp/ MCP 服务器  llm/ 提供者抽象（openai 兼容 / 宿主协议）│
└──────────────┬─────────────────────────────────────┘
               │ subprocess + JSON（唯一跨层通道）
┌─ 引擎层（.venv 白名单依赖）───────────────────────────┐
│ engines/  ruff / libcst / astgrep 适配器 + testgen      │
│ agent/    repo_map / edit_formats / code-task 编码循环  │
│           trace 埋点 / swe_run（SWE-bench 编排）        │
└──────────────────────────────────────────────────────┘
        写被审仓库的唯一入口：repair/scripts/fix-apply.py
        （审核人批准书 → 五道闸 → 行为回归，失败自动回滚）
```

| 组件 | 负责 | 不负责 |
|---|---|---|
| `skills/`（治理壳） | 评审/修复/审核/迭代/总监五类技能脚本，全 stdlib | 不 import 任何第三方（R-001） |
| `engines/`（引擎适配层） | ruff/libcst/astgrep subprocess+JSON 接入、testgen 生成 | 不直接写被审仓库（产物走修复链） |
| `agent/`（编码循环） | repo 地图、编辑格式、code-task 循环、trace、SWE-bench 编排 | 不直接写被审仓库（补丁走修复链） |
| `llm/` | openai 兼容 / host 宿主协议抽象 | 不落盘密钥（key 只过环境变量） |
| `mcp/` | JSON-RPC 2.0 stdio 服务器（16 工具，含异步 submit/status/cancel/purge） | 不承担 CLI 职责 |
| `repair/scripts/fix-apply.py` | 写被审仓库的唯一入口（五道闸） | 不做修复决策（只执行批准书） |

## 5. 关键数据流

**评审（0–10 步）**：`intent-parse`（意图三键）→ `preflight`（预检/定档）→ `edge-detect`（11 类边界）→ `deterministic-rules`（38 条硬规则）→ `score`（三维评分）→ `dispatch-plan`（定维度路数）→ 子代理按七要素提交 → `findings-check`（校验）→ 流式核验 → 高风险多轮查证 → 反向验证（coverage/perspective-scan）→ `report-check`+`schema-check`（交付双闸）。

**修复链**：工单 → 补丁 → 批准书 → 五道闸落盘；失败 `ROLLED_BACK` 并落 apply-log；`--undo` 撤销修复分支；修复在 `review-fix/<id>` 分支上，是否合并由人工决定。

## 6. 外部集成点

- **MCP**：`mcp/review_mcp.py`（JSON-RPC 2.0 stdio，2025-06-18 协议；ZCode 插件与 DeepSeek Harness 接线见 `interop/deepseek-harness/`）。
- **LLM**：openai 兼容端点或宿主协议（`llm/provider.py`）；端点白名单=公网 https 或本地回环，跳转与响应体限制见 BASELINE「LLM 提供者契约」。密钥只过环境变量，不落盘。
- **被审仓库**：只读评审 + 经五道闸的受治理写入，无其他写路径。

## 7. 已知架构性局限（诚实列出）

- 真实 LLM 端点层行为只能实跑暴露（r85 评审维度 6：三坑皆出于此层）。
- host 端到端小 n（评测结论 n≤20 不外推能力上限）。
- 套件时长由负载主导（D-041：300s 观测线 / 600s 挂死护栏）。
- 宿主文件协议在 SWRBench 语料上 n=1000 recall=0，按 D-053 归因为执行质量无保障，对外标 unavailable。
- 无第三方安全审计；不提供通用 SLA。

## 8. 文档结构变更提示（本轮合并）

原 `docs/01-overview/README.md`、`docs/02-architecture/README.md`、`docs/GLOSSARY.md` 合并进本文件；术语表四组全部保留。原 `docs/DECISIONS.md` 正文与 `BASELINE-HISTORY`/`ROADMAP-HISTORY`/`PROGRESS` 等记录类原文复制到 `records/`。

> ⚠ **待确认**：能力总览中的「Ruff 973/482/250」「ast-grep 29/2」为 `engines/*-matrix.json` 的当前快照，升级引擎后须以矩阵文件为准；「16 工具」以 `mcp/review_mcp.py` 的 `TOOLS` 为准。