# CLM-009 — Serving bowl: price stated, receipt not attached

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** A customer's statement of the price is not a receipt, so REQUEST_EVIDENCE  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-009: I knocked my ceramic serving bowl off the table this morning and it shattered. The receipt said €38 but I can't find it right now. Photo attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `REQUEST_EVIDENCE` | MISSING_RECEIPT | Not calculated | — |
| approved | `REQUEST_EVIDENCE` | MISSING_RECEIPT | Not calculated | — |

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-009 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt MISSING
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · visible_damage yes · damage_type break_or_crack · item_matches_description yes · water_source not_water · onset sudden_single_event (not checked, inputs missing: receipt_readable, item_matches_receipt)
*4. Proposed outcome* — REQUEST_EVIDENCE (MISSING_RECEIPT)
*5. Decision basis* — No purchase receipt was supplied. The customer's own statement of the price is not a receipt. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — No adjuster action yet: ClaimShift has asked the customer for the missing items and re-runs the claim when they reply.
_Customer reply posted:_ "Thanks, we have received claim CLM-009. To continue we need: the purchase receipt for the item (photo or PDF)."
```
