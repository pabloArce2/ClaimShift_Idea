---
name: evidence-inspector
description: Use after escalation-gate G1 lets a claim through and a photo or receipt is attached. Turns the photo into structured VLM observations, extracts receipt fields, checks the claim record for a reused receipt, and answers the typed System One checks in system_one_checks.json. Returns observations only, never a coverage decision.
---

# Evidence inspection: perception, then System One judgement

Three layers, each with one job:

| Layer | Tool | Output |
|---|---|---|
| **Perception** | `vlm_inspect_image` (or the model's own vision) | Structured observations: item label, damage regions as bounding boxes, visible text. No prose verdicts |
| **Extraction** | `receipt_extract` | Receipt ID, merchant, purchase date, line items, total |
| **Judgement** | `liquid_d1_system_one` | One typed answer per check in [`system_one_checks.json`](system_one_checks.json) |

The route is chosen later, by rules (`hhc01-claim-review`, or the `hhc01_route` tool). This skill never chooses an outcome.

## Rules

- Inspect only what you can actually open in this run. If a photo is a link or a file you cannot see, set `visual_check_performed: false` and report `VISUAL_CHECK_NOT_PERFORMED`. **Never describe a photo you have not seen.**
- A photo shows visible features only. It cannot prove cause, timing or intent.
- Link every extracted fact to its source (`photo`, `receipt` or `description`).
- Skip a check whose `requires` are not met and report it as `NOT_CHECKED`; do not guess it. Example: no receipt means no `item_matches_receipt`.
- Report d1's actual answers (p, choice, score) and the `label` it returns. If you answer a check yourself (the tool is not connected, returned `error`, or listed the check under `skipped`), label it `answered_by: llm_fallback`.

## Steps

1. **Perception.** For each photo: `vlm_inspect_image` → `{usable, item_label, damage_regions: [{label, bbox}], visible_text}`.
2. **Extraction.** For the receipt: `receipt_extract` → `{receipt_id, merchant, purchase_date, line_items, total_eur}`.
3. **Duplicate check.** `claim_record_search` with the `receipt_id`; put any other claim IDs into `history.receipt_id_seen_in`.
4. **System One checks.** Ask every check whose `requires` are met in one `liquid_d1_system_one` call, with the `claim_id` (the tool attaches the claim photo it holds) and `state` = customer_message, item_reported, the receipt fields and your perception output. A check under `skipped` had no photo the tool could open: answer it from the photo you can see, or report `VISUAL_CHECK_NOT_PERFORMED`. A check with `counts: false` is `NOT_CHECKED`, because the gate check before it failed. The checks, in file order (`photo_quality` and `receipt_readable` gate the checks after them):

| Check | Type | Question (short) | Criteria | Answer → effect |
|---|---|---|---|---|
| `photo_quality` | Score 1–5 | How clearly can the item be seen? | usable if score ≥ 3 and P(score ≥ 3) ≥ 0.70 | unusable or unsure → REQUEST_EVIDENCE (`UNREADABLE_PHOTO`) |
| `receipt_readable` | Noul | Are item, date and total legible? | yes ≥ 0.80, no ≤ 0.20 | no or unsure → REQUEST_EVIDENCE (`UNREADABLE_RECEIPT`) |
| `visible_damage` | Noul | Is damage visible on the item? | yes ≥ 0.80, no ≤ 0.20 | no → `SOURCE_CONFLICT`; unsure → `LOW_CONFIDENCE` |
| `damage_type` | Choice | break_or_crack, tear_or_cut, liquid_stain, scorch_or_burn, other, none_visible | p ≥ 0.70, else treat as `other` | informational; lessons may use it |
| `item_matches_receipt` | Noul | Is the photo's item the receipt's item? | yes ≥ 0.80, no ≤ 0.20 | no → `SOURCE_CONFLICT`; unsure → `LOW_CONFIDENCE` |
| `item_matches_description` | Noul | Do photo and description agree? | yes ≥ 0.80, no ≤ 0.20 | no → `SOURCE_CONFLICT`; unsure → `LOW_CONFIDENCE` |
| `water_source` | Choice | not_water, spill_by_insured, leak_from_building_or_neighbour, weather_or_flood, unknown | p ≥ 0.70, else treat as `unknown` | informational; HHC-01-L01 uses it |
| `onset` | Choice | sudden_single_event, gradual_over_time, unclear | p ≥ 0.70 | gradual or unclear → `EXCLUSION_QUESTION`; unsure → `LOW_CONFIDENCE` |

`SOURCE_CONFLICT`, `LOW_CONFIDENCE` and `EXCLUSION_QUESTION` all lead to ADJUSTER_REVIEW.

5. **Record.** Append an `observations` entry with the VLM output, the receipt fields and every check answer.
6. **Hand over** to `escalation-gate` (G2) with the receipt total, then to `hhc01-claim-review`.

## Output

```yaml
visual_check_performed: true
vlm: {item_label: "ceramic table lamp", damage_regions: [{label: "broken base", bbox: [412, 820, 690, 1180]}]}
receipt: {receipt_id: DEMO-RCPT-002, item: "Ceramic table lamp", purchase_date: 2026-10-10, total_eur: 80.00}
history: {receipt_id_seen_in: []}
observations:
  photo_quality: {score: 5, p: 0.93}
  visible_damage: {p_yes: 0.96}
  damage_type: {choice: break_or_crack, p: 0.92}
  item_matches_receipt: {p_yes: 0.93}
  answered_by: liquid_d1      # or llm_fallback
```

## Why this shape

The VLM reports *what is in the picture* as structured output (boxes, labels), the way System-1 VLMs such as NVIDIA's VFlash emit structured predictions instead of long text. The System One model answers bounded questions with calibrated probabilities. Code composes those answers into a decision. Each layer can be swapped or tested on its own.
