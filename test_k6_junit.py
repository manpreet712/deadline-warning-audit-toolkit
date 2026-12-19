# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent


class DeadlineReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.folder = self.work / "private-capture"
        shutil.copytree(ROOT / "examples/k6/single", self.folder)
        self.points = self.folder / "raw.ndjson"
        self.out = self.work / "report.xml"

    def run_check(self, *args):
        return subprocess.run([sys.executable, "-B", str(ROOT / "k6_junit.py"), str(self.folder),
                               "--junit", str(self.out), *args], cwd=self.work,
                              capture_output=True, text=True, timeout=10)

    def check_result(self, limit, code, tag):
        res = self.run_check("--max-misses", str(limit))
        self.assertEqual(res.returncode, code, res.stderr)
        report = self.out.read_text(encoding="utf-8")
        for token in ("private-capture", str(self.work), "single-01", "pulse"):
            self.assertNotIn(token, report + res.stdout + res.stderr)
        root = ET.fromstring(report)
        suite = root.find("testsuite")
        for node in root, suite:
            self.assertEqual(node.get("tests"), "1")
            self.assertEqual(node.get("failures"), str(int(code == 1)))
            self.assertEqual(node.get("errors"), str(int(code == 2)))
        case, = suite.findall("testcase")
        self.assertEqual([elem.tag for elem in case], [tag])
        self.assertEqual(case.findtext(tag), res.stdout.strip())
        return res.stdout

    def test_http_success_can_exceed_the_scheduled_budget(self):
        result = self.check_result(0, 1, "failure")
        self.assertIn("1 of 4", result)
        self.assertIn("HTTP duration misses: 0", result)

    def test_budget_is_inclusive(self):
        self.assertIn("Allowed misses: 1", self.check_result(1, 0, "system-out"))

    def test_missing_whole_slot_is_an_error_even_with_permissive_budget(self):
        keep = [line for line in self.points.read_text().splitlines()
                if json.loads(line)["data"]["tags"]["dwa_slot"] != "b"]
        self.points.write_text("\n".join(keep) + "\n")
        self.assertIn("No score", self.check_result(4, 2, "error"))

    def test_no_fallback_for_missing_input(self):
        self.points.unlink()
        self.assertIn("No score", self.check_result(1, 2, "error"))

    def test_explicit_valid_budget_is_required(self):
        for flags in [(), ("--max-misses", "-1"), ("--max-misses", "0.9"), ("--max-misses", str(self.work))]:
            result = self.run_check(*flags)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(str(self.work), result.stderr)
            self.assertFalse(self.out.exists())

    def test_stale_output_is_never_overwritten(self):
        self.out.write_text("earlier")
        res = self.run_check("--max-misses", "1")
        self.assertEqual(res.returncode, 2)
        self.assertEqual(self.out.read_text(), "earlier")
        self.assertNotIn(str(self.work), res.stderr)


if __name__ == "__main__":
    unittest.main()
