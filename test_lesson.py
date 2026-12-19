# SPDX-License-Identifier: Apache-2.0
"""Run the lesson in an isolated directory, using the scenario's own asset map."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from practice import LESSON, stage

ROOT = LESSON.parent
INDEX = json.loads((LESSON / "index.json").read_text(encoding="utf-8"))
STEPS = ("clock", "measure", "challenge")


class Lesson(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        stage(self.base)

    def call(self, *args, answers="", expected=0):
        res = subprocess.run([sys.executable, "-B", "lab.py", *args], input=answers, text=True,
                             cwd=self.base, capture_output=True, timeout=10)
        self.assertEqual(res.returncode, expected, (res.stdout, res.stderr))
        return res.stdout

    def test_manifest(self):
        group = json.loads((ROOT / "structure.json").read_text(encoding="utf-8"))
        self.assertEqual(group, {"items": [{"path": "deadline-clocks"}]})
        self.assertEqual(INDEX["backend"]["imageid"], "ubuntu")
        parts = INDEX["details"]
        self.assertEqual(len(parts["steps"]), 3)
        for section in [parts["intro"], *parts["steps"], parts["finish"]]:
            self.assertTrue((LESSON / section["text"]).read_text(encoding="utf-8").strip())
        for key, section in zip(STEPS, parts["steps"]):
            doc = (LESSON / section["text"]).read_text(encoding="utf-8")
            self.assertIn("`python3 -B /opt/dwa/lab.py " + key + "`{{exec}}", doc)
            self.assertEqual(section["verify"], f"check-{key}.sh")
            self.assertIn("verify " + key, (LESSON / section["verify"]).read_text(encoding="utf-8"))

    def test_capture_is_consistent(self):
        refs = [ROOT / name for name in ("audit.py", "audit_k6.py")]
        refs += [ROOT / "examples" / "k6" / "sample" / n for n in ("raw.ndjson", "actions.csv", "plan.json")]
        if (ROOT / "audit.py").is_file():
            for ref in refs:
                self.assertEqual(ref.read_bytes(), (LESSON / "assets" / ref.name).read_bytes())
        before = (self.base / "sample/raw.ndjson").read_bytes()
        out = self.call(answers="2\nb\n3\n3\n")
        self.assertIn("The scheduled clock found 3", out)
        self.assertIn("expected 12 points, found 9", out)
        self.assertIn("All three checks passed", out)
        self.assertEqual(before, (self.base / "sample/raw.ndjson").read_bytes())

    def test_missing_or_incorrect_steps(self):
        for key in STEPS:
            self.call("verify", key, expected=1)
        self.call("challenge", answers="3\n", expected=1)
        self.call("clock", answers="1\n", expected=1)
        self.call("verify", "clock", expected=1)
        self.call("clock", answers="2\n")
        self.call("measure", answers="b\n1\n", expected=1)
        self.call("verify", "measure", expected=1)
        self.call("measure", answers="b\n3\n")
        self.call("challenge", answers="2\n", expected=1)
        self.call("verify", "challenge", expected=1)

    def test_retry_and_order(self):
        out = self.call(answers="1\n2\na\nB\n4\n3\n1\n3\n")
        self.assertEqual(out.count("Try again"), 4)
        self.call("verify", "challenge")
        (self.base / ".answer-measure").write_text("[]", encoding="utf-8")
        self.call("verify", "measure", expected=1)
        self.call("verify", "challenge", expected=1)

    @unittest.skipUnless(shutil.which("bash"), "Bash is required for platform script checks")
    def test_check_scripts(self):
        for step, response in zip(INDEX["details"]["steps"], ("2\n", "b\n3\n", "3\n")):
            script = (LESSON / step["verify"]).read_text(encoding="utf-8")
            self.assertIn("cd /opt/dwa\n", script)
            script = script.replace("cd /opt/dwa\n", 'cd "$1"\n')
            def check():
                return subprocess.run(["bash", "-c", script, "verify", str(self.base)],
                                      capture_output=True, timeout=10).returncode
            self.assertEqual(check(), 1)
            name = step["verify"].removeprefix("check-").removesuffix(".sh")
            self.call(name, answers=response)
            self.assertEqual(check(), 0)


if __name__ == "__main__":
    unittest.main()
