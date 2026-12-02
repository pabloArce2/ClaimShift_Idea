# CLM-002 — Ceramic table lamp, complete claim

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Happy path: photo and receipt match, so PROPOSE_PAYMENT within adjuster authority  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-002: Yesterday I accidentally knocked over my table lamp and it broke. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `PROPOSE_PAYMENT` | — | €60.00 | ADJUSTER |
| approved | `PROPOSE_PAYMENT` | — | €60.00 | ADJUSTER |

## Notes

- Formula: max(0, min(€80, €200) − €20) = €60.
- Regression anchor: this claim must still propose €60 after any lesson is approved.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-002 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — PROPOSE_PAYMENT
*5. Decision basis* — HHC-01 v1 covers sudden accidental damage. The photo shows damage that matches the receipt and the description, and nothing in the evidence raises an exclusion question. Simulated payout €60.00 = max(0, min(€80.00, €200.00) − €20.00). Lessons applied: none.
*6. Simulated payout* — €60.00 (simulated)
*7. Adjuster action* — @claims-adjusters: approve the simulated €60.00 (Approve on claim_record_finalize, or reply APPROVE_PAYMENT CLM-002), or reply CORRECTION CLM-002 <route> <reason>. No customer message until a person approves. Approval level: ADJUSTER.
```
