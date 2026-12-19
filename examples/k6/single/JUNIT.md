# Test a scheduled deadline in CI

Suppose your test allows no requests to finish 250 ms or more after their planned arrival. A summary of HTTP durations can miss time spent waiting for dispatch. Set your allowed **number** of scheduled misses before looking at the results.

## Try the four-request example

With the installed toolkit, run `dwa-k6-init my-kit` and then `dwa-k6-junit my-kit/single --max-misses 0 --junit review.xml`. [The module guide](../ADAPTER.md) covers fresh captures.

From the source checkout, use Python 3.11 or later and a new output file.

```sh
mkdir -p local
python3 -B k6_junit.py examples/k6/single --max-misses 0 --junit local/deadline.xml
```

Expect **exit 1**. The deliberate delay makes the scheduled interval 402 ms for one of the four requests, although all HTTP durations stay below 250 ms. Open the XML to see a single failed test. Use [the two-clock report](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/examples/k6/single/README.md) to review the timings.

| Exit | JUnit result | What the comparison found |
| --- | --- | --- |
| 0 | Pass | The number of late requests is at or below the declared budget. |
| 1 | Failure | The number of late requests exceeds the budget. |
| 2 | Error when writable | No score. Check the paired capture, arguments and output path. |

The budget is an inclusive, nonnegative whole number. Exactly the deadline counts as late. The original `audit_k6.py --single` remains report-only. This additional command tests the budget. Neither command authorizes deployment.

## Use a capture of your own

Follow the [single-run recording instructions](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/examples/k6/single/README.md#adapt-a-small-test-you-control). Point the command at a directory containing the independent `plan.json` and matching tagged `raw.ndjson` from one successful k6 run. An ordinary summary lacks the required pairs. Missing slots, failed requests, reported drops or duplicated points prevent scoring even if the budget is generous.

Keep raw exports private. The XML includes aggregate counts, the deadline, the budget and evaluation time. Review whether those values may be shared. Use a new XML file per run. An invalid command or existing output path may leave no new report.

## GitLab CI and Jenkins

Run a separate test job in a clean checkout with Python 3.11 or later on a Unix runner. Start with synthetic data and keep deployment steps out of the trial. Expect a failed test and exit 1. To exercise a passing comparison on the same sample, rerun with a budget of one and a fresh XML path.

### GitLab CI

Use this example in a test pipeline. The [JUnit report](https://docs.gitlab.com/ci/testing/unit_test_reports/) supplies the test view. The command’s exit code determines the job result. GitLab uploads report artifacts even for failed jobs.

```yaml
check_deadline:
  stage: test
  script:
    - mkdir -p local
    - python3 -B k6_junit.py examples/k6/single --max-misses 0 --junit "local/deadline-$CI_JOB_ID.xml"
  artifacts:
    when: always
    reports:
      junit: "local/deadline-$CI_JOB_ID.xml"
```

### Jenkins

Place this stage within `stages` in a Declarative Pipeline with the source checked out on the agent. The [JUnit plugin](https://www.jenkins.io/doc/pipeline/steps/junit/) reads the report even if the shell step fails. Keep the nonzero exit visible.

```groovy
stage('Review deadline') {
    steps {
        sh 'mkdir -p local'
        sh 'python3 -B k6_junit.py examples/k6/single --max-misses 0 --junit "local/deadline-$BUILD_NUMBER.xml"'
    }
    post {
        always {
            junit testResults: "local/deadline-${env.BUILD_NUMBER}.xml", skipPublishingChecks: true
        }
    }
}
```

Collect only the current job’s XML. Run one comparison per job and keep real inputs out of shared pipelines unless explicitly authorized. The examples never upload raw inputs.

## Report an independent evaluation

Before running, privately record the decision you would make using your current tools. Start with a load test you control. Would HTTP duration alone have changed your decision? If you lack an independent schedule or cannot pair arrivals with receipts, describe that gap instead.

[Share a short observation](https://github.com/manpreet712/deadline-warning-audit-toolkit/issues/new?template=trial.yml) if you choose. Include the commit, where you ran the check, the expected and actual result, and what changed or stayed the same. Distinguish a supplied example from your own case and repeat use. Report any connection to the project in general terms. Negative results and blockers are welcome. Public reports should omit raw files, identifiers, employer details and private metrics.

OpenAI ChatGPT and Codex assisted with implementation, documentation and testing.
