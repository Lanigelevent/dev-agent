#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一发布管道：本地门禁 -> Gitea 真源 -> GitHub 脱敏公开仓（单向）。

用途:
    把 dev-agent 的发布流程收敛为单一可机读入口：预检（工作区干净 + HEAD
    绑定 + 分支/领先落后校验）→ 本地门禁 → push origin → 等 Gitea Actions
    终态 conclusion=success → 调 sync-public.py 脱敏同步 GitHub → 等 GitHub
    check-runs 全部终态 success → stdout 单 JSON 报告。任一步失败即停，
    公开仓禁止裸 push；源码不硬编码内网地址（由 --gitea-api / 环境变量 /
    本地 secrets 文件提供），可安全同步到公开仓。

用法:
    python scripts/publish-pipeline.py --status
    python scripts/publish-pipeline.py --dry-run
    python scripts/publish-pipeline.py --expect-head <sha> --message "feat: ..."
    python scripts/publish-pipeline.py --expect-head <sha> --skip-tests

参数:
    --root ROOT              仓库根（缺省脚本父目录的父目录）
    --expect-head SHA        本会话产出的预期 HEAD（短/全 SHA 均可）；
                             publish 模式必填且须与当前 HEAD 匹配，防推会话外提交
    --message MSG             GitHub 同步提交信息（缺省自动生成，带本地短 SHA）
    --gitea-api URL           Gitea API 基址；依次取参数 / 环境变量
                             DEV_AGENT_GITEA_API / ~/.config/example/gitea.url
    --gitea-repo SLUG         Gitea 仓库（缺省 zcx/dev-agent）
    --gitea-token-file PATH   缺省 ~/.config/example/gitea.token
    --token-file PATH         GitHub token（缺省 ~/.config/example/github.token）
    --timeout SEC             CI 轮询总超时（缺省 900 秒）
    --poll SEC                轮询间隔（缺省 10 秒）
    --skip-tests              跳过全量 unittest（仅文档/配置改动，报告标注）
    --skip-coverage           跳过本地 coverage-gate（仅口径差异已证伪时用，CI 侧仍跑）
    --dry-run                 只跑预检 + 门禁并输出计划，不 push / 不同步
    --status                  只读查询两端 CI 状态，不跑门禁、不改远端

退出码:
    0 = 成功（发布完成 / dry-run 计划 / status 查询完成）
    1 = 可处理问题（预检失败 / 门禁红 / CI 非 success / 同步被拒 / 超时）
    2 = 环境错误（token 或 API 基址缺失 / API 不可达 / git 不可用 / 参数非法）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

GITHUB_API = "https://api.github.com"
GITHUB_REPO = "Lanigelevent/dev-agent"
GITEA_REPO_DEFAULT = "zcx/dev-agent"
GH_ACCEPT = "application/vnd.github+json"
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")

# 本地门禁（顺序固定：快检在前，全量 unittest 最后）
GATES = [
    ("session-probe", ["skills/self-iteration/scripts/session-probe.py", "--root", "."]),
    ("doc-freshness", ["skills/self-iteration/scripts/doc-freshness.py", "--root", "."]),
    ("doc-structure", ["skills/self-iteration/scripts/doc-structure.py", "--root", "."]),
    ("doc-drift", ["skills/self-iteration/scripts/doc-drift.py", "--root", "."]),
    ("coverage-gate", ["skills/self-iteration/scripts/coverage-gate.py", "check", "--root", "."]),
]


def _emit(obj: dict) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, sort_keys=True))


def diag(msg: str) -> None:
    print(msg, file=sys.stderr)


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def read_secret(path: Path) -> str:
    if not path.is_file():
        raise RuntimeError("token 文件不存在: %s" % path.name)
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError("token 文件为空: %s" % path.name)
    return value


