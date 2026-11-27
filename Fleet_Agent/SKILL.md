---
name: hhc01-claim-review
description: Use when reviewing a fictional ClaimShift household contents claim under demo policy HHC-01 version 1. Contains the coverage, evidence, exclusion, and valuation rules to apply before proposing an outcome.
---

# HHC-01 v1 — fictional demo policy

This policy is for the ClaimShift course demonstration. It is not a real insurance contract. A human adjuster decides every final outcome; any payment proposal is simulated.

## Coverage and required evidence

HHC-01 v1 covers sudden, accidental damage to a household item owned by the fictional insured customer. The incident description must state what happened and when. A usable photograph showing the damage and a purchase receipt for the matching item are required before proposing payment. A customer's statement about a receipt or photo does not substitute for the file itself.

The description supplies the customer's reported cause and timing. Treat those as reported, not independently verified. The demo policy does not require separate proof of the cause or timing unless the available evidence creates a concrete conflict or uncertainty.

## Exclusions and uncertainty

Gradual wear, damage that existed before the reported incident, and intentional damage are excluded. If the available evidence raises a concrete question about an exclusion, route to `ADJUSTER_REVIEW`. A photo may show damage but cannot establish when it happened or whether it was intentional. Do not infer that an exclusion is absent merely because the photo does not show it.

If a required photo or receipt is missing, use `REQUEST_EVIDENCE` unless the evidence actually available reveals a conflict or another reason for `ADJUSTER_REVIEW`. Evidence not supplied cannot be checked for consistency.

## Valuation

For a covered claim with the required matching evidence, use the purchase price printed on the receipt as item value. Apply the per-claim limit of €200 first, then subtract the €20 deductible:

`simulated proposal = max(0, min(receipt purchase price, €200) - €20)`

Only calculate and state a payout for `PROPOSE_PAYMENT`. For other outcomes, write `Not calculated` and do not preview a hypothetical payout.
