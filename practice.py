# SPDX-License-Identifier: Apache-2.0
"""Stage the same Killercoda assets in a fresh temporary folder for local practice."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

LESSON = Path(__file__).resolve().parent / "deadline-clocks"


def stage(folder):
    data = json.loads((LESSON / "index.json").read_text(encoding="utf-8"))
    for row in data["details"]["assets"]["host01"]:
        target = {"/opt/dwa": folder, "/opt/dwa/sample": folder / "sample"}[row["target"]]
        target.mkdir(exist_ok=True)
        name = row["file"]
        if Path(name).name != name:
            raise ValueError("Expected a flat asset name")
        shutil.copyfile(LESSON / "assets" / name, target / name)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp))
        sys.exit(subprocess.call([sys.executable, "-B", "lab.py"], cwd=tmp))
