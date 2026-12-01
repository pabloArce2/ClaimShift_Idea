---
name: claim-intake
description: Use when a new household claim arrives in Slack or intake. Open the case record, normalize fields, and identify missing required evidence before inspection.
---

# Claim intake

## When to use

First pass on every new claim ID or customer message in `#claims-desk`.

## Inputs

- Claim ID (assign `CLM-###` if missing)
- Policy ID and version (default `HHC-01 v1`)
- Customer description (what happened, when)
- Attachments: damage photos, purchase receipt

## Steps

1. Read or create the shared claim record (SoR): claimant label, item, incident date, claimed amount if stated, policy version.
2. Tag each evidence slot:
   - `PRESENT` — file or trusted record available in this claim
   - `MISSING` — required but not supplied
   - `UNREADABLE` — supplied but not usable
   - `NOT_CHECKED` — not yet evaluated
3. Customer text such as "my receipt says €80" is **reported only**; mark receipt `MISSING` until the file is attached.
4. Never invent policy terms or evidence.
5. Emit `intake_summary`: claim ID, policy version, evidence matrix, customer-reported facts (label **unverified**).

## Routing from intake

- Missing description or policy version → note in SoR; coordinator may route `ADJUSTER_REVIEW`.
- Required evidence missing with no higher-priority conflict → coordinator uses `REQUEST_EVIDENCE` after `hhc01-claim-review` confirms requirement.
- Required files present or partial set ready for inspection → hand off to `evidence-inspector`.