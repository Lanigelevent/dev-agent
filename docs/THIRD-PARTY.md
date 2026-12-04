# 公开项目引用台账

> **权威范围**：本项目引用的全部公开项目、引用部分与仓库地址（唯一清单）。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> **不是权威**：依赖版本以 `pyproject.toml` 与 `requirements-lock.txt` 为准；许可证全文以各上游仓库为准。
> **维护规则**：新增/升级依赖或引入语料、任务集时同批更新本表；移除时删行，不留死行。

## 1. 直接依赖与运行时依赖

| 公开项目 | 仓库地址 | 引用类型 | 引用部分 | 本项目位置/用途 | 许可证 | 依据 |
|---|---|---|---|---|---|---|
| Ruff | https://github.com/astral-sh/ruff | 直接依赖 | `ruff`（subprocess 调用） | lint/autofix 引擎 | MIT | pyproject.toml:9；engines/ruff_adapter.py |
| LibCST | https://github.com/Instagram/LibCST | 直接依赖 | `libcst` | codemod/重构引擎 | MIT | pyproject.toml:10；engines/libcst_adapter.py |
| tree-sitter | https://github.com/tree-sitter/tree-sitter | 直接依赖 | `tree_sitter` | 仓库地图解析 | MIT | pyproject.toml:11；agent/repo_map.py |
| tree-sitter-python / -typescript / -go | https://github.com/tree-sitter/tree-sitter-python | 直接依赖 | 语法包（0.25/0.23/0.25） | 多语言解析 | MIT | requirements-lock.txt |
| ast-grep-py | https://github.com/ast-grep/ast-grep | 直接依赖 | `ast_grep_py` | 多语言 AST 规则引擎 | MIT | pyproject.toml:15；engines/astgrep_adapter.py |
| Semgrep | https://github.com/semgrep/semgrep | 直接依赖 | `semgrep`（isolated，仅 subprocess） | 安全扫描 | LGPL-2.1 | pyproject.toml:20-23 |
| Pynguin | https://github.com/se-research/Pynguin | 直接依赖 | `pynguin`（isolated，仅 subprocess） | 测试生成 | LGPL-3.0 | pyproject.toml:20-23 |
| pytest / coverage / hypothesis / pytest-xdist | https://github.com/pytest-dev/pytest | 直接依赖 | 契约测试、覆盖率、属性测试、并行 | 测试门禁 | MIT / Apache-2.0 / MPL-2.0 | pyproject.toml:26-29 |
| Python（CPython） | https://github.com/python/cpython | 运行时 | 3.11+（本机 .venv 3.12） | 运行与门禁 | PSF-2.0 | pyproject.toml:5 |
| uv | https://github.com/astral-sh/uv | 运行时 | 依赖同步/虚拟环境 | 开发环境 | Apache-2.0/MIT | Dockerfile；README |
| Docker / python:3.12-slim | https://hub.docker.com/_/python | 运行时 | 基础镜像（按 tag 固定） | 容器化运行 | 各层许可 | Dockerfile:4 |
| actions/checkout / actions/setup-python | https://github.com/actions/checkout | 运行时 | CI 检出与 Python 安装（SHA 钉版） | `.github/workflows/self-check.yml` | MIT | self-check.yml:27-29 |

## 2. 代码 / 数据 / 模型级引用

| 公开项目 | 仓库地址 | 引用类型 | 引用部分 | 本项目位置/用途 | 许可证 | 依据 |
|---|---|---|---|---|---|---|
| SWE-bench | https://huggingface.co/datasets/SWE-bench/SWE-bench_Lite | 代码·数据 | 官方 harness `run_evaluation`、`swe-bench-tasks` 任务仓、Lite 数据集 image 列 | 评测编排 | MIT（数据条款随 HF） | agent/swe_run.py；agent/swe-workflow.md |
| DeepSWE | https://github.com/datacurve-ai/deep-swe | 代码·数据 | 113 任务语料（Harbor 格式） | 评测语料导入 | 随上游 | skills/eval-harness/scripts/deepswe-fetch.py |
| ReviewBench | https://github.com/review-bench/ReviewBench | 代码·数据 | 12 例 golden 评审语料 | 评审精度基线 | MIT | reviewbench-import.py |
| SWRBench | ⚠ 待确认（文件仅出现 `ZZR0/SWRench` 名称） | 代码·数据 | 1000 真实 PR slim 语料/双评审臂口径 | 评审评测 | 待确认 | swrenbench-import.py |
| DeepSeek Harness（MCP 桥接） | https://github.com/deepseek-ai/deepseek-harness | 仅参考 | MCP 桥接插件形态（MIT，TS） | `interop/deepseek-harness/` | MIT | interop README |
| SWE-agent / Aider / OpenHands | ⚠ 待确认（仓库内无 URL） | 仅参考 | ACI、repo map、编辑格式、事件流 | 设计参考 | 随上游 | README；agent/repo_map.py |

语料与镜像不随仓分发；数据来源、镜像地址与获取脚本见 `skills/eval-harness/` 与 `agent/swe-workflow.md`。

## 3. 仅参考设计 / 接口（无代码引入）

- SWE-agent、Aider、OpenHands：只借鉴 ACI 与编辑格式，不复制代码。
- DeepSeek Harness：仅按 MCP 协议接线（`interop/`），不内置其框架。

## 4. ⚠ 待确认

| 项 | 现状 | 核实方法 |
|---|---|---|
| SWRBench 仓库地址 | 仅出现 `ZZR0/SWRench` 名称 | 按名称检索上游并核对任务格式后补登 |
| SWE-bench 任务仓地址 | 文件出现组织/仓名，未见完整 URL | 查 `agent/swe-workflow.md` 引用与 HF 数据集卡 |
| 设计参考项目地址 | SWE-agent/Aider/OpenHands 无 URL | 以各项目官方仓库补登（仅参考不引入代码） |

## 5. 维护规则

- 引用范围：`pyproject.toml`、`requirements-lock.txt`、评测语料、CI Action、运行时外部程序。
- 地址必须可点击；无法确认写 `⚠ 待确认` 并给核实方法，不得编造。
- 依赖或语料变更同批更新本表；本表与 [INDEX](INDEX.md) 同批登记。