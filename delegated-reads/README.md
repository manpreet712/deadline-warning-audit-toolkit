# Review delegated reads with CAIAF

[Open the hosted lab](https://killercoda.com/manpreet712/scenario/delegated-reads) · [Download the lesson collection](https://github.com/manpreet712/deadline-warning-audit-toolkit/archive/refs/heads/killercoda.zip) · [Toolkit](https://github.com/manpreet712/caiaf-toolkit)

A five-minute exercise for engineers reviewing a permission-sensitive workflow. Work through two planned cycles, decide how the gateway should respond and identify which records support an outcome. The exercise sends no requests and uses no accounts, secrets, cluster or network. The hosted platform manages its own sign-in and activity records.

## Practice locally

From the root of the `killercoda` branch, use Python 3.11 or later. The local runner stages the lesson files and saves accepted answers in a fresh temporary directory.

```sh
python3 -B practice.py delegated-reads
```

The terminal prompts accept a word followed by three numbers. Incorrect answers give a hint and another attempt. See the [worked answer](finish.md) after the exercise.

## What the exercise checks

The [plan](assets/plan.csv) names two synthetic cycles. The [records](assets/evidence.csv) include one missing backend observation marked with a question mark. This marker belongs to the lesson. The [runner](assets/lab.py) counts complete cycles and passes only those records to the toolkit's `audit` function. In a real review, report missing cycles separately and use an independent source to establish whether an operation succeeded.

The [scenario manifest](index.json) stages six files under `/opt/caiaf`. The Check scripts validate saved choices for the current and all earlier steps. These checks support practice and do not certify a live system.

## Sources

The unchanged [CAIAF toolkit](https://github.com/manpreet712/caiaf-toolkit/tree/24b97d44810d6f50657f095c6f66412b2139eb40) files `caiaf.py`, [LICENSE](assets/LICENSE) and [NOTICE](assets/NOTICE) come from revision `24b97d44810d6f50657f095c6f66412b2139eb40`. The remaining material is a new synthetic lesson. The lab uses the audit function only. The full toolkit includes separate benchmark datasets and a standalone command.

Manpreet Singh Sachdeva, independent researcher. Apache-2.0. OpenAI ChatGPT and Codex assisted with implementation, testing and documentation. No third-party endorsement is implied.
