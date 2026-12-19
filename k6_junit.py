# SPDX-License-Identifier: Apache-2.0
"""Compare a complete k6 capture with an explicit scheduled-miss budget."""
import argparse
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

if __package__:
    from .audit_k6 import single_report
else:
    from audit_k6 import single_report


def compare(folder, limit):
    try:
        m = single_report(folder)["measurement"]
    except (OSError, ValueError, OverflowError, RecursionError):
        # A raw parser exception can disclose an input path or capture details.
        return 2, "No score. Check the independent plan and the complete tagged k6 export."
    misses = m["scheduled_misses"]
    message = (
        f'{misses} of {m["requests"]} at or above {m["deadline_ms"]} ms from scheduled arrival. '
        f'Allowed misses: {limit}. HTTP duration misses: {m["http_at_or_above_deadline"]}. '
        f'Missed only on the scheduled clock: {m["scheduled_only_misses"]}.'
    )
    return int(misses > limit), message


def report(status, message, elapsed):
    counts = dict(tests="1", failures=str(int(status == 1)), errors=str(int(status == 2)),
                  skipped="0", time=f"{elapsed:.6f}")
    root = ET.Element("testsuites", **counts)
    suite = ET.SubElement(root, "testsuite", name="Deadline Warning Audit", **counts)
    case = ET.SubElement(suite, "testcase", classname="k6.deadline",
                         name="Scheduled arrivals within miss budget", file="k6_junit.py",
                         time=counts["time"])
    if status:
        tag, category = ("failure", "MissBudgetExceeded") if status == 1 else ("error", "InvalidCapture")
        ET.SubElement(case, tag, type=category, message=message).text = message
    else:
        ET.SubElement(case, "system-out").text = message
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Supply a capture directory, a nonnegative miss budget and a fresh .xml path.\n")


def main():
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("folder", type=Path, help="directory containing plan.json and raw.ndjson")
    parser.add_argument("--max-misses", type=int, required=True, help="allowed count, inclusive")
    parser.add_argument("--junit", type=Path, required=True, help="fresh .xml path")
    args = parser.parse_args()
    if args.max_misses < 0:
        parser.error("--max-misses must be nonnegative")
    if args.junit.suffix != ".xml":
        parser.error("--junit requires a new .xml file")
    start = time.perf_counter()
    status, message = compare(args.folder, args.max_misses)
    payload = report(status, message, time.perf_counter() - start)
    try:
        with args.junit.open("xb") as out:
            out.write(payload)
    except (OSError, ValueError):
        print("Cannot create report. Use a new .xml file in a writable directory.", file=sys.stderr)
        return 2
    print(message)
    return status


if __name__ == "__main__":
    sys.exit(main())
