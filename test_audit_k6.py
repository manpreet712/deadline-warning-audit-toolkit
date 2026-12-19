# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import audit_k6 as k

ROOT = Path(__file__).resolve().parent


class BridgeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "input"
        shutil.copytree(ROOT / "examples/k6/sample", self.folder)
        self.src = self.folder / "raw.ndjson"
        self.lines = [json.loads(s) for s in self.src.read_text().splitlines()]

    def run_sample(self):
        self.src.write_text("".join(json.dumps(x) + "\n" for x in self.lines))
        return k.report(self.folder, self.src)

    def point(self, metric=k.END, slot="b"):
        return next(x["data"] for x in self.lines if x["metric"] == metric and
                    x["data"]["tags"]["dwa_slot"] == slot and x["data"]["tags"]["dwa_policy"] == "control")

    def test_replay(self):
        self.lines.reverse()
        r = self.run_sample()
        m = r["measurement"]
        self.assertEqual((m["requests"], m["http_at_or_above_deadline"], m["scheduled_misses"]), (12, 0, 3))
        self.assertTrue(all(copy["scheduled_misses"] == 1 for copy in m["per_copy"].values()))
        self.assertIsNone(r["pooled"]["upstream"]["joint_pass"])

    def test_common_omission_withholds_cli_score(self):
        self.lines = [x for x in self.lines if x["data"]["tags"]["dwa_slot"] != "b"]
        with self.assertRaisesRegex(ValueError, "expected 12 points, found 9"):
            self.run_sample()
        p = subprocess.run([sys.executable, "-B", str(ROOT/"audit_k6.py"), str(self.folder), "--json"],
                           text=True, capture_output=True, timeout=8)
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertIn("No score", p.stderr)

    def test_threshold_is_inclusive(self):
        point = self.point()
        point["value"] = 400
        self.assertEqual(self.run_sample()["pooled"]["control_misses"], 1)
        point["value"] = 399
        self.assertEqual(self.run_sample()["pooled"]["control_misses"], 0)

    def test_real_action_fields_use_scheduled_onset(self):
        a = self.folder/"actions.csv"
        a.write_text(a.read_text().replace("reactive,,,,,,", "reactive,-2000000000,-1800000000,-600000000,2500000000,0,1"))
        result = self.run_sample()["pooled"]["reactive"]
        self.assertEqual((result["joint"],result["ready_in_budget"],result["verified_stops"]), (1,1,1))
        self.assertIsNone(result["joint_pass"])

    def test_wrong_action_run(self):
        a = self.folder/"actions.csv"
        a.write_text(a.read_text().replace("loopback-01","unrelated"))
        with self.assertRaises(ValueError):
            self.run_sample()

    def test_mismatched_or_unexpected_tags(self):
        for tag, value in [("dwa_slot","x"), ("dwa_run","foreign"), ("dwa_policy","other"),
                           ("dwa_workload","else"), ("dwa_due_ms","151"), ("dwa_slot",[])]:
            with self.subTest(tag=tag):
                x = self.point()["tags"]
                original=x[tag]
                x[tag] = value
                with self.assertRaises(ValueError):
                    self.run_sample()
                x[tag]=original

    def test_dropped_or_failed(self):
        for metric in ["dropped_iterations","http_req_failed"]:
            self.lines.append({"type":"Point","data":{"value":1},"metric":metric})
            with self.assertRaisesRegex(ValueError, metric):
                self.run_sample()
            self.lines.pop()

    def test_response_required(self):
        for status in ("0","500","302",None):
            self.point(k.HTTP)["tags"]["status"]=status
            with self.assertRaises(ValueError):
                self.run_sample()

    def test_no_http_only_fallback(self):
        self.lines = [x for x in self.lines if x["metric"] != k.END]
        with self.assertRaisesRegex(ValueError, "dwa_completed_ms"):
            self.run_sample()

    def test_missing_duplicate_and_wrong_clock(self):
        self.lines.append(self.lines[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.run_sample()
        self.lines.pop()
        for value in (149, 301.5, "301", True, float("nan"), 300000000):
            self.point()["value"]=value
            with self.assertRaises(ValueError):
                self.run_sample()

    def test_impossible_http_time(self):
        self.point(k.HTTP)["value"]=505
        with self.assertRaises(ValueError):
            self.run_sample()

    def test_floored_elapsed_time_cannot_hide_a_full_millisecond(self):
        self.point()["value"] = 399  # due at 150 ms, measured elapsed time is 249 ms
        self.point(k.HTTP)["value"] = 249.999
        self.assertEqual(self.run_sample()["pooled"]["control_misses"], 0)
        self.point(k.HTTP)["value"] = 250
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            self.run_sample()

    def test_plan_rejects_duplicate_id(self):
        plan = self.folder / "plan.json"
        plan.write_text(plan.read_text().replace('"slot":"d"', '"slot":"a"'))
        with self.assertRaises(ValueError):
            self.run_sample()

    def test_rejects_summaries_and_duplicate_keys(self):
        for example in ('{"metrics":{}}','{"type":"Metric","type":"Metric","metric":"http","data":{}}'):
            self.src.write_text(example)
            with self.assertRaises(ValueError):
                k.report(self.folder, self.src)


if __name__ == "__main__":
    unittest.main()
