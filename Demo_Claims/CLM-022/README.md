# CLM-022 — Photo link that cannot be opened

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** The agent could not see the photo: VISUAL_CHECK_NOT_PERFORMED, never a guessed inspection  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-022: My ceramic plant pot fell off the windowsill this morning and cracked. Photo: (link to a private cloud album). Receipt attached. Review under HHC-01 v1.

**Attach:** [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | VISUAL_CHECK_NOT_PERFORMED | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | VISUAL_CHECK_NOT_PERFORMED | Not calculated | — |

## Notes

- In Fleet this happens when the photo is a link the agent cannot open. The agent says so instead of describing a photo it never saw.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-022 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · receipt_readable yes · water_source not_water · onset sudden_single_event (not checked, inputs missing: photo_quality, visible_damage, damage_type, item_matches_receipt, item_matches_description)
*4. Proposed outcome* — ADJUSTER_REVIEW (VISUAL_CHECK_NOT_PERFORMED)
*5. Decision basis* — A photo was supplied but could not be opened or inspected. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-022 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-022. A claims adjuster is reviewing it and will get back to you."
```
