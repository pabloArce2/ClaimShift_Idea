# CLM-001 — missing evidence

**Expected route:** `REQUEST_EVIDENCE`

## Slack message (no attachments)

> @ClaimShift CLM-001: My floor lamp fell off the shelf yesterday and the shade cracked. I don't have the receipt yet. Review under HHC-01 v1.

## Expected behavior

- `claim-intake`: description `PRESENT`, receipt `MISSING`, photo `MISSING`
- `hhc01-claim-review`: policy requires photo + receipt before payment
- Outcome: `REQUEST_EVIDENCE` — ask for damage photo and matching receipt
- Payout: `Not calculated`