def resolve_gitea_api(explicit: str | None) -> str:
    value = explicit or os.environ.get("DEV_AGENT_GITEA_API", "")
    if not value:
        local = Path.home() / ".agent-memory" / "secrets" / "gitea_api_base"
        if local.is_file():
            value = local.read_text(encoding="utf-8").strip()
    if not value:
        raise RuntimeError("缺 Gitea API 基址：用 --gitea-api / DEV_AGENT_GITEA_API / secrets/gitea_api_base 提供")
    return value.rstrip("/")


def run_cmd(cmd: list[str], cwd: Path, timeout: int | None = None) -> tuple[int, str, str]:
    try:
        proc = subprocess.run([str(x) for x in cmd], cwd=str(cwd),
                              capture_output=True, text=True, timeout=timeout,
                              encoding="utf-8", errors="replace")
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "命令超时（%ss）: %s" % (timeout, cmd[0])
    except OSError as exc:
        raise RuntimeError("命令不可用 %s: %s" % (cmd[0], exc)) from exc


def git(root: Path, *args: str) -> tuple[int, str, str]:
    return run_cmd(["git", *args], root, timeout=60)


def api_get(url: str, token: str, scheme: str, accept: str = "application/json",
            timeout: int = 30, attempts: int = 3) -> dict:
    req = urllib.request.Request(url)
    req.add_header("Authorization", scheme + " " + token)
    req.add_header("Accept", accept)
    req.add_header("User-Agent", "dev-agent-publish-pipeline")
    last = None
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return json.loads(body) if body.strip() else {}
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return {}
            last = exc
            if exc.code < 500:
                break
        except (urllib.error.URLError, OSError, ValueError) as exc:
            last = exc
        if attempt + 1 < attempts:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("API 不可达 %s: %s" % (url.split("?")[0], last))


def gitea_run(api_base: str, repo: str, token: str, sha: str) -> dict | None:
    data = api_get("%s/api/v1/repos/%s/actions/runs?limit=50" % (api_base, repo),
                   token, "token")
    runs = data.get("workflow_runs", []) if isinstance(data, dict) else []
    matched = [r for r in runs if str(r.get("head_sha", "")).startswith(sha)]
    return max(matched, key=lambda r: int(r.get("id") or 0)) if matched else None


def github_checks(token: str, sha: str) -> tuple[list, int]:
    data = api_get("%s/repos/%s/commits/%s/check-runs" % (GITHUB_API, GITHUB_REPO, sha),
                   token, "Bearer", accept=GH_ACCEPT)
    if not isinstance(data, dict):
        return [], 0
    return data.get("check_runs", []), int(data.get("total_count") or 0)


def probe_gitea_ci(api_base: str, repo: str, token: str, sha: str) -> tuple[bool, dict]:
    run = gitea_run(api_base, repo, token, sha)
    if not run:
        return False, {"reason": "run 未生成", "head_sha": sha}
    detail = {"id": run.get("id"), "status": run.get("status"),
              "conclusion": run.get("conclusion"), "html_url": run.get("html_url")}
    return (run.get("status") == "completed"
            and run.get("conclusion") == "success"), detail


def github_head(token: str) -> str:
    data = api_get("%s/repos/%s/commits/main" % (GITHUB_API, GITHUB_REPO),
                   token, "Bearer", accept=GH_ACCEPT)
    return str(data.get("sha", "")) if isinstance(data, dict) else ""


def sync_outcome(rc: int, out: str) -> tuple[str, dict]:
    """把 sync-public 结果归一为 (状态, 详情)；状态 = synced / noop / error。

    「无差异，拒绝空提交」是 sync-public 的正常守门（退出码 1），表示公开仓
    已与脱敏清单一致，不是同步失败；管道须继续用现有 HEAD 验证 CI。
    """
    try:
        data = json.loads(out)
    except (ValueError, TypeError):
        return "error", {"rc": rc, "error": "输出非单 JSON", "out": out[-400:]}
    if rc == 0 and data.get("ok"):
        return "synced", data
    if rc == 1 and "无差异" in str(data.get("error", "")):
        return "noop", data
    return "error", {"rc": rc, "data": data, "out": out[-400:]}


