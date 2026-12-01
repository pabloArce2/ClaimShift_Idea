---
name: claims-curator
description: Use on scheduled review or after a confirmed adjuster correction. Draft reusable lessons from corrections; never activate without human approval.
---

# Claims curator (knowledge factory)

## When to use

- Nightly or cron-triggered summary in `#claims-desk`
- Immediately after adjuster marks a correction `confirmed: true`
- When human runs `@ClaimShift review lessons`

## In-session: flag corrections

On adjuster correction, append to the claim SoR:

```yaml
lesson_candidate:
  source_claim_id: CLM-###
  agent_proposal: <outcome>
  adjuster_decision: <outcome>
  reason: <adjuster text>
  confirmed: true
  status: CANDIDATE
```

Do not change live routing until a lesson is **approved**.

## Nightly / batch steps

1. Read all `lesson_candidate` with `confirmed: true`.
2. Group by pattern (same error type, same policy clause).
3. Draft `lesson_draft` with:
   - `lesson_id` (e.g. `HHC-01-L01`)
   - `title`
   - `trigger_pattern` (observations + flags)
   - `instruction_change` (bullet for `hhc01-claim-review` or coordinator)
   - `source_claim_ids[]`
   - `regression_cases[]` (CLM-002, CLM-004)
4. Post to `#claims-desk` with status `PENDING_APPROVAL`.
5. Wait for human message: `APPROVE_LESSON HHC-01-L01` or `REJECT_LESSON HHC-01-L01 <reason>`.

## On approval

1. Append lesson to `Fleet_Agent/lessons/HHC-01-active.md` (or provide block for human to paste into Fleet).
2. Set `lesson_candidate.status: APPROVED` on source claims.
3. Log `activated_at` and approver name in SoR.
4. Remind coordinator to replay CLM-002 (must still pay) and CLM-004 (must apply lesson).

## On reject

Archive draft with reason; leave routing unchanged.

## Design rationale (course)

- Agents **flag** missing or wrong knowledge (Chase knowledge factory).
- Curator **updates** procedural memory; user agents do not self-edit skills mid-claim.
- Human approval gate before active memory (Nadella private evals / hill-climb; Anthropic dreaming consolidates offline, humans approve injection).