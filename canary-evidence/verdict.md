# Can one late result settle the comparison?

In a separate test, a retry recovers a candidate outcome. A control result is still missing. Replay two possible replies for that same candidate request.

The terminal shows the full range of **candidate failure rate minus control failure rate**, in percentage points. Negative values favor the candidate. Both versions use the same target traffic mix.

- **STOP** if even the lowest possible excess is above 0.5.
- **PROMOTE** if the highest possible excess is at most 0.5.
- **HOLD** if the missing result could change the answer.

`python3 -B /opt/canary/lab.py verdict`{{exec}}

Enter one verdict for a late failure, then another for a late success. Select **Check** after both answers. A pass applies only to this comparison.
