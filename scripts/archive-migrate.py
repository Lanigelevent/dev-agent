#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一次性迁移脚本：把主仓 git 跟踪的 reports/ retro/ 复制到归档仓并生成哈希清单。

用途（A-06 第 1~2 步）：
    python .agent-memory/memory/_migrate_to_archive.py \
        --src "C:/Users/<user>/Desktop/agent/dev-agent" \
        --dst "C:/Users/<user>/Desktop/agent/dev-agent-archive"

只复制 git ls-files 列出的文件（不含 reports/_work 这类未跟踪临时产物）。
输出 .archive-manifest.json：{rel: {sha256, size}}，供完整性复核。
退出码：0 成功；1 有文件缺失；2 参数错误。
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


def _emit(obj):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dst", required=True)
    args = ap.parse_args()

    src, dst = Path(args.src), Path(args.dst)
    if not (src / ".git").exists():
        _emit({"ok": False, "error": "源仓不是 git 仓: %s" % src})
        return 2

    rels = subprocess.run(
        ["git", "ls-files", "reports", "retro"],
        cwd=src, capture_output=True, text=True, encoding="utf-8",
        errors="replace").stdout.splitlines()
    rels = [r for r in rels if r.strip()]

    dst.mkdir(parents=True, exist_ok=True)
    manifest, missing = {}, []
    for rel in rels:
        s = src / rel
        if not s.is_file():
            missing.append(rel)
            continue
        d = dst / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(s, d)
        manifest[rel] = {"sha256": sha256(d), "size": d.stat().st_size}

    (dst / ".archive-manifest.json").write_text(
        json.dumps({"source": str(src), "files": manifest},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")

    total = sum(v["size"] for v in manifest.values())
    _emit({"ok": not missing, "files": len(manifest), "bytes": total,
          "missing": missing[:20], "missing_count": len(missing),
          "manifest": str(dst / ".archive-manifest.json")})
    return 0 if not missing else 1


if __name__ == "__main__":
    sys.exit(main())
