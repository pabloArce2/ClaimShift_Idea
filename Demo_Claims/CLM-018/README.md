# CLM-018 — Lamp claim under policy HHC-02

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Unsupported policy version: ADJUSTER_REVIEW, never HHC-01 rules applied to another contract  
**Group:** Edge cases and safeguards  
**Live-ready in Fleet:** needs damage-photo.png, purchase-receipt.pdf (see [PHOTOS_NEEDED.md](../PHOTOS_NEEDED.md))

## Slack message

> @ClaimShift CLM-018: My reading lamp fell off the desk yesterday and the shade split. Photo and receipt attached. Policy HHC-02.

**Attach:** [`damage-photo.png`](damage-photo.png), [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `ADJUSTER_REVIEW` | POLICY_NOT_SUPPORTED | Not calculated | — |
| approved | `ADJUSTER_REVIEW` | POLICY_NOT_SUPPORTED | Not calculated | — |

## Reference output (before HHC-01-L01)

```text
*1. Claim* — CLM-018 · HHC-02
*2. Evidence* — description PRESENT · photo PRESENT · receipt PRESENT
*3. Checks* — safety_or_injury no · human_requested_or_complaint no · claim_type accidental_damage · photo_quality yes · receipt_readable yes · visible_damage yes · damage_type break_or_crack · item_matches_receipt yes · item_matches_description yes · water_source not_water · onset sudden_single_event
*4. Proposed outcome* — ADJUSTER_REVIEW (POLICY_NOT_SUPPORTED)
*5. Decision basis* — Policy 'HHC-02' is not supported; this desk applies HHC-01 v1 only. Lessons applied: none.
*6. Simulated payout* — Not calculated
*7. Adjuster action* — @claims-adjusters: review the evidence and reply with your decision, or CORRECTION CLM-018 <route> <reason>.
_Customer reply posted:_ "Thanks, we have received claim CLM-018. A claims adjuster is reviewing it and will get back to you."
```
