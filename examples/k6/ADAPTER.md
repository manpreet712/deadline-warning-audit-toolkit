# Measure scheduled arrivals in an existing k6 script

Use `deadline.js` with one local k6 process and a small, predeclared sequence of requests. It pairs the HTTP duration with a receipt time measured from the workload origin. The audit checks the pairs against your original schedule.

## Try the measurement locally

From a checkout, use `python3 export_k6.py my-kit` to create the same new directory as the installed command below. The two offline replays need only Python 3.11 or newer and the installed toolkit.

```sh
dwa-k6-init my-kit
dwa-k6 --single my-kit/single
dwa-k6 my-kit/sample
```

Expect one scheduled miss in four requests, then three in twelve, with zero HTTP duration misses. For a fresh rehearsal, install k6 separately and choose a new output directory.

```sh
python3 my-kit/local_capture.py --single my-run
dwa-k6 --single my-run --json
dwa-k6-junit my-run --max-misses 0 --junit my-review.xml
```

The helper starts its own loopback server and deliberately waits 400 ms on slot b. The budget check should exit 1. Actual timings vary. See [probe.js](probe.js) for the complete caller and [single/JUNIT.md](single/JUNIT.md) for GitLab and Jenkins examples. With a source checkout, replace `dwa-k6` and `dwa-k6-junit` with `python3 audit_k6.py` and `python3 k6_junit.py` respectively.

## Add the module to a test you control

Copy [deadline.js](deadline.js) beside your script. Before running, create a separate `plan.json` using [single/plan.json](single/plan.json) as the schema. Choose a fresh run ID and a positive deadline in whole milliseconds. Declare every expected request in advance. Use unique workload names and unique slot IDs per workload. IDs and groups take 1–64 ASCII letters, digits, hyphens or underscores. List slots in the order you intend to send them. Arrival offsets are whole milliseconds from zero to one day. The maximum deadline is one day.

For example, an existing synchronous GET to a local test server can keep its URL, timeout and tags. The following function assumes `url` is the existing test's local endpoint. Call it once from the test at the planned workload origin, before any queueing.

```js
import http from 'k6/http';
import { beginWorkload } from './deadline.js';

const plan = JSON.parse(open('./plan.json'));

export function checkWorkload(url) {
  const workload = plan.workloads[0];
  const measure = beginWorkload(plan.run, workload);
  for (const job of workload.slots) {
    const response = measure(job.slot, tags =>
      http.get(url, {timeout: '2s', redirects: 0, tags: {operation: 'read', ...tags}})
    );
    // Inspect the response here, after the receipt timestamp.
  }
}
```

- Keep one fixed origin per workload. The wrapper waits until the slot is due. A late call keeps all delay since the planned arrival. Resetting the origin at each dispatch hides queueing.
- Return one synchronous HTTP response immediately. Pass the supplied tags through unchanged. Keep postprocessing outside the callback. Disable retries and redirects. Exclude unrelated HTTP calls, parallel batches and distributed runs.
- The wrapper tags both points with `dwa_run`, `dwa_workload`, `dwa_slot` and `dwa_due_ms`. It records `dwa_completed_ms` as whole milliseconds since the origin, rounded down. The checker subtracts the planned offset once. Equality with the deadline counts as late.
- For a matched three-copy comparison, call `beginWorkload(plan.run, workload, policy)` separately for each of `control`, `reactive` and `upstream`. This adds `dwa_policy`. Supply independent action records as described in the [comparison guide](https://github.com/manpreet712/deadline-warning-audit-toolkit/blob/main/examples/k6/README.md).
- Save the full local k6 JSON stream with `--out json=raw.ndjson` alongside the unchanged plan. Use a fresh private directory. Keep high-cardinality tags and raw URLs out of shared telemetry. Verify k6 exited successfully before running an audit.

To run the optional end-to-end test from a checkout, set `DWA_K6_BIN` to the path to your local k6 executable.

```sh
DWA_K6_BIN="$(command -v k6)" python3 -B -m unittest test_k6_adapter -v
```

## Decide whether to trust a result

`dwa-k6 --single my-run` exits 0 after a valid calculation, even with misses. The separate JUnit command exits 1 when the scheduled miss count exceeds the declared budget. A missing receipt, duplicate request, wrong tag, failed exchange or reported dropped iteration invalidates the comparison. Expect exit 2 and no score. Preserve the original records. A plan drawn from surviving requests cannot reveal missing jobs.

Use [DECISION.md](DECISION.md) to record which timing boundary matters and whether the evidence changed a decision. These checks cannot establish how a scheduler defined its origin or whether the original plan included all work. A successful timing check alone gives no deployment approval.
