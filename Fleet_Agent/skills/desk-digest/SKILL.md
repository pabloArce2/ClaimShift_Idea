---
name: desk-digest
description: Use on the weekday 07:00 UTC schedule (digest mode), on the 10:00, 13:00 and 16:00 UTC schedules (watchdog mode), and when someone posts "@ClaimShift digest". Summarises the desk for the claims ops lead and re-pages any hard-stop claim that nobody has taken over.
---

# Desk digest and handoff watchdog

The desk coordinates through the shared claim record instead of status meetings. Each morning ClaimShift posts what changed, what is waiting, and where people disagreed with it.

## Digest mode (07:00 UTC weekdays, or `@ClaimShift digest`)

Read the claim records changed in the last 24 hours (`claim_record_search`) and the `#claims-desk` history, then post **one** message mentioning `@claims-ops-lead`:

```text
*ClaimShift desk digest · Tue 2 Dec 2026*
New claims: 9 · HUMAN_HANDOFF 2 · ADJUSTER_REVIEW 3 · REQUEST_EVIDENCE 2 · PROPOSE_PAYMENT 2
Waiting on people: 2 payments to approve (1 senior) · 1 handoff not taken over (CLM-005, 3 h)
Overrides yesterday: 1 (CLM-003: proposed PROPOSE_PAYMENT €25, decided ADJUSTER_REVIEW)
Lessons: HHC-01-L01 PENDING_APPROVAL since 22:00
Desk health (7 days): first response 2 min median · override rate 11% · evidence requests 22% · payout formula errors 0
```

Rules:

- Counts come from the claim records, never from estimates. If a number is unavailable, write `n/a`.
- Name claims by ID only, with no customer details.
- **Override rate** = adjuster decisions that differ from ClaimShift's proposal ÷ decided claims. A rising rate is the first sign a lesson is needed or a lesson is wrong.

## Watchdog mode (10:00, 13:00, 16:00 UTC weekdays)

1. Find every `handoff` entry without a later `TAKEOVER` or `RETURN_TO_AGENT`.
2. For each one older than **4 hours**, reply in its thread mentioning `@claims-oncall`, and send `@claims-ops-lead` a private message: "CLM-### has waited N h for a person (reason: HIGH_VALUE)."
3. Append a `handoff` entry with `repaged_at` to the claim record, so the next run does not page twice within the same window.
4. If nothing is overdue, post nothing.

## Never

- Approve, finalize or re-route a claim from this skill.
- Post customer data beyond claim IDs and route codes.
