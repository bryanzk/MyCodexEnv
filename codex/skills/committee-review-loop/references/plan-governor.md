# Plan Governor

Owner-specific addendum to `committee-review-loop` for reviewing plans. It is
not part of the DHF release: the owner-skill-routing skill tells an agent to
read it when the committee reviews a plan.

## Contract

- Admit each structured finding before it can drive a revision. Finding admission may result in `MITIGATE_IN_V1`, `MANUAL_CONTROL`, `ACCEPTED_RISK`, `DEFERRED`, `UNSUPPORTED`, `NEEDS_EVIDENCE`, `SCOPE_DECISION_REQUIRED`, or `SCOPE_REBASE_REQUIRED`.
- Treat `MANUAL_CONTROL`, `ACCEPTED_RISK`, `DEFERRED`, and `UNSUPPORTED` as legitimate outcomes; do not convert them into mandatory architecture merely to improve a score.
- Product-plan committees must include product or operations representation alongside the relevant engineering and risk perspectives.
- After the same unresolved category repeats for two rounds, run a simplification review before any further revision.
- The blind final reviewer must not receive prior history or scores, but must receive the current scope envelope so the review remains scoped.
- Structured admission checks declared-contract consistency only. Internally consistent but semantically wrong scope, evidence, or manual-control labels remain reviewer/user challenges.
