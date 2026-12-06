# -*- coding: utf-8 -*-
"""tests/test_check_hardcoded_counts.py — A-05 手写数字检测反向测试。

证明 check-hardcoded-counts.py 不是摆设：漂移必报、正常通过、
历史行跳过。临时目录构造，不碰真仓。
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check-hardcoded-counts.py"


def run_case(readme_text, counts=None, progress_text=None):
    counts = counts or {
        "version": "2.200.0", "tests": 897, "scripts": 93,
        "mcp_tools": 16, "skills": 13, "pitfalls_total": 277,
    }
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        (root / "docs" / "COUNTS.json").write_text(
            json.dumps(counts), encoding="utf-8")
        (root / "README.md").write_text(readme_text, encoding="utf-8")
        (root / "AGENTS.md").write_text("AGENTS\n", encoding="utf-8")
        (root / "docs" / "DEVELOPMENT.md").write_text("DEV\n",
                                                      encoding="utf-8")
        (root / "docs" / "PROGRESS.md").write_text(
            progress_text or "P\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(root)],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace")
        data = None
        try:
            data = json.loads(proc.stdout)
        except ValueError:
            data = None
        return proc.returncode, data


class TestHardcodedCounts(unittest.TestCase):
    def test_matching_counts_pass(self):
        rc, data = run_case("契约测试 **897 项**；13 个技能 × 93 个脚本；16 个工具\n")
        self.assertEqual(rc, 0, data)
        self.assertTrue(data["ok"])
        self.assertEqual(data["drift_count"], 0)

    def test_test_count_drift_detected(self):
        """A-05 验收：把 897 改成 894，检查失败。"""
        rc, data = run_case("契约测试 **894 项**\n")
        self.assertEqual(rc, 1, data)
        self.assertFalse(data["ok"])
        self.assertTrue(any(d["doc_value"] == "894"
                            for d in data["drifts"]), data)

    def test_script_count_drift_detected(self):
        rc, data = run_case("13 个技能 × 90 个脚本\n")
        self.assertEqual(rc, 1, data)
        self.assertTrue(any(d["id"] == "H2" for d in data["drifts"]), data)

    def test_historical_line_skipped(self):
        rc, data = run_case("历史沿革：当时 800 项，曾 850 个脚本\n")
        self.assertEqual(rc, 0, data)
        self.assertEqual(data["drift_count"], 0)

    def test_decimal_version_not_count(self):
        """版本号/小数不是计数（H4 假阳性）：Python 3.12 项目不得报漂移。"""
        rc, data = run_case("| 引擎层与全量测试 | Python 3.12 项目 `.venv` |\n")
        self.assertEqual(rc, 0, data)
        self.assertEqual(data["drift_count"], 0)

    def test_missing_counts_is_input_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("x\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace")
            self.assertEqual(proc.returncode, 2)


class TestCollectCounts(unittest.TestCase):
    """A-04：collect-counts 连续两次除时间戳外一致。"""

    def test_twice_stable_except_timestamp(self):
        collect = ROOT / "scripts" / "collect-counts.py"
        outs = []
        for i in range(2):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / ".zcode-plugin").mkdir()
                (root / ".zcode-plugin" / "plugin.json").write_text(
                    '{"version": "2.200.0"}', encoding="utf-8")
                (root / "skills").mkdir()
                (root / "mcp").mkdir()
                (root / "mcp" / "review_mcp.py").write_text(
                    'TOOLS = [{"name": "code_review_run"}]\n',
                    encoding="utf-8")
                (root / "tests").mkdir()
                proc = subprocess.run(
                    [sys.executable, str(collect), "--root", str(root)],
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace")
                self.assertEqual(proc.returncode, 0, proc.stdout)
                data = json.loads(proc.stdout)
                data.pop("generated_at", None)
                data.pop("ok", None)
                data.pop("out", None)
                outs.append(data)
        self.assertEqual(outs[0], outs[1])
        self.assertEqual(outs[0]["version"], "2.200.0")
        self.assertEqual(outs[0]["mcp_tools"], 1)


if __name__ == "__main__":
    unittest.main()
