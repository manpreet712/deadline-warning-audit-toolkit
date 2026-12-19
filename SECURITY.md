# Deadline Warning Audit security policy

The supported toolkit release is [v1.1.0](https://github.com/manpreet712/deadline-warning-audit-toolkit/releases/tag/v1.1.0).

## Report privately

[Report a vulnerability to the toolkit maintainer](https://github.com/manpreet712/deadline-warning-audit-toolkit/security/advisories/new). Include the version, affected command, expected behavior and potential impact. Use synthetic inputs. Omit credentials, real endpoints and private links. Public issues and trial forms are visible to everyone.

## Audit a k6 capture in CI

- Keep load generation separate from offline replay. Run fresh captures only against authorized targets. The audit job needs no service credentials or deployment access. Grant only `contents: read` if a checkout is needed. Pin actions to reviewed full commit SHAs.
- Keep raw exports private. URLs and metric tags may identify services or requests. Restrict access to logs and review aggregate counts, thresholds and timing data before sharing reports.
- Fix the schedule and miss budget before the run. Check that k6 completed successfully and that the plan covers every intended request. Reconstructing a schedule from recorded responses can hide missing work.
- Preserve the exit code from `dwa-k6-junit`. Exit 1 means the budget was exceeded and exit 2 means the comparison produced no usable score. A successful report-only replay can still contain deadline misses.
