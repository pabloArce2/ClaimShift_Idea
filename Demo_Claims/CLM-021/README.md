# CLM-021 — Third claim this year from the same customer

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Repeat claims go to ADJUSTER_REVIEW (CLAIM_FREQUENCY): a review signal, not an accusation  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png, purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-021: I dropped my glass carafe while washing up yesterday and it shattered. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | CLAIM_FREQUENCY | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | CLAIM_FREQUENCY | Not calculated | — |

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-021 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (CLAIM_FREQUENCY)
*5. Decision basis* — This claimant has 2 earlier claims in the last 12 months; an adjuster reviews repeat claims. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-021 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-021. A claims adjuster is reviewing it and will get back to you."
```
