# CLM-003 — case C (adjuster correction → lesson HHC-01-L01)

**Expected route after correction:** `ADJUSTER_REVIEW`  
**Teaching claim:** generates lesson from adjuster override.

## Evidence

Attach a **water ring / stain** photo (replace `water-stain-photo-placeholder.png` when the team has a real stain image) plus `purchase-receipt.pdf` (placeholder copied from CLM-002 — align item name in the Slack description).

## Slack message

> @ClaimShift CLM-003: My decorative cushion was ruined by water from an upstairs leak. I'm not sure exactly when it started but I noticed the stain last week. Receipt and photo attached. Review under HHC-01 v1.

## Demo narrative

1. **First run** (optional, before lesson approved): agent may wrongly propose payment because photo + receipt are complete.
2. **Adjuster correction** (paste in thread):

   > CORRECTION: Route ADJUSTER_REVIEW. Visible water staining does not prove sudden accidental damage under HHC-01. Photo does not verify timing or rule out gradual/pre-existing damage. Payout not calculated.

3. ClaimShift records `lesson_candidate`; run `@ClaimShift review lessons` or wait for curator schedule.
4. Approve in Slack: `APPROVE_LESSON HHC-01-L01`

## SoR snapshot after correction

```yaml
claim_id: CLM-003
agent_proposal: PROPOSE_PAYMENT  # optional mistake for demo
adjuster_decision: ADJUSTER_REVIEW
correction_reason: Water stain ≠ verified sudden accidental cause
lesson_candidate:
  confirmed: true
  status: CANDIDATE
```