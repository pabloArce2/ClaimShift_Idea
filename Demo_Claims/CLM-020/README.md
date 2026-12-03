# CLM-020 — Headphones bought after the reported accident

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Source conflict from dates: the receipt is dated after the incident  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png, purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-020: I sat on my headphones on 20 November and the headband snapped. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | SOURCE_CONFLICT | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | SOURCE_CONFLICT | Not calculated | — |

## Notes

- A replacement bought after the accident is a common innocent explanation; the adjuster asks for the original receipt.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-020 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (SOURCE_CONFLICT)
*5. Decision basis* — The receipt is dated 2026-11-25, after the reported incident on 2026-11-20. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-020 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-020. A claims adjuster is reviewing it and will get back to you."
```
