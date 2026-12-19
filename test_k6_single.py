# SPDX-License-Identifier: Apache-2.0
"""Exercise the timing-only path, including omissions that leave healthy survivors."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import audit_k6 as k

ROOT = Path(__file__).resolve().parent
EXAMPLES = ROOT / "examples/k6"


class SingleRunTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "capture"
        shutil.copytree(EXAMPLES / "single", self.folder)
        self.source = self.folder / "raw.ndjson"
        self.points = [json.loads(line) for line in self.source.read_text().splitlines()]

    def save(self, points):
        self.source.write_text("".join(json.dumps(p) + "\n" for p in points))

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "audit_k6.py"), "--single", str(self.folder), *args],
            cwd=self.folder, capture_output=True, text=True, timeout=10,
        )

    def point(self, metric):
        return next(p["data"] for p in self.points
                    if p["metric"] == metric and p["data"]["tags"]["dwa_slot"] == "b")

    def test_replay_without_actions_or_policy_claims(self):
        self.assertFalse((self.folder / "actions.csv").exists())
        self.save(reversed(self.points))
        result = self.cli("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"mode": "single", "source": "provided", "measurement": {
            "requests": 4, "deadline_ms": 250, "max_http_ms": 3.158,
            "http_at_or_above_deadline": 0, "scheduled_misses": 1,
            "max_scheduled_ms": 402, "scheduled_only_misses": 1,
        }})

    def test_summary_only_displays_aggregates(self):
        result = self.cli("--markdown")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| HTTP duration | 0 | 3.158 |", result.stdout)
        self.assertIn("| Scheduled arrival to receipt | 1 | 402 |", result.stdout)
        self.assertIn("Report only", result.stdout)
        self.assertIn("Provided capture", result.stdout)
        for value in ("single-01", "pulse", str(self.folder)):
            self.assertNotIn(value, result.stdout)

    def test_bundled_report_is_labeled_and_matches_preview(self):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "audit_k6.py"), "--single", "--markdown"],
            cwd=self.folder, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Bundled synthetic example", result.stdout)
        self.assertEqual(result.stdout, (EXAMPLES / "single/summary.md").read_text(encoding="utf-8"))

    def test_missing_entire_slot_prevents_score_in_every_format(self):
        survivors = [p for p in self.points if p["data"]["tags"]["dwa_slot"] != "b"]
        self.save(survivors)
        for flags in [(), ("--json",), ("--markdown",)]:
            with self.subTest(flags=flags):
                result = self.cli(*flags)
                self.assertEqual((result.returncode, result.stdout), (2, ""))
                self.assertIn("expected 4 points, found 3", result.stderr)

    def test_partial_and_duplicate_measurements(self):
        for metric in (k.HTTP, k.END):
            point = self.point(metric)
            for case in ("missing", "duplicate"):
                with self.subTest(metric=metric, case=case):
                    if case == "missing":
                        self.save(p for p in self.points if p["data"] is not point)
                    else:
                        self.save(self.points + [{"type": "Point", "metric": metric, "data": point}])
                    with self.assertRaises(ValueError):
                        k.single_report(self.folder)

    def test_deadline_is_inclusive_for_both_clocks(self):
        for http, receipt, expected in [
            (249.999, 399, (0, 0, 0)),
            (249.999, 400, (0, 1, 1)),
            (250, 400, (1, 1, 0)),
        ]:
            with self.subTest(http=http, receipt=receipt):
                self.point(k.END)["value"] = receipt
                self.point(k.HTTP)["value"] = http
                self.save(self.points)
                m = k.single_report(self.folder)["measurement"]
                self.assertEqual((m["http_at_or_above_deadline"], m["scheduled_misses"],
                                  m["scheduled_only_misses"]), expected)

    def test_foreign_or_inconsistent_points(self):
        tags = self.point(k.HTTP)["tags"]
        for key, value in [("dwa_run", "foreign"), ("dwa_policy", "control"),
                           ("dwa_due_ms", "149"), ("dwa_slot", "unplanned"),
                           ("dwa_workload", "other"), ("status", "500")]:
            with self.subTest(key=key):
                original = tags.copy()
                tags[key] = value
                self.save(self.points)
                with self.assertRaises(ValueError):
                    k.single_report(self.folder)
                tags.clear()
                tags.update(original)

    def test_failed_and_dropped_iterations(self):
        for metric in ("http_req_failed", "dropped_iterations"):
            with self.subTest(metric=metric):
                self.save(self.points + [{"metric": metric, "type": "Point", "data": {"value": 1}}])
                with self.assertRaisesRegex(ValueError, metric):
                    k.single_report(self.folder)

    def test_summary_cannot_substitute_for_capture(self):
        self.source.write_text('{"metrics":{"http_req_duration":{}}}\n')
        with self.assertRaises(ValueError):
            k.single_report(self.folder)

    def test_cannot_treat_three_copies_as_one(self):
        with self.assertRaisesRegex(ValueError, "dwa_policy"):
            k.single_report(EXAMPLES / "sample")

    def test_single_run_needs_an_independent_plan(self):
        (self.folder / "plan.json").unlink()
        result = self.cli("--json")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertIn("No score", result.stderr)


if __name__ == "__main__":
    unittest.main()
