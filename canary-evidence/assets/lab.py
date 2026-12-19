# SPDX-License-Identifier: Apache-2.0
"""Rehearse three release reviews against fixed local canary windows."""
from fractions import Fraction
import json
from pathlib import Path
import sys

from canary_evidence import evaluate, loads

HOME = Path(__file__).resolve().parent
STEPS = ("coverage", "verdict", "budget")


def window(name):
    data = loads((HOME / "data" / (name + ".json")).read_text(encoding="utf-8"))
    if data["threshold"] != "1/200":
        raise ValueError("Restore the original lesson windows.")
    return data


def ask(question, correct, hint):
    while True:
        answer = input(question + " ").strip().lower()
        if answer == correct:
            return answer
        print("Try again. " + hint)


def coverage():
    first, second = window("unrepresented"), window("unknown")
    try:
        evaluate(first)
    except ValueError as exc:
        if str(exc) != "missing or invalid denominator":
            raise
    else:
        raise ValueError("Expected a fleet with no assignments.")
    result = evaluate(second)["final"]
    if (result["lower"], result["upper"], result["decision"]) != ("0", "1/4", "HOLD"):
        raise ValueError("Unexpected coverage window.")
    print("New fleet share of the target mix = 25%.")
    print("All seven visible requests in each window passed.")
    print("Candidate requests on the new fleet")
    print("Window    Assigned   Results received")
    for name, data in (("A", first), ("B", second)):
        ids = {row["id"] for row in data["assignments"]
               if row["arm"] == "candidate" and row["route"] == "new"}
        observed = {row["id"] for row in data["observations"]}
        print(f"{name:6}    {len(ids):8}   {len(ids & observed):16}")
    print("Which window has a request to look up?")
    answer = ask("Enter A or B.", "b", "A lookup needs an assigned request.")
    print("A needs a new test covering both fleets.")
    print("B has one assigned request with no result.")
    print("The excess could be 0 to 25 percentage points.")
    print("Keep B on HOLD and seek that result.")
    return [answer]


def verdict():
    print("A new test compares browsing and checkout.")
    print("Six of eight results arrived. All six passed.")
    print("A retry recovers the missing candidate result.")
    print("One control result remains unknown.")
    print("Limit = 0.5 percentage points of excess failures.")
    answers = []
    for name, outcome in (("retry", "failure"), ("promote", "success")):
        result = evaluate(window(name))
        final = result["final"]
        if final["unresolved"] != 1 or result["initial"]["decision"] != "HOLD":
            raise ValueError("Unexpected retry window.")
        low = Fraction(final["lower"]) * 100
        high = Fraction(final["upper"]) * 100
        print(f"\nLate candidate {outcome}")
        print(f"Excess range = {float(low):g} to {float(high):g} percentage points.")
        answer = ask("STOP, HOLD or PROMOTE?", final["decision"].lower(),
                     "STOP if even the low end exceeds 0.5.\n"
                     "PROMOTE if the high end is at most 0.5.\n"
                     "Otherwise choose HOLD.")
        answers.append(answer)
        print("Correct. Every possible control result agrees.")
    print("PROMOTE passes this one comparison only.")
    return answers


def budget():
    data = window("budget")
    base = evaluate(data, guard=False)
    guard = evaluate(data)
    if guard["reason"] != "insufficient_budget" or base["final"]["decision"] != "HOLD":
        raise ValueError("Unexpected budget window.")
    print("A new window has six requests per version.")
    print("Each version has one success and five unknowns.")
    print("Initial excess = -5/6 to +5/6. Limit = 1/200.")
    print("One lookup can move one end by at most 1/6.")
    print("You have four lookups and only need a verdict.")
    print("How many lookups should the guard use?")
    answer = ask("Enter 0 or 4.", str(guard["counts"]["calls"]),
                 "Four reads can move either end by at most 4/6.\n"
                 "Can either end reach the limit?")
    print("Replay         Reads   Unknown   Verdict")
    for label, report in (("Baseline", base), ("Guard", guard)):
        final = report["final"]
        print(f'{label:12}   {report["counts"]["calls"]:5}   '
              f'{final["unresolved"]:7}   {final["decision"]}')
    print("Four reads recovered useful evidence.")
    print("The verdict stayed on HOLD either way.")
    print("Would those results change your diagnosis?")
    return [answer]


def verify(step):
    expected = {"coverage": ["b"], "verdict": ["stop", "promote"], "budget": ["0"]}
    for name in STEPS[:STEPS.index(step) + 1]:
        try:
            saved = json.loads((HOME / (".answer-" + name)).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if saved != expected[name]:
            return False
    return True


def run(step):
    index = STEPS.index(step)
    if index and not verify(STEPS[index - 1]):
        print("Complete the previous activity first.")
        return 1
    answers = {"coverage": coverage, "verdict": verdict, "budget": budget}[step]()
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
            print("\n", step.upper())
            if run(step) or not verify(step):
                return 1
        print("\nAll three checks passed. No rollout changed.")
        return 0
    print("Choose coverage, verdict, budget or no arguments for all three.")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError):
        sys.exit("Stopped. Run the same activity to resume.")
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(f"Could not complete the exercise. {exc}")
