# -*- coding: utf-8 -*-
"""tests/test_doc_freshness_versions.py — A-03 版本门禁反向测试。

证明 doc-freshness F3 多模式（A-02）不是摆设：正文/表格/反引号/徽章四种
漂移写法必须报错；历史行与兼容语境不报。临时目录构造，不碰真仓。
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "skills" / "self-iteration" / "scripts" /
          "doc-freshness.py")


def run_case(readme_text, plugin_version="2.200.0", extra=None):
    """在临时根跑 doc-freshness，返回 (returncode, parsed_json_or_None)。"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".zcode-plugin").mkdir()
        (root / ".zcode-plugin" / "plugin.json").write_text(
            '{"version": "%s"}' % plugin_version, encoding="utf-8")
        (root / "README.md").write_text(readme_text, encoding="utf-8")
        (root / "AGENTS.md").write_text("AGENTS\n", encoding="utf-8")
        dev = root / "docs"
        dev.mkdir()
        (dev / "DEVELOPMENT.md").write_text(
            "1. 版本唯一事实源是 plugin.json（当前 %s）；\n" % plugin_version,
            encoding="utf-8")
        # truth_values 最小面：skills/ 与 mcp/review_mcp.py 与 tests/
        (root / "skills").mkdir()
        (root / "mcp").mkdir()
        (root / "mcp" / "review_mcp.py").write_text(
            'SERVER_INFO = {"version": "%s"}\n'
            'TOOLS = [{"name": "code_review_run"}]\n' % plugin_version,
            encoding="utf-8")
        (root / "tests").mkdir()
        for rel, text in (extra or {}).items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace")
        data = None
        try:
            m = re.search(r"\{.*\}", proc.stdout, re.S)
            if m:
                data = json.loads(m.group(0))
        except ValueError:
            data = None
        return proc.returncode, data


def f3_drifts(data):
    if not data:
        return []
    return [d for d in data.get("drifts", []) if d.get("id") == "F3"]


class TestDocFreshnessVersions(unittest.TestCase):
    """A-02/A-03：四种漂移写法失败，历史/兼容行通过。"""

    def test_body_drift_detected(self):
        rc, data = run_case("当前版本 2.105.0 见 plugin.json\n",
                            plugin_version="2.200.0")
        self.assertNotEqual(rc, 0)
        self.assertTrue(f3_drifts(data), data)

    def test_badge_drift_detected(self):
        rc, data = run_case(
            "![Version](https://img.shields.io/badge/version-2.105.0-green.svg)\n",
            plugin_version="2.200.0")
        self.assertNotEqual(rc, 0)
        self.assertTrue(f3_drifts(data), data)

    def test_table_drift_detected(self):
        rc, data = run_case(
            "| 版本号（唯一源） | `2.105.0` | plugin.json |\n",
            plugin_version="2.200.0")
        self.assertNotEqual(rc, 0)
        self.assertTrue(f3_drifts(data), data)

    def test_backtick_drift_detected(self):
        rc, data = run_case("见 `2.105.0` 发布说明\n",
                            plugin_version="2.200.0")
        self.assertNotEqual(rc, 0)
        self.assertTrue(f3_drifts(data), data)

    def test_historical_line_skipped(self):
        rc, data = run_case("历史沿革：当时版本 2.105.0，后升 2.200.0\n",
                            plugin_version="2.200.0")
        self.assertFalse(f3_drifts(data), data)
        self.assertEqual(rc, 0, data)

    def test_compat_context_skipped(self):
        rc, data = run_case("兼容 2.105.0 的旧插件形态说明\n",
                            plugin_version="2.200.0")
        self.assertFalse(f3_drifts(data), data)
        self.assertEqual(rc, 0, data)

    def test_correct_version_passes(self):
        rc, data = run_case(
            "当前版本 2.200.0\n",
            plugin_version="2.200.0")
        self.assertFalse(f3_drifts(data), data)
        self.assertEqual(rc, 0, data)


if __name__ == "__main__":
    unittest.main()
