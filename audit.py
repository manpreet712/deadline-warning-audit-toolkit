"""Compare two capacity policies against a matched untreated control, offline."""
import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent / "examples"
POLICIES = ("reactive", "upstream")
REQUESTS = "workload slot due_ns control_ns reactive_ns upstream_ns".split()
ACTIONS = ("workload group policy warning_ns ready_ns first_send_ns "
           "occupied_ns canceled stopped").split()
MS = 1_000_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as f:
        data = csv.DictReader(f, strict=True)
        require(data.fieldnames == fields, f"{path.name}: expected {','.join(fields)}")
        for i, row in enumerate(data, 2):
            require(None not in row and all(v is not None and v == v.strip() for v in row.values()),
                    f"{path.name}:{i}: missing, extra or untrimmed fields")
            yield row


def collect(requests, actions, deadline):
    """Recompute onset for each untreated run even if the intervention prevented all misses."""
    jobs = defaultdict(dict)
    for r in requests:
        key, slot = r["workload"], r["slot"]
        require(key and slot and slot not in jobs[key], f"empty or duplicate key {key}/{slot}")
        elapsed = [int(r[name + "_ns"]) for name in ("control", *POLICIES)]
        require(min(elapsed) >= 0, f"{key}: negative response duration")
        jobs[key][slot] = (int(r["due_ns"]), *(ns >= deadline for ns in elapsed))
    require(jobs, "no requests")
    groups, events = {}, defaultdict(dict)
    for r in actions:
        k, name, group = r["workload"], r["policy"], r["group"]
        require(k in jobs and group and groups.setdefault(k, group) == group,
                f"{k}: unknown workload or inconsistent group")
        require(name in POLICIES and name not in events[k], f"{k}: unknown or repeated policy")
        if r["warning_ns"] == "":
            require(all(not r[c] for c in ACTIONS[3:]), f"{k}: action without warning")
            events[k][name] = None
            continue
        warning, ready, held = (int(r[c]) for c in ("warning_ns", "ready_ns", "occupied_ns"))
        send = int(r["first_send_ns"]) if r["first_send_ns"] else None
        require(warning <= ready and held >= 0 and (send is None or ready <= send),
                f"{k}: invalid action times")
        require(r["canceled"] in ("0", "1") and r["stopped"] in ("0", "1"),
                f"{k}: invalid cancellation or restoration flag")
        events[k][name] = (warning, ready, send, held, r["canceled"] == "1", r["stopped"] == "1")
    result = []
    for k, entries in jobs.items():
        require(set(events[k]) == set(POLICIES), f"{k}: need a row for each policy")
        cases = list(entries.values())
        onset = min((t for t, c, _, _ in cases if c), default=None)
        result.append((groups[k], cases, onset, events[k]))
    return result


