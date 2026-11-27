# ClaimShift

ClaimShift is a course-demo claims desk for small household contents damage. A customer supplies a description, damage photo, and purchase receipt. A LangSmith Fleet agent reviews the evidence under a fictional policy and proposes one of three outcomes: `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT`, or `ADJUSTER_REVIEW`. A human adjuster makes the final decision; all payments are simulated.

## Current working demo

- A Fleet agent reviews claims using the instructions in [`Fleet_Agent/AGENTS.md`](Fleet_Agent/AGENTS.md).
- The reusable `hhc01-claim-review` skill contains the HHC-01 v1 policy in [`Fleet_Agent/SKILL.md`](Fleet_Agent/SKILL.md).
- The agent runs as `@ClaimShift` in the Slack `#claims-desk` channel. The live Fleet and Slack connections are configured in those services, not stored in this repository.
- CLM-001 demonstrates missing-evidence routing. CLM-002 demonstrates reading an attached photo and receipt and proposing a **€60 simulated payment** from an €80 receipt, €200 policy limit, and €20 deductible.

Changes to these local files do not update the live Fleet agent automatically; copy revised instructions or skill content into Fleet after editing.

## Try CLM-002

1. Create or open the ClaimShift agent in LangSmith Fleet and paste [`Fleet_Agent/AGENTS.md`](Fleet_Agent/AGENTS.md) into its instructions.
2. Add a Fleet skill named `hhc01-claim-review`, using the description and policy instructions in [`Fleet_Agent/SKILL.md`](Fleet_Agent/SKILL.md).
3. Connect the agent to Slack and invite it to `#claims-desk`.
4. Attach [`damage-photo.png`](Demo_Claims/CLM-002/damage-photo.png) and [`purchase-receipt.pdf`](Demo_Claims/CLM-002/purchase-receipt.pdf) to a Slack message:

   > @ClaimShift CLM-002: Yesterday I accidentally knocked over my table lamp and it broke. Review the attached evidence under HHC-01 v1.

The expected proposal is `PROPOSE_PAYMENT` with `max(0, min(€80, €200) - €20) = €60` simulated. The agent must say when it cannot access an attachment, and the adjuster remains responsible for approval.

## Project files

| File | Purpose |
| --- | --- |
| [`Concept.md`](Concept.md) | Startup concept and pitch narrative |
| [`Implementation_Scope.md`](Implementation_Scope.md) | Implementation options and recommended demo |
| [`Fleet_Agent/AGENTS.md`](Fleet_Agent/AGENTS.md) | Agent behavior and routing instructions |
| [`Fleet_Agent/SKILL.md`](Fleet_Agent/SKILL.md) | Persistent HHC-01 v1 Fleet skill |
| [`Fleet_Agent/DEMO_POLICY.md`](Fleet_Agent/DEMO_POLICY.md) | Standalone copy of the fictional demo policy |
| [`Demo_Claims/CLM-002/`](Demo_Claims/CLM-002/) | Fictional photo and receipt for the complete-claim test |

## Next build steps

The shared claim record, adjuster correction workflow, nightly curator, typed decision tool, and final assignment artifacts are still design work. See [`Implementation_Scope.md`](Implementation_Scope.md) for the proposed sequence. Keep the Fleet skill and standalone policy in sync when editing policy terms.
