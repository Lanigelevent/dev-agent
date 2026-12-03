#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地真源 -> GitHub 脱敏公开仓的增量同步入口（单向）。

用途:
    把本地 dev-agent 的改动安全同步到 Lanigelevent/dev-agent 公开仓。
    唯一支持的通道是 GitHub Git Data API（contents/blobs/trees/commits/refs）——
    本机 raw.githubusercontent.com 不可达，且裸 git push 会把未脱敏真源
    （内网地址 / 本地用户路径）推到公开仓，故脚本不执行裸 push。
    公开仓 github remote 仅作入口标识与人工核对，凭据不写入 git config。

脱敏规则（与历史同步口径一致，逐行作用）:
    · 本地用户路径 C:/Users/<user>/... -> C:/Users/<user>/...（正反斜杠均覆盖）
    · 公开仓不含 logs/ 目录：Markdown 日志链接降级为反引号纯文本
    反向验证：脱敏后残留任一禁用形态即阻断（退出码 1），不推送。

同步策略:
    仅同步「显式文件列表」中两端内容不同的文件；GitHub 独有文件不动，
    本地独有文件不推（避免把内部运维工具暴露到公开仓）。

用法:
    python scripts/sync-public.py --dry-run
    python scripts/sync-public.py --apply --message "sync: <说明>"
    python scripts/sync-public.py --apply --files engines/testgen.py --files mcp/review_mcp.py
    python scripts/sync-public.py --check-remote          # 核对 github remote 与公开仓 HEAD

参数:
    --root ROOT              仓库根（缺省本脚本父目录的父目录）
    --files PATH             显式同步文件（可重复）；缺省用内置核心清单
    --message MSG            提交信息（--apply 时必填）
    --dry-run                只输出变更计划 JSON，不推送（默认行为）
    --apply                  实际推送（须显式给出）
    --check-remote           只核对 github remote 的 URL 与公开仓 HEAD

退出码:
    0 = 成功（dry-run 计划产出 / 同步完成 / 无差异 / 远端核对通过）
    1 = 可处理问题（脱敏反向验证失败 / 无差异却要求 apply / remote 未配置或不一致）
    2 = 环境错误（token 文件缺失 / API 不可达 / 参数非法）
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.github.com"
OWNER, REPO, BRANCH = "Lanigelevent", "dev-agent", "main"
REMOTE_NAME = "github"

# 缺省核心清单：可机械脱敏的代码/配置文件。
# 文档类（README.md / docs/DEVELOPMENT.md / retro/pitfalls.json 等）不在清单内：
# 公开仓文档经 doc-freshness / doc-structure 多轮打磨，与真源「同源不同形」
# （计数口径、内网行删除、日志链接降级、台账 open 数等），机械化覆盖会重新
# 引入 drift——这类文件须人工定向处理并经 CI 验证。
DEFAULT_FILES = [
    "engines/testgen.py",
    "llm/provider.py",
    "mcp/review_mcp.py",
    "mcp/tools-pin.json",
    "requirements-lock.txt",
    "skills/eval-harness/precision-baseline.json",
    "skills/eval-harness/scripts/precision-gate.py",
    "skills/eval-harness/scripts/swrenbench-import.py",
    "skills/self-iteration/coverage-baseline.json",
    "skills/self-iteration/scripts/bump-version.py",
    "skills/self-iteration/scripts/release-gate.py",
    "skills/self-iteration/scripts/transport-corruption-scan.py",
    "tests/_scripts_common.py",
    "tests/test_bump_version.py",
    "tests/test_interop.py",
    "tests/test_provider_ssrf.py",
    "tests/test_repair.py",
    "tests/test_round_gate.py",
    "tests/test_scripts_gates.py",
    "tests/test_scripts_images.py",
    "tests/test_scripts_selfiter.py",
    "tests/test_swrenbench.py",
    "tests/test_xdist_audit.py",
]

