# 升级手册 Phase A 执行状态（round-260）

> 手册：`dev-agent-upgrade.txt`（2026-12-01）｜分支：`upgrade/phase-a`｜回滚标签：`pre-upgrade-20261202`
> 本文只记**卡进度与裁决点**，不替代 CHANGELOG / BASELINE-HISTORY。

## 1. 已完成卡（验收摘要）

| 卡 | 结果 | 关键验收 |
|---|---|---|
| P-01 | ✅ | `.upgrade-baseline/` 七件非空；HEAD `a86d1d09`；1564 文件 |
| P-02 | ✅ | 分支 `upgrade/phase-a`；tag `pre-upgrade-20261202` |
| P-03 | ✅ | PR 模板三栏：验收结果 / 回滚步骤 / 影响范围 |
| A-01 | ✅ | `grep -nE '2\.[0-9]+\.[0-9]+' README.md` 零命中；指针形态；version_sync PASS |
| A-02 | ✅ | F3 五模式（正文/当前/反引号/表格/徽章）；兼容/历史跳过 |
| A-03 | ✅ | 7 反向用例全绿（四类漂移必报 + 历史/兼容不报）；smoke 208→212 |
| A-04 | ✅ | `docs/COUNTS.json`；collect 两次除时间戳一致 |
| A-05 | ✅ | 897→894 必报；正常通过；缺快照 rc=2 |
| A-09 | ✅ | `run-mcp.sh`/`.cmd`；plugin.json `python`；stdio 冒烟 2.111.0 |
| A-10 | ✅ | `CHANGELOG.md` 立卷；发布流程写明 |

提交序列（每卡一提交，可独立 revert）：
`b95e136` P-01 → `6a3d14d` P-03 → `f3a11b9` A-01 → `2c3834b` A-02 → `c0a2f95` A-03 →
`7d92775` A-04 → `367958e` A-05 → `d2361e8` A-09 → `1581719` A-10。

## 2. 未做卡与裁决点（A-06~A-08）

| 卡 | 状态 | 阻塞 |
|---|---|---|
| A-06 产物迁移 | **未动** | 见下 |
| A-07 归档索引 | 未动 | 前置 A-06 |
| A-08 主仓瘦身 | **未动** | 前置 A-06/07；目标与现状冲突 |

### A-06~A-08 评估（请总监裁决）

**现状**：`reports/` 71MB（release-gate 证据、评测基线、回归报告）、`retro/` 3.4MB（pitfalls 台账 277 条）。

**依赖面**：
- CI：`self-check.yml` 写 `reports/_work/`（latency、mcp-scan）
- 测试：`test_gold_sample` 读 `reports/deepswe/baseline-*.json`；`test_director` 引 `retro/pitfalls.json`
- 发布闸/文档：release-gate 证据路径、README 状态表权威出处

**与 A-08 目标冲突**：手册验收「clone < 3MB、`git ls-files` < 300」；当前 1564 文件且证据入仓是既定设计（D-035 发布闸证据、评测基线可复算）。

**建议**（三选一）：
1. **维持现状**（推荐）：证据留主仓，只补 `reports/INDEX.md` 检索；A-06~A-08 标「设计不采纳」
2. **半迁移**：只迁历史轮报/原始 run 产物到归档仓，基线/台账/发布闸证据留主仓
3. **全迁移**：按手册执行，需先出「CI/测试去依赖清单」+ 许可证/密钥扫描 + 归档仓就位，预计独立 1–2 轮

## 3. 回滚

- 整批：`git checkout main && git branch -D upgrade/phase-a`（基线 tag 保留）
- 单卡：`git revert <sha>`（见上表）
- A-01 专：revert 后需复跑 `release-gate.py --only version_sync`（README 回字面量形态）

## 4. 下一批（手册顺序）

- 若批方案 2/3 → A-06 产物迁移（独立轮）
- 否则跳至 **B 阶段** B-01 评测语料扩样（前置 A-08 若不采纳则改为「评测语料在 eval/ 独立目录」）
