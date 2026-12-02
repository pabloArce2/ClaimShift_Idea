# CLM-006 — €249 espresso machine dropped

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Approval tier: a payout above €150 needs a senior adjuster  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-006: I dropped my espresso machine while cleaning the counter on Saturday and the water tank and drip tray cracked. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `PROPOSE_PAYMENT` | SENIOR_APPROVAL_REQUIRED | €180.00 | SENIOR_ADJUSTER |
| approved | `PROPOSE_PAYMENT` | SENIOR_APPROVAL_REQUIRED | €180.00 | SENIOR_ADJUSTER |

## Notes

- Formula: max(0, min(€249, €200) − €20) = €180, above the €150 adjuster limit.
- The €200 policy limit caps the payout; the €500 stop rule does not apply because the claimed value is €249.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-006 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — PROPOSE_PAYMENT (SENIOR_APPROVAL_REQUIRED)
*5. Decision basis* — HHC-01 v1 covers sudden accidental damage. The photo shows damage that matches the receipt and the description, and nothing in the evidence raises an exclusion question. Simulated payout €180.00 = max(0, min(€249.00, €200.00) − €20.00). The payout is above €150.00, so a senior adjuster must approve it. Lessons applied: none.
*6. Simulated payout* — €180.00 (simulated)
*7. Adjuster action* — @senior-adjuster: approve the simulated €180.00 (Approve on claim_record_finalize, or reply APPROVE_PAYMENT CLM-006), or reply CORRECTION CLM-006 <route> <reason>. No customer message until a person approves. Approval level: SENIOR_ADJUSTER.
```