# 脱敏：删除整行的形态（内网主机 / 内部平台 / 凭据路径约定）
# 脱敏：路径泛化（正反斜杠、含/不含尾斜杠）
PATH_REPLACES = [
    ("C:/Users/<user>/", "C:/Users/<user>/"),
    ("C:\\Users\\ZCX\\", "C:\\Users\\<user>\\"),
    ("C:/Users/<user>", "C:/Users/<user>"),
    ("C:\\Users\\ZCX", "C:\\Users\\<user>"),
]
# 脱敏：公开仓不含 logs/，Markdown 链接降级为纯文本
LOG_LINK = re.compile(r"\[([^\]]+)\]\((logs/[^)]+)\)")
# 反向验证：脱敏后残留即阻断（用完整内网主机，避免误伤测试里的 RFC1918 字面量）


def _emit(obj: dict) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, sort_keys=True))


def diag(msg: str) -> None:
    print(msg, file=sys.stderr)


def api(method: str, path: str, token: str, payload: dict | None = None) -> dict:
    # URL-encode non-ASCII chars in the path portion (Chinese filenames etc.)
    if "?" in path:
        base, query = path.split("?", 1)
        path = urllib.parse.quote(base, safe="/:") + "?" + query
    else:
        path = urllib.parse.quote(path, safe="/:")
    req = urllib.request.Request(
        API + path, method=method,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8")
        if payload is not None else None)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "dev-agent-sync-public")
    last = None
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read().decode("utf-8")
                return json.loads(body) if body.strip() else {}
        except urllib.error.HTTPError as exc:
            if exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0":
                wait = int(exc.headers.get("X-RateLimit-Reset", "0")) - int(time.time()) + 3
                time.sleep(max(wait, 5))
                continue
            if exc.code >= 500:
                last = exc
                time.sleep(3 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, OSError) as exc:
            last = exc
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("api failed: %s / %s" % (path, last))


def sanitize(text: str) -> str:
    kept = [ln for ln in text.splitlines(keepends=True)
            if not DROP_LINE.search(ln)]
    out = "".join(kept)
    for old, new in PATH_REPLACES:
        out = out.replace(old, new)
    out = LOG_LINK.sub(lambda m: "`%s`" % m.group(2), out)
    return out


def resolve(root: Path, token_file: Path, files: list[str]) -> tuple[dict, str]:
    """返回 {path: 脱敏后文本} 与 token。异常以 RuntimeError 抛出（退出码 2）。"""
    if not token_file.is_file():
        raise RuntimeError("token 文件不存在: %s" % token_file)
    token = token_file.read_text(encoding="utf-8").strip()
    if not token:
        raise RuntimeError("token 文件为空: %s" % token_file)
    prepared: dict[str, str] = {}
    for rel in files:
        src = root / rel
        if not src.is_file():
            diag("跳过（本地不存在）: %s" % rel)
            continue
        text = src.read_text(encoding="utf-8", errors="replace")
        clean = sanitize(text)
        leftovers = [bad for bad in FORBIDDEN if bad in clean]
        if leftovers:
            raise RuntimeError("脱敏反向验证失败 %s: 残留 %s" % (rel, leftovers))
        prepared[rel] = clean
    return prepared, token


def gh_contents(token: str, path: str) -> dict | None:
    try:
        return api("GET", "/repos/%s/%s/contents/%s?ref=%s"
                   % (OWNER, REPO, path, BRANCH), token)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def plan(root: Path, token_file: Path, files: list[str]) -> tuple[dict, dict, list]:
    prepared, token = resolve(root, token_file, files)
    updates = []
    for rel, clean in prepared.items():
        cur = gh_contents(token, rel)
        cur_text = (base64.b64decode(cur["content"]).decode("utf-8")
                    if cur else None)
        if cur_text == clean:
            continue
        updates.append({"path": rel,
                        "reason": "new" if cur is None else "changed",
                        "local_sha": __import__("hashlib").sha256(
                            clean.encode("utf-8")).hexdigest()[:12]})
    return prepared, token, updates


