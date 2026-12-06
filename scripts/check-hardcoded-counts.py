#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手写数字检测：文档计数与 docs/COUNTS.json 快照对账（A-05）。

用途
----
防止有人再把测试数/脚本数/工具数写回文档后不同步。扫描 README、
docs/PROGRESS.md、docs/DEVELOPMENT.md、AGENTS.md 中的
「N 项 / N 个脚本 / N 个工具 / N 条」形态，与 COUNTS.json 比对；
不一致即退出码 1。历史行（→/当时/原为/曾/上一轮/历史/沿革）跳过。

用法示例:
    python scripts/check-hardcoded-counts.py --root .
    python scripts/check-hardcoded-counts.py --root . --counts docs/COUNTS.json

退出码: 0 = 对账通过；1 = 存在手写数字漂移；2 = 参数或输入错误。
stdout 输出单个 JSON 文档。
"""
import argparse
import json
import re
import sys
from pathlib import Path

DOC_FILES = ("README.md", "AGENTS.md", "docs/DEVELOPMENT.md",
             "docs/PROGRESS.md")
HIST_MARK = re.compile(r"→|当时|原为|曾|上一轮|历史|沿革")
# (id, pattern, counts_key)
PATTERNS = (
    ("H1", re.compile(r"(?<![\d.])(\d+)\s*个技能"), "skills"),
    ("H2", re.compile(r"(?<![\d.])(\d+)\s*个脚本"), "scripts"),
    ("H3", re.compile(r"(?<![\d.])(\d+)\s*(?:个工具|工具\b)"), "mcp_tools"),
    ("H4", re.compile(r"(?<![\d.])(\d+)\s*项"), "tests"),
    ("H5", re.compile(r"台账\W*(\d+)\W*条"), "pitfalls_total"),
)


def _emit(obj):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _is_historical(line, pos):
    ctx = line[max(0, pos - 12):pos]
    return bool(HIST_MARK.search(ctx))


def scan(root: Path, counts: dict):
    drifts = []
    for name in DOC_FILES:
        path = root / name
        if not path.is_file():
            continue
        for i, line in enumerate(
                path.read_text(encoding="utf-8", errors="replace").splitlines(),
                1):
            for hid, pat, key in PATTERNS:
                expect = counts.get(key)
                if expect is None:
                    continue
                for m in pat.finditer(line):
                    if _is_historical(line, m.start()):
                        continue
                    val = m.group(1)
                    if int(val) != int(expect):
                        drifts.append({
                            "id": hid, "doc": name, "line_no": i,
                            "doc_value": val, "truth": str(expect),
                            "text": line.strip()[:80],
                        })
    return drifts


def main():
    parser = argparse.ArgumentParser(
        description="文档手写计数 vs COUNTS.json 对账")
    parser.add_argument("--root", default=".")
    parser.add_argument("--counts", default="docs/COUNTS.json")
    args = parser.parse_args()
    root = Path(args.root)
    if not root.is_dir():
        _emit({"ok": False, "error": "项目根不存在: %s" % root})
        return 2
    counts_path = root / args.counts
    if not counts_path.is_file():
        _emit({"ok": False,
               "error": "计数快照缺失: %s（先跑 scripts/collect-counts.py）"
                        % args.counts})
        return 2
    try:
        counts = json.loads(counts_path.read_text(encoding="utf-8"))
    except ValueError as exc:
        _emit({"ok": False, "error": "COUNTS.json 不可读: %s" % exc})
        return 2
    drifts = scan(root, counts)
    result = {
        "ok": not drifts,
        "check": "hardcoded-counts",
        "counts": {k: counts.get(k) for k in
                   ("version", "tests", "scripts", "mcp_tools", "skills")},
        "drifts": drifts,
        "drift_count": len(drifts),
    }
    _emit(result)
    return 0 if not drifts else 1


if __name__ == "__main__":
    sys.exit(main())
