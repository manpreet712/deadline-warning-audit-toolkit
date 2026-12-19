# SPDX-License-Identifier: Apache-2.0
"""Exercise the public catalog and each lab in a new, isolated session."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from practice import ROOT, TARGETS, stage

# Steps must still work independently in hosted sessions and in one local run.
CASES = {
    "deadline-clocks": (("clock", "2"), ("measure", "b\n3"), ("challenge", "3")),
    "delegated-reads": (("policy", "deny"), ("outcome", "2"), ("coverage", "1\n3")),
    "canary-evidence": (("coverage", "B"), ("verdict", "STOP\nPROMOTE"), ("budget", "0")),
}


def execute(cwd, command, answers=""):
    return subprocess.run(command, input=answers, cwd=cwd, text=True, capture_output=True, timeout=15)


class Catalog(unittest.TestCase):
    def test_catalog(self):
        structure = json.loads((ROOT / "structure.json").read_text())
        self.assertEqual(structure["items"], [{"path": name} for name in CASES])
        self.assertEqual(set(CASES), set(TARGETS))
        for name, cases in CASES.items():
            with self.subTest(name=name):
                folder = ROOT / name
                manifest = json.loads((folder / "index.json").read_text())
                self.assertEqual(manifest["backend"]["imageid"], "ubuntu")
                sections = manifest["details"]
                self.assertEqual(len(sections["steps"]), len(cases))
                self.assertTrue((folder / sections["intro"]["text"]).read_text().strip())
                self.assertIn("issues/new?template=trial.yml", (folder / sections["finish"]["text"]).read_text())
                actual = {path.name for path in (folder / "assets").iterdir() if path.is_file()}
                self.assertEqual(actual, {a["file"] for a in sections["assets"]["host01"]})
                for (key, _), step in zip(cases, sections["steps"]):
                    self.assertEqual(step["verify"], "check-" + key + ".sh")
                    expected = "`python3 -B " + TARGETS[name] + "/lab.py " + key + "`{{exec}}"
                    self.assertIn(expected, (folder / step["text"]).read_text())

    def test_offline_walkthroughs(self):
        for name, steps in CASES.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                answers = "".join("wrong\n" + answer + "\n" for _, answer in steps)
                run = execute(tmp, [sys.executable, "-B", str(ROOT / "practice.py"), name], answers)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout.count("Try again"), 3)
                self.assertEqual(run.stdout.count("Activity complete."), 3)
                self.assertIn("All three checks passed", run.stdout)
                self.assertEqual(list(Path(tmp).iterdir()), [])

    @unittest.skipUnless(shutil.which("bash"), "Bash is needed for the hosted verification scripts")
    def test_new_check_scripts(self):
        for name in ("delegated-reads", "canary-evidence"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp)
                lesson = ROOT / name
                stage(directory, lesson)
                steps = CASES[name]
                command = [sys.executable, "-B", "lab.py"]
                early = execute(tmp, command + [steps[1][0]], steps[1][1] + "\n")
                self.assertEqual(early.returncode, 1)
                for key, answer in steps:
                    script = (lesson / f"check-{key}.sh").read_text()
                    prefix = "cd " + TARGETS[name] + "\n"
                    self.assertIn(prefix, script)
                    check = ["bash", "-c", script.replace(prefix, 'cd "$1"\n'), "verify", tmp]
                    self.assertEqual(execute(tmp, check).returncode, 1)
                    self.assertEqual(execute(tmp, command + [key], "wrong\n").returncode, 1)
                    self.assertEqual(execute(tmp, check).returncode, 1)
                    result = execute(tmp, command + [key], answer + "\n")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(execute(tmp, check).returncode, 0)
                (directory / (".answer-" + steps[0][0])).write_text("[]")
                self.assertEqual(execute(tmp, check).returncode, 1)


if __name__ == "__main__":
    unittest.main()