def check_remote(root: Path, token: str) -> int:
    import subprocess
    out = {}
    try:
        url = subprocess.run(["git", "remote", "get-url", REMOTE_NAME],
                             cwd=root, capture_output=True, text=True)
        out["remote_url"] = url.stdout.strip() if url.returncode == 0 else None
    except OSError as exc:
        diag("git 不可用: %s" % exc)
        return 2
    ref = api("GET", "/repos/%s/%s/git/refs/heads/%s"
              % (OWNER, REPO, BRANCH), token)
    out["public_head"] = ref["object"]["sha"]
    expect_url = "https://github.com/%s/%s.git" % (OWNER, REPO)
    ok = (out["remote_url"] == expect_url)
    out["ok"] = ok
    out["expect_url"] = expect_url
    _emit(out)
    return 0 if ok else 1


def apply_sync(root: Path, token: str, prepared: dict,
               updates: list, message: str) -> int:
    ref = api("GET", "/repos/%s/%s/git/refs/heads/%s"
              % (OWNER, REPO, BRANCH), token)
    head = ref["object"]["sha"]
    commit = api("GET", "/repos/%s/%s/git/commits/%s"
                 % (OWNER, REPO, head), token)
    tree_entries = []
    for item in updates:
        blob = api("POST", "/repos/%s/%s/git/blobs" % (OWNER, REPO), token,
                   {"content": prepared[item["path"]], "encoding": "utf-8"})
        tree_entries.append({"path": item["path"], "mode": "100644",
                             "type": "blob", "sha": blob["sha"]})
        item["blob_sha"] = blob["sha"][:12]
    tree = api("POST", "/repos/%s/%s/git/trees" % (OWNER, REPO), token,
               {"base_tree": commit["tree"]["sha"], "tree": tree_entries})
    author = {"name": "Lanigelevent",
              "email": "359437478+Lanigelevent@users.noreply.github.com"}
    new_commit = api("POST", "/repos/%s/%s/git/commits" % (OWNER, REPO), token,
                     {"message": message, "tree": tree["sha"],
                      "parents": [head], "author": author, "committer": author})
    api("PATCH", "/repos/%s/%s/git/refs/heads/%s" % (OWNER, REPO, BRANCH), token,
        {"sha": new_commit["sha"], "force": False})
    _emit({"ok": True, "mode": "apply", "updated": updates,
          "new_head": new_commit["sha"], "count": len(updates)})
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="本地真源 -> GitHub 脱敏公开仓增量同步")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--token-file", default=str(Path.home() / ".workbuddy"
    parser.add_argument("--files", action="append", default=None)
    parser.add_argument("--message", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--check-remote", action="store_true")
    args = parser.parse_args()

    if args.dry_run and args.apply:
        diag("--dry-run 与 --apply 互斥")
        return 2
    if args.apply and not args.message:
        diag("--apply 需要 --message")
        return 2
    root = Path(args.root).resolve()
    if not (root / "AGENTS.md").is_file():
        diag("非法仓库根（缺 AGENTS.md）: %s" % root)
        return 2
    token_file = Path(args.token_file).expanduser()
    files = args.files or DEFAULT_FILES

    try:
        if args.check_remote:
            _, token = resolve(root, token_file, [])
            return check_remote(root, token)
        prepared, token, updates = plan(root, token_file, files)
        if args.apply:
            if not updates:
                _emit({"ok": False, "mode": "apply", "error": "无差异，拒绝空提交"})
                return 1
            return apply_sync(root, token, prepared, updates, args.message)
        _emit({"ok": True, "mode": "dry-run", "planned": updates,
              "count": len(updates), "hint": "加 --apply --message 实际推送"})
        return 0
    except RuntimeError as exc:
        _emit({"ok": False, "error": str(exc)})
        return 2
    except (urllib.error.URLError, OSError, ValueError) as exc:
        _emit({"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)})
        return 2


if __name__ == "__main__":
    sys.exit(main())
