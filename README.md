# SRE practice labs

Choose a decision you need to make. Each five-minute lab uses synthetic records, gives a hint after a wrong answer and ends with a worked review. The labs are independent. Start anywhere.

| Question | Interactive lab | Source and offline notes |
| --- | --- | --- |
| Can a fast HTTP response still miss a deadline? | [Replay a k6 trace](https://killercoda.com/manpreet712/scenario/deadline-clocks) | [Deadline Warning Audit](deadline-clocks/README.md) |
| What does a gateway denial prove about a delegated read? | [Review a permission change](https://killercoda.com/manpreet712/scenario/delegated-reads) | [CAIAF](delegated-reads/README.md) |
| Would another lookup change a rollout decision? | [Investigate a canary](https://killercoda.com/manpreet712/scenario/canary-evidence) | [Canary Evidence](canary-evidence/README.md) |

## Run offline

From this `killercoda` branch, run any one command with Python 3.11 or later. The scripts use the standard library. You need no account, network connection, cluster or credentials for the offline exercise.

```sh
python3 -B practice.py deadline-clocks
python3 -B practice.py delegated-reads
python3 -B practice.py canary-evidence
```

Each run stages the files in a new temporary directory. Closing the exercise removes its local answers. The scripts make no network calls. For the hosted experience, Killercoda manages the session.

## Maintain the lessons

[structure.json](structure.json) lists the published lessons in order. Each directory contains a scenario manifest, a copy of its required assets, three verification scripts and a worked answer. Run `python3 -B -m unittest discover -v` from this directory to check the lessons and the bundled deadline examples. Bash is needed for the platform script tests.

This branch hosts the lesson collection. Follow the current toolkit documentation for new measurements and releases.

- [Deadline Warning Audit](https://github.com/manpreet712/deadline-warning-audit-toolkit/tree/main)
- [CAIAF](https://github.com/manpreet712/caiaf-toolkit)
- [Canary Evidence Toolkit](https://github.com/manpreet712/canary-evidence-toolkit)

Manpreet Singh Sachdeva, independent researcher. OpenAI ChatGPT and Codex assisted with development, testing and documentation. [Apache-2.0](LICENSE).
