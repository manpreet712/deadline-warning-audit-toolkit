# Which permissions count?

This application requires **all three participants** to hold permission for the same named read when the gateway checks it. The application adds this rule to its own delegation process.

Read the three digits from left to right. They represent the requester, planner and worker. A **1** means the participant holds the permission. A **0** means it is absent.

`python3 -B /opt/caiaf/lab.py policy`{{exec}}

Type **allow** or **deny** for the middle attempt. Press Enter, then select **Check** after the command finishes.
