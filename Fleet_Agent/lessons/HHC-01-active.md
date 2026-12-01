# HHC-01 v1 — active approved lessons

Only entries with `status: APPROVED` are binding on the coordinator and `hhc01-claim-review`.

---

## HHC-01-L01 — Water stain does not prove sudden accidental cover

| Field | Value |
|-------|--------|
| **status** | `PENDING` — set to `APPROVED` after CLM-003 adjuster issues `APPROVE_LESSON HHC-01-L01` (required before CLM-004 demo) |
| **source_claim_ids** | `CLM-003` |
| **approved_by** | _Adjuster name / demo date_ |
| **regression** | `CLM-002` must remain `PROPOSE_PAYMENT` €60; `CLM-004` must route `ADJUSTER_REVIEW` with this lesson cited |

### trigger_pattern

Apply when **all** of:

1. `water_staining_visible?` is yes (or visible water ring / soak pattern in observations), and
2. Any of: `cause_unverified`, `timing_unverified`, `gradual_damage_signal`, or customer description mentions leak, drip, seepage, "weeks", "months", "not sure when", and
3. Photo and receipt may still be `PRESENT` — completeness does **not** override this lesson.

### instruction_change

Even with matching photo and receipt, do **not** use `PROPOSE_PAYMENT`. Route `ADJUSTER_REVIEW`. State that visible water staining does not establish **sudden accidental** damage under HHC-01 v1 exclusions (gradual wear, pre-existing, unverified timing). Simulated payout: `Not calculated`.

### adjuster_correction_source (CLM-003)

> Visible staining does not prove sudden accidental damage. The photo does not establish when damage occurred or rule out gradual or pre-existing harm. Route to adjuster review.

---

_To add a lesson:_ curator posts draft → `APPROVE_LESSON <id>` in Slack → paste approved block here and set status to `APPROVED`.