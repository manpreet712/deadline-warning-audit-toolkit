# How a 0.567 ms HTTP request missed a 250 ms deadline

*Manpreet Singh Sachdeva*

In a [local load test](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/540037c0b3e4b36326cc7614865773e99e369de6/examples/k6/README.md), a job was due 150 ms after the first copy of the schedule began. It had to finish in under 250 ms, so a response at the 400 ms mark would already be late. The client received an HTTP 200 response at 551 ms. Grafana k6 reported a request duration of 0.567 ms.

Both measurements were right. The deadline had passed before the client sent the request.

I wanted to know whether the load test would catch a delay that happened entirely before the HTTP call. Then I tried a second check. Would the report still catch the problem if the record of every late request disappeared?

## Make one request late on purpose

The [probe](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/540037c0b3e4b36326cc7614865773e99e369de6/examples/k6/probe.js) runs one virtual user against a local HTTP server. It runs three copies of the same schedule in sequence. The script marks the start of each copy on the same k6 clock. Jobs are due 0, 150, 850 and 1,000 ms after that copy starts.

When the second job, slot `b`, comes due, the script sleeps for 400 ms before sending it. This pause is a positive control, a known miss that a working check must detect. The gap before the third job gives the client time to catch up. All three copies use the same pause and server configuration. The labels identify the copies. No scaling action takes place.

| Copy | HTTP duration for b | Receipt from copy start | Elapsed since due |
|---|---:|---:|---:|
| Control | 0.567 ms | 551 ms | 401 ms |
| Reactive | 1.382 ms | 553 ms | 403 ms |
| Upstream | 0.661 ms | 551 ms | 401 ms |

[Grafana’s k6 metric reference](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/) defines `http_req_duration` as the sum of sending the request, waiting for the response and receiving it. A slow first byte would show up in that metric. The pause before dispatch falls outside it.

Immediately after the HTTP call returns, the probe records the elapsed time as `dwa_completed_ms`, rounded down to whole milliseconds. Subtract the due time on the same clock. For the first copy, 551 minus 150 gives 401 ms, or 151 ms beyond budget.

## Replay the capture

From the root of the [Deadline Warning Audit repository](https://github.com/manpreet712/deadline-warning-audit-toolkit/tree/540037c0b3e4b36326cc7614865773e99e369de6), run the following with Python 3.11 or later. The saved capture works offline without installing k6.

```sh
python3 -B audit_k6.py
```

All twelve HTTP exchanges succeeded. The slowest took 1.382 ms. Measuring from scheduled arrival caught three misses, one per copy. Repeating the same injected fault tells us which check detected it. It gives us no estimate of how often a real scheduler falls behind.

## Remove the records for the late requests

Suppose a collector loses every record for slot `b`. Each copy still contains slots `a`, `c` and `d`. Join the copies on their surviving IDs and everything lines up. All nine remaining responses were on time. Even a check that compares the number of receipts across copies would pass.

Try the [omission test](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/540037c0b3e4b36326cc7614865773e99e369de6/test_audit_k6.py), which operates on a temporary copy.

```sh
python3 -B -m unittest test_audit_k6.BridgeTest.test_common_omission_withholds_cli_score -v
```

The test passes when the checker refuses to issue a score. The reason is in [the plan](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/540037c0b3e4b36326cc7614865773e99e369de6/examples/k6/sample/plan.json). Four slots across three copies require twelve HTTP duration points. The checker finds nine, exits with status 2 and leaves the JSON result empty. The missing records alone cannot tell us whether the jobs ran.

## Decide what counts before the run

For a job promised at a specific time, save the due times and job IDs before dispatch. Match each receipt to its planned job. Measure both times from the same origin within a run. Starting the timer at dispatch erases the wait you want to measure. In a small test, keep those per-job tags in the local export to avoid creating a monitoring series for every job.

Check coverage before calculating a success rate. Keep timeouts, failed requests and missing evidence visible as separate outcomes. This small replay requires exactly one successful exchange per slot. A system with retries needs a rule for matching several attempts to one scheduled job.

If your promise starts when the server accepts a request, instrument that boundary. If it starts when the job is due, keep the HTTP graph for diagnosis and test the scheduled deadline separately. Before you sign off, ask which graph would change if the client waited another second before sending anything.

[Try the five-minute exercise on Killercoda](https://killercoda.com/manpreet712/scenario/deadline-clocks).

---

*Disclosure. I used OpenAI ChatGPT and Codex to help draft this article and check the calculations against the recorded k6 sample.*
