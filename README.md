# dev-agent · 治理先行的代码智能体

![CI](https://github.com/Lanigelevent/dev-agent/actions/workflows/self-check.yml/badge.svg)
![License](https://img.shields.io/badge/license-Apache--2.0-blue)
![Python](https://img.shields.io/badge/python-3.11%2B%20shell%20%2F%203.12%20engine-3776AB)
![MCP](https://img.shields.io/badge/MCP-stdio%20JSON--RPC-6E56CF)

[简体中文](README.md) | [English](README.en.md)

> **版本**：版本见 [.zcode-plugin/plugin.json](.zcode-plugin/plugin.json)（唯一事实源，本页不写死版本号）。

## 项目简介

dev-agent 把「AI 审查代码」变成一条可检查、可签字、可回滚的流水线：diff 进入后依次完成意图解析、风险评分、多维审查、证据核验与报告；发现可继续走工单 → 补丁 → 人工批准书 → 五道闸 → 行为回归，任一写入验证失败自动回滚。

技术上它是一套 Python 治理壳 + 复用引擎适配层 + 无头 MCP 服务器（stdio），评审、修复、审核、复盘、发布全链路都有机器可复算的证据。核心性质：

- **确定性优先**：只读评审链不需要 LLM key；机械事实与 LLM 意见分源。
- **写入受控**：对被审仓库的写入收敛到唯一入口，必须持审核人批准书（sha256 绑定补丁字节）。
- **提案与批准分离**：RACI 固定唯一签字人，提案人 ≠ 批准人；修复分支永不自动合并。
- **证据可复算**：日志 sha256 与 gate 记录对账，评测结论必须带样本量与判分口径。

## 目录

- [项目简介](#项目简介)
- [适用场景](#适用场景)
- [核心功能](#核心功能)
- [安装与运行](#安装与运行)
- [配置说明](#配置说明)
- [使用示例](#使用示例)
- [目录结构](#目录结构)
- [测试](#测试)
- [贡献指南](#贡献指南)
- [许可证](#许可证)

## 适用场景

- 对 feature 分支做只读、可复现的代码评审，结论可直接用于决策。
- 需要「补丁落盘前必须人工批准、失败自动回滚」的受控修复流程。
- 把评审/修复/审核/复盘/发布串成有机器证据的治理流水线。
- 在 MCP 客户端（Claude Desktop 等）中以 stdio 服务器方式调用评审能力。

不适用：期望「自动合并修复」的无人值守场景；把 n≤20 的评测观测当作通用能力上限；无第三方安全审计或 SLA 承诺的场景。

## 核心功能

| 能力 | 说明 | 入口 |
|---|---|---|
| 只读评审（CLI） | 意图解析 → 取数 → 风险评分 → 并行审查 → 流式核验 → 多轮查证 → 反向验证 → 汇总 | `skills/orchestrator/scripts/runner.py` |
| 硬规则快扫 | 确定性规则输出脱敏后的可复现事实，无需 LLM | `skills/multi-agent-review/scripts/deterministic-rules.py` |
| MCP stdio 服务器 | 同步评审/快扫/规划/反馈/审核/修复/落盘/复盘/调度/测试生成/编码/重构 + 异步作业提交/状态/取消/清理 | `mcp/review_mcp.py`；作业产物经 `review://jobs/{job_id}` 资源拉取 |
| 受控修复 | 工单 → 补丁 → 批准书（sha256）→ 五道闸 → 行为回归；失败 `ROLLED_BACK` | `skills/repair/scripts/fix-apply.py` |
| 工程门禁 | session-probe / doc-structure / doc-freshness / secret-scan / license-check / coverage / precision / latency / release-gate | `skills/self-iteration/scripts/` |
| 评测驱动 | SWE-bench gold/agent/Pro/Live、DeepSWE、ReviewBench、SWRBench、CVEfixes；结论带样本量、判分桥、blocked 与部分口径 | `skills/eval-harness/scripts/` |

### 已知限制

| 限制 | 性质 | 怎么核 |
|---|---|---|
| 不自动合并修复分支、不允许无批准书写入 | 设计内 | `fix-apply.py` 五道闸与批准书 sha256 绑定 |
| 宿主评审臂对外不可用（SWRBench n=1000 recall=0，D-053 归因执行质量无保障） | 设计内 | `swrenbench-import.py judge` |
| 评测结论 n≤20 不外推能力上限 | 设计内 | [架构文档](docs/ARCHITECTURE.md) 信任边界 |
| Docker / 远程 SSH 档需目标环境 | 外部前提 | `--workspace container:<image>` / `remote:<target>` 真跑 |
| 公开语料缺失时跳过并标注 | 外部前提 | 评测脚本 code=2 + `blocked_source` 保留样本 |
| 真实 LLM 端点行为靠实跑观察 | 外部前提 | 白名单校验不能替代模型评测 |
| Windows 大段中文宿主编辑可能静默失效 | 真实缺陷/绕行 | 脚本补丁 + 锚点 count==1 + 读回验证 |

## 安装与运行

### 环境要求

| 层 | 要求 |
|---|---|
| 治理壳 | Python ≥3.11，纯标准库，零依赖可分发 |
| 引擎层与全量测试 | Python 3.12 项目 `.venv`，依赖用 `uv` 锁定 |
| 平台 | Windows / Linux（CI 矩阵含 ubuntu / windows × Python 3.11 / 3.12 / 3.13） |
| 网络 | 确定性评审链可离线；LLM 臂需可访问的 OpenAI 兼容端点 |

### 从零跑起来

```bash
git clone https://github.com/Lanigelevent/dev-agent.git
cd dev-agent
uv sync

# 只读评审（确定性路径，无需 LLM key）
python skills/orchestrator/scripts/runner.py --repo <target-repo> --range main..feature

# MCP stdio 服务器
.venv/Scripts/python.exe mcp/review_mcp.py      # Windows
python mcp/review_mcp.py                        # Linux/macOS
```

MCP 客户端配置：

```json
{
  "mcpServers": {
    "dev-agent": {
      "command": ".venv/Scripts/python.exe",
      "args": ["mcp/review_mcp.py"]
    }
  }
}
```

成功的标志：`runner.py` 在目标仓库上产出按严重度降序的报告，每项带定位、证据、原因、修复步骤与证据等级；`review_mcp.py` 启动后通过 stdio 响应 JSON-RPC 2.0 初始化请求。工具数量与协议版本以 `mcp/review_mcp.py` 的 `serverInfo` 为准，不在文档中手抄。

## 配置说明

- 运行参数单一事实源：`agent.json` 的 `args`，脚本经 `manifest_args.py` 读取。
- 版本单一源：`.zcode-plugin/plugin.json` 的 `version`，由 `bump-version.py` 同步到 `pyproject.toml`、MCP `serverInfo.version` 等位置。
- 数据落点：`runs/`（作业、断点、账本）、`reports/`（入仓证据 + gitignored `_work/` 临时产物）、`datasets/`（gitignored 评测语料与缓存）、`retro/`（台账与轮报）。清理历史运行产物不得删受控证据。

| 环境变量 | 作用 | 默认 |
|---|---|---|
| `CRA_LLM_PROVIDER` | LLM 后端：`host` / `openai` / `none` | `host` |
| `REVIEW_LLM_BASE_URL` | OpenAI 兼容端点（仅公网 https 或本地回环） | 空 |
| `REVIEW_LLM_API_KEY` | 端点密钥，只走环境变量，不进产物 | 空 |
| `REVIEW_LLM_MODEL` | 模型名 | 空 |
| `REVIEW_LLM_JSON_MODE` | 请求 JSON response format | 关闭 |
| `CRA_MEMORY_FILE` | few-shot 记忆文件 | 关闭 |
| `CRA_TEST_IMAGE` | 容器档测试镜像 | 未设置则跳过真机用例 |
| `PYTHONUTF8` / `PYTHONIOENCODING` | Windows 解码基线 | 套件链通常置空 |

完整配置与风险档见 [运维手册](docs/OPERATIONS.md) 与 [使用说明与配置](docs/USAGE.md)。

### 写入安全模型

| 保证 | 机制 |
|---|---|
| 写入必须批准 | 工单 → `approval.json`（sha256 绑定补丁）→ `fix-apply.py` |
| 五道闸 | 批准书、干净工作树、HEAD 与 `base_sha`、`git apply` 预检、行为回归 |
| 失败自动回滚 | 落盘前预检 + 验证失败 `ROLLED_BACK`（落 apply-log） |
| 提案与批准分离 | RACI 唯一 A；任何一方不得自审自批 |
| 凭据零明文 | 命中密钥形态的 snippet 脱敏为 `<redacted>` |
| 网络白名单 | LLM 端点仅公网 https / 本地回环，重定向逐跳复验，响应体上限 |
| 依赖合规 | MIT/Apache/BSD 可 import；MPL test-only；LGPL subprocess；GPL 禁入 |
| 审计链 | 统一事件账本 JSONL + sha256 哈希链 + 发布闸证据 |

## 使用示例

**示例 1：只读评审一个分支区间**

```bash
python skills/orchestrator/scripts/runner.py --repo ../my-project --range main..feature
```

**示例 2：硬规则快扫**

```powershell
.venv/Scripts/python.exe skills/multi-agent-review/scripts/deterministic-rules.py --help
```

输出为 38 条硬规则、11 类边界形态与跨文件污点的机械事实；snippet 一律脱敏。

**示例 3：跑全量契约与门禁**

```powershell
.venv/Scripts/python.exe -m pytest tests -n 2 -q
.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text
.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync
```

**示例 4：提交前自查**

```powershell
.venv/Scripts/python.exe skills/self-iteration/scripts/session-probe.py --root .
.venv/Scripts/python.exe skills/self-iteration/scripts/secret-scan.py --root .
.venv/Scripts/python.exe skills/self-iteration/scripts/license-check.py --root .
```

## 目录结构

```text
dev-agent/
├─ skills/                     治理壳技能：评审 / 修复 / 审核 / 迭代 / 总监 / 门禁
│   ├─ orchestrator/           评审编排与 runner.py
│   ├─ multi-agent-review/     多维审查与确定性规则
│   ├─ repair/                 补丁生成与 fix-apply.py（唯一落盘入口）
│   ├─ self-iteration/         文档、秘密、许可证、发布闸
│   └─ eval-harness/           评测驱动与精度基线
├─ mcp/                        stdio JSON-RPC 2.0 服务器与 jobs 资源
├─ llm/                        OpenAI 兼容端点与宿主文件协议（key 只走环境变量）
├─ engines/                    Ruff / LibCST / ast-grep 适配器 + testgen
├─ agent/                      仓库地图、编辑格式、编码循环、trace、SWE-bench 编排
├─ tests/                      契约测试与反向验证
├─ docs/                       概览、架构、决策、进度、运维、排障、术语
├─ reports/                    入仓证据（临时产物在 gitignored _work/）
├─ retro/                      坑台账与轮报
└─ .github/workflows/          GitHub Actions（self-check.yml / review.yml）
```

## 测试

| 层级 | 命令 | 说明 |
|---|---|---|
| 全量契约 | `.venv/Scripts/python.exe -m pytest tests -n 2 -q` | Windows/Linux；含反向验证 |
| 文档新鲜度 | `.venv/Scripts/python.exe skills/self-iteration/scripts/doc-freshness.py --format text` | 计数/版本漂移 |
| 发布闸 | `.venv/Scripts/python.exe skills/self-iteration/scripts/release-gate.py --only version_sync` | 版本六处同步；完整发布闸七项全绿才放行 |
| 秘密扫描 | `.venv/Scripts/python.exe skills/self-iteration/scripts/secret-scan.py --root .` | 凭据形态 |
| 依赖许可证 | `.venv/Scripts/python.exe skills/self-iteration/scripts/license-check.py --root .` | 许可证白名单 |

通过判据：pytest 退出码 0；门禁脚本输出无漂移项；release-gate 七项（版本六处同步、文档真值、秘密、许可证、双跑、干净树、tag 预检）全绿。CI：push/PR 跑 smoke 与基础门禁，nightly 跑全量、CVE、覆盖率与延迟 SLO（见 [self-check.yml](.github/workflows/self-check.yml)）。

未覆盖（诚实清单）：宿主文件协议的能力宣称、benchmark 观测到通用能力的外推、真实厂商模型服务质量与 macOS 实测、Docker/远程 SSH 真机行为、第三方安全审计与 SLA。三条红线：不改判据换绿、不静默吞审查失败、不把观测或样本上限说成能力。

## 贡献指南

- 开发与提交流程见 [CONTRIBUTING.md](docs/CONTRIBUTING.md)；行为准则见 [CODE_OF_CONDUCT.md](docs/CONTRIBUTING.md)；安全漏洞请勿走公开 issue，报告渠道见 [SECURITY.md](docs/CONTRIBUTING.md)。
- 提交使用 Conventional Commits；提交前按「测试」一节跑门禁与反向验证。
- 结构性变更（治理壳依赖口径、写入通道、工具契约、安全模型）先立 ADR 并记入 [docs/DECISIONS.md](docs/DECISIONS.md)。
- 行为级优化必须过反向验证与精度基线；新依赖须经总监批准并登记 `pyproject.toml` 与 [开源依赖与上游跟踪](docs/OPERATIONS.md)。
- 开工前先读 [AGENTS.md](AGENTS.md)（硬约束）与 [BASELINE.md](BASELINE.md)（固定契约）；开发流程见 [docs/DEVELOPMENT.md](docs/OPERATIONS.md)。

工程方法上参考 SWE-agent 的 ACI 设计、Aider 的仓库地图与编辑格式、OpenHands 的事件流、Ruff / LibCST / ast-grep 的引擎能力，以及 SWE-bench、DeepSWE、ReviewBench、SWRBench 等公开评测工作。

## 许可证

**Apache-2.0**，全文见 [LICENSE](LICENSE)。任何人均可在遵守许可证条款的前提下使用、修改与分发；为项目贡献的代码默认按 Apache-2.0 提交。运行时依赖的许可证与使用范围见 [开源依赖与上游跟踪](docs/OPERATIONS.md)，依赖声明以 `pyproject.toml` 为准，解析版本以 `uv.lock` 与 `requirements-lock.txt` 为准。