# Deadline Warning Audit

A capacity policy can prevent missed deadlines and still give operators too little time to act. This toolkit measures those outcomes separately, using an untreated copy of each workload to keep the reference time fixed.

Run an offline comparison of three policies on matching requests. The control leaves capacity unchanged. The reactive policy uses released work to start a spare. The upstream policy also sees queued demand before release.

## Check a Grafana k6 deadline

**[Try the five-minute lab on Killercoda](https://killercoda.com/manpreet712/scenario/deadline-clocks)**

Can a 2 ms HTTP response miss a 250 ms deadline? Inspect a recorded k6 run in your browser, then decide whether to trust a report with missing requests. No local setup is required.

**[Check a single k6 run](examples/k6/single/README.md)** with Python 3.11 or later. Start with four recorded requests from a local test. One waited 400 ms before dispatch. Which clock catches the delay?

```sh
python3 -B audit_k6.py --single
```

[Preview the CI summary](examples/k6/single/summary.md) or use your own predeclared schedule and tagged k6 export. This mode needs no policy comparison or action log. An incomplete capture receives no score.

For a [three-copy comparison](examples/k6/README.md), run `python3 -B audit_k6.py`. The original sample has twelve successful HTTP responses under 2 ms. Three requests still missed a 250 ms deadline measured from scheduled arrival. Both replays work offline. Generating a new capture requires k6.

## Try one workload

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

## Project

Manpreet Singh Sachdeva, independent researcher. AI tools assisted implementation, analysis, verification and documentation. The examples are independent research. No third-party endorsement or production deployment is claimed.

[Apache-2.0](LICENSE) · [Citation](CITATION.cff) · [Release notes](CHANGELOG.md) · [Feedback](CONTRIBUTING.md)
