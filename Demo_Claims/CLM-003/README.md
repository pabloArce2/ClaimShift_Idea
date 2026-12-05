# CLM-003 — Cushion soaked by a burst pipe upstairs (teaches the lesson)

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Learning loop, step 1: the agent proposes payment, an adjuster corrects it, the curator drafts HHC-01-L01  
**Group:** Core demo (learning loop and the three proposals)  
**Live-ready in Fleet:** needs damage-photo.png (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-003: On Tuesday night a pipe burst in the flat upstairs and water came through my ceiling onto the sofa. My linen cushion was soaked and now has a big brown stain. Photo and receipt attached. Review under HHC-01 v1.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `PROPOSE_PAYMENT` | — | €25.00 | ADJUSTER |
| approved | `ADJUSTER_REVIEW` | LESSON:HHC-01-L01 | Not calculated | — |

## Notes

- If your agent routes this claim to review on the first run anyway, that is not wrong: post the correction regardless. The proof of learning is CLM-004 before vs after.

## Demo script

1. Check that HHC-01-L01 is `PENDING` in `skills/hhc01-claim-review/HHC-01-active.md` and that the Active lessons index in `AGENTS.md` is empty.
2. Post the message with the photo and receipt. Expected: `PROPOSE_PAYMENT` €25.00 (the base policy has no rule about leaks).
3. As the adjuster, reply in the thread: `CORRECTION CLM-003 ADJUSTER_REVIEW Water that came from another flat needs an adjuster: the photo shows a stain, not when or how quickly the water arrived, and the upstairs owner's or the building's insurer may be liable first. Payout not calculated.`
4. ClaimShift records the correction next to its proposal and adds a `lesson_candidate` (confirmed: true).
5. Post `@ClaimShift review lessons` (or wait for the 22:00 UTC curator run). Expected: a HHC-01-L01 draft marked `PENDING_APPROVAL`.
6. Reply `APPROVE_LESSON HHC-01-L01`, then approve Fleet's memory-edit request. ClaimShift sets the lesson to `APPROVED` and adds it to the Active lessons index.
7. Re-run CLM-004, then run CLM-012 and CLM-002 as regression checks.

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-003 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset sudden_single_event
*4. Proposed outcome* — PROPOSE_PAYMENT
*5. Decision basis* — HHC-01 v1 covers sudden accidental damage. The photo shows damage that matches the receipt and the description, and nothing in the evidence raises an exclusion question. Simulated payout €25.00 = max(0, min(€45.00, €200.00) − €20.00). Lessons applied: none.
*6. Simulated payout* — €25.00 (simulated)
*7. Adjuster action* — @claims-adjusters: approve the simulated €25.00 (Approve on claim_record_finalize, or reply APPROVE_PAYMENT CLM-003), or reply CORRECTION CLM-003 <route> <reason>. No customer message until a person approves. Approval level: ADJUSTER.
```

## Reference output (after HHC-01-L01 is approved)

```text
*1. Claim* — CLM-003 · HHC-01 v1
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type liquid_stain · item_matches_receipt yes · item_matches_description yes · water_source leak_from_building_or_neighbour · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (LESSON:HHC-01-L01)
*5. Decision basis* — Approved lesson HHC-01-L01 (from CLM-003): a stain photo shows that water reached the item, not when or how fast it arrived, and water from another flat or the building may be another insurer's responsibility. An adjuster checks the source. Lessons applied: HHC-01-L01.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-003 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-003. A claims adjuster is reviewing it and will get back to you."
```
