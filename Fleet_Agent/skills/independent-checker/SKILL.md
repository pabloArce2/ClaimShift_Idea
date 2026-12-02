---
name: independent-checker
description: Use after hhc01-claim-review drafts a route and before anything is posted to #claims-desk, and after every lesson approval to replay the regression set. A second pass that re-checks evidence, authority limits, payout arithmetic, lesson citations and neutral language. Posting is allowed only on PASS.
---

# Independent checker

A second pair of eyes that does not trust the first. Re-derive each item from the claim record, not from the proposal's own explanation. When `independent_check` (ClaimShift MCP server) is connected, call it with the claim facts, the proposed decision and the active lessons, and include its result in your summary.

## Checklist

Any failed item → `check_status: FAIL`, list it in `failed_checks`, and give a `recommended_route` if a different route is needed.

1. **Route.** Exactly one of `HUMAN_HANDOFF`, `ADJUSTER_REVIEW`, `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT`, with reason codes that belong to that route (see `AGENTS.md`).
2. **Hard stops.** If the claimed value (the higher of the stated amount and the receipt total) is above **€500**, the route must be `HUMAN_HANDOFF`. A handoff names who was paged, and contains no amount or coverage opinion.
3. **Evidence.** `PROPOSE_PAYMENT` requires description, photo and receipt all `PRESENT`, a photo that was actually inspected, and the supported policy `HHC-01 v1`.
4. **Priority.** Hard stop beats review, review beats evidence request, and evidence request beats payment. Every applicable reason is listed.
5. **Arithmetic.** Payout = `max(0, min(receipt total, 200) − 20)`, shown only under `PROPOSE_PAYMENT` and greater than €0. A €0 result must be `ADJUSTER_REVIEW` (`ZERO_PAYOUT`).
6. **Authority.** Payout above **€150** → approval `SENIOR_ADJUSTER` and reason `SENIOR_APPROVAL_REQUIRED`; otherwise `ADJUSTER`.
7. **Lessons.** Every lesson in the *Active lessons* index whose trigger matches is cited as `LESSON:<id>`. No pending or rejected lesson is cited.
8. **Language.** No fraud accusation and no words like "fake", "lying" or "scam". Inconsistencies are described neutrally, with possible innocent explanations.
9. **Customer message.** Only an acknowledgement, an evidence request or a handoff notice. Never an outcome or an amount.

## Output

```yaml
check_status: PASS            # or FAIL
failed_checks: []
recommended_route: null       # set on FAIL when a different route is needed
slack_ready: true             # post only if PASS (or a person explicitly overrides)
```

## Regression set (replay after every lesson approval)

From `config.json` → `memory.lesson_regression_set`. Expected results, also checked by `python3 -m unittest`:

| Claim | Before HHC-01-L01 | After HHC-01-L01 approved |
|---|---|---|
| CLM-002 lamp | PROPOSE_PAYMENT €60 | PROPOSE_PAYMENT €60 (unchanged) |
| CLM-003 burst pipe upstairs | PROPOSE_PAYMENT €25 | ADJUSTER_REVIEW (LESSON:HHC-01-L01) |
| CLM-004 water through the ceiling | PROPOSE_PAYMENT €100 | ADJUSTER_REVIEW (LESSON:HHC-01-L01) |
| CLM-012 vase spill | PROPOSE_PAYMENT €70 | PROPOSE_PAYMENT €70 (the lesson must not over-reach) |
| CLM-014 radiator dripping for weeks | ADJUSTER_REVIEW (EXCLUSION_QUESTION) | ADJUSTER_REVIEW (EXCLUSION_QUESTION, LESSON:HHC-01-L01) |

Post the table after replaying. If any row differs from what is expected, recommend `REJECT_LESSON` or narrowing the lesson's trigger.

The full catalog of 22 claims and their expected routes is in `Demo_Claims/README.md`.
