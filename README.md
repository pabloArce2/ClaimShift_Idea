# ClaimShift

ClaimShift is a course-demo claims desk for small household contents damage. A customer supplies a description, damage photo, and purchase receipt. A LangSmith Fleet agent reviews the evidence under a fictional policy and proposes one of three outcomes: `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT`, or `ADJUSTER_REVIEW`. A human adjuster makes the final decision; all payments are simulated.

## Fleet package (Module 4)

| File | Purpose |
| --- | --- |
| [`Fleet_Agent/AGENTS.md`](Fleet_Agent/AGENTS.md) | Coordinator instructions and skill order |
| [`Fleet_Agent/config.json`](Fleet_Agent/config.json) | Channels, schedule, design spec |
| [`Fleet_Agent/tools.json`](Fleet_Agent/tools.json) | Slack + optional SoR / d1 tools |
| [`Fleet_Agent/skills/*/SKILL.md`](Fleet_Agent/skills/) | Five skills (intake → curator) |
| [`Fleet_Agent/lessons/HHC-01-active.md`](Fleet_Agent/lessons/HHC-01-active.md) | Approved lessons (`HHC-01-L01`) |
| [`Fleet_Agent/Learning_Loop.md`](Fleet_Agent/Learning_Loop.md) | Correction → approval → CLM-003 / CLM-004 |

Install all five skills in LangSmith Fleet and paste `AGENTS.md` into the agent instructions.

## Demo claims

| Case | Folder | Expected route |
| --- | --- | --- |
| A (missing docs) | [CLM-001](Demo_Claims/CLM-001/) | `REQUEST_EVIDENCE` |
| B (lamp) | [CLM-002](Demo_Claims/CLM-002/) | `PROPOSE_PAYMENT` €60 |
| C (water stain — teaches lesson) | [CLM-003](Demo_Claims/CLM-003/) | Adjuster corrects → `HHC-01-L01` |
| D (applies lesson) | [CLM-004](Demo_Claims/CLM-004/) | `ADJUSTER_REVIEW` cites L01 |

## Try CLM-002

1. Create ClaimShift in Fleet; paste [`Fleet_Agent/AGENTS.md`](Fleet_Agent/AGENTS.md).
2. Add all skills under [`Fleet_Agent/skills/`](Fleet_Agent/skills/).
3. Connect `#claims-desk` and `@ClaimShift`.
4. Attach [`damage-photo.png`](Demo_Claims/CLM-002/damage-photo.png) and [`purchase-receipt.pdf`](Demo_Claims/CLM-002/purchase-receipt.pdf):

   > @ClaimShift CLM-002: Yesterday I accidentally knocked over my table lamp and it broke. Review the attached evidence under HHC-01 v1.

Expected: `PROPOSE_PAYMENT`, **€60** simulated (`max(0, min(80, 200) - 20)`).

## Learning loop (C → D)

1. Run CLM-003; adjuster posts correction (see [CLM-003 README](Demo_Claims/CLM-003/README.md)).
2. Curator drafts `HHC-01-L01`; adjuster replies `APPROVE_LESSON HHC-01-L01` and set lesson `status: APPROVED` in `HHC-01-active.md` (or paste approved block from curator output).
3. Run CLM-004; agent routes `ADJUSTER_REVIEW` with lesson cited — not payment despite photo + receipt.

## Other docs

| File | Purpose |
| --- | --- |
| [`Concept.md`](Concept.md) | Pitch narrative |
| [`Implementation_Scope.md`](Implementation_Scope.md) | Build menu |
| [`Fleet_Agent/DEMO_POLICY.md`](Fleet_Agent/DEMO_POLICY.md) | Standalone policy copy |

Hand-in bundle: [`ClaimShift_Fleet.zip`](ClaimShift_Fleet.zip) (regenerate after edits with `zip` from `Fleet_Agent/`).

Changes here do not update live Fleet automatically; copy into Fleet after edits.