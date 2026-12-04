# 当前状态与进度索引

> **创建日期**：2026-10-28 ｜ **当前状态**：维护中 ｜ **所有者**：迭代官
> **权威范围**：当前版本、契约数、台账、最近验证与交付状态的**当前快照**
> **不是权威**：历史沿革（BASELINE-HISTORY / ROADMAP-HISTORY）、待办（retro/next-round.md）、决策理由（DECISIONS）
> **复核期限**：2026-12-31（每轮收官替换本快照）｜ **上次复核**：2026-11-30
> **主导模式**：记录

本文件只保留**当前值**；历史轮次不再在本文累抄，避免与两份 HISTORY 和轮报形成多源。

## 当前快照（round-262 开局）

| 项 | 当前值 | 真值来源 |
|---|---|---|
| 版本 | 见 `.zcode-plugin/plugin.json`（tag 已按 D-035 签发，推送经 execution-confirm；本表不写版本字面量） | `.zcode-plugin/plugin.json` |
| 契约测试 | 950 项（discover 真值；最近实跑见 logs） | `unittest discover -s tests` |
| 最近全量 | r259 light 单跑全绿（904 passed + 4 skip）+ r258 full 双跑 660.07/590.65 秒（coverage 7.18.0 后） | `logs/` |
| 治理壳 | 13 个技能 × 93 个脚本 | `skills/` |
| MCP | 16 个工具 | `mcp/review_mcp.py` |
| 坑台账 | 287 条（open 5 / closed 258 / archived 24） | `retro/pitfalls.json` |
| 评测口径 | agent 侧 20/20；对外硬规则臂 0.42%（r253 复算 3/713 成立）；宿主评审臂 recall 0.8182 / precision 0.8182（DeepSeek flash，n=12，r249 翻正）+ SWRBench n=30（r252）→ **n=100 完成**（千帆个人版 qianfan-code-latest，82 findings 高21/中43/低18，unparsed 23/100 如实，r255）；部分口径与 blocked 单列 | `reports/swebench/`、`reports/host-arm-r249/`、`reports/host-swr-r252/`、`reports/host-swr-r255/report.md` |
| SRE 预算 | 全项 PASS（open 5 ≤ 8，整改冻结解除）。当期补 mutation-sampler 超时语义（异常不再算 killed，kill_rate 不再虚高）。；无数据项如实 N/A | `org-scorecard.py` |
| 覆盖率 | 以 `coverage-gate.py check` 当场结果为准，不在文档手抄 | `coverage-baseline.json` |
| 最近提交 | 以 `git log -1` 为准（round-262 修复提交） | git |
| 探针 / 死代码 | 全绿 / 0 | `session-probe.py`、`dead-code-scan.py` |

## 当前交付状态

- **round-262 补充——公开仓 CI 预存红修复**：test_round_gate.py tmpspace context manager 协议误用修复（`with tmpspace.create()` → `create()` + `addCleanup`）；sync-public DEFAULT_FILES 追加 test_bump_version/test_round_gate/test_xdist_audit（16→19）；同步 3 文件到公开仓 + GitHub API 更新文档计数 906→909；**GitHub CI 全绿**（windows 3.11/3.12/3.13 + ubuntu 3.11/3.12/3.13）。
- **round-262 积压修复轮**：①bump-version COUNT_TESTS_LINE_GUARD 扩展「全量测试」分支 + PROGRESS 入 COUNT_TESTS_FILES + _count_truth 模块缓存修复（948→950 测试）；②公开仓同步清单缺口评估——bump-version.py 加入 DEFAULT_FILES（15→16），doc-freshness/release-gate 暂不同步（依赖链缺口）；评估报告 `reports/sync-public-gap-assessment-r262.md`。
- round-253 维护全量推进：公开仓 nightly 红面三根因修复（testgen 探测回退 / MCP refactor 去 .venv 硬闸 / 指纹 EOL 规范形）+ 环境敏感测加固 + 季度对账 + 发布闸补签，全项验证通过。
- 发布闸 v2.111.0 全项 PASS（双跑 510.53/476.15 秒）；v2.102.0–v2.111.0 的闸证据缺口收口至当前版。
- **A-06~A-08 产物迁移（路线 A）落地**：归档仓 `../dev-agent-archive`（tag `archive-2026-12-03`，1276 文件 4.69MB，全量 sha 复核 0 不一致）；主仓跟踪 1583→327，reports 67M→819K、retro 3.4M→1001K；白名单 13 个运行时真值；`reports/INDEX.md` / `retro/INDEX.md` 登记取回与滚动规则。**A-06~A-08 已按 D-181 结案**（口径修订为 ls-files≤350 / 浅克隆 .git≤3MB / 全量 clone≤12MB / 归档可检索，实测 328 / 1.8MB / 9.9MB / 0 不一致）；历史未重写（路线 B 不实施，材料留 `docs/upgrade/history-rewrite-decision.md`）。
- 公开仓 nightly 终验 ✅（r262 CI 修复已同步，GitHub CI 全绿）。
- 季度对账报告：`reports/quarterly-audit-r253.md`（0.42% 复算 / 门禁面 / 计数 / CI 证据）。
- 未来 tag 仍需人工批准（D-035），脚本不自动打。

## 当前待办与观察

唯一待办清单是 [retro/next-round.md](../retro/next-round.md)。当前观察项：

- 宿主臂扩样 n=100：**r255 已完成**（千帆个人版端点，0 errors）；r254 的 DeepSeek 402 部分批次（17/100）留档。
- 公开仓同步 + nightly 复验（操作员；本轮三根因修复的 CI 终验）。
- CII 注册、internal Git service runner 接入、key 轮换检查（操作员；自 r232 起未再逐轮核对，本轮 secret-scan 零命中 + mcp-scan 本地静态 critical=0/high=0）。
- 依赖刷新第二十跑已完成（r258：coverage 7.18.0，三矩阵零漂移）；下一锚点约 r268。
- MCP async 家族留观（r190 硬化后连续多轮零复现）；传输损坏 4 条 open（纪律有效，结构候选=写后机械闸）。

## 历史与证据去哪读

| 内容 | 唯一来源 |
|---|---|
| 版本发布沿革 | [BASELINE-HISTORY.md](BASELINE-HISTORY.md) |
| 路线阶段与逐轮方向回填 | [ROADMAP.md](ROADMAP.md)、[ROADMAP-HISTORY.md](ROADMAP-HISTORY.md) |
| 每轮完成、证据与候选 | `retro/round-N-report.md`、`retro/round-N-candidates.md` |
| 发布签核证据 | `reports/release-gate/<version>/` |
| 全量运行日志 | `logs/` |
| 当前待办 | [retro/next-round.md](../retro/next-round.md) |
