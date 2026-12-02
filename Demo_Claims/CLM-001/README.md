# CLM-001 — Desk lamp, nothing attached

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Missing photo and receipt: ClaimShift asks the customer itself  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-001: My desk lamp fell off the shelf yesterday and the shade cracked. I don't have a photo or the receipt yet. Review under HHC-01 v1.

**Attach:** nothing

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `REQUEST_EVIDENCE` | MISSING_PHOTO, MISSING_RECEIPT | Not calculated | — |
| approved | `REQUEST_EVIDENCE` | MISSING_PHOTO, MISSING_RECEIPT | Not calculated | — |

## Notes

- Asking for evidence is something ClaimShift does alone: no human approval is needed.
- Payout stays `Not calculated`: there is nothing to value yet.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-001 · HHC-01 v1
*2. Evidence* — description PRESENT · photo MISSING · receipt MISSING
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · water_source not_water · onset sudden_single_event (not checked, inputs missing: photo_quality, receipt_readable, visible_damage, damage_type, item_matches_receipt, item_matches_description)
*4. Proposed outcome* — REQUEST_EVIDENCE (MISSING_PHOTO, MISSING_RECEIPT)
*5. Decision basis* — No damage photo was supplied. No purchase receipt was supplied. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — No adjuster action yet: ClaimShift has asked the customer for the missing items and re-runs the claim when they reply.
_Customer reply posted:_ "Thanks, we have received claim CLM-001. To continue we need: a photo that shows the damaged item; the purchase receipt for the item (photo or PDF)."
```