def timing(panel, policy, warning, send_lead, budget, deadline):
    affected = sum(onset is not None for _, _, onset, _ in panel)
    clear = len(panel) - affected
    timely = joint = expiry = false_starts = false_routes = stopped = 0
    held = canceled = unused = no_warning = 0
    durations = []
    for _, _, onset, events in panel:
        event = events[policy]
        if event is None:
            no_warning += onset is not None
            continue
        triggered, ready, sent, occupied, cancel, restored = event
        durations.append(ready - triggered)
        held += occupied
        canceled += cancel
        stopped += restored
        unused += sent is None
        if onset is None:
            false_starts += 1
            false_routes += sent is not None
            continue
        early = onset - triggered >= warning
        timely += early
        joint += early and sent is not None and onset - sent >= send_lead
        expiry += (onset + deadline - triggered >= warning and sent is not None
                   and onset + deadline - sent >= send_lead)
    n = len(durations)
    p95 = sorted(durations)[(95*n + 99)//100 - 1] if n else None
    eligible = min(affected, clear) >= 5
    return dict(affected=affected, clear=clear, no_warning=no_warning, timely=timely, joint=joint,
                expiry_sensitivity=expiry, false_starts=false_starts, false_routes=false_routes,
                starts=n, ready_in_budget=sum(d <= budget for d in durations), ready_p95_ns=p95,
                occupied_ns=held, unused=unused, canceled=canceled, verified_stops=stopped,
                warning_pass=(timely*5 >= affected*4 and false_starts*10 <= clear) if eligible else None,
                joint_pass=(joint*5 >= affected*4 and false_routes*10 <= clear) if eligible else None,
                readiness_pass=(p95 <= budget) if n else None)


def summarize(panel, limits):
    jobs = [job for _, cases, _, _ in panel for job in cases]
    gained = sum(r and not u for _, _, r, u in jobs)
    lost = sum(u and not r for _, _, r, u in jobs)
    both = sum(r and u for _, _, r, u in jobs)
    out = dict(workloads=len(panel), matched=len(jobs), control_misses=sum(j[1] for j in jobs),
               reactive_misses=gained+both, upstream_misses=lost+both, improved=gained,
               regressed=lost, both_missed=both, neither_missed=len(jobs)-gained-lost-both,
               fewer_misses=gained-lost)
    for name in POLICIES:
        out[name] = timing(panel, name, **limits)
    base = out["reactive"]["occupied_ns"]
    out["held_change_pct"] = round(100*(out["upstream"]["occupied_ns"]/base-1), 1) if base else None
    return out


def audit(requests, actions, deadline_ms=3000, warning_ms=2000, send_ms=500, ready_ms=750):
    require(deadline_ms > 0 and min(warning_ms, send_ms, ready_ms) >= 0, "invalid timing budget")
    limits = dict(deadline=deadline_ms*MS, warning=warning_ms*MS,
                  send_lead=send_ms*MS, budget=ready_ms*MS)
    panel = collect(requests, actions, limits["deadline"])
    groups = {g: summarize([r for r in panel if r[0] == g], limits)
              for g in sorted({r[0] for r in panel})}
    return dict(limits_ns=limits, pooled=summarize(panel, limits), groups=groups)


def display(result):
    s = result["pooled"]
    print(f'{s["workloads"]} workloads, {s["matched"]} matched requests per policy')
    print(f'Misses: control {s["control_misses"]}, reactive {s["reactive_misses"]}, '
          f'upstream {s["upstream_misses"]}')
    print(f'Improved {s["improved"]}, regressed {s["regressed"]}, '
          f'net fewer misses {s["fewer_misses"]}')
    for name in POLICIES:
        a = s[name]
        print(f'{name}: warning {a["timely"]}/{a["affected"]}, both leads '
              f'{a["joint"]}/{a["affected"]} (expiry sensitivity: {a["expiry_sensitivity"]}), '
              f'ready in budget {a["ready_in_budget"]}/{a["starts"]}, '
              f'verified stops {a["verified_stops"]}/{a["starts"]}')
    pct = s["held_change_pct"]
    print("Change in occupied time:", "n/a" if pct is None else f"{pct:+.1f}%")
    print("Group   Policy     Both leads  False routes  Warning  Joint  Readiness")
    for g, group in result["groups"].items():
        for name in POLICIES:
            a = group[name]
            flags = [{True: "pass", False: "fail", None: "n/a"}[a[k + "_pass"]]
                     for k in ("warning", "joint", "readiness")]
            joint = f'{a["joint"]}/{a["affected"]}'
            false = f'{a["false_routes"]}/{a["clear"]}'
            print(f"{g:<7} {name:<10} {joint:<11} {false:<13} {flags[0]:<8} {flags[1]:<6} {flags[2]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--requests", type=Path)
    parser.add_argument("--actions", type=Path)
    parser.add_argument("--json", action="store_true")
    for flag, value in [("deadline", 3000), ("warning", 2000), ("send", 500), ("ready", 750)]:
        parser.add_argument(f"--{flag}-ms", type=int, default=value, help=f"default {value} ms")
    args = parser.parse_args()
    if bool(args.requests) != bool(args.actions):
        parser.error("supply both CSVs or neither")
    result = audit(rows(args.requests or EXAMPLES / "requests.csv", REQUESTS),
                   rows(args.actions or EXAMPLES / "actions.csv", ACTIONS),
                   args.deadline_ms, args.warning_ms, args.send_ms, args.ready_ms)
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result)


def cli():
    try:
        main()
    except (ValueError, OSError, csv.Error, OverflowError) as exc:
        print(f"Invalid input: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(cli())
