# 变更日志（CHANGELOG）

> 版本事实源：`.zcode-plugin/plugin.json`。本文件按 [Keep a Changelog](https://keepachangelog.com/) 风格
> 记录**发布级**变更；逐轮过程证据见 `docs/BASELINE-HISTORY.md` 与 `docs/PROGRESS.md`。
> 发布流程：合并 → release-gate → 人工打 tag → 写本日志 → 推送。禁止 squash 覆盖历史。

## [Unreleased]

### Added
- A-01 版本注入：README/PROGRESS 去版本字面量，指针形态指向 `plugin.json`（release-gate/bump-version 双形态兼容）。
- A-02 doc-freshness F3 多模式：正文/当前版本/反引号/表格/徽章。
- A-03 版本门禁反向测试（`tests/test_doc_freshness_versions.py`）。
- A-04 计数快照 `scripts/collect-counts.py` + `docs/COUNTS.json`。
- A-05 手写数字检测 `scripts/check-hardcoded-counts.py` + 反向测试。
- A-09 跨平台 MCP 启动包装 `scripts/run-mcp.sh` / `scripts/run-mcp.cmd`；`plugin.json` 启动命令改为 `python`。
- A-10 本变更日志。

### Changed
- PR 模板增加验收结果 / 回滚步骤 / 影响范围三栏（P-03）。
- 契约测试计数随新增用例更新（discover 真值，见 `docs/COUNTS.json`）。

## [2.111.0] - 2026-11-30

### Added
- round-253..259 维护与宿主臂扩样（详见 `docs/PROGRESS.md` 与 `docs/BASELINE-HISTORY.md`）。

### Fixed
- 公开仓 nightly 红面三根因（testgen 回退 / MCP refactor 去 .venv 硬闸 / 指纹 EOL 规范形）。
