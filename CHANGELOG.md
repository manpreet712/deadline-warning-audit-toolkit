# Release history

## 1.1.0 — 2026-12-18

- Add a [reusable k6 module](examples/k6/ADAPTER.md) to pair scheduled slots with response receipts. The loopback probe uses the same module in both modes.
- Package the offline reports, synthetic data, module and local capture helper for Python 3.11+. Existing source commands still work.
- Add a scheduled-miss budget check with JUnit output and GitLab CI and Jenkins examples.
- Add a [single-run k6 timing audit](examples/k6/single/README.md) with an offline sample, optional loopback capture and Markdown CI report. The [three-copy comparison](examples/k6/README.md) remains the default.

## 1.0.0 — 2026-12-15

First public toolkit release. Recompute matched outcomes, warning and dispatch leads, readiness, restoration and occupied time. Includes a 45-request example, 120 matched workloads and a blank decision worksheet.

The software release number is separate from the study versions in the recording guide.
