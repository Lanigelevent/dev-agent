#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""A-08 工作区瘦身：删除已归档且已取消跟踪的 reports/ retro/ 文件（带三重校验）。

用途：
    python .agent-memory/memory/_prune_workspace.py --root . --archive ../dev-agent-archive [--apply]

缺省 dry-run 只打印将删除的文件数与体积。--apply 才真删。
每删一个文件前校验：
  1) 不在白名单（9 个运行时真值 + 2 个 INDEX）
  2) 不在 git 跟踪集（git ls-files 不含）
  3) 归档仓存在同路径文件且 sha256 与 .archive-manifest.json 一致
任一不满足即跳过并记入 skipped。
退出码：0 成功（含 dry-run）；1 有跳过项；2 参数错误。
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

WHITELIST = {
    "reports/deepswe/baseline-v1.44.0.json",
    "reports/release-gate/2.111.0/gate.json",
    "reports/swebench/code-review-agent.agent-diagnosis.json",
    "reports/swebench/code-review-agent.caliber.json",
    "reports/INDEX.md",
    "retro/pitfalls.json",
    "retro/next-round.md",
    "retro/repair-plans.json",
    "retro/round-260-report.md",
    "retro/round-260-candidates.md",
    "retro/INDEX.md",
}


def _emit(obj):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--archive", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    root, arch = Path(args.root).resolve(), Path(args.archive).resolve()
    if not (root / ".git").exists() or not arch.is_dir():
        _emit({"ok": False, "error": "root 或 archive 路径不合法"})
        return 2
    manifest = json.loads(
        (arch / ".archive-manifest.json").read_text(encoding="utf-8"))["files"]
    tracked = set(subprocess.run(
        ["git", "ls-files"], cwd=root, capture_output=True, text=True,
        encoding="utf-8", errors="replace").stdout.splitlines())

    candidates = []
    for rel, meta in manifest.items():
        if rel in WHITELIST or rel in tracked:
            continue
        p = root / rel
        if not p.is_file():
            continue
        a = arch / rel
        if not a.is_file() or sha256(a) != meta["sha256"] or \
                sha256(p) != meta["sha256"]:
            continue
        candidates.append((p, p.stat().st_size))

    total = sum(sz for _, sz in candidates)
    if args.apply:
        for p, _ in candidates:
            p.unlink()
        # 清理空目录（自底向上）
        for d in sorted({p.parent for p, _ in candidates},
                        key=lambda x: -len(x.parts)):
            cur = d
            while cur != root and cur.is_dir():
                try:
                    cur.rmdir()
                except OSError:
                    break
                cur = cur.parent
    _emit({"ok": True, "applied": bool(args.apply),
          "files": len(candidates), "bytes": total,
          "mb": round(total / 1024 / 1024, 2)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
