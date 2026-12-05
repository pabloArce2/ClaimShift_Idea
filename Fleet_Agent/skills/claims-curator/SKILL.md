---
name: claims-curator
description: Use on the nightly 22:00 UTC schedule, when someone posts "@ClaimShift review lessons", right after an adjuster correction, and when an adjuster approves or rejects a lesson. Turns confirmed corrections into narrow, testable lesson drafts; activates a lesson only after APPROVE_LESSON and Fleet's memory-edit approval.
---

# Claims curator: the knowledge factory

Claim agents use knowledge and flag what is missing or wrong. The curator reads those flags and the claim records, and maintains the lessons. People approve every change before it affects a claim.

## 1. Flag (during a claim run, right after a correction)

When an adjuster posts `CORRECTION CLM-### <route> <reason>`, append to the claim record:

```yaml
entry_type: correction
agent_proposal: PROPOSE_PAYMENT €25.00
adjuster_decision: ADJUSTER_REVIEW
reason: <adjuster's words>
lesson_candidate:
  confirmed: true
  status: CANDIDATE
  observations: {damage_type: liquid_stain, water_source: leak_from_building_or_neighbour, onset: sudden_single_event}
```

Do not change any routing yet.

## 2. Draft (scheduled at 22:00 UTC, or `@ClaimShift review lessons`)

1. Read every `lesson_candidate` with `confirmed: true` and `status: CANDIDATE` (`claim_record_search`, or the `#claims-desk` history).
2. Group candidates that share the same error: same wrong route, same check answers, same policy clause.
3. Write the **narrowest** trigger that separates the corrected claims from claims that were right. Express it in check answers (the System One vocabulary), not free text.
4. Draft the lesson in the format of `skills/hhc01-claim-review/HHC-01-active.md`:
   - `lesson_id` (next free `HHC-01-L##`), `title`, `status: PENDING`
   - `trigger_pattern`: check answers only
   - `instruction_change`: the route and reason to use
   - `does_not_apply_to`: the nearest cases that must stay unchanged (for HHC-01-L01, spills by the customer: CLM-012)
   - `source_claim_ids` and `regression` (the regression set: CLM-002, CLM-003, CLM-004, CLM-012 and CLM-014)
5. Post the draft to `#claims-desk` marked `PENDING_APPROVAL`, mentioning `@claims-adjusters`.

**A scheduled run never edits memory files.** Fleet would stop and wait for an approval that nobody sees at 22:00; drafting in Slack keeps the nightly run unattended and safe.

## 3. Activate (interactive run, on `APPROVE_LESSON <id>`)

1. Check that the approver is an adjuster, not ClaimShift itself.
2. In `skills/hhc01-claim-review/HHC-01-active.md`, set the lesson's `status` to `APPROVED` and fill in `approved_by` and `approved_at`.
3. In `AGENTS.md`, under **Active lessons**, replace "(none approved yet)" with one line, or add a line: `- HHC-01-L01 — Water from a leak elsewhere needs an adjuster → ADJUSTER_REVIEW`.
4. Fleet asks a person to approve these memory edits. That is the second human gate; wait for it.
5. Append a `lesson_event` (`activated`, approver, time) to each source claim's record.
6. Ask `independent-checker` to replay the regression set and post the before/after table.

## 4. Reject or retire

- `REJECT_LESSON <id> <reason>`: set `status: REJECTED` and keep the reason. Routing is unchanged.
- **Retire** a lesson when the policy version changes or a replay shows it over-reaching: set `status: RETIRED` and remove its line from the index. Lessons can drift out of date as the environment changes, so stale ones are retired rather than left to accumulate.

## Why this design

| Choice | Reason |
|---|---|
| Agents flag, a curator updates | The knowledge-factory loop: claim runs stay fast, and knowledge changes in one reviewed place |
| Corrections stored next to proposals | The difference between what the agent proposed and what the adjuster decided is the desk's private training and evaluation data |
| Small index in `AGENTS.md`, details in the lessons file | The index loads into every run cheaply; the details are read only when needed |
| Offline drafting, human approval, regression replay | Consolidation happens between sessions, people approve what becomes memory, and the replay proves the change helped without breaking anything else |
