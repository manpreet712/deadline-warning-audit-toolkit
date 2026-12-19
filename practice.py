# SPDX-License-Identifier: Apache-2.0
"""Run any of the Killercoda labs offline, with a fresh copy of its staged files."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
LESSON = ROOT / "deadline-clocks"
TARGETS = {"deadline-clocks": "/opt/dwa", "delegated-reads": "/opt/caiaf",
           "canary-evidence": "/opt/canary"}


def stage(folder, lesson=LESSON):
    data = json.loads((lesson / "index.json").read_text(encoding="utf-8"))
    base = Path(TARGETS[lesson.name])
    for row in data["details"]["assets"]["host01"]:
        name = row["file"]
        relative = Path(row["target"]).relative_to(base)
        if ".." in relative.parts or Path(name).name != name or name in ("", ".", ".."):
            raise ValueError("Invalid lab asset path")
        target = folder / relative / name
        target.parent.mkdir(exist_ok=True, parents=True)
        if target.exists():
            raise ValueError(f"Duplicate asset destination {target.name}")
        shutil.copyfile(lesson / "assets" / name, target)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("lesson", nargs="?", default=LESSON.name, choices=TARGETS)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp), ROOT / args.lesson)
        sys.exit(subprocess.call([sys.executable, "-B", "lab.py"], cwd=tmp))
