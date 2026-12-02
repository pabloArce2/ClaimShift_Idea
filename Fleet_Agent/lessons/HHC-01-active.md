# HHC-01 v1: lessons

Every lesson the curator has drafted, with its status. A lesson is **active** only when its status is `APPROVED` here **and** it is listed under *Active lessons* in `AGENTS.md`. The claims-curator skill keeps both in step; `tests/test_package.py` fails if they disagree.

Statuses: `PENDING` (drafted, waiting for `APPROVE_LESSON`) · `APPROVED` · `REJECTED` · `RETIRED` (policy changed or the lesson over-reached).

---

## HHC-01-L01 — Water from a leak elsewhere needs an adjuster

| Field | Value |
|---|---|
| **status** | `PENDING` |
| **source_claim_ids** | `CLM-003` |
| **drafted_by** | claims-curator (pre-drafted copy for the demo; the curator's own draft from CLM-003 should match it) |
| **approved_by** | — |
| **approved_at** | — |
| **policy_version** | HHC-01 v1 (retire if the policy version changes) |
| **regression** | CLM-002 stays PROPOSE_PAYMENT €60 · CLM-003 and CLM-004 → ADJUSTER_REVIEW citing this lesson · CLM-012 stays PROPOSE_PAYMENT €70 · CLM-014 cites this lesson next to EXCLUSION_QUESTION |

### trigger_pattern

Apply when **both** are true:

1. `damage_type` = `liquid_stain`, and
2. `water_source` = `leak_from_building_or_neighbour` or `unknown`.

A matching photo and receipt do **not** override this lesson.

### instruction_change

Route `ADJUSTER_REVIEW` with reason `LESSON:HHC-01-L01`; simulated payout `Not calculated`. Explain in the decision basis: a stain photo shows that water reached the item, not when or how fast it arrived, and water from another flat or the building may be another insurer's responsibility. The adjuster checks the source.

### does_not_apply_to

- Spills caused by the customer (`water_source` = `spill_by_insured`), e.g. CLM-012, a vase knocked over onto a rug.
- Damage that is not a liquid stain (`damage_type` other than `liquid_stain`).

### adjuster_correction_source (CLM-003)

> CORRECTION CLM-003 ADJUSTER_REVIEW Water that came from another flat needs an adjuster: the photo shows a stain, not when or how quickly the water arrived, and the upstairs owner's or the building's insurer may be liable first. Payout not calculated.

---

## Adding a lesson

The curator posts a draft marked `PENDING_APPROVAL` → an adjuster replies `APPROVE_LESSON <id>` → ClaimShift sets `status` to `APPROVED` here and adds one line to *Active lessons* in `AGENTS.md` → Fleet asks a person to approve the memory edit → the regression set is replayed.

For the local engine, a new lesson also needs its trigger added to `engine/lessons.py`. The trigger is written in check answers, so this is a few lines.
