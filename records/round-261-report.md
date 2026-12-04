# 复盘轮报 round-261

open 13 / closed 248 / archived 24

## 分类统计

- 手工：167
- 口径纪律：23
- 评测：20
- 行为回归：19
- 误报：14
- correction：11
- 能力盲区：5
- 补丁返工：4
- 外部依赖：4
- 测试：3
- 转人工：2
- env：2
- gate-gap：2
- process：2
- 能力缺口：2
- 门禁自举：2
- migration：1
- sync-gap：1
- 自迭代盲区：1

## 未结坑明细

| ID | 类别 | 坑 | 根因 | 对策 | 来源 |
|---|---|---|---|---|---|
| 08dac21110f8 | correction | 命令文本传输损坏在本轮继续：新文件 Write 注入乱串 5 处（mcp-selfscan.py 3、tests 2）、 | 长命令与含反斜杠转义的命令文本在传输层被注入乱串；≤15 行数据件 + 短命令拼 | 新文件一律走「数据分件 Write + 垃圾标记探针 + 短命令装配 + py_ | round-233 编辑链 |
| 58aca3522aad | correction | 传输损坏继续（mt1 数据件 6 处自注标记）——清洗后零残留；选择器顶层包名碎片跨模块碰撞（test_other 误选 | mod.split('.')[0] 顶层片段在同包多模块场景产生假交集；同包碰撞 | 匹配键改为模块全名+后缀链（pkg.calc → {pkg.calc, calc | round-235 编辑链 |
| 619744008fae | correction | 公开仓 nightly 全量面存量红（早于本次同步，11-25 晚起三夜必红）：testgen×4 需 pytest、r | nightly 全量口径（D-051）与 CI runner 环境资产不匹配：d | 本轮已修三项（CVE=setuptools 日鲜通告前置升级；mcp-scan= | round-239 公开仓同步收尾 |
| 8451a0894bb1 | correction | 编辑链连续 5 处单字/乱串错误（§4 标题错字、G17 重号、5.1 行混入乱串、表头错字、G17 证据列错字）——大 | 长行内容经 Edit 工具下发时高频单字损坏；已验「python -c + 断言 | 文档增补一律走「python -c + 断言 + 回读核验」确定性路径，禁长行  | round-232 编辑链 |
| aa7eeb091cb3 | correction | 传输损坏继续（数据件 2 处：f5t 乱串、pii luhn 累加行丢失）——但全被探针/编译/selftest 拦截于 | 长命令与多行数据件在传输层仍偶发注入/丢行；数据分件+探针+编译+selftes | 维持数据分件装配纪律；新引擎类脚本必须带 --selftest 反向样例 ver | round-234 编辑链 |
| 63313c65d913 | env | 全量套件 63 错误 ModuleNotFoundError tree_sitter_go + 2 错误 tmpspac | 引擎可选依赖与 tmpspace API 形态问题，改动前提交 a86d1d0  | 非本批回归；本批相关面 bump/doc_freshness_versions/ | round-260 全量落盘 logs/suite-upgrade-phase-a-run1.log |
| c2987d927746 | env | 用系统 python(3.13) 跑全量导致 63E+2E 假红并误判为存量问题，改用项目 venv(3.12) 后仅  | 引擎层依赖（tree_sitter_go 等）只装在 .venv；3.13 已移 | 全量测试入口唯一化为 .venv/Scripts/python.exe；报存量红 | round-260/261 |
| 375b8ac0bca3 | gate-gap | 发布管道对所有门禁统一 300s、unittest 900s，与本机实测（coverage 1664s / unitte | 超时常量按 CI 假设设定，未与本机实测对齐；coverage check 不带 | 按门类给超时：coverage 2400s、unittest 2400s；并在脚 | round-261 publish |
| 8dd5de29a875 | gate-gap | bump-version COUNT_TESTS_LINE_GUARD 漏匹配「全量测试：**N 项**」行，docs/ | guard 正则 unittest discover\|契约\|共 \d+ 项 不含 | 手改残留计数后 doc-freshness 绿；后续可扩 guard 或把 PR | round-260 A-04 |
| 48d46ed6588d | migration | A-06 产物迁移白名单只按 grep 代码路径拟定，漏掉模块级常量引用的 3 个测试真值，删工作区后 test_gol | pro/live baseline 由 _load(name) 间接拼路径、ju | 白名单必须由『测试全绿』反推：先删后跑全量相关测试，红灯即补；已从归档仓恢复三文 | round-260 A-08 |
| 5ad9bd62ae88 | process | A-01 给 release-gate 新增指针分支未同轮补测，覆盖率在发布门禁才拦（89.46→86.93） | 改代码时只跑功能测试，未意识到 coverage 基线按分支计；本机 measu | 新增分支同轮补测；已补 ReadmeVersionFormTests 6 用例并 | round-261 coverage |
| 7abd525e6820 | process | 升级手册 Plan A「去版本字面量」与既有六处同步契约（release-gate/bump-version/test_ | 手册通用方案未感知本仓 README_VER/S4/test_interop 钉 | 四同步：文档改指针 + release-gate 双形态 + bump-vers | round-260 A-01 |
| 06877e4aa6c3 | sync-gap | 公开仓同步清单（15 个文件）未覆盖本轮改动的 release-gate/doc-freshness/bump-vers | DEFAULT_FILES 为人工维护的核心清单，历轮治理脚本改动未纳入；pub | 下轮评估将 release-gate/doc-freshness/bump-ve | round-261 sync |

## 改进候选（按 权重×数量 排序）

- **correction：5 个未结坑** — 纳入下一轮改进候选
- **env：2 个未结坑** — 纳入下一轮改进候选
- **gate-gap：2 个未结坑** — 纳入下一轮改进候选
- **migration：1 个未结坑** — 纳入下一轮改进候选
- **process：2 个未结坑** — 纳入下一轮改进候选
- **sync-gap：1 个未结坑** — 纳入下一轮改进候选
