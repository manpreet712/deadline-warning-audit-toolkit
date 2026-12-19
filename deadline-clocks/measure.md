# Inspect the capture

The three runs reuse the same four slot letters. Each row is one planned request. The policy labels identify three copies. No spare capacity was enabled.

`python3 -B /opt/dwa/lab.py measure`{{exec}}

1. Subtract **Due** from **Receipt** on each row. Timestamps are relative to the start of that copy. Receipt times are rounded down to whole milliseconds.
2. A difference of 250 ms or more counts as late. Enter the late slot letter.
3. Count the late requests across all three copies and enter the count.

Select **Check** after both answers. If a rounded receipt appears equal to its due time, the exchange can still have taken a fraction of a millisecond.
