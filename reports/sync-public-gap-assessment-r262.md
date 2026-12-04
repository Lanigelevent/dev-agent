# 公开仓同步清单缺口评估（round-262）

> 评估时点：2026-12-03 16:00，主仓 HEAD `3cd7bad`
> 触发：a06-a08-closure.md §6.1「下轮评估清单扩充 + 脱敏可行性」

## 评估结论

| 脚本 | 脱敏可行性 | 运行可行性（公开仓） | 处置 |
|---|---|---|---|
| **bump-version.py** | ✅ 零敏感物 | ✅ 目标文件均在公开仓 | **已加入 DEFAULT_FILES** |
| **doc-freshness.py** | ✅ 零敏感物 | ⚠️ F6/F7/F10 依赖缺失 | 暂不同步（待依赖链评估） |
| **release-gate.py** | ✅ 零敏感物 | ❌ R5/R6 + 依赖链缺失 | 暂不同步（待整链评估） |

## 1. bump-version.py — 已同步

**目标文件存在性**：README.md / docs/DEVELOPMENT.md / docs/PROGRESS.md /
`.zcode-plugin/plugin.json` / pyproject.toml / mcp/review_mcp.py 在公开仓均存在。
**风险**：公开仓文档计数口径与真源「同源不同形」，`--sync-counts` 在公开仓侧
意义有限（不会误改，因为公开仓文档不被 sync-public 同步）。

**改动**：`scripts/sync-public.py` DEFAULT_FILES 追加
`skills/self-iteration/scripts/bump-version.py`（15→16 个）。

## 2. doc-freshness.py — 暂不同步

**脱敏扫描**：零敏感物，文本层面可安全同步。
**运行依赖缺口**：
- F6 依赖 `retro/pitfalls.json`（公开仓无此文件）
- F7 依赖 `reports/swebench/`（公开仓无此目录）
- F10 依赖 `BASELINE.md`（公开仓无此文件）
- 公开仓文档计数与真源不同 → F5 会误红

**最小可行方案**（如需同步）：
1. 同步 `retro/pitfalls.json` + `BASELINE.md` 到公开仓（但 pitfalls 含内网
   信息需脱敏，BASELINE 含历史沿革可能不适合公开仓）
2. 公开仓 CI 只跑 F1-F5 分项，F6/F7/F10 跳过
3. 统一公开仓文档计数口径（人工定向处理）

**结论**：依赖链复杂，暂不纳入 DEFAULT_FILES，留待后续专项轮评估。

## 3. release-gate.py — 暂不同步

**脱敏扫描**：零敏感物（publish-pipeline 含内网地址是另一脚本）。
**运行依赖缺口**：
- GATE_SCRIPTS 依赖 `doc-drift.py` / `secret-scan.py` / `license-check.py`
  （三个均未同步）
- R5 `suite_double_run` 会当场跑两遍全量套件（公开仓 CI 无此需求）
- R6 `git_state` 假定本地 main 仓库
- R1 依赖 `.zcode-plugin/plugin.json` + BASELINE 沿革卷
- F6 依赖 `retro/pitfalls.json`；F7 依赖 `reports/swebench/*.json`

**最小可行方案**（如需同步）：
1. 同步整链：doc-drift.py + secret-scan.py + license-check.py + release-gate.py
2. 同步 retro/pitfalls.json（脱敏后）+ BASELINE.md
3. 公开仓 CI 只跑 version_sync + doc_freshness 分项，R5/R6 跳过

**结论**：依赖链最长，且 R5/R6 在公开仓语义不成立，暂不纳入。

## 4. publish-pipeline.py — 不应同步

含 internal Git service API 基址解析逻辑与 token 文件约定（内网地址），
a06-a08-closure.md §6.1 已明确「本来就不应进公开仓」。

## 5. 改动清单

| 文件 | 改动 |
|---|---|
| `scripts/sync-public.py` | DEFAULT_FILES 追加 `bump-version.py`（15→16） |
| `skills/self-iteration/scripts/bump-version.py` | guard 扩展「全量测试」+ PROGRESS 入 COUNT_TESTS_FILES + _count_truth 模块缓存修复 |
| `tests/test_bump_version.py` | +1 用例（全量测试行改写 + 历史值跳过） |

## 6. 后续观察

- doc-freshness.py / release-gate.py 的依赖链评估留待后续专项轮
- 公开仓 nightly 终验仍待操作员侧同步（#44 停 11-29）
