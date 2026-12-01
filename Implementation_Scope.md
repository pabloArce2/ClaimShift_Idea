# ClaimShift — implementation menu and project scope

This is a menu of things the group **could implement**, with a recommended end-to-end class demo. Use fictional claims and a fictional policy until a real insurer provides data, authority, and integrations.

## Recommended end-to-end demo

Build one narrow workflow that visibly completes the loop:

1. A customer submits a short description, damage photo, and invoice for a household item.
2. `@ClaimShift` opens a shared claim record and identifies missing evidence.
3. A VLM and a typed decision model answer small questions about the submitted material.
4. A rule-based policy check proposes `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT`, or `ADJUSTER_REVIEW`.
5. An adjuster sees the evidence and reason in `#claims-desk`, then approves or corrects the proposal.
6. The claim records a simulated final payment or an unresolved status.
7. A nightly review converts one confirmed correction into a proposed skill update.
8. A fourth claim demonstrates how the approved lesson changes the next recommendation.

This single sequence covers the assignment's agent team, System One and VLM combination, human and token capital, shared record, memory, Fleet channel, schedule, and Slack teammate.

## 1. Customer intake and communication

**Core**

- [ ] Claim form or Slack intake with claimant ID, item, incident description, date, claimed amount, and policy ID.
- [ ] Upload damage photos and an invoice or receipt.
- [ ] Confirm receipt and show the claim's current status.
- [ ] Ask for a missing photo, invoice, or description in one clear message.

**Expansion**

- [ ] Guided photo instructions and examples of useful evidence.
- [ ] Short video upload.
- [ ] Customer status page and automatic updates.
- [ ] Plain-language decision explanation and a way to request review.
- [ ] Multilingual customer messages.

## 2. Evidence inspection

**Core**

- [ ] Check whether each image is readable and shows the claimed item.
- [ ] Extract the invoice's item name, date, and price into structured fields.
- [ ] Ask narrow questions such as `visible_damage?`, `item_matches_invoice?`, and `needs_human_review?`.
- [ ] Preserve the source photo or invoice behind every extracted fact.

**Expansion**

- [ ] Detect duplicate or reused images within the insurer's own claims.
- [ ] Compare several photos of the same item.
- [ ] Compare a submitted image with an earlier verified image, when available.
- [ ] Flag conflicts between the customer description, images, and invoice.
- [ ] Use video for motion or sequence evidence where it is genuinely useful.

Image evidence can support a question; it cannot, by itself, prove when damage happened or that a customer committed fraud. Uncertain cases go to an adjuster.

## 3. Policy and claim decision

**Core**

- [ ] One versioned fictional policy with coverage, exclusions, deductible, and payment limit.
- [ ] A deterministic calculation of the proposed payment from the approved policy fields.
- [ ] Routing to `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT`, or `ADJUSTER_REVIEW`.
- [ ] A short reason showing which evidence and policy rule supported the proposal.
- [ ] An approval threshold for claims above the insurer's chosen limit.

**Expansion**

- [ ] More claim types, such as theft, accidental breakage, and water damage.
- [ ] Multiple policy versions and policyholders.
- [ ] Repair-versus-replacement options.
- [ ] Specialist investigation queue for unusual patterns.
- [ ] Reopened claims and appeals.
- [ ] Real payment preparation after an insurer approves the integration and authority.

Treat an unusual pattern as a **review signal**, never an automated accusation. Payment, denial, and investigation authority must be explicit in the insurer's workflow.

## 4. Specialized agents and human roles

**Core**

- [x] **Intake agent:** `Fleet_Agent/skills/claim-intake/SKILL.md`
- [x] **Evidence agent:** `Fleet_Agent/skills/evidence-inspector/SKILL.md`
- [x] **Policy agent:** `Fleet_Agent/skills/hhc01-claim-review/SKILL.md`
- [x] **Independent checker:** `Fleet_Agent/skills/independent-checker/SKILL.md`
- [ ] **Human adjuster:** approves, changes, or escalates the proposal.
- [x] **Memory curator:** `Fleet_Agent/skills/claims-curator/SKILL.md` + `Learning_Loop.md`

**Expansion**

