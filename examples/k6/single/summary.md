## k6 deadline audit · Bundled synthetic example

4 planned requests checked. A duration of 250 ms or more counts as late.

| Clock | Misses | Longest time (ms) |
| --- | ---: | ---: |
| HTTP duration | 0 | 3.158 |
| Scheduled arrival to receipt | 1 | 402 |

HTTP timing alone would overlook 1 late request.

Report only. A completed audit does not authorize a rollout.
