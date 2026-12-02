# CLM-011 — Lamp claim reusing CLM-002's receipt

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Possible duplicate found in the shared claim record, so a neutral ADJUSTER_REVIEW  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-011: The cat knocked my ceramic table lamp over on Sunday and the base broke. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`../CLM-002/damage-photo.png`](../CLM-002/damage-photo.png), [`../CLM-002/purchase-receipt.pdf`](../CLM-002/purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | POSSIBLE_DUPLICATE | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | POSSIBLE_DUPLICATE | Not calculated | — |

## Notes

- Run CLM-002 first so the claim record already holds receipt DEMO-RCPT-002 (the MCP server's seed data also includes it).
- Wording stays neutral: a shared household or an accidental resubmission are possible explanations.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-011 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (POSSIBLE_DUPLICATE)
*5. Decision basis* — Receipt DEMO-RCPT-002 is also attached to CLM-002. This may have an innocent explanation; an adjuster should compare the claims. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-011 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-011. A claims adjuster is reviewing it and will get back to you."
```
