# ClaimShift — concept pitch

**One-line idea:** A self-driving claims desk that helps insurers settle simple household damage quickly and brings an adjuster into every uncertain case.

## The customer experience

A customer breaks a lamp or discovers a water-stained rug. They open a claim, describe what happened, and upload photos and a receipt. ClaimShift immediately creates a case, checks whether the evidence is complete, and gives a clear next step: provide a missing detail, receive a proposed payment, or speak with an adjuster. The customer can see the status and the reason for each request.

Several specialist agents work together behind the desk. One organizes the submission, one checks what the images and invoice show, one applies the insurer's policy, and one checks the proposed decision. The agents can handle routine steps on their own within limits set by the insurer. An adjuster handles unclear damage, policy exceptions, larger payments, and possible misuse. The adjuster can correct the case before a final decision is made.

## The first market

Start with **low-value household contents damage** under one sample insurer policy. These claims give the team repeatable decisions, photographs, invoices, and a measurable result. The paying customer is an insurer; the everyday users are policyholders and adjusters. The first commercial promise is a shorter time to a clear claim outcome, with fewer routine cases occupying adjusters. A pilot would measure this against the insurer's existing process before claiming savings.

For the class presentation, use fictional customers, a fictional policy, and simulated payments. Show three cases: a complete claim that qualifies for a proposed payment, an incomplete claim that needs another document, and an uncertain claim sent to an adjuster. The adjuster corrects one recommendation and the team applies that lesson to a fourth case.

## Shared record and learning advantage

Every claim has one case record that both humans and agents can read. It stores the customer's account, the evidence, the applicable policy version, the questions asked, the proposed decision, the adjuster's correction, and the final outcome. This is the **system of record for agents and humans**.

The desk improves when real work reveals a mistake. An adjuster might explain that a visible water stain does not establish when the damage happened, or that a particular invoice belongs to a different product. A review agent flags the correction; a nightly curator groups recurring lessons; a human approves any change to the desk's working instructions. The record of **evidence → decision → correction → final payment or reopening** becomes ClaimShift's advantage. Final paid amounts, reopened cases, and customer appeals provide outcome signals for checking whether the workflow improved.

## Why it fits Module 4

ClaimShift gives the group a concrete problem, solution, value proposition, market, and moat. It also provides an end-to-end example of specialized agents, a visual model, small typed decisions, human approval, persistent memory, and a learning loop. The agent can work as `@ClaimShift` in `#claims-desk`, responding to new cases and preparing a scheduled daily review. The detailed implementation menu is in [Implementation_Scope.md](Implementation_Scope.md).

The initial design keeps a named human responsible for disputed or high-impact decisions. This is consistent with [EIOPA's description of current AI use in insurance claims](https://www.eiopa.europa.eu/eiopa-survey-generative-ai-shows-swift-cautious-adoption-among-europes-insurers-2026-02-02_en), which emphasizes human oversight.
