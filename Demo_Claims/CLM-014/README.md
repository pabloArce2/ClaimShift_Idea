# CLM-014 — Books warped by a radiator dripping for weeks

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Exclusion question: gradual damage goes to ADJUSTER_REVIEW; after the lesson, HHC-01-L01 is cited too  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png, purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-014: The radiator valve under my window has been dripping for a few weeks and the books on the shelf below are warped and stained. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | EXCLUSION_QUESTION | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | EXCLUSION_QUESTION, LESSON:HHC-01-L01 | Not calculated | — |

## Notes

- The base policy already sends this to review (gradual damage is excluded), so it is not the proof of learning. After the lesson both reasons are cited.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-014 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset gradual_over_time
*4. Proposed outcome* — ADJUSTER_REVIEW (EXCLUSION_QUESTION)
*5. Decision basis* — The account describes damage that built up over time; HHC-01 excludes gradual wear and pre-existing damage. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-014 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-014. A claims adjuster is reviewing it and will get back to you."
```

## Reference output (after HHC-01-L01 is approved)

```text
*1. Claim* — CLM-014 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset gradual_over_time
*4. Proposed outcome* — ADJUSTER_REVIEW (EXCLUSION_QUESTION, LESSON:HHC-01-L01)
*5. Decision basis* — The account describes damage that built up over time; HHC-01 excludes gradual wear and pre-existing damage. Approved lesson HHC-01-L01 (from CLM-003): a stain photo shows that water reached the item, not when or how fast it arrived, and water from another flat or the building may be another insurer's responsibility. An adjuster checks the source. Lessons applied: HHC-01-L01.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-014 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-014. A claims adjuster is reviewing it and will get back to you."
```
