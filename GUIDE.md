# Recording and interpreting a warning audit

## Fix the clock before the run

Pick the workload groups, deadline and operating budgets first. Execute the same schedule and work sizes under a control and two active policies. Keep a stable request key across all three copies. Record a response for each request. Verify the join against the planned work count before export. Document incomplete runs and timeouts separately. The current format assumes every scheduled request has a measured response duration.

For each workload, find the earliest **scheduled arrival** of a request that missed its deadline under the untreated control. This is the reference onset for both active policies. It stays fixed when an intervention removes the miss. A workload with no control miss is clear.

| Measurement | Calculation |
| --- | --- |
| Response duration | Time of response receipt minus scheduled arrival |
| Warning lead | Reference onset minus warning time |
| Preparation time | Successful readiness probe time minus warning time |
| First send lead | Reference onset minus first actual send to the spare |
| Capacity held | Verified restoration time minus start request time |

Leads can be negative. A missing warning or send cannot pass a timing target. Do not fill gaps with zero. A clear workload contributes to the false-start and false-route denominators.

## CSV contract

Both inputs use UTF-8 with headers in the example order. Use integer nanoseconds throughout. Set a common local origin for each workload and express all its timestamps relative to that origin. Negative timestamps are allowed. Durations are nonnegative.

### [Requests](examples/small-requests.csv)

One row represents the same scheduled job in all three copies.

| Column | Definition |
| --- | --- |
| workload, slot | Opaque workload ID and request ID. The combination must be unique. |
| due_ns | Scheduled arrival relative to the workload origin. |
| control_ns, reactive_ns, upstream_ns | Elapsed time from scheduled arrival to response in each copy. Include any delay between schedule and actual send. |

### [Actions](examples/small-actions.csv)

Supply exactly two rows per workload, one per active policy, even if neither started a spare. The audit models one warning that triggers at most one spare per active copy. Every observed start in the example reached the readiness probe. If a startup fails to become ready, flag that failed run separately before scoring. Never drop it to obtain a pass.

| Column | Definition |
| --- | --- |
| workload, group | Same workload ID as in requests. Keep the same group across both policies. |
| policy | reactive or upstream |
| warning_ns | Decision timestamp. With no start, leave this and all subsequent columns empty. |
| ready_ns | Timestamp of the first successful work probe. |
| first_send_ns | Actual send time of the first job routed to the spare. Empty for an unused start. |
| occupied_ns | Elapsed time from start request through restoration, or observation end if restoration is unverified. |
| canceled | 1 for a cancellation, otherwise 0. Include its startup and occupancy. |
| stopped | 1 for verified restoration, otherwise 0. Investigate any discrepancy between starts and verified stops. |

The tool checks input structure and time ordering. It cannot detect a request omitted from every copy, prove equivalent work or authenticate the stop flag. Retain the original observations locally.

## Interpret the results

The bundled settings count elapsed times of at least 3,000 ms as misses. Warning lead must reach 2,000 ms. The joint check also requires first send lead of at least 500 ms. The preparation budget is 750 ms. Timing gates are evaluated separately per group.

* **Warning** requires at least 80% timely coverage on affected workloads and at most 10% starts on clear workloads.
* **Joint** requires both leads in at least 80% of affected workloads and routes on at most 10% of clear ones.
* **Readiness** requires the nearest-rank 95th percentile across all starts, including cancellations, to meet the preparation budget.

Warning and joint gates need at least five affected and five clear workloads in the group. Readiness requires a start. Insufficient evidence yields null in JSON. A pooled result can hide a failing group. In the example, the upstream policy routed on 3 of 48 clear workloads overall, all in A15, which had 3 of 12.

The expiry sensitivity shifts the reference by the deadline duration while keeping the same records. Changing the deadline itself reclassifies control misses. Run `python3 -I -B audit.py --warning-ms 750 --json` for a separate sensitivity check. Use `--help` for all four parameters. Document any post hoc changes.

Exit 0 means computation completed. Exit 2 means invalid or unreadable input. The program reports evidence for an operator to review. It never changes live capacity or authorizes a rollout.

## Example provenance

The release contains selected, normalized measurements from the Deadline Warning Audit v0.10 intervention study. The request table joins 16,200 synthetic HTTP observations into 5,400 triplets. The action table includes all 240 policy observations, including 60 without a start. The two small CSVs select workload A-00-10 from the larger files. They are a subset of the same study.

Two hosted virtual machines (A and B) each ran two worker CPU quotas (10 and 15 mean 0.10 and 0.15 CPU). Each group ran ten workload patterns in three blocks. The primary workers rotated roles. The reactive policy triggered when at least three extra jobs released within 500 ms represented at least 900 ms of work. The upstream policy also checked the first 500 ms of due times in the visible queue. It could fall back to the release rule.

Each spare was a local container. Health and a successful work probe preceded routing. The spare received the first eligible extra job and alternating eligible jobs thereafter. The harness stopped the spare after cancellation or drain and checked restoration. Time occupied includes startup and drain and is a capacity measure, not a currency estimate.

Workloads shared resources, so request counts describe matched outcomes. They are not independent statistical trials. The example does not estimate production effectiveness, compare against an always-on spare or establish a general startup time.
