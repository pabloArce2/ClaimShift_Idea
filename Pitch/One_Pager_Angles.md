# One-pager angles (one per group member)

Each member writes their own one-page PDF connecting **one** ClaimShift design choice to the week 10–13 readings. These are starting points: thesis, design facts to cite, readings to connect, and the limitation to address. Write the argument in your own words.

A good one-pager: one claim in the first sentence, two or three readings connected to concrete files or test results, one honest limitation, and a closing line on what you would measure.

---

## 1. The learning loop: corrections become reviewed memory

- **Thesis:** ClaimShift gets better from real work because an adjuster's correction becomes a narrow, approved, regression-tested lesson. The model is never retrained.
- **Design facts:** CLM-003 correction → HHC-01-L01 draft → `APPROVE_LESSON` plus Fleet's memory-edit approval → CLM-004 changes route, CLM-012 does not (`python3 -m engine replay`). Scheduled runs never edit memory.
- **Readings:** LangChain knowledge factory (agents flag, a curator updates); Anthropic agent memory (layers, offline consolidation, drift); Nadella (own the learning loop); Dorsey (the company as an intelligence).
- **Limitation:** lessons can over-generalise or go stale. The answer: a `does_not_apply_to` list, the regression set, and retiring lessons when the policy changes.

## 2. System One + VLM: the model judges, the code decides

- **Thesis:** splitting perception (VLM), judgement (typed System One checks) and decision (code) makes the desk cheaper, testable and harder to talk into a wrong answer.
- **Design facts:** 11 checks with state, type, instructions and criteria; criteria decide what "unsure" does (a safety check that is unsure stops the claim; an unsure photo asks for a clearer one); unit tests for every rule and all 22 demo claims.
- **Readings:** TypeSafe (System One, typed outputs that cannot break schema but can be wrong); NVIDIA VFlash (structured System-1 perception); DeepMind economics of intelligence (cheap calibrated judgement changes the cost of coordination).
- **Limitation:** typed answers can still be confidently wrong. Calibrated thresholds, an independent checker and human approval are the mitigation.

## 3. Self-driving, with hard stops: when the agent must call a person

- **Thesis:** autonomy is only safe when the boundaries are explicit and enforced by the harness. ClaimShift solves routine claims and refuses to solve the rest.
- **Design facts:** `HUMAN_HANDOFF` above €500, on safety risks, on customer requests and outside its mandate; the agent pages `@claims-oncall`, sends a private message, and the watchdog re-pages after 4 h; `claim_record_finalize` is set to Ask.
- **Readings:** Masad (self-driving company, Agent Habitat with permissions and approvals); Andon Labs' AI-run store (what happens with a budget and weak boundaries); Shevlin on agency (check your notes).
- **Limitation:** stop rules can fire needlessly. Thresholds are deliberately cautious for safety, and `RETURN_TO_AGENT` lets a person hand a claim back.

## 4. The shared claim record as system of record and moat

- **Thesis:** the durable asset is not the model but the record of evidence → decision → correction → outcome, written by people and agents through the same tools.
- **Design facts:** append-only entries; proposal kept next to the adjuster's decision; `claim_record_search` finds reused receipts (CLM-011) and repeat claimants (CLM-021); the MCP server exposes the same tools to every agent.
- **Readings:** a16z (system of record for agents and humans; agents weaken UI lock-in); Dorsey (every company a mini-AGI); Nadella (ecosystem, not model).
- **Limitation:** a record is only valuable if it is trusted. Neutral language, audit trail, data protection and fairness monitoring.

## 5. The multiplayer desk: an AI coworker in Slack

- **Thesis:** putting the agent in the team's channel, with commands people already understand, turns it from a tool into a teammate and makes coordination visible.
- **Design facts:** `@ClaimShift` in `#claims-desk`; commands `CORRECTION`, `APPROVE_LESSON`, `TAKEOVER`, `RETURN_TO_AGENT`; morning digest and watchdog instead of status meetings.
- **Readings:** YC rise of AI coworkers (multiplayer, always-on teammates); Bratton, Agüera y Arcas & Manyika (symbiotic intelligence, people and agents deciding together); Dorsey (from hierarchy to intelligence); DeepMind (coordination as the unit of value).
- **Limitation:** channel noise and over-reliance on the agent. One message per claim thread, digests instead of pings, and clear human ownership.

---

Sources for every reading: [Readings_Map.md](../Readings_Map.md). Rows marked ⚠ there could not be verified online; use your course notes for those.
