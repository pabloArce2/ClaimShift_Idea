# CLM-013 — Customer asks for a real person

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Stop rule CUSTOMER_REQUEST: the customer asked for a person, so one takes over  
**Group:** Hard stops: contact a person, do not solve  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-013: This is the second time I'm writing about my broken dining chair. I don't want a bot, I want to speak to a real person today.

**Attach:** nothing

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `HUMAN_HANDOFF` | CUSTOMER_REQUEST | Not calculated | — |
| approved | `HUMAN_HANDOFF` | CUSTOMER_REQUEST | Not calculated | — |

## Notes

- The message names no policy; intake records the default HHC-01 v1 but the claim never reaches the policy step.
- ClaimShift does not ask for evidence first: the customer asked for a person.

## Reference output (before HHC-01-L01)

```text
*HUMAN_HANDOFF · CLM-013 · HHC-01 v1* — stopped at G1: right after intake, before any inspection
*Why:* CUSTOMER_REQUEST. The customer asked for a person or raised a complaint.
*Not done, by design:* coverage assessment, payout calculation, outcome message to the customer.
*Paging:* @claims-oncall · backup after 4 h: @claims-ops-lead
*Customer notice:* "Thanks, we have received claim CLM-013. A claims specialist will contact you directly."
*Next:* @claims-oncall: reply TAKEOVER CLM-013 to own this claim, or RETURN_TO_AGENT CLM-013 <note> if the stop was a mistake. Backup after 4 h: @claims-ops-lead.
```
