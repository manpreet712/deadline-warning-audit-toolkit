# SPDX-License-Identifier: Apache-2.0
"""Test the exported kit offline. Set DWA_K6_BIN to also exercise the local k6 runtime."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import audit_k6
import export_k6
import k6_junit

K6 = os.environ.get("DWA_K6_BIN")


class AdapterTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.kit = self.root / "kit"
        export_k6.export(self.kit)

    def test_kit_contains_standalone_probe_and_replays(self):
        for name in ("deadline.js", "probe.js", "local_capture.py", "ADAPTER.md", "single/JUNIT.md"):
            self.assertTrue((self.kit / name).stat().st_size, name)
        self.assertEqual(k6_junit.compare(self.kit / "single", 0)[0], 1)
        self.assertEqual(k6_junit.compare(self.kit / "single", 1)[0], 0)
        sample = self.kit / "sample"
        report = audit_k6.report(sample, sample / "raw.ndjson")
        self.assertEqual(report["measurement"]["scheduled_misses"], 3)

    def test_export_preserves_existing_files(self):
        module = self.kit / "deadline.js"
        module.write_text("my own script")
        result = subprocess.run(
            [sys.executable, "-B", export_k6.__file__, self.kit],
            cwd=self.root, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(module.read_text(), "my own script")

    def test_invalid_or_missing_evidence_overrides_generous_budget(self):
        path = self.kit / "single/raw.ndjson"
        original = path.read_text().splitlines()
        for metric in ("dropped_iterations", "http_req_failed", "missing"):
            with self.subTest(metric=metric):
                lines = original[:-1] if metric == "missing" else original + [
                    json.dumps({"type": "Point", "metric": metric, "data": {"value": 1}})]
                path.write_text("\n".join(lines) + "\n")
                self.assertEqual(k6_junit.compare(self.kit / "single", 100)[0], 2)

    @unittest.skipUnless(K6, "optional loopback test requires DWA_K6_BIN")
    def test_exported_module_on_loopback(self):
        for mode in ("single", "sample"):
            with self.subTest(mode=mode):
                target = self.root / mode
                command = [sys.executable, "-B", self.kit / "local_capture.py",
                           "--k6", Path(K6).resolve(), target]
                if mode == "single":
                    command.append("--single")
                result = subprocess.run(command, cwd=self.root, capture_output=True, text=True, timeout=40)
                self.assertEqual(result.returncode, 0, result.stderr)
                run, deadline, _, slots = audit_k6.read_plan(target / "plan.json")
                metrics = audit_k6.read_metrics(target / "raw.ndjson", run, slots, single=mode == "single")
                copies = [None] if mode == "single" else audit_k6.COPIES
                self.assertEqual(len(metrics[audit_k6.END]), 4 * len(copies))
                for policy in copies:
                    # Scheduling jitter may delay more requests. Only b has an injected wait.
                    self.assertGreaterEqual(metrics[audit_k6.END]["pulse", "b", policy], deadline)


if __name__ == "__main__":
    unittest.main()
