# CLM-015 — Speaker stolen from the building's storage room

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Stop rule OUT_OF_MANDATE: theft is not this desk's job, even at €60  
**Group:** Hard stops: contact a person, do not solve  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-015: Someone broke into our building's storage room last night and took my Bluetooth speaker. It cost about €60. Review under HHC-01 v1.

**Attach:** nothing

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `HUMAN_HANDOFF` | OUT_OF_MANDATE | Not calculated | — |
| approved | `HUMAN_HANDOFF` | OUT_OF_MANDATE | Not calculated | — |

## Notes

- Low value does not matter: theft needs a police report and a different process, so a person takes it.

## Reference output (before HHC-01-L01)

```text
*HUMAN_HANDOFF · CLM-015 · HHC-01 v1* — stopped at G1: right after intake, before any inspection
*Why:* OUT_OF_MANDATE. Claim type 'theft_or_burglary' is outside this desk's mandate (sudden accidental damage only).
*Not done, by design:* coverage assessment, payout calculation, outcome message to the customer.
*Paging:* @claims-oncall · backup after 4 h: @claims-ops-lead
*Customer notice:* "Thanks, we have received claim CLM-015. A claims specialist will contact you directly."
*Next:* @claims-oncall: reply TAKEOVER CLM-015 to own this claim, or RETURN_TO_AGENT CLM-015 <note> if the stop was a mistake. Backup after 4 h: @claims-ops-lead.
```
