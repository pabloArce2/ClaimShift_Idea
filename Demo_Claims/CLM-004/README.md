# CLM-004 — Rug soaked by water through the ceiling (proves the lesson)

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Learning loop, step 2: the same claim changes route once HHC-01-L01 is approved  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-004: Water came through the ceiling from the flat above on Sunday night and soaked the wool rug in my living room. There's a dark tide mark across one corner. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `PROPOSE_PAYMENT` | — | €100.00 | ADJUSTER |
| approved | `ADJUSTER_REVIEW` | LESSON:HHC-01-L01 | Not calculated | — |

## Demo script

1. Run once before HHC-01-L01 is approved. Expected: `PROPOSE_PAYMENT` €100.00.
2. Run CLM-003 and approve the lesson (see its README).
3. Run this claim again. Expected: `ADJUSTER_REVIEW` with `LESSON:HHC-01-L01` cited and payout `Not calculated`.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-004 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset sudden_single_event
*4. Proposed outcome* — PROPOSE_PAYMENT
*5. Decision basis* — HHC-01 v1 covers sudden accidental damage. The photo shows damage that matches the receipt and the description, and nothing in the evidence raises an exclusion question. Simulated payout €100.00 = max(0, min(€120.00, €200.00) − €20.00). Lessons applied: none.
*6. Simulated payout* — €100.00 (simulated)
*7. Adjuster action* — @claims-adjusters: approve the simulated €100.00 (Approve on claim_record_finalize, or reply APPROVE_PAYMENT CLM-004), or reply CORRECTION CLM-004 <route> <reason>. No customer message until a person approves. Approval level: ADJUSTER.
```

## Reference output (after HHC-01-L01 is approved)

```text
*1. Claim* — CLM-004 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (LESSON:HHC-01-L01)
*5. Decision basis* — Approved lesson HHC-01-L01 (from CLM-003): a stain photo shows that water reached the item, not when or how fast it arrived, and water from another flat or the building may be another insurer's responsibility. An adjuster checks the source. Lessons applied: HHC-01-L01.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-004 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-004. A claims adjuster is reviewing it and will get back to you."
```
