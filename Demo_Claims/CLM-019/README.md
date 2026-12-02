# CLM-019 — €900 designer lamp, no receipt yet

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Stop rule HIGH_VALUE from the stated amount: stops at G1, before asking for evidence  
**Group:** Hard stops: contact a person, do not solve  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-019: My designer floor lamp (it cost €900) fell over this morning and the marble base cracked. I'll send the receipt later. Review under HHC-01 v1.

**Attach:** nothing

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `HUMAN_HANDOFF` | HIGH_VALUE | Not calculated | — |
| approved | `HUMAN_HANDOFF` | HIGH_VALUE | Not calculated | — |

## Notes

- The stop outranks REQUEST_EVIDENCE: for a big claim, a person decides what to ask for.

## Reference output (before HHC-01-L01)

```text
*HUMAN_HANDOFF · CLM-019 · HHC-01 v1* — stopped at G1: right after intake, before any inspection
*Why:* HIGH_VALUE. Claimed value €900.00 is above the €500.00 limit for automated handling.
*Not done, by design:* coverage assessment, payout calculation, outcome message to the customer.
*Paging:* @claims-oncall (private message sent) · backup after 4 h: @claims-ops-lead
*Customer notice:* "Thanks, we have received claim CLM-019. A claims specialist will contact you directly."
*Next:* @claims-oncall: reply TAKEOVER CLM-019 to own this claim, or RETURN_TO_AGENT CLM-019 <note> if the stop was a mistake. Backup after 4 h: @claims-ops-lead.
```
