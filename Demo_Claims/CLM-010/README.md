# CLM-010 — €15 mug, below the deductible

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Formula gives €0, so ADJUSTER_REVIEW: a no-payment outcome is an adjuster's decision  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-010: My favourite mug slipped out of my hand yesterday and broke. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | ZERO_PAYOUT | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | ZERO_PAYOUT | Not calculated | — |

## Notes

- max(0, min(€15, €200) − €20) = €0. ClaimShift never tells a customer 'no payment'; an adjuster explains it.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-010 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (ZERO_PAYOUT)
*5. Decision basis* — The receipt total €15.00 is at or below the €20.00 deductible, so max(0, min(€15.00, €200.00) − €20.00) = €0.00. A no-payment outcome is a decision for an adjuster to make and explain. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: decide and explain the outcome to the customer (the formula gives €0.00).
_Customer reply posted:_ "Thanks, we have received claim CLM-010. A claims adjuster is reviewing it and will get back to you."
```
