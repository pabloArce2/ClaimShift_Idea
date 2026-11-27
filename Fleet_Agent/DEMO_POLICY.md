# ClaimShift demo policy HHC-01, version 1

**Status:** Fictional course-demo policy. It is not a real insurance contract.

## Coverage

This policy covers sudden, accidental damage to a household item owned by the fictional insured customer. The incident description must state what happened and when. A usable photograph showing the damage and a purchase receipt for the matching item are required to propose payment. The description supplies the customer's reported cause and timing; those are not independently verified. This demo policy does not require separate proof of cause or timing unless the available evidence creates a concrete conflict or uncertainty.

## Exclusions and uncertainty

Gradual wear, damage that existed before the reported incident, and intentional damage are excluded. If the available evidence raises a concrete question about whether an exclusion applies, send the case to `ADJUSTER_REVIEW`. An image alone cannot establish when damage occurred or the customer's intent. A missing required document should lead to `REQUEST_EVIDENCE` unless the evidence actually available reveals a conflict or another reason for `ADJUSTER_REVIEW`. Evidence that has not been supplied cannot be checked for consistency.

## Valuation

Use the purchase price printed on the matching receipt as the item value. Apply the per-claim limit of **€200** first, then subtract a **€20 deductible**. The proposed simulated payment is:

`max(0, min(receipt purchase price, €200) - €20)`

This is a proposed amount only. A human adjuster makes the final decision. No real payment is initiated.
