# dev-agent · 使用与接口

> 权威范围：评审/修复/复盘/SWE-bench 的使用命令、MCP 工具面、输出解读、退出码。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：环境与发布见 `OPERATIONS.md`；契约全文见仓库根 `BASELINE.md`。

## 1. 评审（只读）

```bash
# CLI
python skills/orchestrator/scripts/runner.py --repo <目标仓库> --range main..feature

# 硬规则快扫（无需 LLM）
.venv/Scripts/python.exe skills/multi-agent-review/scripts/deterministic-rules.py --help

# MCP 客户端拉起
.venv/Scripts/python.exe mcp/review_mcp.py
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

**输出**：报告按严重度降序，每项五要素（定位 / 证据 / 原因 / 修复步骤 / 证据等级）；高风险项修复步骤含四要素（怎么改 / 影响面 / 怎么验证 / 替代方案）。报告过 `report-check.py`（七段模板）与 `schema-check.py` 双闸；行内评论包经 `pr-kit.py` → `pr-publish.py`（只创建 PR 不合并）。

**设计内分支**：不配 LLM key 时只有确定性评审链可用；语料缺失、环境失败、`blocked` 与 `NEED_HUMAN` 均显式记录，不冒充能力失败或 resolved。

## 2. 修复（受治理写入）

```
评审发现 → 审核人闸 1（approve-plan.py 签工单）
        → 修复团队（fix-patch.py 只吃工单，生成 unified diff + manifest）
        → 审核人闸 2（approve-patch.py 五项核验，签批准书 approval.json）
        → fix-apply.py --apply 过五道闸落盘（失败自动回滚）
        → 修复在 review-fix/<id> 分支，是否合并由人工决定
```

- 闸 1 拒绝项必带原因；凭据类一律拒绝（补丁会复制明文，违反硬约束 5）。
- 闸 2 五项核验：工单绑定 / 三方基线一致 / `git apply` 预检 / 补丁新增行零命中 / 路径安全；`REJECTED` 必给 reasons。
- 第五道闸=行为回归：逐文件重扫原规则消失且无新增 + 仓库测试（测试失败等同验证失败）。
- `--undo` 撤销修复分支。

## 3. 复盘（每轮末尾）

```bash
# 1) 事件 + 产物痕迹去重入台账
python skills/retro/scripts/retro-ledger.py --events <轮内事件> --scan <runs/修复产物目录> --out retro
# 2) 轮报 + 机器候选清单
python skills/retro/scripts/retro-report.py --ledger retro/pitfalls.json --out retro --round <N>
# 3) 轻量收官（零代码轮）
python skills/self-iteration/scripts/round-gate.py close --round <N> --round-type light
# 4) 事件账本哈希链
python skills/production-guardrails/scripts/event-ledger.py record ...
```

- 每轮开局先读 `records/next-round.md`（人工维护的检查单，report 不写它）。
- 同 category 反复新增坑视为对策无效，应升级为结构改造候选。

## 4. MCP 工具面

| 类别 | 工具 |
|---|---|
| 同步评审/修复 | `code_review_run`、`code_review_scan`、`code_review_plan`、`code_review_feedback`、`code_review_approve`（mode=scope 或 patch）、`code_review_fix`、`code_review_apply`（confirm=true 且持批准书）、`code_review_retro`、`code_review_schedule`、`code_review_testgen`、`code_review_coding`、`code_review_refactor` |
| 异步作业 | `code_review_submit`（repo/range 或 resume, budget）→ job_id；`code_review_status`（state/step/progress/findings_url）；`code_review_cancel`；`code_review_purge`（confirm=true） |

- 作业产物经 `review://jobs/{job_id}` 与 `review://jobs/{job_id}/ledger` 只读资源拉取；作业目录 `runs/jobs/<uuid4>/`。
- 工具描述即契约：功能、入参语义、返回形态、副作用、退出码语义必须写清；写类工具必须写明闸面条件。
- isError 语义：脚本退出码 2 → isError true；退出码 1（NEED_HUMAN）不是错误（apply/fix 例外：非 0 均算错误）。

## 5. SWE-bench 与评测

```bash
# 单实例四阶段
python agent/swe_run.py prepare|build|eval|report ...

# 镜像源判定（下载前必跑，硬约束 8）
python scripts/docker-mirror-probe.py --image <owner/repo>
```

- 口径：gold（验管线）与 agent（验编码循环）双驱动；Pro/Live 独立驱动与 key，不折算。
- 镜像：基础镜像走国内 rootfs + `docker import`；task 镜像 sparse clone + 本地 Dockerfile（官方 heredoc 与 import 基镜像不兼容）。
- Windows harness CRLF 坑：`.venv` 内 `run_evaluation.py` 两处 `newline="\n"` 补丁，**swebench 重装/升级后必须重打**；`swe_run.py eval` 自带机器自检闸。

## 6. 退出码与状态语义

| 码 / 状态 | 含义 |
|---|---|
| 0 | 成功 |
| 1 | 有可处理的问题（不是崩溃；含 `NEED_HUMAN`、`WAIT_HOST_LLM`；apply/fix 的非 0 均算错误） |
| 2 | 输入/环境错误 |
| 3 | intent-parse 专用：需要追问（C 级意图） |
| `WAIT_HOST_LLM` | 宿主模型未填响应；回执含 prompt / response 路径，`--resume` 续跑 |
| `blocked` / `unavailable` | 语料或环境缺失，显式记录，不冒充通过 |

## 7. 文档结构变更提示（本轮合并）

原 `docs/06-operations/使用说明与配置.md` 的使用部分与 README 三条路线合并进本文件；MCP 工具描述规范与 ACI 准则保留在 `CONTRIBUTING.md` 的扩展 checklist。