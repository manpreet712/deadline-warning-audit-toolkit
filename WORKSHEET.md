# Deadline Warning Audit worksheet

Copy this file for each policy and group. Use non-sensitive labels. Keep identifying records in your own environment.

## Before running the test

| Decision input | Record before comparing outcomes |
| --- | --- |
| Policy, group, revision and date | |
| Planned workloads and requests per copy | |
| How schedules, work size and completion are matched | |
| Untreated control and two active policies | |
| Deadline and clock origin | |
| Required warning lead and first send lead | |
| Maximum preparation p95 | |
| Minimum coverage and maximum false-start and false-route rates | |
| Limit on capacity held and regressions | |
| Evidence of successful restoration | |
| Handling of missing observations and failed starts | |

## After the run

| Observation | Count or measurement |
| --- | --- |
| Planned, matched and missing requests | |
| Affected and clear workloads | |
| Timely warnings and absent warnings among affected workloads | |
| Both leads met among affected workloads | |
| Starts and routes among clear workloads | |
| Improved, regressed, both missed and neither missed | |
| Readiness p95 and starts in budget | |
| Starts, unused starts, cancellations and verified stops | |
| Worker time held and change relative to reactive | |
| Groups with insufficient evidence or failed gates | |

## Decision record

- Which group limits the decision, and why?
- Which service improvement remains after counting regressions?
- Were all actions reversed and verified? Record exceptions.
- What changes if timing is measured from expiry? Label this as sensitivity analysis.
- Record the decision, responsible reviewer, evidence location and next test.
