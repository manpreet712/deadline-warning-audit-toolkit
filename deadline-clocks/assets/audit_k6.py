# SPDX-License-Identifier: Apache-2.0
"""Check one dedicated k6 export against a predeclared schedule and run a DWA report."""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

import audit

COPIES = ("control", *audit.POLICIES)
HTTP = "http_req_duration"
END = "dwa_completed_ms"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def object_only(items):
    d = dict(items)
    check(len(d) == len(items), "duplicate JSON field")
    return d


def bad_number(_):
    raise ValueError("non-finite number")


def decode(line):
    return json.loads(line, object_pairs_hook=object_only, parse_constant=bad_number)


def word(x):
    return isinstance(x, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", x)


def fields(x, names):
    check(isinstance(x, dict) and set(x) == set(names.split()), "invalid fields in plan")


def read_plan(path):
    p = decode(path.read_text(encoding="utf-8"))
    fields(p, "run deadline_ms workloads")
    check(word(p["run"]), "invalid run ID")
    check(type(p["deadline_ms"]) is int and 0 < p["deadline_ms"] <= 86400000, "invalid deadline")
    check(isinstance(p["workloads"], list) and p["workloads"], "empty or invalid plan")
    groups, slots = {}, {}
    for w in p["workloads"]:
        fields(w, "workload group slots")
        name = w["workload"]
        check(word(name) and name not in groups and word(w["group"]), "duplicate or invalid workload/group")
        groups[name] = w["group"]
        check(isinstance(w["slots"], list) and w["slots"], "empty or invalid slot list")
        for s in w["slots"]:
            fields(s, "slot due_ms")
            i, due = s["slot"], s["due_ms"]
            check(word(i) and (name, i) not in slots, "duplicate or invalid planned slot")
            check(type(due) is int and 0 <= due <= 86400000, "invalid scheduled arrival")
            slots[name, i] = due
    return p["run"], p["deadline_ms"], groups, slots


def read_metrics(path, run, slots):
    samples = {HTTP: {}, END: {}}
    with path.open(encoding="utf-8") as src:
        for i, line in enumerate(src, 1):
            item = decode(line)
            check(isinstance(item, dict) and item.get("type") in ("Point", "Metric")
                  and isinstance(item.get("metric"), str) and isinstance(item.get("data"), dict),
                  f"line {i}: expected a k6 JSON point or definition")
            if item["type"] == "Metric":
                continue
            metric, d = item["metric"], item["data"]
            value = d.get("value")
            if metric in ("dropped_iterations", "http_req_failed"):
                check(type(value) in (int, float) and value == 0,
                      f"line {i}: {metric} must be zero")
            if metric not in samples:
                continue
            tags = d.get("tags")
            check(isinstance(tags, dict) and tags.get("dwa_run") == run, f"line {i}: wrong or missing run")
            pair = tags.get("dwa_workload"), tags.get("dwa_slot")
            copy = tags.get("dwa_policy")
            check(all(map(word, pair)) and pair in slots and copy in COPIES,
                  f"line {i}: unplanned workload, slot or policy")
            key = (*pair, copy)
            check(tags.get("dwa_due_ms") == str(slots[pair]), f"line {i}: schedule disagreement")
            check(key not in samples[metric], f"line {i}: duplicate {metric} point")
            check(type(value) in (float, int) and math.isfinite(value) and 0 <= value <= 172800000,
                  f"line {i}: invalid metric value")
            if metric == HTTP:
                check(tags.get("status") == "200" and tags.get("expected_response") == "true"
                      and not tags.get("error_code"), f"line {i}: missing or unsuccessful response")
            else:
                check(int(value) == value and value >= slots[pair], f"line {i}: invalid completion")
                value = int(value) - slots[pair]
            samples[metric][key] = value
    expected = len(slots) * len(COPIES)
    for name, series in samples.items():
        check(len(series) == expected, f"{name}: expected {expected} points, found {len(series)}")
    # Capture floors the completion time to a whole millisecond. The probe never sends early.
    check(all(t < samples[END][k] + 1 for k, t in samples[HTTP].items()),
          "HTTP duration inconsistent with receipt or early dispatch")
    return samples


def report(folder, points):
    run, deadline, groups, slots = read_plan(folder / "plan.json")
    events = list(audit.rows(folder / "actions.csv", ["run", *audit.ACTIONS]))
    for row in events:
        check(row.pop("run") == run and groups.get(row["workload"]) == row["group"],
              "action run or group disagrees with plan")
    samples = read_metrics(points, run, slots)
    jobs = []
    for (work, slot), due in slots.items():
        row = dict(workload=work, slot=slot, due_ns=due * audit.MS)
        for name in COPIES:
            row[name + "_ns"] = samples[END][work, slot, name] * audit.MS
        jobs.append(row)
    result = audit.audit(jobs, events, deadline_ms=deadline)
    result["measurement"] = {
        "requests": len(samples[HTTP]), "deadline_ms": deadline,
        "max_http_ms": max(samples[HTTP].values()),
        "http_at_or_above_deadline": sum(t >= deadline for t in samples[HTTP].values()),
        "scheduled_misses": sum(t >= deadline for t in samples[END].values()),
        "per_copy": {name: {"http_misses": sum(v >= deadline for k, v in samples[HTTP].items() if k[2] == name),
                            "scheduled_misses": result["pooled"][name + "_misses"]}
                     for name in COPIES}
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path, help="directory with plan.json, actions.csv and raw.ndjson")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    folder = args.folder or Path(__file__).resolve().parent / "examples/k6/sample"
    try:
        res = report(folder, folder / "raw.ndjson")
    except (ValueError, OSError, csv.Error, OverflowError, RecursionError) as exc:
        print(f"No score. {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, indent=2, allow_nan=False))
    else:
        m = res["measurement"]
        print(f'{m["requests"]} checked requests across three copies. Deadline {m["deadline_ms"]} ms.')
        print(f'HTTP duration at or above deadline     {m["http_at_or_above_deadline"]}')
        print(f'Scheduled arrival to receipt misses    {m["scheduled_misses"]}')
        audit.display(res)
        print("Report only. A completed calculation does not authorize scaling.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
