# Deadline Warning Audit

A fast HTTP response can still miss a deadline when a request waits before dispatch. Compare HTTP duration and time from scheduled arrival to response receipt for the same requests. A separate report compares capacity policies against an untreated control.

## Try the bundled offline examples

After installation, run these commands in a working directory with space for a new folder and a new XML report. Python 3.11 or later is required. The offline reports have no runtime dependencies outside the standard library.

```sh
dwa-k6 --single
dwa-k6-init my-kit
dwa-k6-junit my-kit/single --max-misses 1 --junit review.xml
deadline-warning-audit
```

All four HTTP exchanges finish within 250 ms. One request takes 402 ms from scheduled arrival. The budget of one passes. A budget of zero with a fresh XML path produces a test failure and exit 1. An incomplete capture yields no score and exit 2. The final command compares 120 matched workloads.

## Use your own test

[Add the local k6 module](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/examples/k6/ADAPTER.md) from `my-kit/deadline.js` to an existing small script. Declare expected slots before the run. Keep raw exports private. Fresh captures require Grafana k6. Replays use the recorded data alone. This toolkit reports timing evidence and makes no deployment decisions.

[Source and recording guides](https://github.com/manpreet712/deadline-warning-audit-toolkit) · [JUnit, GitLab CI and Jenkins](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/examples/k6/single/JUNIT.md) · [Release history](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/CHANGELOG.md)

Independent work by Manpreet Singh Sachdeva with AI assistance in implementation, analysis, testing and documentation. Apache-2.0. No Grafana affiliation or endorsement is implied.
