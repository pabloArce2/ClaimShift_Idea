---
name: hhc01-claim-review
description: Use when reviewing a fictional ClaimShift household contents claim under demo policy HHC-01 version 1. Applies coverage, exclusion, valuation, and active approved lessons before proposing an outcome.
---

# HHC-01 v1 — fictional demo policy

This policy is for the ClaimShift course demonstration. It is not a real insurance contract. A human adjuster decides every final outcome; any payment proposal is simulated.

## Approved lessons

Before routing, read active lessons from the claim SoR or `Fleet_Agent/lessons/HHC-01-active.md`.

- If a lesson applies, cite `lesson_id` in the decision basis.
- Approved lessons adjust **routing and interpretation** only; they do not remove human approval for payment or denial.
- If no active lesson file is available, apply policy text below only.

## Coverage and required evidence

HHC-01 v1 covers **sudden, accidental** damage to a household item owned by the fictional insured customer. The incident description must state what happened and when. A usable photograph showing the damage and a purchase receipt for the matching item are required before proposing payment. A customer's statement about a receipt or photo does not substitute for the file itself.

The description supplies the customer's reported cause and timing. Treat those as reported, not independently verified. The demo policy does not require separate proof of cause or timing **unless** available evidence creates a concrete conflict or uncertainty—or an approved lesson requires `ADJUSTER_REVIEW`.

## Exclusions and uncertainty

Gradual wear, damage that existed before the reported incident, and intentional damage are excluded. If the available evidence raises a concrete question about an exclusion, route to `ADJUSTER_REVIEW`. A photo may show damage but cannot establish when it happened or whether it was intentional. Do not infer that an exclusion is absent merely because the photo does not show it.

Water staining with unverified sudden accidental cause: when `water_staining_visible?` is supported and `cause_unverified` or `timing_unverified` or `gradual_damage_signal` is set, route `ADJUSTER_REVIEW` even if photo and receipt are `PRESENT` (see lesson `HHC-01-L01` when active).

If a required photo or receipt is missing, use `REQUEST_EVIDENCE` unless evidence actually available reveals a conflict or another reason for `ADJUSTER_REVIEW`.

## Valuation

For a covered claim with the required matching evidence and no blocking uncertainty flags:

`simulated proposal = max(0, min(receipt purchase price, €200) - €20)`

Only calculate and state a payout for `PROPOSE_PAYMENT`. For other outcomes, write `Not calculated`.

## Proposed outcomes (exactly one)

1. `ADJUSTER_REVIEW` — policy missing, conflict, exclusion question, unverified cause/timing per policy or lesson, visual check not performed
2. `REQUEST_EVIDENCE` — missing required file, no higher-priority review reason
3. `PROPOSE_PAYMENT` — coverage conditions met, valuation computable