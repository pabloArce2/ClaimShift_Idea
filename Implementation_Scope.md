# ClaimShift: implementation scope

What is built in this repository, what still needs the team before the hand-in, and what would come next. Everything uses fictional claims, a fictional policy and simulated payments.

**Legend:** [x] built and tested in the repo · [ ] still to do · *(Fleet)* configured in LangSmith Fleet, verify in a live run

## 1. Customer intake and communication

- [x] Slack intake (mention or DM) with claim ID, item, incident, stated amount and policy version (`claim-intake`)
- [x] Evidence matrix: `PRESENT` / `MISSING` / `UNREADABLE` / `NOT_CHECKED`; customer text is never treated as a receipt
- [x] One clear evidence request listing exactly what is missing (`REQUEST_EVIDENCE`, CLM-001, CLM-009, CLM-016)
- [x] Customer messages limited to acknowledgements, evidence requests and handoff notices; never an outcome
- [ ] *(Fleet)* Live run of the intake in `#claims-desk`
- Next: customer status page, multilingual messages, guided photo instructions

## 2. Evidence inspection

- [x] Perception layer: VLM returns structured observations (item label, damage boxes); never a verdict
- [x] Receipt extraction fields (ID, merchant, date, line items, total)
- [x] 8 typed System One checks with state, type, instructions and criteria (`system_one_checks.json`)
- [x] Unsure answers handled by criteria (clearer photo, adjuster review, or treat as unknown)
- [x] `VISUAL_CHECK_NOT_PERFORMED` instead of guessing when a photo cannot be opened (CLM-022)
- [x] Reused-receipt detection through the claim record (CLM-011)
- [ ] Photos for the water-damage and appliance claims ([PHOTOS_NEEDED.md](Demo_Claims/PHOTOS_NEEDED.md))
- Next: duplicate-image detection, multiple photos per claim, video

## 3. Policy, money and authority

- [x] HHC-01 v1: coverage, exclusions, €200 limit, €20 deductible ([DEMO_POLICY.md](Fleet_Agent/DEMO_POLICY.md))
- [x] Deterministic payout formula and routing priority (`engine/hhc01.py`, mirrored in the skills)
- [x] Authority tiers: adjuster up to €150 payout, senior adjuster above (CLM-006)
- [x] €0 result goes to an adjuster (CLM-010)
- [x] Unsupported policy versions go to review (CLM-018)
- Next: more claim types with people in the loop, repair-vs-replace, multiple policy versions

## 4. Hard stops: contact a person, do not solve

- [x] `HUMAN_HANDOFF` for claims above €500 (stated amount at G1 or receipt total at G2), safety or injury, customer requests or complaints, and out-of-mandate claim types (`escalation-gate`)
- [x] Page `@claims-oncall`, private message for high-value and safety stops, emergency-number notice for safety
- [x] `TAKEOVER` / `RETURN_TO_AGENT` commands; 4-hour watchdog re-pages and alerts the ops lead (`desk-digest`)
- [x] Demo claims CLM-005, CLM-008, CLM-013, CLM-015, CLM-019
- [ ] *(Fleet)* Confirm the exact name of Slack's *Write Private Message* tool in the Connections drawer

## 5. Specialised agents and human roles

- [x] Seven skills: claim-intake, escalation-gate, evidence-inspector, hhc01-claim-review, independent-checker, claims-curator, desk-digest
- [x] Human roles with explicit permissions: adjuster, senior adjuster, on-call adjuster, claims ops lead (`AGENTS.md` → The team)
- [x] Independent checker as code (`engine/checker.py`) and as a skill
- Next: workload assignment across adjusters, quality sampling of settled claims

## 6. Shared claim record (system of record)

- [x] Append-only, dated entries; proposal kept next to the adjuster's decision
- [x] `claim_record_get` / `append` / `search` / `finalize` in the MCP server, with seed data
- [x] `claim_record_finalize` refuses agent decisions and is designed to run on Ask
- [x] Fallback when the MCP server is not connected: `RECORD:` blocks in the claim thread
- [ ] *(Fleet)* Optional: expose the MCP server over HTTPS and add it as a custom MCP connection
- Next: permission-controlled views, exportable claim packet, links to core claims systems

## 7. Fleet, Slack, schedules and tools

- [x] Channel, schedules, tools and approval modes specified in `config.json` and `tools.json`
- [ ] *(Fleet)* `@ClaimShift` in `#claims-desk`; three schedules in UTC; Slack tools; memory approval on Ask
- [x] Available checks run against real Liquid d1 (`d1.2`): 22/22 claims routed as expected with d1 answers where inputs existed and fixture answers for missing photos. Three photos were sent; four new photos need a rerun ([D1_RESULTS.md](Demo_Claims/D1_RESULTS.md))
- [x] Live d1 inside Fleet through the ClaimShift MCP server (`liquid_d1_system_one`; Liquid offers no MCP URL of its own). The server holds the key; `scripts/serve_mcp_for_fleet.sh` puts it online. The shared Render service needs a redeploy with `LIQUID_API_KEY` to expose it. Without it, the agent labels its own answers `llm_fallback`

## 8. Memory, learning loop and evaluation

- [x] Corrections flagged as `lesson_candidate`; nightly curator drafts; `APPROVE_LESSON` plus Fleet memory approval
- [x] Scheduled runs never edit memory (so they never hang waiting for approval)
- [x] HHC-01-L01 with trigger, scope (`does_not_apply_to`) and regression set; the base rules do not contain it (tested)
- [x] Before/after replay: CLM-003, CLM-004 and CLM-014 change; CLM-002 and CLM-012 do not
- [x] Desk health metrics in the digest: override rate, evidence-request rate, formula errors, first response
- Next: compare prompts and models on the same replay set; fairness monitoring by claim type

## 9. Course submission artifacts

- [x] `AGENTS.md`, `config.json`, seven `SKILL.md` files, `tools.json`, zipped as `ClaimShift_Fleet.zip`
- [x] Readings mapped to design choices ([Readings_Map.md](Readings_Map.md))
- [ ] Pitch deck PDF (content: [Pitch/Pitch_Deck_Outline.md](Pitch/Pitch_Deck_Outline.md))
- [ ] One-pager PDF per member (angles: [Pitch/One_Pager_Angles.md](Pitch/One_Pager_Angles.md))
- [ ] Screenshots from one live Fleet run for the deck

## Demo claims

All 22, with expected routes before and after the lesson: [Demo_Claims/README.md](Demo_Claims/README.md).
