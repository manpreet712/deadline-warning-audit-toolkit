# Deadline Warning Audit

A fast HTTP response can still miss a deadline if the request waited before dispatch. Compare the two clocks in a k6 capture, or review whether a capacity warning gave operators enough time to act.

**[Try the five-minute lab on Killercoda](https://killercoda.com/manpreet712/scenario/deadline-clocks)** · [Run the lab offline](https://github.com/manpreet712/deadline-warning-audit-toolkit/tree/killercoda/deadline-clocks) · [Share trial feedback](https://github.com/manpreet712/deadline-warning-audit-toolkit/issues/new?template=trial.yml)

## Try the GitHub Action

The [Deadline Warning Audit action](https://github.com/marketplace/actions/deadline-warning-audit) compares a scheduled deadline with HTTP duration. Try this pinned step in a Linux job with `permissions: {}`. The bundled capture needs no checkout or k6 installation.

```yaml
- name: Check four scheduled requests
  uses: manpreet712/deadline-warning-audit-action@1e564d48958cdece478d61f01fc6197758ef63ac # v1.0.0
  with:
    sample: 'true'
    max-misses: '1'
```

One scheduled miss meets this budget. A budget of zero fails the step. For a private run, replace `sample` with `capture` and point it to a workspace directory containing the plan and complete tagged export.

**[Capture fresh traffic with Grafana k6](examples/k6/REHEARSAL.md)** on a GitHub runner. Four loopback requests show how a delay before dispatch can cause a scheduled miss even when every HTTP duration is below 250 ms.

## Install the timing tools

In a virtual environment with Python 3.11 or newer, install the release wheel directly from GitHub. The tools use only the Python standard library at runtime. To install from a checkout instead, run `python3 -m pip install .` in the repository root.

```sh
python3 -m pip install --no-deps https://github.com/manpreet712/deadline-warning-audit-toolkit/releases/download/v1.1.0/deadline_warning_audit_toolkit-1.1.0-py3-none-any.whl
dwa-k6 --single
dwa-k6-init my-kit
dwa-k6-junit my-kit/single --max-misses 1 --junit review.xml
deadline-warning-audit
```

The four-request example has one scheduled miss. The budget of one passes. Try zero with a new XML path to see a failed test. The final command compares 120 matched workloads.

**[Add the timing check to your existing k6 script](examples/k6/ADAPTER.md)** using the exported `my-kit/deadline.js`. The module waits for each planned slot, tags the HTTP request and records the receipt. Keep the original schedule separate from the observed requests. Only fresh captures require Grafana k6.

## Check a Grafana k6 deadline

Can a 2 ms HTTP response miss a 250 ms deadline? In the browser lab, inspect a recorded run and decide whether to trust a report with missing requests.

**[Check a single k6 run](examples/k6/single/README.md)** with Python 3.11 or later. Start with four recorded requests from a local test. One waited 400 ms before dispatch. Which clock catches the delay?

```sh
python3 -B audit_k6.py --single
```

[Preview the CI summary](examples/k6/single/summary.md) or use your own predeclared schedule and tagged k6 export. This mode needs no policy comparison or action log. An incomplete capture receives no score.

For a [three-copy comparison](examples/k6/README.md), run `python3 -B audit_k6.py`. The original sample has twelve successful HTTP responses under 2 ms. Three requests still missed a 250 ms deadline measured from scheduled arrival. Both replays work offline. Generating a new capture requires k6.

**[Check a scheduled-miss budget in GitLab CI or Jenkins](examples/k6/single/JUNIT.md)**. A scheduled miss can fail the test even when every HTTP request succeeds.

See the [security policy](SECURITY.md) for handling k6 captures in CI and reporting a concern privately.

## Try one workload

Compare three policies on matching requests. The control leaves capacity unchanged and fixes the reference time. The reactive policy uses released work to start a spare. The upstream policy also sees queued demand before release.

Use Python 3.11 or newer from the repository root. No packages, network access, credentials or containers are needed.

```sh
python3 -I -B audit.py --requests examples/small-requests.csv --actions examples/small-actions.csv
python3 -I -B audit.py
python3 -I -B audit.py --json
python3 -B -m unittest -v
```

In the small example, 45 requests ran under each policy. The control missed 24 deadlines, the reactive policy missed 12 and the upstream policy missed none. Should the team enable automatic routing?

| Upstream observation | Measured | Target | Result |
| --- | ---: | ---: | --- |
| Warning lead | 2.598 s | At least 2 s | Pass |
| Preparation time | 2.344 s | At most 0.750 s | Fail |
| First send lead | 0.197 s | At least 0.500 s | Fail |

The upstream copy eliminated all misses in this example. The timing results still call for a review of startup and dispatch. One workload is insufficient to judge coverage, so the group report displays n/a for the warning and joint rates.

## Recount the complete example

The default command uses 120 matched workload triplets with 5,400 scheduled requests per policy. Each request is classified by whether its response took at least three seconds from its scheduled arrival.

| Reactive outcome | Upstream on time | Upstream missed |
| --- | ---: | ---: |
| On time | 4,402 | 28 |
| Missed | 429 | 541 |

The upstream policy reduced the count from 970 to 569. The 401 net improvement includes 28 regressions. Among 72 workloads with misses in the untreated copy, only 26 met both lead targets. Measuring from the later deadline instead would count 45. No start met the 750 ms preparation budget. Occupied worker time rose 26.9%, and all 180 stops were verified.

The example uses synthetic HTTP traffic and actual container starts and stops. The result is specific to these workloads and limits. A positive change in the miss count alone cannot qualify an action for deployment.

## Apply it to your own load test

1. Fill out the [decision worksheet](WORKSHEET.md) before examining results.
2. Export matched requests and action times using the [recording guide](GUIDE.md). Keep workloads with no warning, no route or a canceled start.
3. Run `python3 -I -B audit.py --requests requests.csv --actions actions.csv --json`. Inspect group results, including false starts, false routes and verified stops.
4. Record the decision, the weakest group and the change needed before the next trial.

## Share a trial result

Which clock matched your deadline, and could you measure it? [Open the optional feedback form](https://github.com/manpreet712/deadline-warning-audit-toolkit/issues/new?template=trial.yml) to report a result, a disagreement or a blocker. An unchanged decision is useful too.

GitHub issues are public. Keep real records private and use synthetic examples for any reproduction. The form distinguishes a practice run from first or repeat use on your own inputs.

## Project

Manpreet Singh Sachdeva, independent researcher. AI tools assisted implementation, analysis, verification and documentation. The examples are independent research. No third-party endorsement or production deployment is claimed.

[Apache-2.0](LICENSE) · [Citation](CITATION.cff) · [Release notes](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)
