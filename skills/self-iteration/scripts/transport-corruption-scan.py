#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""传输损坏扫描：检测 Write/Edit/Bash 工具分发后文件内容的乱串、丢行、单字损坏。

用途：
    阶段三 3.4 门禁。扫描 git 跟踪的 Python 与 Markdown 文件，检测传输层损坏信号：
    (1) syntax_error — compile 失败（仅 .py；语法级损坏：丢行/乱串入代码位）；
    (2) replacement_char — \\ufffd 替换字符（UTF-8 解码失败直接信号）；
    (3) control_char — 控制字符（源码不应出现的 \\x00-\\x08 等）；
    (4) zero_width — 零宽字符（\\u200b/\\u200c/\\u200d/\\ufeff）；
    (5) mojibake_char — Latin-1 增补区 2+ 连续字符（UTF-8 误读签名）。

用法：
    python transport-corruption-scan.py --root .
    python transport-corruption-scan.py --root . --max-hits 200

退出码：
    0 = 无损坏信号
    1 = 存在损坏信号
    2 = 输入或环境错误
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

MAX_BYTES = 1_000_000
SCAN_SUFFIXES = {".py", ".md"}

REPLACEMENT_CHAR_RE = re.compile(r"\ufffd")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")
MOJIBAKE_RE = re.compile(r"[\u00c0-\u00ff]{2,}")

CHAR_RULES = [
    ("replacement_char", REPLACEMENT_CHAR_RE),
    ("control_char", CONTROL_CHAR_RE),
    ("zero_width", ZERO_WIDTH_RE),
    ("mojibake_char", MOJIBAKE_RE),
]


def _emit(obj):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _tracked_files(root):
    proc = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(
            "git ls-files failed: %s"
            % proc.stderr.decode("utf-8", "replace")[:200])
    names = proc.stdout.decode("utf-8", "replace").split("\0")
    return [n for n in names if n.strip()]


def scan_file(path, root):
    """Scan one file, return findings list."""
    findings = []
    rel = path.relative_to(root).as_posix()
    try:
        raw = path.read_bytes()
    except OSError:
        return findings
    if len(raw) > MAX_BYTES:
        return findings
    if b"\x00" in raw[:4096]:
        return findings
    text = raw.decode("utf-8", "replace")
    for lineno, line in enumerate(text.splitlines(), 1):
        for rule_name, pattern in CHAR_RULES:
            if pattern.search(line):
                findings.append({
                    "path": rel, "line": lineno,
                    "rule": rule_name,
                    "snippet": line.strip()[:80],
                })
                break
    if path.suffix.lower() == ".py":
        try:
            compile(text, str(path), "exec")
        except SyntaxError as exc:
            findings.append({
                "path": rel, "line": exc.lineno or 0,
                "rule": "syntax_error",
                "snippet": str(exc.msg or exc)[:200],
            })
    return findings


def scan(root, max_hits):
    root = Path(root).resolve()
    started = time.monotonic()
    try:
        files = _tracked_files(root)
    except RuntimeError as exc:
        raise ValueError(str(exc))
    all_findings = []
    scanned = 0
    skipped = {"suffix": 0, "binary": 0, "large": 0, "missing": 0}
    for name in files:
        path = root / name
        if path.suffix.lower() not in SCAN_SUFFIXES:
            skipped["suffix"] += 1
            continue
        if not path.is_file():
            skipped["missing"] += 1
            continue
        try:
            if path.stat().st_size > MAX_BYTES:
                skipped["large"] += 1
                continue
        except OSError:
            skipped["missing"] += 1
            continue
        scanned += 1
        all_findings.extend(scan_file(path, root))
    seen = set()
    deduped = []
    for f in all_findings:
        key = (f["path"], f["rule"])
        if key not in seen:
            seen.add(key)
            deduped.append(f)
    truncated = len(deduped) > max_hits
    if truncated:
        deduped = deduped[:max_hits]
    return {
        "ok": not deduped,
        "state": "PASS" if not deduped else "CORRUPTED",
        "root": str(root),
        "scanned_files": scanned,
        "skipped": skipped,
        "rules": [r[0] for r in CHAR_RULES] + ["syntax_error"],
        "findings": deduped,
        "findings_truncated": truncated,
        "elapsed_sec": round(time.monotonic() - started, 3),
    }


def main():
    parser = argparse.ArgumentParser(
        description="传输损坏扫描")
    parser.add_argument("--root", default=".")
    parser.add_argument("--max-hits", type=int, default=100)
    argv = parser.parse_args()
    try:
        result = scan(argv.root, argv.max_hits)
    except ValueError as exc:
        _emit({"ok": False, "state": "ERROR", "error": str(exc)})
        return 2
    _emit(result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
