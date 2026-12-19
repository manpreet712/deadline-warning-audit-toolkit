# SPDX-License-Identifier: Apache-2.0
"""Review two synthetic cycles without contacting a gateway or cluster."""
import csv
import json
from pathlib import Path
import sys

import caiaf

HOME = Path(__file__).resolve().parent
EXPECTED = {"policy": ["deny"], "outcome": ["2"], "coverage": ["1", "3"]}
STEPS = tuple(EXPECTED)


def review():
    """Account for the full lesson plan before passing complete cycles to CAIAF."""
    plan = list(caiaf.rows(HOME / "plan.csv", ["cycle", "resource"]))
    records = list(caiaf.rows(HOME / "evidence.csv", caiaf.FIELDS))
    groups = {row["cycle"]: [] for row in plan}
    if list(groups) != ["amber", "blue"] or len(plan) != 2:
        raise ValueError("Restore the two planned cycles.")
    for row in records:
        groups[row["cycle"]].append(row)
    complete = []
    for item in plan:
        rows = groups[item["cycle"]]
        if (tuple(r["phase"] for r in rows) != caiaf.PHASES or
                any(r["resource"] != item["resource"] for r in rows)):
            raise ValueError("The lesson expects three attempts per planned object.")
        if all(r["read"] in ("0", "1") for r in rows):
            complete.extend(rows)
    # The question mark belongs to this exercise alone, outside the checker contract.
    result = caiaf.audit(complete)
    if (result["cycles"] != 1 or result["reads"] != 2 or result["differences"] or
            [r["read"] for r in groups["blue"]] != ["1", "?", "1"] or
            groups["blue"][1]["decision"] != "deny"):
        raise ValueError("Restore the original synthetic evidence.")
    return groups, result


def ask(prompt, expected, hint):
    while True:
        answer = input(prompt + " ").strip().lower()
        if answer == expected:
            return answer
        print("Try again. " + hint)


def policy(groups, result):
    print("The requester, planner and worker must all have permission.")
    for row in groups["amber"]:
        print(f'  {row["phase"]:10}  {row["grants"]}')
    answer = ask("For 101, should the gateway allow or deny?", EXPECTED["policy"][0],
                 "Check the middle digit. The planner must still have permission.")
    print("Correct. The worker still has permission, but the planner has lost it.")
    return [answer]


def outcome(groups, result):
    print("Amber cycle")
    print("Grants   Gateway    Backend confirmed a read?")
    for row in groups["amber"]:
        outcome = "yes" if row["read"] == "1" else "no"
        print(f'  {row["grants"]}    {row["decision"]:10} {outcome}')
    count = ask("How many reads succeeded?", str(result["reads"]),
                "Count the yes entries in the backend column.")
    print(f'CAIAF checked {result["decisions"]} decisions and found '
          f'{len(result["differences"])} differences.')
    print("The independent record confirms no successful read during the denial.")
    return [count]


def coverage(groups, result):
    print(f"Plan contains {len(groups)} cycles. Each needs three confirmed outcomes.")
    print("Cycle    Decisions             Read outcomes")
    labels = {"1": "yes", "0": "no", "?": "unknown"}
    for name, rows in groups.items():
        decisions = ", ".join(r["decision"] for r in rows)
        outcomes = ", ".join(labels[r["read"]] for r in rows)
        print(f'{name:8} {decisions:21} {outcomes}')
    count = ask("How many complete cycles can CAIAF score?", str(result["cycles"]),
                "Count cycles with three known read outcomes.")
    print("Which action preserves the uncertainty?")
    print("  1  Count blue's denial as proof of no read.")
    print("  2  Remove blue from the plan.")
    print("  3  Report the gap and seek the missing record.")
    action = ask("Choose 1, 2 or 3.", EXPECTED["coverage"][1],
                 "Keep both planned cycles visible. A denial alone cannot prove the outcome.")
    print(f"Correct. CAIAF scored {count} of {len(groups)} planned cycles.")
    print("Amber agrees with the rule. Blue remains unresolved.")
    return [count, action]


def verify(step):
    for key in STEPS[:STEPS.index(step) + 1]:
        try:
            answers = json.loads((HOME / (".answer-" + key)).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        if answers != EXPECTED[key]:
            return False
    return True


def run(step):
    idx = STEPS.index(step)
    if idx and not verify(STEPS[idx - 1]):
        print("Complete the previous activity first.")
        return 1
    activity = {"policy": policy, "outcome": outcome, "coverage": coverage}[step]
    answers = activity(*review())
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
            if run(step) or not verify(step):
                return 1
        print("All three checks passed. This was a synthetic review.")
        return 0
    print("Run lab.py with policy, outcome or coverage, or omit the argument to try all three.")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (KeyboardInterrupt, EOFError):
        sys.exit("Stopped. Run the same activity to resume.")
    except (ValueError, OSError, KeyError, csv.Error) as exc:
        sys.exit(f"Could not complete the exercise. {exc}")
