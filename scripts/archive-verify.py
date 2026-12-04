#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""归档仓全量规范化复核：逐文件比对「git 历史 blob」与「归档副本」，忽略 CRLF。

用法：
    python .agent-memory/memory/_verify_archive_vs_history.py \
        --root . --archive ../dev-agent-archive --rev 50ae3d5

对每个 manifest 文件：
  a = sha256(git cat-file blob rev:path)        # 历史存储形态（LF）
  b = sha256(归档文件去 CR)                      # 工作区形态规范化
a == b 即内容一致；输出不一致清单。
退出码：0 全一致；1 有差异；2 参数错误。
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def _emit(obj):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def norm_sha(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--archive", required=True)
    ap.add_argument("--rev", required=True)
    args = ap.parse_args()
    root, arch = Path(args.root).resolve(), Path(args.archive).resolve()
    manifest = json.loads(
        (arch / ".archive-manifest.json").read_text(encoding="utf-8"))["files"]

    bad, checked = [], 0
    for rel in manifest:
        p = subprocess.run(["git", "show", "%s:%s" % (args.rev, rel)],
                           cwd=root, capture_output=True)
        if p.returncode != 0:
            bad.append({"path": rel, "error": "git show 失败"})
            continue
        a = norm_sha(p.stdout)
        f = arch / rel
        if not f.is_file():
            bad.append({"path": rel, "error": "归档缺失"})
            continue
        b = norm_sha(f.read_bytes())
        checked += 1
        if a != b:
            bad.append({"path": rel, "git": a, "archive": b})
    _emit({"ok": not bad, "checked": checked, "mismatch": len(bad),
          "details": bad[:10]})
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
