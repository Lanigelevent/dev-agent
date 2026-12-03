# dev-agent · 测试、评测与质量门禁

> 权威范围：契约测试、评测四类与口径、精度基线、CI 步骤、覆盖率、反向验证、未覆盖清单。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：命令风险见 `OPERATIONS.md`；决策理由见 `DECISIONS.md` 与 `records/DECISIONS.md`。

## 1. 契约测试（unittest）

```bash
# 全量契约（Windows/Linux；必须用 .venv 解释器，会 import 引擎层）
.venv/Scripts/python.exe -m pytest tests -n 2 -q
# 或 unittest discover
.venv/Scripts/python.exe -m unittest discover -s tests
```

- 契约数现取：`python -m unittest discover -s tests -v 2>&1 | grep -E "^Ran"`（不抄快照）。
- 预算：60 秒/断言；最近全量以 `logs/suite-pipeline-round.log` 为准。
- 含临时 git 仓库端到端与反向验证；`tests/test_agent.py` 会 import `agent/repo_map.py`（tree-sitter），解释器错会出现 `ModuleNotFoundError`。

## 2. 评测四类

| 类别 | 内容 | 入口 |
|---|---|---|
| 合成语料 | `forward-bench.py synth` 确定性基准；clean 误报 0、precision/recall 1.0 是回归下限 | `skills/eval-harness/` |
| 真实 CVE 语料 | 缺陷引入态反向 diff；五仓聚合 61 提交、claimed 2、grounded 1（recall 0.016 / precision 0.5），残余低 recall 是能力边界 | `run-samples.py` |
| SWE-bench | gold 口径（验管线）与 agent 口径（验编码循环）；首评 django-14999 resolved（n=1 基线） | `gold-sample.py` / `agent-sample.py` / `agent/swe_run.py` |
| DeepSWE | 113 任务（5 语言）解析为 JSONL；gate 语料不入库 | `deepswe-fetch.py` / `deepswe-sample.py` |

口径规则：

- 汇总必须同时输出 **recall 与 precision**，只报一个视为不合格；分母只用有效样本，必须输出 `valid_samples`。
- 单文件 gt 标识符 <2 的样本标 weak，单列，不计入 recall 分母。
- 跨编号体系对齐只用 sha（`fix_commit`/`evidence_commit`），不用序号。
- judge 阈值：finding 提到 ≥2 个 fix 改动行的 ≥6 字符标识符（`--min-tokens` 可调）。
- 回归默认样本数 5，预算 10 分钟。
- 归因分类：F2P_MISSED / PATCH_APPLY_FAILED / PATCH_BROKE_MODULE / REGRESSION / PLAN_FAILED；`stale_patch` 拒绝静默评旧版。

## 3. 精度护栏与基线

- ReviewBench deterministic precision 下限 0.65（基线容差 0.01）；语料不入库、不进 CI，基线钉 revision+sha256（D-042/D-047）。
- SWRBench 宿主臂 n=1000 recall=0，按 D-053 归因为执行质量无保障，对外标 unavailable；ReviewBench n=12 宿主臂 recall/precision 0.8182（DeepSeek flash，单批次）。
- 对外只报硬规则臂 0.42%（3/713，point_recall）；任何 benchmark 观测值到通用能力的外推都不允许。

## 4. 工程门禁

| 门禁 | 命令 | 说明 |
|---|---|---|
| 开局探针 | `python skills/self-iteration/scripts/session-probe.py --root .` | doc-drift 15 问、死代码扫描、视角反向验证；0=全绿 |
| 文档漂移 | `python skills/self-iteration/scripts/doc-freshness.py --root .` | `drift_count=0` 才算传播完成 |
| 死代码 | `python skills/self-iteration/scripts/dead-code-scan.py --root .` | 孤儿脚本/未接入 |
| 秘密扫描 | `python skills/self-iteration/scripts/secret-scan.py --root .` | 凭据形态；全历史 |
| 许可证 | `python skills/self-iteration/scripts/license-check.py --root .` | MIT/Apache/BSD 可 import；MPL test-only；LGPL subprocess；GPL 禁入 |
| 覆盖率 | `python skills/self-iteration/scripts/coverage-gate.py check --root .` | 固定五项测试子集；基线平台 windows-latest × 3.12 |
| 发布闸 | `python skills/self-iteration/scripts/release-gate.py --root . --tag v<version> --run-suite` | 七项全绿；只读，不打 tag |
| 轮次闸 | `python skills/self-iteration/scripts/round-gate.py open / close` | 开局门/收官门 |
| 报告双闸 | `report-check.py` + `schema-check.py` | 失败即 NEED_HUMAN |

## 5. CI

`.github/workflows/self-check.yml`（ubuntu+windows × py3.11/3.12/3.13）：

unittest（CI/PR=smoke 清单 `tests/smoke-manifest.json`，nightly=全量）→ session-probe → dead-code-scan → doc-freshness → trigger-audit → forward-bench 合成语料 → fingerprint → 覆盖率对账（仅 windows-latest × 3.12 单格）→ secret-scan → license-check。

覆盖率基线更新：`coverage-gate.py measure --root . --out skills/self-iteration/coverage-baseline.json`（固定五项测试子集：`test_scripts_*.py` / `test_agent.py` / `test_dual_reviewer.py` / `test_provider_ssrf.py` / `test_report_adapter.py`；全量套件不测覆盖率，实测 2.6× 成本）。

## 6. 反向验证与红线

- 每个检查器必须有反向验证（造违规样例确认抓得住），纳入 tests（红线 6）。
- 修复后逐文件重扫原规则消失且无新增，并跑仓库测试；测试失败等同验证失败。
- 三条红线：不改判据换绿、不静默吞审查失败、不把观测或样本上限说成能力。

## 7. 未覆盖（诚实清单）

1. 宿主文件协议在 SWRBench 语料的能力宣称（n=1000 recall=0，D-053）。
2. 任何 benchmark 观测值到通用代码评审能力的外推。
3. 真实厂商模型的服务质量（限流/拒答/成本）与 macOS 实测。
4. Docker / 远程 SSH 档的真机行为（本地只验证接口与假壳契约）。
5. 无第三方安全审计；不提供通用 SLA。

## 8. 文档结构变更提示（本轮合并）

原 `docs/DEVELOPMENT.md` §7、`docs/05-troubleshooting/README.md` 的验证部分与 README「质量门禁」合并进本文件；契约数值仍以 `BASELINE.md` 与 `tests/` 为准。