def check_github(token: str, sha: str) -> tuple[bool, dict]:
    checks, total = github_checks(token, sha)
    detail = [{"name": c.get("name"), "status": c.get("status"),
               "conclusion": c.get("conclusion")} for c in checks]
    if total == 0 or not checks:
        return False, {"total": 0, "detail": detail, "reason": "check-runs 未生成"}
    bad = [c for c in checks if c.get("status") != "completed"
           or c.get("conclusion") != "success"]
    return not bad, {"total": total, "detail": detail,
                     "failed": [c.get("name") for c in bad]}


def wait_for(label: str, probe, timeout: int, poll: int) -> tuple[bool, dict, float]:
    start = time.monotonic()
    last = {}
    while True:
        ok, last = probe()
        if ok:
            return True, last, round(time.monotonic() - start, 1)
        if time.monotonic() - start >= timeout:
            diag("%s 等待超时（%ss）: %s" % (label, timeout, json.dumps(last, ensure_ascii=False)))
            return False, last, round(time.monotonic() - start, 1)
        time.sleep(poll)


def preflight(root: Path, expect_head: str | None, apply: bool) -> tuple[bool, dict]:
    info: dict = {"at": now()}
    rc, out, err = git(root, "status", "--porcelain")
    if rc != 0:
        return False, {"error": "git status 失败", "stderr": err}
    info["clean"] = (out == "")
    if out:
        info["dirty_files"] = out.splitlines()[:20]
    rc, head, _ = git(root, "rev-parse", "HEAD")
    info["head"] = head if rc == 0 else None
    rc, branch, _ = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    info["branch"] = branch if rc == 0 else None
    rc, ahead, _ = git(root, "rev-list", "--count", "origin/main..HEAD")
    info["ahead"] = int(ahead) if rc == 0 and ahead.isdigit() else None
    rc, behind, _ = git(root, "rev-list", "--count", "HEAD..origin/main")
    info["behind"] = int(behind) if rc == 0 and behind.isdigit() else None
    if expect_head:
        if not SHA_RE.match(expect_head):
            return False, {**info, "error": "expect-head 非法（须 7-40 位 hex）"}
        info["expect_head"] = expect_head
        info["head_matches"] = bool(head and (
            head.startswith(expect_head) or expect_head.startswith(head)))
    elif apply:
        return False, {**info, "error": "publish 模式必须显式给 --expect-head（防推会话外提交）"}
    else:
        info["head_matches"] = None
    reasons = []
    if not info["clean"]:
        reasons.append("工作区不干净")
    if info["branch"] != "main":
        reasons.append("当前分支不是 main")
    if (info["behind"] or 0) > 0:
        reasons.append("本地落后 origin（远端有会话外提交）")
    if info["head_matches"] is False:
        reasons.append("HEAD 与 expect-head 不符")
    info["ok"] = not reasons
    info["reasons"] = reasons
    return info["ok"], info


