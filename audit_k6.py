# SPDX-License-Identifier: Apache-2.0
"""Check one k6 export against its plan. Compare three policies or audit a single run."""
import argparse
import csv
import json
import math
import re
import sys
from pathlib import Path

if __package__:
    from . import audit
else:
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


def read_metrics(path, run, slots, *, single=False):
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
            if single:
                check("dwa_policy" not in tags, f"line {i}: omit dwa_policy in single-run mode")
            check(all(map(word, pair)) and pair in slots and (single or copy in COPIES),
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
    expected = len(slots) if single else len(slots) * len(COPIES)
    for name, series in samples.items():
        check(len(series) == expected, f"{name}: expected {expected} points, found {len(series)}")
    # Capture floors the completion time to a whole millisecond. The probe never sends early.
    check(all(t < samples[END][k] + 1 for k, t in samples[HTTP].items()),
          "HTTP duration inconsistent with receipt or early dispatch")
    return samples


def measurement(samples, deadline):
    return {
        "requests": len(samples[HTTP]), "deadline_ms": deadline,
        "max_http_ms": max(samples[HTTP].values()),
        "http_at_or_above_deadline": sum(t >= deadline for t in samples[HTTP].values()),
        "scheduled_misses": sum(t >= deadline for t in samples[END].values()),
    }


def single_report(folder):
    run, deadline, _, slots = read_plan(folder / "plan.json")
    samples = read_metrics(folder / "raw.ndjson", run, slots, single=True)
    m = measurement(samples, deadline)
    m["max_scheduled_ms"] = max(samples[END].values())
    m["scheduled_only_misses"] = sum(
        samples[HTTP][key] < deadline <= elapsed for key, elapsed in samples[END].items()
    )
    return {"mode": "single", "measurement": m}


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
    result["measurement"] = measurement(samples, deadline)
    result["measurement"]["per_copy"] = {
        name: {"http_misses": sum(v >= deadline for k, v in samples[HTTP].items() if k[2] == name),
               "scheduled_misses": result["pooled"][name + "_misses"]}
        for name in COPIES
    }
    return result


def display_single(result, markdown):
    # Only aggregate numbers from the validated capture go into the summary.
    m = result["measurement"]
    source = "Bundled synthetic example" if result["source"] == "bundled_synthetic" else "Provided capture"
    print(f'{"## " if markdown else ""}k6 deadline audit · {source}\n')
    print(f'{m["requests"]} planned requests checked. A duration of {m["deadline_ms"]} ms or more counts as late.')
    if markdown:
        print("\n| Clock | Misses | Longest time (ms) |")
        print("| --- | ---: | ---: |")
        print(f'| HTTP duration | {m["http_at_or_above_deadline"]} | {m["max_http_ms"]} |')
        print(f'| Scheduled arrival to receipt | {m["scheduled_misses"]} | {m["max_scheduled_ms"]} |\n')
    else:
        print(f'HTTP duration misses                  {m["http_at_or_above_deadline"]}')
        print(f'Scheduled arrival to receipt misses   {m["scheduled_misses"]}')
    hidden = m["scheduled_only_misses"]
    print(f'HTTP timing alone would overlook {hidden} late request{"s" if hidden != 1 else ""}.')
    print("\nReport only. A completed audit does not authorize a rollout.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", type=Path,
                        help="directory with plan.json and raw.ndjson, plus actions.csv for three copies")
    parser.add_argument("--single", action="store_true",
                        help="check timings once per planned slot, without policies or actions")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true")
    output.add_argument("--markdown", action="store_true", help="print an aggregate CI summary for --single")
    args = parser.parse_args()
    if args.markdown and not args.single:
        parser.error("--markdown requires --single")
    sample = "single" if args.single else "sample"
    folder = args.folder or Path(__file__).resolve().parent / "examples/k6" / sample
    try:
        res = single_report(folder) if args.single else report(folder, folder / "raw.ndjson")
        if args.single:
            res["source"] = "bundled_synthetic" if args.folder is None else "provided"
    except (ValueError, OSError, csv.Error, OverflowError, RecursionError) as exc:
        print(f"No score. {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(res, indent=2, allow_nan=False))
    elif args.single:
        display_single(res, args.markdown)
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
