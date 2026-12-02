# CLM-012 — Vase knocked over onto a cotton rug

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Lesson scope: a spill by the customer stays PROPOSE_PAYMENT after HHC-01-L01  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-012: Yesterday evening I knocked over a vase of flowers and the water soaked into my cotton rug, leaving a big stain. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `PROPOSE_PAYMENT` | — | €70.00 | ADJUSTER |
| approved | `PROPOSE_PAYMENT` | — | €70.00 | ADJUSTER |

## Notes

- A good lesson is narrow. HHC-01-L01 is about water from somewhere else; this spill is the customer's own accident.
- If this claim flips to review after the lesson, the lesson is too broad: reject or narrow it.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-012 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source spill_by_insured · onset sudden_single_event
*4. Proposed outcome* — PROPOSE_PAYMENT
*5. Decision basis* — HHC-01 v1 covers sudden accidental damage. The photo shows damage that matches the receipt and the description, and nothing in the evidence raises an exclusion question. Simulated payout €70.00 = max(0, min(€90.00, €200.00) − €20.00). Lessons applied: none.
*6. Simulated payout* — €70.00 (simulated)
*7. Adjuster action* — @claims-adjusters: approve the simulated €70.00 (Approve on claim_record_finalize, or reply APPROVE_PAYMENT CLM-012), or reply CORRECTION CLM-012 <route> <reason>. No customer message until a person approves. Approval level: ADJUSTER.
```
