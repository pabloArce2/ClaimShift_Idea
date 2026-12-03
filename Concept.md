# ClaimShift: concept pitch

**One line:** a self-driving claims desk that settles simple household-damage claims quickly, hands anything big, unsafe or unusual to a named person at once, and gets better from every correction.

## Problem

Small household claims (a broken lamp, a stained rug) are frequent and repetitive, yet they wait in the same queue as complex ones. Adjusters spend their time chasing photos and receipts. Full automation is not acceptable either: insurers are adopting AI cautiously and with human oversight ([EIOPA](https://www.eiopa.europa.eu/eiopa-survey-generative-ai-shows-swift-cautious-adoption-among-europes-insurers-2026-02-02_en)).

## Solution

`@ClaimShift` is a teammate in the insurer's `#claims-desk` Slack channel, built on LangSmith Fleet. For every claim it opens a shared record, inspects the photo and receipt, and proposes exactly one route:

| Route | What happens | Who acts |
|---|---|---|
| `HUMAN_HANDOFF` | Claim above €500, a safety risk, a customer asking for a person, or theft, fire, flood or liability: ClaimShift stops, pages the on-call adjuster and solves nothing | A person takes over |
| `ADJUSTER_REVIEW` | Conflicting evidence, an exclusion question, low confidence, a possible duplicate, a €0 result or an approved lesson | An adjuster decides |
| `REQUEST_EVIDENCE` | Something required is missing or unreadable | ClaimShift asks the customer itself |
| `PROPOSE_PAYMENT` | Everything checks out | An adjuster approves (a senior adjuster above €150) |

Behind the desk, seven skills work in order: intake, an escalation gate, evidence inspection, policy review and an independent checker, plus a nightly curator and a morning digest. A VLM turns photos into structured observations; a System One model answers small typed questions about them; plain code turns the answers into a route. The same rules exist as a tested reference engine (`engine/`) and as an MCP server that Fleet can call.

## First market

Low-value **household-contents accidental-damage claims** under one sample policy (HHC-01). They are frequent, they come with photos and receipts, and the outcome is measurable. The paying customer is the insurer; the everyday users are adjusters and policyholders. The first promise is a shorter time to a clear outcome and fewer routine claims on adjusters' desks, measured in a pilot against the insurer's current process before claiming savings.

For the class demo everything is fictional: customers, stores, receipts, policy and payments. Twenty-two test claims cover every route and reason code; see [Demo_Claims/README.md](Demo_Claims/README.md).

## Shared record: the system of record for agents and humans

Every claim has one append-only record that adjusters and agents read and write through the same tools: the customer's account, the evidence, the policy version, each check answer, the agent's proposal, any handoff, the adjuster's correction and the final outcome. Keeping the agent's proposal next to the person's decision turns everyday work into evaluation data.

## Learning loop and moat

When an adjuster corrects a proposal, ClaimShift records it as a lesson candidate. The nightly curator drafts a narrow lesson in the vocabulary of the typed checks. An adjuster approves it, Fleet asks for a second approval of the memory edit, and the regression set is replayed. In the demo, one correction on CLM-003 changes CLM-004 from a €100 payment proposal to an adjuster review, while CLM-012 (a spill) and CLM-002 (a lamp) stay unchanged.

The moat is the insurer's own record of **evidence → decision → correction → outcome**, plus the reviewed lessons built from it. Anyone can buy the same models; nobody else has this record. Because the expertise lives in files and code rather than in a model, the insurer can change models without losing it.

## Competition and why now

Shift Technology, Tractable and Lemonade show that insurers already buy AI for claims, and Guidewire shows how valuable the core system of record is. ClaimShift's angle is a narrow, visibly safe start with hard stops, and learning from the insurer's own corrections, delivered as a teammate in the tools adjusters already use. It is possible now because System One models make calibrated typed judgements cheap, System-1 VLMs make perception fast, and agent platforms such as Fleet put agents into Slack with per-tool approvals.

## Risks and how the design answers them

| Risk | Answer |
|---|---|
| Wrong or unfair outcomes | People decide every outcome; independent checker; override-rate and fairness monitoring in the digest |
| Accusing customers | Duplicates and repeat claims are review signals described neutrally; the checker blocks accusatory words |
| Runaway autonomy | Hard stops, authority tiers, tools set to Ask, 4-hour watchdog |
| Lessons that over-reach or go stale | Narrow triggers, `does_not_apply_to`, regression replay, retirement on policy change |
| Data protection | Fictional data in the demo; claim IDs only in digests; record access through authenticated tools |

More: [Pitch/Pitch_Deck_Outline.md](Pitch/Pitch_Deck_Outline.md) (slides and market sizing), [Readings_Map.md](Readings_Map.md) (course readings), [Implementation_Scope.md](Implementation_Scope.md) (what is built).
