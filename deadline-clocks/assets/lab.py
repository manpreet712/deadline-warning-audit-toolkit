# SPDX-License-Identifier: Apache-2.0
"""Three activities for a fixed local k6 capture. No external services."""
import json
from pathlib import Path
import sys
import tempfile

import audit_k6 as bridge

HOME = Path(__file__).resolve().parent
SAMPLE = HOME / "sample"
RAW = SAMPLE / "raw.ndjson"
STEPS = ("clock", "measure", "challenge")


def ask(prompt, answer, hint):
    while True:
        value = input(prompt + " ").strip().lower()
        if value == answer:
            return value
        print("Try again. " + hint)


def clock():
    print("The promise starts at scheduled arrival and ends when the client gets a response.")
    print("The HTTP chart covers the exchange after dispatch. All 12 requests returned 200.")
    print("The slowest HTTP exchange was 1.382 ms. A request is late at 250 ms or more.")
    print("Which measurement tests the promise?")
    print("  1  HTTP duration\n  2  Receipt time minus planned arrival\n  3  Receipt time minus actual dispatch")
    answer = ask("Choose 1, 2 or 3.", "2", "Include time spent waiting to dispatch.")
    print("Correct. Waiting before the HTTP exchange counts toward this deadline.")
    return [answer]


def measure():
    result = bridge.report(SAMPLE, RAW)["measurement"]
    run, limit, _, slots = bridge.read_plan(SAMPLE / "plan.json")
    records = bridge.read_metrics(RAW, run, slots)
    print(f"Each row uses its own copy's clock. All times are milliseconds. Deadline = {limit} ms.")
    print("Slot  Copy        Due  Receipt  HTTP duration")
    affected = set()
    for key, due in slots.items():
        for policy in bridge.COPIES:
            k = (*key, policy)
            elapsed = records[bridge.END][k]
            print(f"{key[1]:4}  {policy:9} {due:5} {due + elapsed:8} {records[bridge.HTTP][k]:14.3f}")
            if elapsed >= limit:
                affected.add(key[1])
    if len(affected) != 1 or result["requests"] != 12 or result["http_at_or_above_deadline"] != 0:
        raise ValueError("The bundled capture has changed. Use a fresh copy of the lesson.")
    slot = ask("Which slot was late? Enter its letter.", next(iter(affected)),
               "Subtract Due from Receipt. Check the row due at 150 ms.")
    count = ask("How many requests missed the deadline across all three copies?",
                str(result["scheduled_misses"]), "Count each late row, even with the same slot letter.")
    print(f"Correct. The HTTP clock found 0 misses. The scheduled clock found {count}.")
    print("The client waited 400 ms before sending one request in each copy. No scaling occurred.")
    return [slot, count]


def challenge():
    with tempfile.TemporaryDirectory() as tmp:
        edited = Path(tmp) / "remaining.ndjson"
        total = passed = 0
        with edited.open("w", encoding="utf-8") as dest:
            for line in RAW.read_text(encoding="utf-8").splitlines():
                point = json.loads(line)
                if point["data"]["tags"]["dwa_slot"] == "b":
                    continue
                dest.write(line + "\n")
                if point["metric"] == bridge.END:
                    total += 1
                    data = point["data"]
                    passed += data["value"] - int(data["tags"]["dwa_due_ms"]) < 250
        if total != 9 or passed != 9:
            raise ValueError("Unexpected capture. Restore the original sample.")
        print("I removed slot b from every copy of the results in a temporary file.")
        print(f"Looking only at surviving requests, {passed} of {total} met the deadline.")
        try:
            bridge.report(SAMPLE, edited)
        except ValueError as exc:
            if str(exc) != "http_req_duration: expected 12 points, found 9":
                raise
            print("The checker withheld the score.", exc)
        else:
            raise ValueError("The incomplete run should not have received a score.")
    print("Choose the next action.")
    print("  1  Accept the nine successes\n  2  Change the plan to nine\n  3  Recover the missing records or repeat the full test")
    answer = ask("Choose 1, 2 or 3.", "3", "Keep the predeclared workload intact.")
    print("Correct. Check coverage against the plan before scoring the deadline.")
    print("For your next review, name the independent source of your planned arrivals.")
    return [answer]


def verify(step):
    expected = {"clock": ["2"], "measure": ["b", "3"], "challenge": ["3"]}
    for name in STEPS[:STEPS.index(step)+1]:
        try:
            value = json.loads((HOME / (".answer-" + name)).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if value != expected[name]:
            return False
    return True


def run(step):
    i = STEPS.index(step)
    if i and not verify(STEPS[i-1]):
        print("Complete the previous activity first.")
        return 1
    answers = {"clock": clock, "measure": measure, "challenge": challenge}[step]()
    (HOME / (".answer-" + step)).write_text(json.dumps(answers), encoding="utf-8")
    print("Activity complete.")
    return 0


def main(args):
    if len(args) == 2 and args[0] == "verify" and args[1] in STEPS:
        return 0 if verify(args[1]) else 1
    if len(args) == 1 and args[0] in STEPS:
        return run(args[0])
    if not args:
        for step in STEPS:
            print("\n---", step.upper(), "---")
            if run(step) or not verify(step):
                return 1
        print("\nAll three checks passed. This was a rehearsal on synthetic traffic.")
        return 0
    print("Run lab.py with clock, measure or challenge, or no arguments to do all three.")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError):
        sys.exit("Stopped. Run the same activity to resume.")
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(f"Could not complete the exercise. {exc}")
