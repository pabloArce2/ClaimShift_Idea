---
name: evidence-inspector
description: Use after claim-intake when photos or receipts are present or inspection is required. Run bounded VLM and System One questions; return observations only, not coverage conclusions.
---

# Evidence inspection (VLM + System One)

## When to use

After `claim-intake`, before `hhc01-claim-review`.

## Rules

- Inspect only content available in the current run.
- If a photo link or filename exists but pixels are inaccessible → `VISUAL_CHECK_NOT_PERFORMED`; do not invent probabilities.
- Photos prove **visible** features, not cause, timing, or intent.
- Extract from receipt when readable: item name, purchase date, price (each fact links to `source: receipt`).

## Atomic questions (System One / Liquid d1 when connected)

Ask narrow questions in parallel where the tool allows:

| Question key | Purpose |
|--------------|---------|
| `image_usable?` | Photo can be evaluated |
| `visible_damage?` | Damage visible on item |
| `item_matches_description?` | Image consistent with customer text |
| `item_matches_receipt?` | Image/receipt same item |
| `water_staining_visible?` | Water ring, tide mark, or soak pattern |
| `conflict_between_sources?` | Description vs image vs receipt mismatch |
| `needs_human_review?` | Low confidence or ambiguous observation |

Store actual tool labels or probabilities only when returned.

## Uncertainty flags (for policy routing)

Set when supported by observations, not by guesswork:

- `cause_unverified` — reported cause not established by evidence
- `timing_unverified` — when damage occurred not established
- `water_stain_only` — staining visible without verified sudden accidental event
- `gradual_damage_signal` — customer or visible pattern suggests slow onset

## Outputs

- `extracted_facts[]` with `source` (photo | receipt | description)
- `system_one_observations` or `VISUAL_CHECK_NOT_PERFORMED`
- `uncertainty_flags[]`

## Handoff

Pass full package to `hhc01-claim-review`. Do not choose `PROPOSE_PAYMENT` in this skill.