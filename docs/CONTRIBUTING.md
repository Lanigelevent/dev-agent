# dev-agent · 协作指南与硬约束

> 权威范围：硬约束（R-001~R-009）、维护红线（R-101~R-108）、组织架构、扩展流程、提交纪律、安全披露、行为准则、接手顺序。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：技术机制见 `ARCHITECTURE.md`；命令见 `OPERATIONS.md`；契约全文见仓库根 `BASELINE.md` 与 `AGENTS.md`。

## 1. 硬约束（唯一权威：`AGENTS.md`「硬约束」）

| 编号 | 约束 | 违反后果 |
|---|---|---|
| R-001 | 分层依赖：治理壳（skills/*/scripts、llm/）只用标准库；引擎层按白名单引入第三方——MIT/Apache/BSD 可 import；MPL 仅测试侧（optional-dependencies.dev）；LGPL 仅 subprocess 隔离；GPL 禁入 | 依赖漂移破坏可分发性与合规性，CI license-check 判红 |
| R-002 | 每个脚本：shebang + docstring（用途/用法/退出码）+ stdout 单 JSON（诊断走 stderr）；带主入口的脚本须 `sys.stdout.reconfigure(encoding="utf-8")` | 产物不可机读，下游链路断裂 |
| R-003 | 退出码：0=成功；1=有可处理的问题（含 NEED_HUMAN / WAIT_HOST_LLM，不是崩溃）；2=输入/环境错误；intent-parse 另有 3=需追问 | 误判崩溃与业务失败，重试逻辑失灵 |
| R-004 | 路径参数必须显式可指定，禁止硬编码绝对路径 | 脚本不可移植，换机即坏 |
| R-005 | 产物零明文凭据：命中密钥形态的 snippet 一律 `<redacted>` | 凭据泄漏 |
| R-006 | 扫描 diff 内容的正则不得行首锚定（`^\s*`） | diff 前缀致静默漏检 |
| R-007 | 修复与审核分立；写被审仓库唯一入口五道闸；修复分支永不自动合并 | 治理失效，自审自批 |
| R-008 | 镜像/大文件下载前必须实测国内可达性并优先国内源；慢即判死（缺省 2 分钟），国际直连仅回退并记录原因 | 国际直连慢链路阻塞整轮 |
| R-009 | CI 全绿（终态 success）→ 走 `scripts/publish-pipeline.py` 自动 push origin + 脱敏同步 GitHub；公开仓禁裸推、不碰会话外提交 | 反复请示阻塞交付 / 误推未脱敏真源或他人提交 |

### 维护红线（唯一权威：`AGENTS.md`「维护红线」）

| 编号 | 约束 |
|---|---|
| R-101 | 扫描 diff 的正则不得用行首锚定 |
| R-102 | 剥 diff 前缀时只保留 `+` 行，否则符号计数翻倍 |
| R-103 | 跨编号体系对齐只用不可变标识（sha），不用序号 |
| R-104 | 汇总层必须输出有效样本数；分母错了不会报错只会算错 |
| R-105 | 两组数字完全相同 = 一定是 bug |
| R-106 | 每个检查器都要有反向验证（造违规样例确认抓得住） |
| R-107 | 改结论时搜索所有引用处（README/SKILL.md/BASELINE 可能各有一份） |
| R-108 | 结论要标证据等级：观测 ≠ 因果；单变量实验 ≠ 独立复现 |

## 2. 组织架构（科层制 v2，事实源 `skills/director/org.json`）

- **三层管理**：总监（分派与验收）→ 各团队首席（runner.py / fix-apply.py / approve-patch.py / retro-report.py / research-brief.py，守门与守口径）→ 成员技能。
- **RACI 签字权**：每类交付物固定 R=执行 / A=唯一签字人 / C=咨询 / I=知会；补丁包由修复团队 R、审核人 A；行为级优化由迭代官 R、总监 A（提案人≠批准人）。
- **SRE 错误预算**：修复回滚率≤0.2、审核每轮拒绝≤3、未结坑≤8、无链接案例=0；`org-scorecard.py` 每轮结算；WARN 整改关注、EXCEEDED 整队整改冻结（只修质量不扩功能）；无数据如实标 N/A。
- **值班式升级链**：L1 团队首席（查案例库）→ L2 总监（研究简报/审批）→ L3 人工（预算超限/安全争议转 NEED_HUMAN）。
- **案例库 v2（链接型档案）**：本地只存轻索引（title/category/takeaway/verification + 链接）；无链接不得入库。

## 3. 扩展流程（新增脚本 / 技能 / 引擎 / MCP 工具）

### 新增脚本

- [ ] 满足 R-002~R-006
- [ ] `AGENTS.md` 脚本清单加行
- [ ] `tests/` 增契约断言（含反向验证样例）
- [ ] `session-probe.py --root .` 的 doc-drift 15 问全绿
- [ ] 若触及行数基线，同步 `BASELINE.md` 行数基线表
- [ ] `fingerprint.py --root .` 指纹必变，属预期

### 新增技能

- [ ] `skills/<name>/SKILL.md`，头部带 harness frontmatter（name/description）
- [ ] `BASELINE.md` 行数基线表增行
- [ ] `AGENTS.md` 主流程接入点写明
- [ ] 需要时登记 `.zcode-plugin/plugin.json`

### 接入新引擎

- [ ] `engines/<name>_adapter.py`：scan / fix-dry / matrix / clean-fp 四能力 + subprocess+JSON（禁 import LGPL）
- [ ] 能力矩阵 JSON 入仓（可自动修复规则集 / safe-unsafe 分级 / 目标语言）
- [ ] 修复链接线：fix-plan 分诊 → fix-patch 混合修复（manifest 记 engine 与 before_codes）→ 闸五按引擎复扫（修复码消失且 after_codes ⊆ before_codes）
- [ ] 引擎修复产物与机械补丁同链落盘，不经白名单豁免
- [ ] 引擎干净样例误报（engine_clean_fp）计入错误预算

### 新增 MCP 工具

- 工具固定名 + 输入 schema（object）；子进程调用显式参数列表 + `shell=False`；脚本目标白名单常量；超时 run 600s、其余 60s。
- **注册点两处缺一不可**：`TOOLS` 目录 + `_TOOL_HANDLERS` 分发表；漏一处 tools/list 契约测试抓不到，必须补 tools/call 真调用用例。
- isError 语义：脚本退出码 2 → isError true；退出码 1（NEED_HUMAN）不是错误（apply/fix 例外）。
- 同步：`tests/test_interop.py` 的 `TOOL_NAMES` 与 BASELINE「互操作契约」。
- **ACI 三准则**：短命令（参数面最小化）/ 反馈及时（错误即返+退出码语义）/ 防呆（条件必填显式+危险面拦截）。

## 4. 提交与验证

- Conventional Commits；每轮工作按 `round-gate.py` 开局与收官，提交信息带轮次。
- 提交前跑：`python -m unittest discover -s tests`（契约面）、`.venv/Scripts/python.exe -m pytest tests -n 2 -q`（改代码时全量）。
- 文档改动跑 `doc-structure.py` 与 `doc-freshness.py`；结论改动先搜全部引用处（R-107）。
- 每个检查器都要带反向验证（R-106）。
- 结构性改动先立 ADR（`records/DECISIONS.md`），行为级优化须过反向验证与精度基线。
- 推送：本会话产出且 CI 全绿 → `publish-pipeline.py`（R-009）；公开仓一律走 `sync-public.py` 脱敏。

## 5. 安全披露

- 支持版本：main（v2.x 最新）；更早 tag 不再单独修复。
- **请勿在公开 issue 中披露可利用细节**。通过 GitHub Security Advisories 或仓库所有者报告；72 小时内确认，修复/披露时间线与报告人协商。
- 安全承诺是**治理面**：唯一写入口 + 五道闸 + 失败回滚 + 产物脱敏。明确不在承诺内：被审仓库自身漏洞、宿主环境安全配置、LLM 端点服务质量。
- 已知机制：MCP 工具清单 sha256 固化 + 分级门控（`mcp/tools-pin.json`、`mcp/tools-policy.json`，漂移拒服务）；LLM 端点 SSRF 白名单；凭据/PII 出站脱敏闸。

## 6. 行为准则

采用 Contributor Covenant v2.1（中文节选版，官方英文原文为准，CC BY 4.0）。期望：同理心与善意、尊重不同观点、得体接受批评、以团队利益为重。不可接受：性化言语、trolling/侮辱/人身攻击、公开或私下骚扰、未经许可发布隐私信息。报告：仓库所有者（GitHub 私有渠道）；所有报告审慎处理并保密。

## 7. 接手顺序

1. 读 `docs/INDEX.md`（导航与权威映射）。
2. 读 `records/next-round.md`（人工维护的开局检查单）与 `records/PROGRESS.md`（当前快照）。
3. 跑 `python skills/self-iteration/scripts/session-probe.py --root .`，全绿才开工。
4. 动代码前读本文件第 1 节与 `ARCHITECTURE.md` 第 4–7 节。
5. 排障走 `TROUBLESHOOTING.md`；决策背景走 `records/DECISIONS.md`。

## 8. 文档结构变更提示（本轮合并）

原 `AGENTS.md`（约束/组织/流程的完整正文仍在仓库根，作为唯一权威）、`docs/RULES.md`（读者视图）、`CONTRIBUTING.md`、`SECURITY.md`、`CODE_OF_CONDUCT.md` 合并进本文件；扩展 checklist 来自 `docs/DEVELOPMENT.md` §5。原文件可保留作为权威源，本文件提供单一入口。