- [ ] Workload assignment across adjusters.
- [ ] Specialist handoff for complex claims.
- [ ] Quality-review agent sampling settled cases.
- [ ] Customer support agent for status questions.

These can be six agents or six labelled passes in one Fleet agent for the demo. Describe the implementation honestly.

## 5. Shared claim record: system of record

**Core**

- [ ] Stable claim ID and one timeline per claim.
- [ ] Policy version, submitted evidence, extracted facts, and source links.
- [ ] Typed model answers and uncertainty values.
- [ ] Proposed route, policy calculation, reason, and named human owner.
- [ ] Adjuster approval or correction, final amount, and final status.
- [ ] Trace ID or a local demo log connecting actions to evidence.

**Expansion**

- [ ] Permission-controlled customer and adjuster views.
- [ ] Full change history and version comparison.
- [ ] Exportable claim packet for audit or appeal.
- [ ] Links to insurer systems, repair partners, and payment systems.

Keep both the agent's initial suggestion and the adjuster's correction. The difference is essential training and evaluation data.

## 6. Fleet, Slack, schedule, and tools

**Core**

- [ ] A Fleet agent named `@ClaimShift` connected to `#claims-desk`.
- [ ] Slack mention or direct-message trigger for a new case or adjuster question.
- [ ] Daily scheduled run that summarizes open cases and drafts memory candidates.
- [ ] Read and write tools for the fictional claim register.
- [ ] Visual inspection tool and a typed decision tool such as Liquid AI d1, if connected.
- [ ] Slack reply tool for an internal recommendation and approval request.

**Expansion**

- [ ] Customer email trigger.
- [ ] Insurer policy database connection.
- [ ] Invoice OCR and claim-management-system connection.
- [ ] Payment system connection with explicit approval controls.

Fleet supports [Slack channels](https://docs.langchain.com/langsmith/fleet/channels) and [recurring schedules](https://docs.langchain.com/langsmith/fleet/schedules). The other listed tools describe interfaces to build or connect; a classroom run should label mock outputs clearly.

## 7. Memory and evaluation

**Core**

- [ ] Flag claims where the adjuster changed the agent's recommendation.
- [ ] Store the correction, reason, source claim, and final result.
- [ ] Nightly curator drafts a reusable lesson or skill change.
- [ ] Human reviews the lesson before it becomes active.
- [ ] Replay fixed test cases to see whether the change helps.
- [ ] Track time to decision, missing-evidence requests, adjuster overrides, payout calculation errors, reopened claims, and appeals.

**Expansion**

- [ ] Compare different prompts, tools, or decision thresholds on the same test set.
- [ ] Monitor whether certain customers or claim types receive consistently worse outcomes.
- [ ] Separate short-lived case facts from long-lived policy guidance and approved lessons.
- [ ] Retire memories that become outdated when the insurer changes its policy.

The learning-loop design follows the idea of retaining useful corrections across sessions described in [Anthropic's agent-memory research](https://www.anthropic.com/research/components-of-agent-memory).

## 8. Course submission artifacts

- [x] `AGENTS.md`: mission, roles, approval limits, escalation, and shared-record rules.
- [x] `config.json`: model and workflow configuration, channels, schedules, and statuses as a design specification.
- [x] `SKILL.md`: five skills under `Fleet_Agent/skills/` (stub `SKILL.md` points to canonical paths).
- [x] `tools.json`: proposed tool schemas and permissions.
- [ ] Pitch deck PDF: problem, solution, value, beachhead market/TAM method, system of record, and moat.
- [ ] Individual one-page PDF per member: one design choice tied to the week 10–13 readings.

**Suggested one-pager angle:** Explain why an adjuster's correction becomes a reviewed memory and how the team checks whether it actually improves future payouts. The final amount paid is an outcome signal; reopening and appeals help reveal whether that outcome held up.

## Four sample claims for the demo

| Case | Situation | Expected route |
| --- | --- | --- |
| A | Broken lamp, clear photo, matching receipt, sample policy covers it. | Propose payment within the demo limit. |
| B | Damaged rug, photo present, no purchase evidence. | Request evidence. |
| C | Water-stained item with uncertain cause or timing. | Adjuster review. |
| D | Similar to a previous case corrected by an adjuster. | Use the approved lesson and show the changed recommendation. |
