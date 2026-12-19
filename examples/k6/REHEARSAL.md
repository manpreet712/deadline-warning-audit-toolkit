# Run a fresh Grafana k6 deadline check in GitHub Actions

Can an HTTP request finish quickly and still miss its deadline? [Rehearse k6 scheduled deadlines](../../.github/workflows/k6-rehearsal.yml) generates four synthetic requests and checks the timing of each against a schedule fixed before the run. The workflow runs only when requested.

## Try it on your fork

1. Open **Actions** in a fork that includes this workflow on its default branch. If Actions are disabled, review the workflow before enabling them.
2. Choose **Rehearse k6 scheduled deadlines**, then **Run workflow** on the default branch. The job takes no inputs and needs no deployment credentials or external test target.
3. Open the run summary and check the **Deadline Warning Audit** table. Also check the final step, which verifies the expected counts independently of the miss budget.

| Measurement | Expected |
| --- | ---: |
| Requests checked | 4 |
| Deadline from the plan | 250 ms |
| HTTP durations at or above the deadline | 0 |
| Scheduled arrivals to receipts at or above the deadline | 1 |
| Misses visible only from scheduled arrival | 1 |

The [probe](probe.js) deliberately waits 400 ms before sending request `b`. This wait is included in the scheduled interval. The HTTP clock starts later. The action allows one miss, so **PASS** means the result falls within this rehearsal's budget. A budget of zero fails on the same evidence. Real timings vary with runner load.

## How the workflow handles evidence

The job has read-only repository access. It uses [Grafana's setup action v1.3.0](https://github.com/grafana/setup-k6-action/blob/c47136d33d365efbeb9ae7266908b5dcf98cdece/action.yaml) to install [k6 v2.4.0](https://github.com/grafana/k6/releases/tag/v2.4.0). Setup requires network access. The [capture helper](local_capture.py) starts an HTTP server on the runner's loopback interface and sends test traffic only there.

The [Deadline Warning Audit action v1.0.0](https://github.com/manpreet712/deadline-warning-audit-action/releases/tag/v1.0.0) reads the new plan and tagged export locally. The workflow publishes aggregate results and omits raw artifacts. The action output `synthetic=false` means the files came from the workspace. The requests in this exercise are still synthetic.

If capture fails, the audit step does not run. Missing timing pairs or reported dropped iterations invalidate the comparison. Unexpected counts also fail the job, even if they fall within budget. Investigate the failed step before interpreting a result.

## Reproduce locally

From this repository's root with Python 3.11+ and k6 v2.4.0 on your path, choose a fresh capture directory.

```sh
mkdir -p local
python3 -I -B examples/k6/local_capture.py --single local/k6-window
python3 -B audit_k6.py --single local/k6-window --json
```

The local report describes timing. The workflow's separate miss budget determines whether the scored result passes. For your own test, use the [k6 timing module](ADAPTER.md), choose the budget before capture and keep raw exports private. A successful rehearsal demonstrates compatibility on a synthetic example. It does not establish production performance or Grafana endorsement.
