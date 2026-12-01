---
name: independent-checker
description: Use after hhc01-claim-review before posting to Slack. Second pass for missing evidence, policy compliance, lesson application, and payout consistency.
---

# Independent checker

## When to use

After `hhc01-claim-review` drafts an outcome; before the coordinator messages `#claims-desk`.

## Checklist

Fail any item → set `check_status: FAIL` and `recommended_outcome` if different.

1. Policy version stated (`HHC-01 v1` or `UNKNOWN` → fail if proposing payment).
2. Evidence matrix matches intake; no payout based on `MISSING` receipt or photo.
3. Outcome priority matches coordinator rules: review before request before pay.
4. Active lessons cited when their trigger pattern matches observations.
5. `PROPOSE_PAYMENT` only if no blocking `uncertainty_flags` (unless lesson and adjuster override documented).
6. Payout formula: `max(0, min(receipt price, 200) - 20)`, non-negative, only under `PROPOSE_PAYMENT`.
7. No simulated payout text under `REQUEST_EVIDENCE` or `ADJUSTER_REVIEW`.
8. No fraud accusation; inconsistencies described neutrally.

## Regression cases (demo)

| Claim | Expected outcome after check |
|-------|------------------------------|
| CLM-002 | `PROPOSE_PAYMENT` €60 |
| CLM-001 | `REQUEST_EVIDENCE` |
| CLM-003 | `ADJUSTER_REVIEW` (before or after lesson draft) |
| CLM-004 | `ADJUSTER_REVIEW` with citation of `HHC-01-L01` when active |

## Output

- `check_status`: `PASS` | `FAIL`
- `failed_checks[]`
- `recommended_outcome` (optional)
- `slack_ready`: boolean — coordinator may post only if `PASS` or adjuster explicitly overrides