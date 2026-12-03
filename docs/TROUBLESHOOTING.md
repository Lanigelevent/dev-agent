# dev-agent · 排障手册

> 权威范围：常见故障的现象、根因、处置、预防；坑台账读法；人工介入与降级语义。
> 创建日期：2026-10-24
> 当前状态：维护中
> 所有者：Lanigelevent
> 复核期限：2026-12-31
> 主导模式：Agent
> 上次复核：2026-12-04
> 不是权威：坑台账真值在 `records/pitfalls.json`；机制见 `ARCHITECTURE.md`。

## 1. 坑台账读法

台账真值与逐条根因/对策/验证口径在 `records/pitfalls.json`（机械维护：`retro-ledger.py` 入册 / `--close` 结案 / `--archive` 归档）。

| 字段 | 含义 |
|---|---|
| status=open | 未结坑（SRE 预算「未结坑 ≤8」口径） |
| status=closed | 已结案（带可验证验收口径） |
| status=archived | 非坑归档（入册错误的完成事件，保留原文） |

无根因不结案；只缓解不治本的条目显式标注留观。当前 open 数以 `records/pitfalls.json` 当场读取为准。

## 2. 常见问题

### Windows CRLF

补丁文件必须 LF（CRLF 使 `git apply` 失配）；swebench harness 在 `.venv` 内两处 `newline="\n"` 补丁，重装/升级后必须重打——`swe_run.py eval` 自带该补丁的机器自检闸。

### Mimosa 提交闸误拦

本机 push/commit 前静态安全扫描会误拦第三方克隆（评测数据）——评测数据保持移出工作区或接受扫描后再推；钩子在命令**执行前**拦截，「移出 → 提交 → 移回」必须分三次独立调用（坑 022913d6c6a4）。

### 宿主 PYTHONUTF8 注入

ZCode 会话向子进程注入 `PYTHONUTF8=1` / `PYTHONIOENCODING`，改变解码行为致 cp936 报错——套件与 locale 敏感子进程链以 `PYTHONUTF8= PYTHONIOENCODING=` 置空前缀运行（坑 8cfbcaf7d227，round-gate 探针已内建净化）。

### Docker 找不到

Docker Desktop 用户级安装的 PATH 不在旧进程环境快照里——按 `swe_run.py find_docker` 三级顺序探测：显式 > PATH > `%LOCALAPPDATA%\Programs\DockerDesktop`。

### uv trampoline 失效

整目录移动项目后 `.venv` 内脚本启动器失效——`uv pip install --reinstall <包>` 修复。

### Gitee 镜像 401

并非所有上游仓库都有官方 Gitee 镜像（SWE-bench-tasks 即无）——逐仓验证，失败走预构建镜像或记录降级。

### 宿主 Edit/Write 大段中文静默失效

大段中文改动走「脚本补丁 + 锚点 count==1 + 读回验证」三件套（坑 daf1a5fc2f9f；严禁 `git checkout` 当复位）。

### `git apply` 失配

补丁文件必须 LF；检查 `git diff` 是否被 CRLF 污染；用 `git show <rev>:<路径>` 取评审对象那一版，禁止读工作区。

### 覆盖率门禁失败但 covered 行数少

过滤用例脏 exec 被单独跑的 `jacoco`/coverage 捡走——按 CI 原样单次调用；本地口径差异须用改动前快照证伪后才能跳过（`--skip-coverage`），CI 侧仍严格运行。

### 双跑偶发红

先查是否并发清理/机器负载，再同树复跑；失败日志留档，不绕闸。

## 3. 人工介入与降级

`human-gate.py` 五类触发：预检拒绝、预算两档都超、结论未收敛、查证未完成、降级跨两级以上。

四类不算门：单个低置信度发现、材料不足、风格建议、测试建议。

| 状态 | 含义 | 处置 |
|---|---|---|
| `NEED_HUMAN` | 流程无法自行收敛（退出码 1） | 人工决策，不得写成通过 |
| `WAIT_HOST_LLM` | 宿主模型未填响应 | 填 `<id>.response.md` 后 `--resume` |
| `blocked` / `unavailable` | 语料或环境缺失 | 显式记录，不冒充通过 |
| `ROLLED_BACK` | 五道闸失败自动回滚 | 看 apply-log；修复分支未落地 |

## 4. 排障入口

- 坑台账：`records/pitfalls.json`（真值）；本文件只做人类可读导航。
- 运维命令与风险：`OPERATIONS.md`。
- 决策背景：`DECISIONS.md` 索引 → `records/DECISIONS.md`。
- 轮次状态：`records/PROGRESS.md` 与 `records/next-round.md`。

## 5. 文档结构变更提示（本轮合并）

原 `docs/05-troubleshooting/README.md` 的常见问题、`AGENTS.md` 的人工介入节、`DEVELOPMENT.md` §10 的运维要点合并进本文件；台账 JSON 原文复制到 `records/`。