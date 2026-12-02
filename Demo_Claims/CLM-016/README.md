# CLM-016 — Glass bowl, blurry photo

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** System One criteria: photo quality score 2, so ClaimShift asks for a clearer photo  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png, purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-016: My glass fruit bowl fell off the counter this morning and cracked. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `REQUEST_EVIDENCE` | UNREADABLE_PHOTO | Not calculated | — |
| approved | `REQUEST_EVIDENCE` | UNREADABLE_PHOTO | Not calculated | — |

## Notes

- Checks that need a usable photo (damage, item match) are skipped, not guessed.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-016 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality no · receipt_readable yes · water_source not_water · onset sudden_single_event (not checked, inputs missing: visible_damage, damage_type, item_matches_receipt, item_matches_description)
*4. Proposed outcome* — REQUEST_EVIDENCE (UNREADABLE_PHOTO)
*5. Decision basis* — The photo is not clear enough to evaluate the item. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — No adjuster action yet: ClaimShift has asked the customer for the missing items and re-runs the claim when they reply.
_Customer reply posted:_ "Thanks, we have received claim CLM-016. To continue we need: a clearer photo of the damaged item."
```
