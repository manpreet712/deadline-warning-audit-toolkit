# Can a canary pass with missing telemetry?

[Open the hosted lab](https://killercoda.com/manpreet712/scenario/canary-evidence) · [Download the lesson collection](https://github.com/manpreet712/deadline-warning-audit-toolkit/archive/refs/heads/killercoda.zip) · [Toolkit](https://github.com/manpreet712/canary-evidence-toolkit)

A five-minute offline review for release engineers and SREs. Learn to separate a gap in traffic coverage from a missing result, interpret a late response and decide whether four extra reads can settle a rollout question.

## Try it locally

From the root of the `killercoda` branch, use Python 3.11 or later with the standard library.

```sh
python3 -B practice.py canary-evidence
```

The [scenario manifest](index.json) maps the files in `assets` into an Ubuntu sandbox at `/opt/canary`. The local runner stages the same files in a temporary folder. Each Check script verifies the saved choices for the current and preceding steps. The exercise stores only the four correct choices in its working directory. It uses synthetic examples, performs no network calls and has no deployment controls. Killercoda manages its own platform activity records.

The [worked review](finish.md) explains the decisions. To compare a completed rollout privately, see the [toolkit guide](https://github.com/manpreet712/canary-evidence-toolkit/tree/main/examples/ci).

## Source and license

The evaluator modules in `canary_evidence`, the two fleet windows in `examples/coverage` and the three cases in `canary_evidence/samples` are copied unchanged from [Canary Evidence Toolkit commit 7102cec](https://github.com/manpreet712/canary-evidence-toolkit/tree/7102cece534fbff12ad6b6ee4276103e1fb022e6). See [LICENSE](assets/LICENSE) and [NOTICE](assets/NOTICE).

Manpreet Singh Sachdeva, independent researcher. OpenAI ChatGPT and Codex assisted with implementation, testing and documentation. Apache-2.0.
