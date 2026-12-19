# What to tell the release manager

**A canary can pass this comparison with missing telemetry** when every possible value of the missing outcomes keeps the excess failure rate within the limit.

- **Coverage.** Window **B** had one assigned request to recover. Its missing result left the excess between 0 and 25 percentage points, so the verdict was HOLD. Window A needed a new test because no candidate request reached the required fleet.
- **Late result.** A candidate failure put the excess between 12.5 and 25 percentage points, so **STOP**. A success put it between −12.5 and 0, so **PROMOTE**. The unknown control outcome could change the number but could never reverse either verdict.
- **Budget.** The guard used **0** reads. Even four ideal replies could raise the lower bound only to −1/6 or lower the upper bound only to 1/6. The limit of 1/200 stays inside. Four actual lookups reduced the unknown count from ten to six and still left HOLD.

At your next review, identify the independent source of assignment counts. Which missing result would change your decision? Which would help only with diagnosis?

These bounds cover the recorded requests. Keep sample size, latency, absolute reliability and deployment approval separate.

[Canary Evidence Toolkit and sample report](https://github.com/manpreet712/canary-evidence-toolkit/tree/main/examples/ci)

[Share optional feedback on GitHub](https://github.com/manpreet712/canary-evidence-toolkit/issues/new?template=trial.yml) if a step was unclear or changed your decision. Issues are public. Use synthetic details only.
