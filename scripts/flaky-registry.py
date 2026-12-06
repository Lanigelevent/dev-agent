#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""flaky 隔离台账校验（M1-4）：条目缺字段或过期即失败。

用途：
    `retro/flaky-registry.json` 记录已知 flaky 测试的隔离信息；本脚本做
    机械校验——每条必须含 test/owner/reason/expires_at，过期（早于今天）
    即判红，防止隔离演变成永久跳过。当前基线 0 条（见台账 note）。

用法：
    python scripts/flaky-registry.py check --root .
    python scripts/flaky-registry.py check --root . --registry retro/flaky-registry.json
    python scripts/flaky-registry.py check --root . --today 2026-12-31

退出码：
    0 = 台账有效（可含 0 条）；1 = 有问题的条目；2 = 输入错误。
"""
import argparse
import datetime
import json
import sys
from pathlib import Path

REQUIRED = ("test", "owner", "reason", "expires_at")


def _emit(obj):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def check(entries, today):
    problems = []
    for idx, entry in enumerate(entries):
        for key in REQUIRED:
            if not entry.get(key):
                problems.append({"index": idx, "id": entry.get("test"),
                                 "problem": "missing %s" % key})
        raw = entry.get("expires_at")
        if raw:
            try:
                expires = datetime.date.fromisoformat(str(raw))
            except ValueError:
                problems.append({"index": idx, "id": entry.get("test"),
                                 "problem": "bad expires_at"})
            else:
                if expires < today:
                    problems.append({"index": idx, "id": entry.get("test"),
                                     "problem": "expired %s" % raw})
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description="flaky 隔离台账校验")
    parser.add_argument("command", choices=["check"])
    parser.add_argument("--root", default=".")
    parser.add_argument("--registry", default="retro/flaky-registry.json")
    parser.add_argument("--today", default="")
    ns = parser.parse_args(argv)
    root = Path(ns.root).resolve()
    path = Path(ns.registry)
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        _emit({"ok": False, "error": "台账不存在: %s" % path})
        return 2
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        _emit({"ok": False, "error": "台账 JSON 非法: %s" % exc})
        return 2
    entries = data.get("entries") or []
    if not isinstance(entries, list):
        _emit({"ok": False, "error": "entries 必须是数组"})
        return 2
    today = (datetime.date.fromisoformat(ns.today) if ns.today
             else datetime.date.today())
    problems = check(entries, today)
    _emit({"ok": not problems, "entries": len(entries),
           "problems": problems, "today": today.isoformat()})
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())