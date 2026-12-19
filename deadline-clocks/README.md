# Two clocks in a k6 load test

[Open the hosted lab](https://killercoda.com/manpreet712/scenario/deadline-clocks) · [Download the lesson collection](https://github.com/manpreet712/deadline-warning-audit-toolkit/archive/refs/heads/killercoda.zip) · [Toolkit](https://github.com/manpreet712/deadline-warning-audit-toolkit)

A five-minute practice scenario for SREs and performance engineers. Review 12 measurements, identify the requests a fast HTTP chart misses and test what happens when a whole slot vanishes. All assets are local. No k6 installation, cluster, account or network is required for the local replay.

## Run on your machine

From the root of the **killercoda** branch or the unpacked lesson directory, use Python 3.11 or newer.

```sh
python3 -B practice.py
```

The runner uses a fresh temporary directory. It prompts for one choice, a slot letter, a count and a final decision. Hints are available after each incorrect answer. Read [the worked answer](finish.md) after trying it.

## How it works

The [scenario manifest](index.json) copies six files into an Ubuntu session under /opt/dwa. The interactive script stores only the four accepted choices in that exercise directory. Each Check script recomputes whether that step and all preceding steps have correct saved answers. These checks are for practice. The script sends no data and runs no load generator. Killercoda controls its own platform activity records.

The [official creator setup](https://killercoda.com/creators/get-started) describes linking a repository and branch. Use the repository root, which has structure.json, and branch `killercoda`. The scenario slug is `deadline-clocks`. Publishing source alone does not activate hosted lessons. Keep keys and webhook settings out of this repository.

## Verify the package

```sh
python3 -B -m unittest test_lesson -v
```

The checks stage the declared assets in temporary directories, try both incomplete and correct sessions, and simulate the Check scripts when Bash is available. The [scenario intro](intro.md) and all steps are included. The bundled sample, audit.py and audit_k6.py come from [the public k6 example at 32b107e](https://github.com/manpreet712/deadline-warning-audit-toolkit/tree/32b107e4ec61f774b7e614b2068b3f309818a3b0). The test compares those files when the full toolkit checkout is available.

Manpreet Singh Sachdeva, independent researcher. OpenAI ChatGPT and Codex assisted with development, testing and documentation. Apache-2.0. The exercise is independent of Grafana Labs and Killercoda. No endorsement is implied.
