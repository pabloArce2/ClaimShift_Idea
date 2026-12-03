# CLM-007 — Lamp photo with a kettle receipt

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Source conflict: the receipt is for a different item, so a neutral ADJUSTER_REVIEW  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-007: My table lamp fell off the side table on Monday and the base broke. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`../CLM-002/damage-photo.png`](../CLM-002/damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | SOURCE_CONFLICT | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | SOURCE_CONFLICT | Not calculated | — |

## Notes

- ClaimShift describes the mismatch neutrally (a wrong receipt attached by mistake is the likeliest explanation) and never accuses the customer.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-007 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt no · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (SOURCE_CONFLICT)
*5. Decision basis* — The item in the photo does not match the item on the receipt (Electric kettle 1.7 L). Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-007 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-007. A claims adjuster is reviewing it and will get back to you."
```
