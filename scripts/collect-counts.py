#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""计数快照生成：把版本/测试/脚本/工具真值写入 docs/COUNTS.json（A-04）。

用途
----
文档里的测试数、脚本数、工具数不再手写——本脚本实算真值并落盘
docs/COUNTS.json，供文档引用与 check-hardcoded-counts.py 对账。
与 doc-freshness.py truth_values 同口径（技能/脚本/unittest discover/
MCP code_review_* 工具数）。

用法示例:
    python scripts/collect-counts.py --root .
    python scripts/collect-counts.py --root . --out docs/COUNTS.json

产物字段（固定）:
    version / tests / scripts / mcp_tools / generated_at
    （另附 skills 与 source 便于人读，不参与对账键）

退出码: 0 = 成功写出；1 = 采集失败；2 = 参数或环境错误。
stdout 输出单个 JSON 文档（即 COUNTS 内容）。
"""
import argparse
import json
import re
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path


def _emit(obj):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def collect(root: Path) -> dict:
    plugin = root / ".zcode-plugin" / "plugin.json"
    version = json.loads(plugin.read_text(encoding="utf-8"))["version"]
    skills_dir = root / "skills"
    skills = len([d for d in skills_dir.iterdir() if d.is_dir()]) \
        if skills_dir.is_dir() else 0
    scripts = len(list(root.glob("skills/*/scripts/*.py")))
    mcp = root / "mcp" / "review_mcp.py"
    mcp_tools = len(re.findall(
        r'"name":\s*"code_review_\w+"',
        mcp.read_text(encoding="utf-8", errors="replace"))) \
        if mcp.is_file() else 0
    loader = unittest.defaultTestLoader
    suite = loader.discover(str(root / "tests"), pattern="test_*.py",
                            top_level_dir=str(root / "tests"))
    tests = suite.countTestCases()
    return {
        "version": version,
        "tests": tests,
        "scripts": scripts,
        "mcp_tools": mcp_tools,
        "skills": skills,
        "generated_at": datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"),
        "source": {
            "version": ".zcode-plugin/plugin.json",
            "tests": "unittest discover -s tests",
            "scripts": "skills/*/scripts/*.py",
            "mcp_tools": "mcp/review_mcp.py code_review_*",
        },
    }


def main():
    parser = argparse.ArgumentParser(description="生成 docs/COUNTS.json 计数快照")
    parser.add_argument("--root", default=".")
    parser.add_argument("--out", default="docs/COUNTS.json")
    args = parser.parse_args()
    root = Path(args.root)
    if not root.is_dir():
        _emit({"ok": False, "error": "项目根不存在: %s" % root})
        return 2
    try:
        counts = collect(root)
    except (OSError, ValueError, KeyError) as exc:
        _emit({"ok": False, "error": "计数采集失败: %s" % exc})
        return 1
    out = root / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(counts, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
    _emit(dict(counts, ok=True, out=str(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
