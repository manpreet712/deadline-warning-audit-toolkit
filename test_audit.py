from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import audit as a


def example(small=False):
    prefix = "small-" if small else ""
    return (list(a.rows(a.EXAMPLES / (prefix + "requests.csv"), a.REQUESTS)),
            list(a.rows(a.EXAMPLES / (prefix + "actions.csv"), a.ACTIONS)))


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.jobs, self.actions = example(True)

    def test_success_keeps_control_onset(self):
        s = a.audit(self.jobs, self.actions)["pooled"]
        self.assertEqual((s["control_misses"], s["reactive_misses"], s["upstream_misses"]),
                         (24, 12, 0))
        u = s["upstream"]
        self.assertEqual((u["affected"], u["timely"], u["joint"], u["expiry_sensitivity"]),
                         (1, 1, 0, 1))
        self.assertIsNone(u["joint_pass"])

    def test_equal_boundary_and_one_nanosecond_late(self):
        job = dict(self.jobs[0], due_ns="0", control_ns="3000000000",
                   upstream_ns="2999999999", reactive_ns="3000000000")
        event = self.actions[1]
        event.update(warning_ns="-2000000000", ready_ns="-1250000000", first_send_ns="-500000000")
        report = a.audit([job], self.actions)["pooled"]
        self.assertEqual(report["improved"], 1)
        self.assertEqual(report["upstream"]["joint"], 1)
        self.assertEqual(report["upstream"]["ready_in_budget"], 1)
        event.update(ready_ns="-1249999999", first_send_ns="-499999999")
        result = a.audit([job], self.actions)["pooled"]["upstream"]
        self.assertEqual((result["joint"], result["ready_in_budget"]), (0, 0))

    def test_warning_one_nanosecond_late(self):
        job = dict(self.jobs[0], due_ns="0", control_ns="3000000000")
        self.actions[1].update(warning_ns="-1999999999", ready_ns="-1300000000",
                               first_send_ns="-1000000000")
        r = a.audit([job], self.actions)["pooled"]["upstream"]
        self.assertEqual((r["timely"], r["joint"], r["expiry_sensitivity"]), (0, 0, 1))

    def test_no_warning_stays_in_denominator(self):
        for field in a.ACTIONS[3:]:
            self.actions[1][field] = ""
        p = a.audit(self.jobs, self.actions)["pooled"]["upstream"]
        self.assertEqual((p["affected"], p["no_warning"], p["timely"], p["joint"]), (1, 1, 0, 0))
        self.assertIsNone(p["readiness_pass"])

    def test_empty_send_fails_both_clocks(self):
        self.actions[1]["first_send_ns"] = ""
        p = a.audit(self.jobs, self.actions)["pooled"]["upstream"]
        self.assertEqual((p["joint"], p["expiry_sensitivity"], p["unused"]), (0, 0, 1))

    def test_stop_failure_is_visible(self):
        self.actions[1]["stopped"] = "0"
        self.assertEqual(a.audit(self.jobs, self.actions)["pooled"]["upstream"]["verified_stops"], 0)

    def test_invalid_records(self):
        for change in [dict(ready_ns="-3000000000"), dict(first_send_ns="0"),
                       dict(occupied_ns="-1"), dict(warning_ns=""), dict(group="X"),
                       dict(policy="reactive"), dict(stopped=""), dict(workload="other")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                a.audit(self.jobs, [self.actions[0], dict(self.actions[1], **change)])

    def test_unpaired_jobs_and_actions(self):
        for jobs, actions in [(self.jobs * 2, self.actions), (self.jobs, self.actions[:1]),
                              ([], []), ([dict(self.jobs[0], control_ns="-1")], self.actions)]:
            with self.assertRaises(ValueError):
                a.audit(jobs, actions)

    def test_thresholds(self):
        for key in ("deadline_ms", "warning_ms", "send_ms", "ready_ms"):
            with self.assertRaises(ValueError):
                a.audit(self.jobs, self.actions, **{key: -1})

    def test_bad_header(self):
        with TemporaryDirectory() as dest:
            path = Path(dest) / "bad.csv"
            path.write_text("invalid\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(a.rows(path, a.REQUESTS))

    def test_complete_panel(self):
        report = a.audit(*example())
        s = report["pooled"]
        self.assertEqual((s["matched"], s["workloads"], s["control_misses"]), (5400, 120, 1060))
        self.assertEqual((s["reactive_misses"], s["upstream_misses"], s["fewer_misses"]),
                         (970, 569, 401))
        self.assertEqual((s["improved"], s["regressed"], s["both_missed"], s["neither_missed"]),
                         (429, 28, 541, 4402))
        u = s["upstream"]
        self.assertEqual((u["affected"], u["timely"], u["joint"], u["expiry_sensitivity"]),
                         (72, 48, 26, 45))
        self.assertEqual((u["clear"], u["false_routes"], u["canceled"]), (48, 3, 12))
        self.assertEqual(s["held_change_pct"], 26.9)
        for policy, n in [("reactive", 84), ("upstream", 96)]:
            self.assertEqual((s[policy]["starts"], s[policy]["ready_in_budget"],
                              s[policy]["verified_stops"]), (n, 0, n))
        self.assertEqual(report["groups"]["A15"]["upstream"]["false_routes"], 3)
        self.assertEqual(len(report["groups"]), 4)
        for g in report["groups"].values():
            self.assertGreater(g["fewer_misses"], 0)
            for policy in a.POLICIES:
                for metric in ("joint_pass", "warning_pass", "readiness_pass"):
                    self.assertIs(g[policy][metric], False)


if __name__ == "__main__":
    unittest.main()
