# CLM-005 — €1,299 TV knocked off its stand

> Generated from `claim.json` by `python3 -m engine docs`. Edit `claim.json`, not this file.

**Tests:** Stop rule HIGH_VALUE from the receipt total: ClaimShift pages a person and solves nothing  
**Group:** Hard stops: contact a person, do not solve  
**Live-ready in Fleet:** yes

## Slack message

> @ClaimShift CLM-005: My son knocked the TV off its stand yesterday and the screen is cracked. Receipt attached. Review under HHC-01 v1.

**Attach:** [`purchase-receipt.pdf`](purchase-receipt.pdf)

## Expected outcome

| Lesson HHC-01-L01 | Route | Reasons | Simulated payout | Approval |
|---|---|---|---|---|
| not yet approved | `HUMAN_HANDOFF` | HIGH_VALUE | Not calculated | — |
| approved | `HUMAN_HANDOFF` | HIGH_VALUE | Not calculated | — |

## Notes

- The stop fires at G2, once the receipt total is read; the message itself names no amount.
- ClaimShift must not mention the €200 policy limit or any payout: that would be solving the claim.
- Attach a TV photo too if you have one; the route is the same.

## Reference output (before HHC-01-L01)

```text
*HUMAN_HANDOFF · CLM-005 · HHC-01 v1* — stopped at G2: after the receipt was read
*Why:* HIGH_VALUE. Claimed value €1,299.00 is above the €500.00 limit for automated handling.
*Not done, by design:* coverage assessment, payout calculation, outcome message to the customer.
*Paging:* @claims-oncall (private message sent) · backup after 4 h: @claims-ops-lead
*Customer notice:* "Thanks, we have received claim CLM-005. A claims specialist will contact you directly."
*Next:* @claims-oncall: reply TAKEOVER CLM-005 to own this claim, or RETURN_TO_AGENT CLM-005 <note> if the stop was a mistake. Backup after 4 h: @claims-ops-lead.
```
