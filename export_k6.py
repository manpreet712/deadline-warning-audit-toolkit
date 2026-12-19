# SPDX-License-Identifier: Apache-2.0
"""Copy the reusable k6 module, local probe and synthetic examples to a new directory."""
import argparse
from pathlib import Path
import shutil
import sys

SOURCE = Path(__file__).resolve().parent / "examples/k6"
# Copy only public assets. Never include unrelated captures in a checkout.
FILES = (
    "deadline.js", "probe.js", "local_capture.py", "ADAPTER.md", "DECISION.md",
    "single/plan.json", "single/raw.ndjson", "single/JUNIT.md",
    "sample/plan.json", "sample/raw.ndjson", "sample/actions.csv",
)


def export(folder):
    folder.mkdir()
    for name in FILES:
        target = folder / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(SOURCE / name, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="new directory with an existing parent")
    args = parser.parse_args()
    try:
        export(args.folder)
    except OSError as exc:
        print(f"Could not copy examples. {exc}", file=sys.stderr)
        return 2
    print(f"Copied the module and examples to {args.folder}. Start with ADAPTER.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
