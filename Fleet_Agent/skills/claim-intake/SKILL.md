---
name: claim-intake
description: Use first on every new claim message in #claims-desk or in a direct message, and on follow-ups that add files to an existing claim. Opens or updates the shared claim record, builds the evidence matrix and the intake facts, then hands over to escalation-gate.
---

# Claim intake

## When to use

- A new message mentions `@ClaimShift` with a claim, or a customer DMs a claim.
- A follow-up in an existing claim thread adds a photo, a receipt or missing details: re-run the whole workflow on the updated record.

## Steps

1. **Claim ID.** Use the `CLM-###` in the message. If there is none, assign the next free ID (`claim_record_search` with no filter lists existing IDs) and say which ID you assigned.
2. **Read before you write.** Call `claim_record_get`. If a record exists, this is a follow-up: merge the new files and keep the earlier entries. If no record exists, create it with a `submission` entry: the message text, the author and the files.
3. **Intake facts.** Extract and label each fact as *reported by the customer*:
   - `item`: what was damaged
   - `incident.what` and `incident.when` (plus `incident.date` in ISO format when a date can be worked out, e.g. "yesterday" → the date)
   - `stated_amount_eur`: only if the customer names a price. A price in the text is **reported**, not evidence
   - `policy_version`: the policy the message names; if it names none, record `HHC-01 v1` and note "default"
4. **Evidence matrix.** Mark each slot:

   | Slot | `PRESENT` | `MISSING` | `UNREADABLE` | `NOT_CHECKED` |
   |---|---|---|---|---|
   | description | what happened and when are both stated | no description | — | — |
   | photo | an image file is attached | no image | file is corrupt or empty | not yet looked at |
   | receipt | a receipt file is attached | no file (customer text does not count) | file cannot be opened | not yet looked at |

   "My receipt says €80" is **not** a receipt: mark the receipt `MISSING`.
5. **Claimant history.** Call `claim_record_search` with the claimant to count earlier claims in the last 12 months (`history.prior_claims_12m`). The receipt-ID search happens later, in evidence-inspector.
6. **Record.** Append an `intake` entry with the facts and the evidence matrix.
7. **Hand over** to `escalation-gate` (G1). Do not inspect images or apply policy in this skill.

## Output: `intake_summary`

```yaml
claim_id: CLM-###
policy_version: HHC-01 v1        # add "(default)" if the message named none
claimant: <label>
item: <reported>
incident: {what: <reported>, when: <reported>, date: <YYYY-MM-DD or null>}
stated_amount_eur: <number or null>   # reported, not verified
evidence: {description: PRESENT, photo: PRESENT, receipt: MISSING}
history: {prior_claims_12m: 0}
```

## Never

- Invent a policy term, a file or a fact the customer did not give.
- Treat the customer's own statement of a price, a receipt or a photo as the file itself.
