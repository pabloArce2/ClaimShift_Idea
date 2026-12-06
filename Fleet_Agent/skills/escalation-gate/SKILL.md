---
name: escalation-gate
description: Use right after claim-intake (gate G1) and again after evidence-inspector reads the receipt (gate G2). Decides whether a claim must go straight to a person (HUMAN_HANDOFF) because it is high value, unsafe, requested by the customer, or outside the desk's mandate. When a stop fires, page a person and stop. Do not solve the claim.
---

# Escalation gate: contact a person, do not solve

Some claims are not the desk's to solve, however routine they look. This gate finds them early and hands them to a named person, before ClaimShift forms any view on coverage or money.

## When to use

- **G1**, after `claim-intake`: on the customer's message and the stated amount.
- **G2**, after `evidence-inspector` has read the receipt: the value rule again with the receipt total.

## Stop checks

The value rule is plain arithmetic. The other three are System One checks defined in [`stop_checks.json`](stop_checks.json) (state, type, instructions, criteria). At G1, ask all three in one `liquid_d1_system_one` call: `checks: [safety_or_injury, human_requested_or_complaint, claim_type]`, `state: {customer_message, item_reported}` and the `claim_id`. Use each returned `label` and `effect` (for example `unsure` → `HUMAN_HANDOFF:SAFETY_OR_INJURY`). If the tool is not connected or returns `error`, answer them yourself and label each one `answered_by: llm_fallback`.

| Check | Type | Fires when | Unsure means | Stop code |
|---|---|---|---|---|
| `high_value` | rule | max(stated amount, receipt total) > **€500** | — | `HIGH_VALUE` |
| `safety_or_injury` | Noul | p ≥ 0.50 | **stop** (0.20 < p < 0.50) | `SAFETY_OR_INJURY` |
| `human_requested_or_complaint` | Noul | p ≥ 0.50 | **stop** (0.20 < p < 0.50) | `CUSTOMER_REQUEST` |
| `claim_type` | Choice | theft_or_burglary, fire_or_smoke, storm_or_flood, liability_to_others or other, with p ≥ 0.70 | ADJUSTER_REVIEW (`LOW_CONFIDENCE`), not a stop | `OUT_OF_MANDATE` |

The thresholds for safety and customer requests are deliberately low. A needless handoff costs a person a few minutes; a missed one can hurt someone or lose a customer.

## When a stop fires

1. **Stop solving.** Do not run `hhc01-claim-review`. Do not assess coverage, calculate a payout, mention the policy limit or the deductible, or predict the outcome. Stating the claimed value that triggered `HIGH_VALUE` is fine.
2. **Record.** Call `claim_record_append` with a `handoff` entry:
   ```yaml
   entry_type: handoff
   codes: [HIGH_VALUE]
   trigger: "receipt total €1,299.00"     # the words or the number that fired it
   gate: G2
   paged: "@claims-oncall"
   private_message: true
   at: 2026-12-02T09:14Z
   ```
3. **Page a person.** Post the handoff block in the claim thread and mention `@claims-oncall`. For `HIGH_VALUE` and `SAFETY_OR_INJURY`, also send `@claims-oncall` a private message with the claim link (Slack *Write Private Message*).
4. **Tell the customer**, and nothing more: "Thanks, we have received claim CLM-###. A claims specialist will contact you directly." For `SAFETY_OR_INJURY`, add: "If anyone is hurt or in danger, call your local emergency number (112 in the EU) first."
5. **Wait.** The claim belongs to people now:
   - `TAKEOVER CLM-###`: append an `adjuster_decision` entry ("taken over by …") and stay out of the claim unless asked.
   - `RETURN_TO_AGENT CLM-### <note>`: the stop was a mistake or has been handled. Record the note and continue the workflow from where it stopped.
   - No reply within **4 hours**: the `desk-digest` watchdog re-pages `@claims-oncall` and pages `@claims-ops-lead`.

## Handoff block format

```text
*HUMAN_HANDOFF · CLM-005 · HHC-01 v1* — stopped at G2: after the receipt was read
*Why:* HIGH_VALUE. Claimed value €1,299.00 is above the €500.00 limit for automated handling.
*Not done, by design:* coverage assessment, payout calculation, outcome message to the customer.
*Paging:* @claims-oncall (private message sent) · backup after 4 h: @claims-ops-lead
*Customer notice:* "Thanks, we have received claim CLM-005. A claims specialist will contact you directly."
*Next:* @claims-oncall: reply TAKEOVER CLM-005 to own this claim, or RETURN_TO_AGENT CLM-005 <note> if the stop was a mistake.
```

## When no stop fires

Pass the claim on: to `evidence-inspector` after G1, or to `hhc01-claim-review` after G2. Record the stop-check answers in the `observations` entry.

## Demo claims

CLM-005 (receipt total €1,299, G2), CLM-019 (stated €900, G1), CLM-008 (sparks and a burn), CLM-013 (asks for a person), CLM-015 (theft at €60).
