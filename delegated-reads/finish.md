# One cycle verified, one unresolved

**The gateway should deny the middle read.** The planner lacks permission in both cycles. This application requires everyone in the chain to remain authorized.

| Observation | Supported conclusion |
| --- | --- |
| Amber, grants 111 → 101 → 111 | Two successful reads. The backend confirms no successful read during the denial. All three observations match the rule. |
| Blue, grants 111 → 101 → 111 | The gateway recorded a denial. The backend outcome for that attempt remains unknown. |

Report **one complete cycle out of two planned** and **zero differences in the complete cycle**. Keep blue unresolved until you recover the independent record. If you repeat the test, label it as a new cycle and preserve the original gap.

The answers were **deny**, **2**, **1**, **3**.

At your next design review, ask who can verify the outcome of a denied request independently of the gateway. Also check whether the application requires continued permission or grants authority for the life of a task.

This exercise evaluates synthetic observations against one application policy. It establishes no guarantee about a live cluster.

[CAIAF recording guide](https://github.com/manpreet712/caiaf-toolkit/blob/24b97d44810d6f50657f095c6f66412b2139eb40/GUIDE.md)

[Share optional feedback on GitHub](https://github.com/manpreet712/caiaf-toolkit/issues/new?template=trial.yml) if a step was unclear or changed your decision. Issues are public. Use synthetic details only.
