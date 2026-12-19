# Which clock did the load test use?

For one instrumented run, [start with the timing-only audit](single/README.md). This page covers the three-copy comparison with an action record.

A performance engineer sees twelve successful HTTP responses under 2 ms. The service promises a 250 ms deadline starting when each job was scheduled. Would you accept the result?

## Reproduce the measurement

Use Python 3.11 or newer in the toolkit root. The captured sample runs offline with the standard library.

```sh
python3 -B audit_k6.py
python3 -B audit_k6.py --json
python3 -B -m unittest test_audit_k6 -v
```

The sample contains four planned slots in each of three copies. All copies use the same loopback service. They perform no scaling. Before dispatching slot b in each copy, the client sleeps for 400 ms. The server responds quickly.

| Copy | HTTP duration for b | Arrival due | Response received | Elapsed from schedule |
| --- | ---: | ---: | ---: | ---: |
| Control | 0.567 ms | 150 ms | 551 ms | 401 ms |
| Reactive | 1.382 ms | 150 ms | 553 ms | 403 ms |
| Upstream | 0.661 ms | 150 ms | 551 ms | 401 ms |

HTTP duration reached or exceeded the deadline on **0 of 12** requests. Elapsed time from scheduled arrival reached the deadline on **3 of 12**. These are three repetitions of one injected delay. The same configuration runs in every copy to isolate the clock choice. The exercise measures neither scaling efficacy nor the frequency of this problem in production. With one workload and no starts, the policy gates are unscored.

**Decision for the rehearsal.** If the objective starts at scheduled arrival, retain the HTTP chart for diagnosis and add a schedule-to-receipt check to the test. If the objective intentionally starts later, document its boundary and track wait time separately.

## Repeat on loopback

Optional. With Grafana k6 installed, run this from the toolkit root. Choose a fresh directory outside the checkout.

```sh
python3 -B examples/k6/local_capture.py ../my-local-run
python3 -B audit_k6.py ../my-local-run
```

The helper starts a temporary HTTP server on 127.0.0.1, runs a fixed one-user script and closes the server. There is no external target option. It writes the plan before running, tags every request, disables k6 usage reporting and keeps the full export in the new directory. Local timing can vary. Keep raw exports private. The included extract came from Grafana k6 v2.4.0 on macOS. Only relevant points, timing values and test tags remain. The sample substitutes a neutral run name and omits clock dates, host details and URLs. The original and trimmed reports agreed.

## Use a small test you control

1. Choose the deadline and create a fresh run ID before executing. Keep the planned slots independent of the output. Use [plan.json](sample/plan.json) as the contract. Workload and slot identify a job. Use opaque names of 1–64 ASCII letters, digits, hyphens or underscores. All three copies must run the same work.
2. Record one dedicated k6 JSON line stream. In each workload and copy, start the relative clock at the planned origin. In a real scheduler keep this origin fixed even if dispatch starts late. Use the [reusable module](ADAPTER.md) as shown in [probe.js](probe.js) to attach the five tags. Emit one tagged http_req_duration and one custom dwa_completed_ms point at receipt for each slot. The receipt is the elapsed time from the **origin**, floored to whole milliseconds. The checker subtracts due_ms. A duration at the deadline counts as a miss. Use nonnegative millisecond arrivals up to one day and receipts up to two days. The timing check allows less than 1 ms for rounding. Avoid early sends.
3. Keep exactly one successful HTTP 200 exchange per slot, with expected_response=true, no other HTTP calls, redirects or retries. Record unsuccessful runs separately. Use one local process and local JSON output for these small trials. Per-slot tags can create expensive time series in shared monitoring systems. Do not upload these metrics. A standard summary, a generic k6 run or a distributed clock is insufficient.
4. Supply [actions.csv](sample/actions.csv) from separate instrumentation. Add run as the first field to the [toolkit action format](../../GUIDE.md). Use nanoseconds relative to the matching copy's origin. Keep the control untreated. An empty action row means an observed absence of a start. It cannot stand for a missing log. The default warning, send and readiness targets remain 2,000, 500 and 750 ms. Keep them only if appropriate. The sample changes just the request deadline.
5. Put plan.json, actions.csv and raw.ndjson in a private directory and run `python3 -B audit_k6.py PATH --json`. Confirm the producer finished normally. On missing or invalid input the command returns 2 without a score. Never drop a timeout to claim a pass. Exit 0 indicates valid computation. It grants no deployment authority.

The validation checks identity and completeness against the supplied plan. It cannot prove original intent, correct clocks, equal work, truthful action records, or missing traffic excluded from the plan itself. Use the same origin across instruments and account for measurement resolution near a boundary.

## Challenge the result

Run `python3 -B -m unittest test_audit_k6.BridgeTest.test_common_omission_withholds_cli_score -v`. This removes slot b from every copy in a temporary file. A join of surviving rows alone would retain nine healthy requests. The independent plan requires twelve. The checker rejects the run.

For a real review, [Slack’s May 2020 technical account](https://slack.engineering/a-terrible-horrible-no-good-very-bad-day-at-slack/) describes how stale load-balancer state prevented new backends from taking traffic. Ask which evidence proves readiness, first dispatch and actual receipt at the spare. This toolkit's first-send field documents dispatch only. The public incident motivates that question. Its timeline supplies no matching untreated run for this audit. No Slack use or endorsement is implied.

## Sources and authorship

[Grafana k6 metrics](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/) · [JSON points](https://grafana.com/docs/k6/latest/results-output/real-time/json/) · [Execution clock](https://grafana.com/docs/k6/latest/javascript-api/k6-execution/) · [Dropped iterations](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/dropped-iterations/)

Manpreet Singh Sachdeva, independent researcher. OpenAI ChatGPT and Codex assisted with design, implementation, testing and documentation. Apache-2.0. No affiliation with Grafana Labs is implied.

Use the [private decision record](DECISION.md) to document what an engineer chose before and after the comparison.