def run_gates(root: Path, skip_tests: bool, skip_coverage: bool = False) -> tuple[bool, dict]:
    results = []
    skipped_coverage = False
    for name, argv in GATES:
        if name == "coverage-gate" and skip_coverage:
            skipped_coverage = True
            diag("按 --skip-coverage 跳过本地 coverage-gate（CI 侧仍严格运行，须在报告标注）")
            continue
        # coverage-gate check 不带 --measured 时现场测量：本机实测约 1664s
        # （CI runner 约 480s），300s 通用超时必然误判。按门禁分别给超时。
        gate_timeout = 2400 if name == "coverage-gate" else 300
        rc, out, err = run_cmd([sys.executable, *argv], root, timeout=gate_timeout)
        passed = (rc == 0)
        results.append({"gate": name, "rc": rc, "passed": passed,
                        "tail": (err or out)[-300:] if not passed else ""})
        if not passed:
            diag("%s FAIL (rc=%s): %s" % (name, rc, (err or out)[-300:]))
            return False, {"all_passed": False, "results": results, "stopped_at": name}
    tests_skipped = False
    if skip_tests:
        tests_skipped = True
        diag("按 --skip-tests 跳过全量 unittest（须在报告标注）")
    else:
        # 本机满负载实测 1449s（942 测），900s 会误杀；与 coverage 同档 2400s
        rc, out, err = run_cmd([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                               root, timeout=2400)
        passed = (rc == 0)
        results.append({"gate": "unittest", "rc": rc, "passed": passed,
                        "tail": (err or out)[-500:] if not passed else (out[-200:] if out else "")})
        if not passed:
            diag("unittest FAIL (rc=%s): %s" % (rc, (err or out)[-500:]))
            return False, {"all_passed": False, "results": results, "stopped_at": "unittest"}
    return True, {"all_passed": True, "results": results,
                  "tests_skipped": tests_skipped,
                  "coverage_skipped": skipped_coverage}


def cmd_status(args, root: Path, gitea_token: str, github_token: str,
               gitea_api: str, gitea_repo: str) -> int:
    rc, local_sha, _ = git(root, "rev-parse", "HEAD")
    rc2, origin_sha, _ = git(root, "rev-parse", "origin/main")
    gh = github_head(github_token)
    grun = gitea_run(gitea_api, gitea_repo, gitea_token, local_sha) if rc == 0 else None
    gh_ok, gh_detail = check_github(github_token, gh) if gh else (False, {"reason": "公开仓无 HEAD"})
    payload = {"mode": "status", "at": now(),
               "local_head": local_sha if rc == 0 else None,
               "origin_head": origin_sha if rc2 == 0 else None,
               "github_head": gh,
               "gitea_run": {"id": grun.get("id"), "status": grun.get("status"),
                             "conclusion": grun.get("conclusion"),
                             "head_sha": grun.get("head_sha")} if grun else None,
               "github_ci": gh_detail, "github_all_success": gh_ok}
    _emit(payload)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="统一发布管道（本地门禁→Gitea→GitHub 脱敏同步）")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--expect-head", default=None)
    parser.add_argument("--message", default=None)
    parser.add_argument("--gitea-api", default=None)
    parser.add_argument("--gitea-repo", default=GITEA_REPO_DEFAULT)
    parser.add_argument("--gitea-token-file",
                        default=str(Path.home() / ".agent-memory" / "secrets" / "gitea_token"))
    parser.add_argument("--token-file",
                        default=str(Path.home() / ".agent-memory" / "secrets" / "github_token"))
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--poll", type=int, default=10)
    parser.add_argument("--skip-tests", action="store_true")
    parser.add_argument("--skip-coverage", action="store_true",
                        help="跳过本地 coverage-gate（仅口径差异已证伪时用；CI 侧仍严格运行）")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    report: dict = {"mode": "status" if args.status else ("dry-run" if args.dry_run else "publish"),
                    "at": now(), "root": str(root), "stages": []}
    try:
        if not (root / "AGENTS.md").is_file():
            raise RuntimeError("非法仓库根（缺 AGENTS.md）: %s" % root)
        if not args.status and not args.dry_run:
            agent_cfg = json.loads((root / "agent.json").read_text(encoding="utf-8"))
            if agent_cfg.get("args", {}).get("auto_push_on_green_ci") is not True:
                diag("agent.json args.auto_push_on_green_ci 非 true，拒绝自动发布")
                _emit({**report, "ok": False, "failed_at": "config_gate",
                       "error": "auto_push_on_green_ci disabled"})
                return 1
        if args.timeout < 30 or args.poll < 1:
            raise RuntimeError("--timeout 须 >=30 且 --poll >=1")
        gitea_api = resolve_gitea_api(args.gitea_api)
        gitea_token = read_secret(Path(args.gitea_token_file).expanduser())
        github_token = read_secret(Path(args.token_file).expanduser())
        report["gitea_api"] = gitea_api  # 内网地址仅出现在本地 stdout，不同步公开仓

        if args.status:
            return cmd_status(args, root, gitea_token, github_token, gitea_api, args.gitea_repo)

        ok, pre = preflight(root, args.expect_head, apply=not args.dry_run)
        report["stages"].append({"stage": "preflight", "ok": ok, "detail": pre})
        if not ok:
            _emit({**report, "ok": False, "failed_at": "preflight"})
            return 1

        ok, gates = run_gates(root, args.skip_tests, args.skip_coverage)
        report["stages"].append({"stage": "gates", "ok": ok, "detail": gates})
        if not ok:
            _emit({**report, "ok": False, "failed_at": "gates"})
            return 1

        local_sha = pre["head"]
        if args.dry_run:
            report["plan"] = ["git push origin main",
                              "wait gitea conclusion=success (head_sha=%s)" % local_sha,
                              "sync-public --apply (脱敏)",
                              "wait github check-runs all success"]
            _emit({**report, "ok": True, "pushed": False})
            return 0

        # 1) push Gitea 真源
        if (pre["ahead"] or 0) > 0:
            rc, out, err = git(root, "push", "origin", "main")
            push_ok = (rc == 0)
            report["stages"].append({"stage": "push_origin", "ok": push_ok,
                                     "detail": {"rc": rc, "out": out[-300:], "err": err[-300:]}})
            if not push_ok:
                _emit({**report, "ok": False, "failed_at": "push_origin"})
                return 1
        else:
            report["stages"].append({"stage": "push_origin", "ok": True,
                                     "detail": {"skipped": "already up-to-date"}})

        # 2) 等 Gitea CI 终态（SHA 绑定，不认旧提交的成功）
        def gitea_probe():
            return probe_gitea_ci(gitea_api, args.gitea_repo, gitea_token, local_sha)

        ok, detail, elapsed = wait_for("gitea CI", gitea_probe, args.timeout, args.poll)
        report["stages"].append({"stage": "gitea_ci", "ok": ok,
                                 "detail": {**detail, "wait_s": elapsed}})
        if not ok:
            _emit({**report, "ok": False, "failed_at": "gitea_ci"})
            return 1

        # 3) GitHub 脱敏同步（公开仓无差异 = noop，不算失败）
        msg = args.message or ("chore: 同步真源 %s（publish-pipeline）" % local_sha[:8])
        rc, out, err = run_cmd([sys.executable, str(root / "scripts" / "sync-public.py"),
                                "--root", str(root), "--apply", "--message", msg],
                               root, timeout=600)
        state, sync = sync_outcome(rc, out)
        report["stages"].append({"stage": "sync_public", "ok": state in ("synced", "noop"),
                                 "detail": {"state": state, "rc": rc,
                                            "count": sync.get("count"),
                                            "new_head": sync.get("new_head"),
                                            "updated": [x.get("path") for x in sync.get("updated", [])],
                                            "stderr": err[-200:]}})
        if state == "error":
            _emit({**report, "ok": False, "failed_at": "sync_public"})
            return 1
        public_sha = sync.get("new_head") or github_head(github_token)
        if not public_sha:
            _emit({**report, "ok": False, "failed_at": "sync_public",
                   "error": "无法确定公开仓 HEAD"})
            return 1

        # 4) 等 GitHub Actions 终态
        def github_probe():
            return check_github(github_token, public_sha)

        ok, detail, elapsed = wait_for("github CI", github_probe, args.timeout, args.poll)
        report["stages"].append({"stage": "github_ci", "ok": ok,
                                 "detail": {**detail, "head_sha": public_sha, "wait_s": elapsed}})
        if not ok:
            _emit({**report, "ok": False, "failed_at": "github_ci"})
            return 1

        _emit({**report, "ok": True, "pushed": True,
               "local_head": local_sha, "public_head": public_sha})
        return 0
    except RuntimeError as exc:
        _emit({**report, "ok": False, "error": str(exc), "failed_at": "environment"})
        return 2
    except (urllib.error.URLError, OSError, ValueError) as exc:
        _emit({**report, "ok": False, "error": "%s: %s" % (type(exc).__name__, exc),
               "failed_at": "environment"})
        return 2


if __name__ == "__main__":
    sys.exit(main())
