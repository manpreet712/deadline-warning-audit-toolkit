# Check a deadline with one k6 run

Use this check when a request has to finish within a fixed time **from its planned arrival**. It compares HTTP duration and time from scheduled arrival to response receipt for the same requests. One instrumented run is enough. You do not need a cluster, spare capacity, an action log or a second policy.

## Try four requests offline

From the root of the current source checkout, use Python 3.11 or later. The sample needs only the standard library.

```sh
python3 -B audit_k6.py --single
python3 -B audit_k6.py --single --json
python3 -B audit_k6.py --single --markdown
```

[Preview the report](summary.md). All four HTTP exchanges finished within 250 ms. Slot **b** was due at 150 ms. The client waited 400 ms before sending it and received the response at 552 ms. The HTTP exchange took 0.908 ms, but the scheduled delay was **552 − 150 = 402 ms**. The scheduled clock catches one miss.

The [plan](plan.json) and [trimmed points](raw.ndjson) come from a single loopback run with k6 v2.4.0 on macOS. The extract keeps the measured values and required tags, replaces the run name and omits URLs, absolute times and machine details. Replaying the full export gave the same counts and maxima. The delay was deliberate. The example says nothing about the frequency of delays in production.

## Capture a fresh example

With k6 installed, choose a new directory and run the following from the toolkit root.

```sh
python3 -B examples/k6/local_capture.py --single ../my-k6-run
python3 -B audit_k6.py --single ../my-k6-run
```

The [helper](../local_capture.py) writes the plan before the run, starts a temporary server on 127.0.0.1, runs the [probe](../probe.js) once, then shuts down the server. Timings will vary. It preserves existing directories. The two output files belong together. Keep the untrimmed export private.

## Adapt a small test you control

[Import the reusable k6 module](../ADAPTER.md) to generate the tags and receipt points automatically. The steps below describe the data contract.

1. Before running, record the decision you would make today and where your deadline starts. If it starts at dispatch, the scheduled clock answers a different question. Keep that distinction in your [review record](../DECISION.md).
2. Create a private directory with a `plan.json` following [the example](plan.json). Pick a fresh run ID, a positive whole-millisecond deadline and the expected slots for each workload. Give each workload a group label for compatibility with the shared plan format. Use 1–64 letters, digits, hyphens or underscores for IDs. Names must be unique within their parent. Keep the plan independent of the records that arrive.
3. For each workload, fix the clock origin before work is due. Use one local k6 process. Never reset the origin to a late dispatch. Emit exactly one successful HTTP 200 exchange and one completion point per slot. Keep redirects, retries and unrelated HTTP traffic out of the capture. Use the four string tags below on **both** points. Omit `dwa_policy` in this mode.
4. Save the dedicated [k6 JSON stream](https://grafana.com/docs/k6/latest/results-output/real-time/json/) as `raw.ndjson` beside the plan. Confirm that k6 finished successfully. Keep the high-cardinality tags local. A summary file alone lacks the request pairs.
5. Run `python3 -B audit_k6.py --single ../my-k6-run --json` with your directory. Record the original decision, the two miss counts, and whether the comparison changed what you would measure or do.

| Tag | Value for slot b |
| --- | --- |
| `dwa_run` | `single-01` |
| `dwa_workload` | `pulse` |
| `dwa_slot` | `b` |
| `dwa_due_ms` | `150` |

Use the built-in [http_req_duration](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/) point with `status=200` and `expected_response=true`. At receipt, add a `dwa_completed_ms` Trend point with the elapsed milliseconds from the workload origin, rounded down. The checker subtracts `due_ms` once. Do not subtract it in the probe. Avoid early dispatch. The checker allows less than one millisecond for rounding. Planned arrivals and deadlines are limited to one day, receipts to two days.

## Interpret the result

A duration **at or above** the deadline counts as late. `scheduled_only_misses` counts requests that were late from planned arrival even though their HTTP duration was below the deadline. The gap can include time outside the HTTP exchange. The two clocks alone cannot identify its cause.

| Exit | Meaning |
| --- | --- |
| 0 | The comparison completed, even if it found late requests. |
| 2 | No score. Check the arguments, plan and capture before retrying. |

Missing, repeated, mismatched or invalid timing points prevent a score. A reported failure or [dropped iteration](https://grafana.com/docs/k6/latest/using-k6/scenarios/concepts/dropped-iterations/) also stops the comparison. Keep failed requests and timeouts in the record of the test. Never filter them away to obtain a score. The checker cannot detect work omitted from the plan or prove that the producer used the correct clock.

Try removing a whole slot in a temporary copy. This regression test verifies that three healthy survivors cannot stand in for four planned requests.

```sh
python3 -B -m unittest test_k6_single.SingleRunTest.test_missing_entire_slot_prevents_score_in_every_format -v
```

## Add a report to CI

The [repository workflow](../../../.github/workflows/verify.yml) uses the bundled synthetic example. For an approved team capture, run this step after a successful export. Set `DWA_RUN_DIR` to the directory containing the two files. Requiring the directory prevents accidental fallback to the example.

```yaml
- name: Summarize the measured k6 run
  shell: bash
  run: |
    python3 -B audit_k6.py --single "${DWA_RUN_DIR:?Set the capture directory}" --markdown >> "$GITHUB_STEP_SUMMARY"
```

The report contains aggregate numbers only. Check whether your team may share them before writing to a job summary. Keep raw data out of shared logs. The check provides timing evidence only. It makes no recommendation about scaling or deployment. For warning lead, intervention performance and cost, use the [three-copy audit](../README.md).

Manpreet Singh Sachdeva, independent researcher. OpenAI ChatGPT and Codex assisted with implementation, testing and documentation. Apache-2.0. No Grafana Labs affiliation is implied.
