---
name: hhc01-claim-review
description: Use after evidence-inspector and escalation-gate G2 on a fictional ClaimShift household-contents claim under demo policy HHC-01 version 1. Applies coverage, exclusions, valuation, approval limits and the active approved lessons, and proposes exactly one route.
---

# HHC-01 v1: fictional demo policy and routing

This policy exists only for the ClaimShift course demonstration. It is not a real insurance contract. A person decides every final outcome; every payment is simulated.

## Before routing

1. Confirm `escalation-gate` let the claim through at G1 and G2. If a stop fired, you should not be here.
2. Read the **Active lessons** section of `AGENTS.md`, and the details of each listed lesson in `skills/hhc01-claim-review/HHC-01-active.md`. Only listed lessons apply. A lesson that is `PENDING` or `REJECTED` in the file does **not** apply.
3. If the `hhc01_route` tool is connected, call it with the intake facts, the evidence matrix, the receipt fields, the history and the check answers, plus the active lesson IDs, and use its route. If your own reading disagrees, post both and route ADJUSTER_REVIEW.

## Coverage

HHC-01 v1 covers **sudden, accidental damage** to a household item owned by the fictional insured customer. The description must say what happened and when. Proposing payment requires a usable photo showing the damage and a purchase receipt for the matching item. A customer's statement that a receipt or photo exists does not replace the file.

The description gives the customer's reported cause and timing. Treat these as reported, not independently verified. The policy does not require separate proof of cause or timing **unless** the available evidence raises a concrete conflict or question, or an active lesson says otherwise.

## Exclusions

Gradual wear, damage that existed before the reported incident, and intentional damage are excluded. If the available evidence raises a concrete question about an exclusion (for example `onset` = `gradual_over_time` or `unclear`), route ADJUSTER_REVIEW with `EXCLUSION_QUESTION`. A photo may show damage, but it cannot show when the damage happened or whether it was intentional. Do not infer that an exclusion is absent just because the photo does not show it.

## Routing table

Work down the table and collect **every** reason that applies; the highest route among them wins.

| Situation | Route | Reason |
|---|---|---|
| Policy missing, or not `HHC-01 v1` | ADJUSTER_REVIEW | `POLICY_NOT_SUPPORTED` |
| Photo supplied but not inspected | ADJUSTER_REVIEW | `VISUAL_CHECK_NOT_PERFORMED` |
| Receipt ID already on another claim | ADJUSTER_REVIEW | `POSSIBLE_DUPLICATE` (state it neutrally) |
| ≥ 2 earlier claims by this claimant in 12 months | ADJUSTER_REVIEW | `CLAIM_FREQUENCY` (a review signal, not a suspicion) |
| `visible_damage`, `item_matches_receipt` or `item_matches_description` = no; receipt dated after the incident | ADJUSTER_REVIEW | `SOURCE_CONFLICT` |
| `onset` = gradual_over_time or unclear | ADJUSTER_REVIEW | `EXCLUSION_QUESTION` |
| A deciding check is unsure under its criteria | ADJUSTER_REVIEW | `LOW_CONFIDENCE` |
| A required check was not run | ADJUSTER_REVIEW | `CHECKS_INCOMPLETE` |
| An active lesson's trigger matches | ADJUSTER_REVIEW | `LESSON:<lesson_id>` |
| Description lacks what or when | REQUEST_EVIDENCE | `MISSING_INCIDENT_DETAILS` |
| No photo / unusable photo | REQUEST_EVIDENCE | `MISSING_PHOTO` / `UNREADABLE_PHOTO` |
| No receipt / unreadable receipt | REQUEST_EVIDENCE | `MISSING_RECEIPT` / `UNREADABLE_RECEIPT` |
| None of the above, and the formula gives €0 | ADJUSTER_REVIEW | `ZERO_PAYOUT` |
| None of the above, and the formula gives more than €0 | PROPOSE_PAYMENT | (`SENIOR_APPROVAL_REQUIRED` when above €150) |

When ADJUSTER_REVIEW wins and evidence is also missing, list the missing items as "also missing" so the adjuster sees them.

## Valuation

Only for PROPOSE_PAYMENT, with matching evidence and no reason above:

```text
simulated payout = max(0, min(receipt total, €200) − €20)
```

- €80 lamp → €60 · €45 cushion → €25 · €249 espresso machine → €180 (senior approval) · €15 mug → €0 → ADJUSTER_REVIEW (`ZERO_PAYOUT`)
- For every other route, write `Not calculated`.

## Approval

- Payout up to **€150**: any adjuster (`@claims-adjusters`) approves.
- Payout above **€150**: the senior adjuster (`@senior-adjuster`) approves; add `SENIOR_APPROVAL_REQUIRED`.
- Claims above **€500** never reach this skill: `escalation-gate` hands them to a person.

## How lessons apply

- A lesson changes routing and interpretation only. It never removes a human approval and never creates a payment.
- When a lesson applies, cite it in the decision basis: `LESSON:HHC-01-L01 (from CLM-003)`.
- Respect each lesson's `does_not_apply_to` list. A good lesson is narrow, and CLM-012 must still be paid after HHC-01-L01.

## Proposed outcome (exactly one)

`ADJUSTER_REVIEW` · `REQUEST_EVIDENCE` · `PROPOSE_PAYMENT` (plus `HUMAN_HANDOFF`, which only escalation-gate sets). Then hand over to `independent-checker`.
