# ClaimShift: pitch deck outline (12 slides + appendix)

Slide-by-slide content for the PDF deck: headline, what goes on the slide, a visual, speaker notes and sources. Market figures marked **A1–A2** and **B1–B4** are stated assumptions, not facts. Say so on the slide and check them against an insurer's annual report or Insurance Europe statistics if you can. Open every linked source once before the PDF goes out: the figures were gathered from public pages on 2 December 2026, several of them vendor-reported.

---

## 1. Title

**ClaimShift: the self-driving claims desk that knows when to call a person**

- Small household-contents claims settled in minutes; big, unsafe or unusual ones handed to a named adjuster at once.
- Visual: the Slack thread for CLM-002 (proposal) next to CLM-005 (handoff).
- Notes: one sentence on the team, then go straight to the problem.

## 2. Problem

**Simple claims wait in the same queue as hard ones**

- Accidental damage is the most common home-insurance claim type in UK data: 19% of claims, average payout £615 ([Which?](https://www.which.co.uk/news/article/the-most-common-home-insurance-claims-ajOQH1x0W5fK)).
- Simple and complex claims share one queue, and adjuster time goes to chasing receipts and photos. Use a pilot insurer's own cycle-time data here rather than a generic industry figure.
- Full automation is not the answer: insurers adopt AI cautiously and stress human oversight ([EIOPA](https://www.eiopa.europa.eu/eiopa-survey-generative-ai-shows-swift-cautious-adoption-among-europes-insurers-2026-02-02_en)).
- Visual: a queue in which a €15 mug, a €1,299 TV and a leak claim all wait behind each other.

## 3. Solution

**An agent teammate in the claims channel: routine work alone, judgement to people**

- `@ClaimShift` in `#claims-desk` opens the claim record, inspects photo and receipt, and proposes one of four routes.
- **Acts alone:** asks for missing evidence (CLM-001). **Proposes:** payments for an adjuster to approve (CLM-002). **Stops:** claims above €500, safety risks, customer requests, theft or fire, all handed to the on-call adjuster with no analysis (CLM-005, CLM-008).
- Visual: the four routes as a funnel: HUMAN_HANDOFF → ADJUSTER_REVIEW → REQUEST_EVIDENCE → PROPOSE_PAYMENT.
- Notes: "self-driving company" (Masad) with an Agent Habitat: permissions and approvals stay in place.

## 4. How it works

**Perception → System One → rules → people**

- VLM turns photos into structured observations (boxes, labels): System-1 style, like NVIDIA's VFlash.
- A System One model answers 11 typed questions, each with state, type, instructions and criteria (TypeSafe's Noul, Choice and Score).
- Plain code composes the answers into one route; the same rules run in Fleet and in `engine/`, and are tested on 22 claims.
- Visual: the architecture diagram from README.md, with the Fleet pieces labelled (channels, schedules, tools, skills).
- Notes: "the model judges, the code decides, the human approves". Errors are cheap to find because each layer is tested on its own.

## 5. Safety by design

**Approval gates enforced by the harness, not just the prompt**

| Gate | How it is enforced |
|---|---|
| Final decisions | `claim_record_finalize` set to **Ask** in Fleet: Approve/Deny buttons in Slack |
| Payouts above €150 | Senior adjuster approval (`SENIOR_APPROVAL_REQUIRED`) |
| Claims above €500, safety, customer requests, out of mandate | `HUMAN_HANDOFF`: page on-call, private message, 4 h watchdog |
| Lessons | `APPROVE_LESSON` plus Fleet's memory-edit approval |
| Language | Independent checker blocks accusations; never says "fraud" |

- Notes: Andon Labs' AI-run store over-ordered stock when it had a budget and few boundaries. ClaimShift's boundaries are hard-coded and tested.

## 6. System of record for agents and humans

**One claim record that adjusters and agents both write to**

- Append-only entries: submission → intake → observations → proposal → handoff/correction → final.
- The agent's proposal is kept next to the adjuster's decision; the difference is training data.
- Same tools for people and agents (`claim_record_*` over MCP), the a16z idea of a system of record shared by agents and humans.
- Visual: the CLM-003 record as a timeline.

## 7. The learning loop (live demo)

**The same claim, a different route after one correction**

| Claim | Before lesson | After lesson |
|---|---|---|
| CLM-004 water through the ceiling | PROPOSE_PAYMENT €100 | ADJUSTER_REVIEW (LESSON:HHC-01-L01) |
| CLM-012 vase spilled on rug | PROPOSE_PAYMENT €70 | PROPOSE_PAYMENT €70 (lesson does not over-reach) |
| CLM-002 lamp | PROPOSE_PAYMENT €60 | PROPOSE_PAYMENT €60 |

- Flow: adjuster correction → curator drafts (knowledge factory) → two human approvals → regression replay.
- Notes: memory consolidated offline, people approve what is injected (Anthropic); the firm owns its loop (Nadella).

## 8. Moat

**Data + workflow → reviewed memories that compound**

- Every correction becomes a narrow, tested lesson that belongs to the insurer.
- Competitors can buy the same models; they cannot buy this insurer's record of evidence → decision → correction → outcome.
- Model-independent: skills, checks, lessons and records are files and code, so swapping the model keeps the expertise (Nadella's test).
- Switching cost grows with every approved lesson and every claim in the record.

## 9. Market

**Start narrow, grow along the record**

| Layer | Estimate | How |
|---|---|---|
| TAM: claims handling across European non-life insurance | **€57–72 bn / year** | €718 bn non-life premiums in 2024 ([Insurance Europe](https://insuranceeurope.eu/mediaitem/7159f753-52ee-4995-9c37-3947b166e430/Insurance+Europe+-+Strength+in+numbers.pdf?inline=1)) × **A1** claims-handling cost 8–10% of premiums |
| SAM: household property claims handling | **€9–14 bn / year** | TAM × **A2** home lines 15–20% of non-life premiums |
| Beachhead: simple accidental-damage contents claims in the EU | **€240–360 m / year** | 202 m EU households ([Eurostat](https://ec.europa.eu/eurostat/statistics-explained/index.php/Household_composition_statistics)) × **B1** 60% with contents cover × **B2** 5% claim each year × **B3** 40% simple accidental damage under €500 ≈ 2.4 m claims × **B4** €100–150 handling cost per claim |

- Anchors for the assumptions: UK regulator data show home claim frequencies of roughly 5–15% depending on insurer and product ([FCA value measures](https://www.fca.org.uk/publications/data/general-insurance-value-measures-data-comparison-2016-17)); Aviva's modelled view puts nearly half of contents claims down to accidental damage ([LoveMoney](https://www.lovemoney.com/news/amp/5038/meet-mr--mrs-average)); AI-native Lemonade says its automation brings loss-adjustment expenses to roughly 4% of premiums, well below traditional levels (company-reported; coverage in [PYMNTS](https://www.pymnts.com/earnings/2026/lemonade-and-porch-show-ai-is-rewriting-insurance-math/); confirm in Lemonade's latest shareholder letter before quoting).
- Notes: be explicit that A1–B4 are assumptions. The point of the slide is the ladder, not the decimals.

## 10. Business model and value

**Paid per claim handled, priced below today's handling cost**

- Per-claim fee for claims ClaimShift processes (e.g. €10–15 against an assumed €100–150 handling cost), plus a platform fee for the claim record.
- Pilot promise, measured against the insurer's current process: time to first response, time to decision, adjuster minutes per claim, override rate, payout formula errors (0 by design), reopened claims and appeals.
- Notes: do not claim savings before a pilot measures them.

## 11. Competition

| Player | What they do | Why ClaimShift is different |
|---|---|---|
| Shift Technology | Agentic "Shift Claims" (May 2026) across the claims lifecycle; vendor-reported 60% automation for early adopters ([FF News](https://insurtech.ffnews.com/newsarticle/insurtech/shift-technology-launches-shift-claims-to-power-claims-transformation-with-agentic-ai/)) | Narrow start, visible hard stops, lessons from the insurer's own corrections |
| Tractable | Computer-vision damage appraisal for motor and property | Perception is one layer for us; the moat is the correction record and workflow |
| Lemonade | Full-stack AI-native insurer | We equip incumbents rather than compete with them |
| Guidewire | Core policy, billing and claims system of record for 570+ insurers; FY2026 revenue $1.48 bn ([Guidewire](https://www.guidewire.com/about/press-center/press-releases/20260903/guidewire-announces-fourth-quarter-and-fiscal-year-2026-financial-results.md)) | An agent-native record of evidence → decision → correction that plugs into the core system |

## 12. Roadmap and ask

- **Now (demo):** one fictional policy, 22 tested claims, Fleet agent in Slack, MCP claim record.
- **Pilot (3 months):** one insurer, simple contents claims, shadow mode first (ClaimShift proposes, adjusters decide as usual), then live.
- **Next:** escape-of-water and theft *with* people in the loop, repair-vs-replace, more policy versions, links to the core system.
- **Risks we manage:** fairness monitoring by claim type, no automated denial, GDPR-compliant records, human accountability for every decision.
- **Ask:** a design-partner insurer and access to anonymised historical claims for the replay set.

---

## Appendix slides

- **A1. Demo script** (from [Demo_Claims/README.md](../Demo_Claims/README.md)): CLM-002 → CLM-001 → CLM-005 → CLM-008 → CLM-004 → CLM-003 + correction + approval → CLM-004 again → CLM-012.
- **A2. Agentic design files:** AGENTS.md, config.json, seven SKILL.md files, tools.json, and what each does.
- **A3. Test evidence:** screenshot of `python3 -m unittest discover -s tests` and `python3 -m engine replay`.
- **A4. Readings map:** one slide from [Readings_Map.md](../Readings_Map.md).
