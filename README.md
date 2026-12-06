# ClaimShift

A course-demo claims desk for small household-contents damage, built as a LangSmith Fleet agent that works in Slack. A customer posts a description, a photo and a receipt. `@ClaimShift` checks them against a fictional policy (HHC-01 v1) and either asks for missing evidence, proposes a simulated payment for an adjuster to approve, sends the claim to adjuster review, or, for anything big, unsafe or out of scope, **stops and hands it to a person**. Every outcome is decided by a person; every payment is simulated; every customer, store and receipt is fictional.

## How it works

```mermaid
flowchart LR
    M["Slack message<br/>@ClaimShift CLM-###"] --> I[claim-intake]
    I --> G1{escalation-gate G1}
    G1 -- "stop: >€500 stated, safety,<br/>asks for a person, theft/fire" --> H[HUMAN_HANDOFF<br/>page @claims-oncall]
    G1 --> E["evidence-inspector<br/>VLM + System One checks"]
    E --> G2{escalation-gate G2}
    G2 -- "stop: receipt >€500" --> H
    G2 --> R["hhc01-claim-review<br/>policy + active lessons"]
    R --> C{independent-checker}
    C -- PASS --> O["ADJUSTER_REVIEW / REQUEST_EVIDENCE /<br/>PROPOSE_PAYMENT"]
    O --> P[Adjuster approves or corrects]
    P -- CORRECTION --> L["claims-curator (22:00 UTC)<br/>draft lesson → APPROVE_LESSON"]
    L -. "Active lessons index" .-> R
    SOR[(Shared claim record)] --- I & E & R & P & L
```

- **Perception → judgement → decision → person.** The VLM describes the photo as structured data, a System One model answers small typed questions (state, type, instructions, criteria), plain rules choose the route, and a person approves.
- **Hard stops.** Above €500, on a safety risk, when the customer asks for a person, or for theft, fire, flood or liability: ClaimShift pages the on-call adjuster, tells the customer a specialist will contact them, and does no analysis.
- **Authority tiers.** Payouts up to €150 need an adjuster; above €150, a senior adjuster. A €0 result always goes to an adjuster.
- **Learning loop.** An adjuster's correction becomes a narrow lesson that two people approve; the same claim then changes route while nearby claims stay the same ([Learning_Loop.md](Fleet_Agent/Learning_Loop.md)).

## Repository map

| Path | What it is |
|---|---|
| [`Fleet_Agent/`](Fleet_Agent/) | **The agentic design (hand-in):** [`AGENTS.md`](Fleet_Agent/AGENTS.md), [`config.json`](Fleet_Agent/config.json), [`tools.json`](Fleet_Agent/tools.json), seven skills in [`skills/`](Fleet_Agent/skills/) (each with its `SKILL.md`), [`lessons`](Fleet_Agent/skills/hhc01-claim-review/HHC-01-active.md), [`DEMO_POLICY.md`](Fleet_Agent/DEMO_POLICY.md), [`Learning_Loop.md`](Fleet_Agent/Learning_Loop.md) |
| [`ClaimShift_Fleet.zip`](ClaimShift_Fleet.zip) | **The hand-in:** `Fleet_Agent/` at the root, plus `mcp_server/`, the `engine/` it runs, `scripts/serve_mcp_for_fleet.sh` and `Demo_Claims/D1_RESULTS.md` (rebuild: `python3 scripts/build_fleet_zip.py`) |
| [`Demo_Claims/`](Demo_Claims/README.md) | 22 fictional test claims: Slack message, files, typed check answers, expected route and reference output |
| [`engine/`](engine/) | The routing rules as plain Python (standard library only): the executable spec of AGENTS.md |
| [`tests/`](tests/) | Rule edge cases, all demo claims before and after the lesson, and consistency checks across docs, config, code and zip |
| [`mcp_server/`](mcp_server/README.md) | ClaimShift MCP server: the shared claim record, the routing engine and Liquid d1 (`liquid_d1_system_one`) as tools for Fleet |
| [`alvaro_mcp_server/`](alvaro_mcp_server/README.md) | Alvaro's merged extended MCP simulation: 18 tools for typed checks, corrections, lesson backtests and metrics. Its demo data and approval rules have been aligned with the group cases; the main Fleet harness uses `mcp_server/` as its record. |
| [`Pitch/`](Pitch/) | [12-page PDF pitch deck](Pitch/ClaimShift_Pitch_Deck.pdf), [Pablo's one-page PDF](Pitch/Pablo_Individual_One_Pager.pdf), the [deck outline](Pitch/Pitch_Deck_Outline.md), and [one-pager angles](Pitch/One_Pager_Angles.md). Rebuild PDFs: `python scripts/build_pdfs.py` (requires ReportLab). |
| [`Concept.md`](Concept.md) · [`Readings_Map.md`](Readings_Map.md) · [`Implementation_Scope.md`](Implementation_Scope.md) | Pitch narrative · course readings mapped to design choices · what is built and what is left |

## Run the core locally (no installs)

```bash
python3 -m unittest discover -s tests     # all rules, all 22 claims, docs/zip consistency
python3 -m engine list                    # every claim, before and after lesson HHC-01-L01
python3 -m engine show CLM-005            # the Slack message ClaimShift should post
python3 -m engine replay                  # the learning-loop before/after table
```

**Liquid d1.2 validation:** `LIQUID_API_KEY=... python3 scripts/run_d1_checks.py --write` sends available checks to Liquid d1.2 and saves [Demo_Claims/D1_RESULTS.md](Demo_Claims/D1_RESULTS.md). Filippos's recorded run routed 22/22 claims as expected, using d1 answers where inputs existed and fixture answers for missing photos. Only three photos were transmitted in that run; the four new demo photos still need a rerun. The same client ([`engine/d1.py`](engine/d1.py)) serves the Fleet agent through the MCP server's `liquid_d1_system_one` tool.

After editing a `claim.json`: `python3 -m engine docs`. After editing anything in `Fleet_Agent/`: `python3 scripts/build_fleet_zip.py`. The tests fail if you forget either.

The merged extended server has its own test suite: from `alvaro_mcp_server/`, install `requirements.txt` and `pytest`, then run `python -m pytest -q tests`. The root suite includes a cross-server check for the four shared demo cases.

## Set it up in LangSmith Fleet

1. **Create the agent** `ClaimShift` and paste [`AGENTS.md`](Fleet_Agent/AGENTS.md) as its instructions. Choose a vision-capable model.
2. **Skills:** add each folder in [`Fleet_Agent/skills/`](Fleet_Agent/skills/) as a skill, including its resource files (`stop_checks.json`, `system_one_checks.json`). The lessons file [`HHC-01-active.md`](Fleet_Agent/skills/hhc01-claim-review/HHC-01-active.md) travels inside the hhc01-claim-review skill.
3. **Channel:** Channels drawer → Slack → `/invite @ClaimShift` in `#claims-desk`. Mentions and DMs start runs; replies go in the thread.
4. **Schedules (UTC):** 22:00 daily (claims-curator); 07:00 weekdays (desk-digest); 10:00, 13:00 and 16:00 weekdays (watchdog). Use the prompts in [`config.json`](Fleet_Agent/config.json).
5. **Tools (Connections drawer):** the Slack tools, including *Write Private Message* for paging. Then the ClaimShift MCP server for the claim record, the rules and Liquid d1: run `LIQUID_API_KEY=... scripts/serve_mcp_for_fleet.sh`, add the printed URL and header with **+ Add custom MCP**, and set `claim_record_finalize` to **Ask** ([setup](mcp_server/README.md)).
6. **Memory approval (Knowledge drawer):** keep "Update memory and instructions" on **Ask**. The nightly curator never edits memory, so scheduled runs never hang waiting for approval.
7. **People:** map `@claims-adjusters`, `@claims-oncall`, `@senior-adjuster` and `@claims-ops-lead` to teammates (Slack user groups or named members).

Changes in this repo do not update Fleet automatically; copy them across after editing.

## Live demo (about 10 minutes)

CLM-002 (payment proposal) → CLM-001 (evidence request) → CLM-005 (€1,299 TV: handoff) → CLM-008 (sparks and a burn: handoff with the emergency notice) → CLM-004 before the lesson → CLM-003, correction, lesson approval → CLM-004 again (now adjuster review) → CLM-012 (still paid). The full script, messages and reference outputs are in [Demo_Claims/README.md](Demo_Claims/README.md). The four priority photos are now present and were AI-generated for this fictional demo; see [PHOTOS_NEEDED.md](Demo_Claims/PHOTOS_NEEDED.md).

## Hand-in checklist (Sunday 6 December)

- [x] Agentic design: `AGENTS.md`, `config.json`, `SKILL.md` (seven skills), `tools.json`, zipped
- [x] Learning loop that visibly changes behaviour, with regression cases
- [x] Hard stops (`HUMAN_HANDOFF`) and authority tiers
- [x] Liquid d1 as a tool: `liquid_d1_system_one` on the ClaimShift MCP server, checked end to end through a public tunnel
- [x] 22 test claims; fictional receipts for the live ones
- [x] Generated demo photos for CLM-003, CLM-004, CLM-006, CLM-012 ([PHOTOS_NEEDED.md](Demo_Claims/PHOTOS_NEEDED.md))
- [ ] One live run in Fleet with screenshots (handoff, payment, lesson before and after)
- [x] [Pitch deck PDF](Pitch/ClaimShift_Pitch_Deck.pdf) (12 pages, with cited sources and an assumptions-based market scenario)
- [ ] One-pager PDF per member: [Pablo's PDF](Pitch/Pablo_Individual_One_Pager.pdf) is ready; each other member still needs an original one-page PDF ([angles](Pitch/One_Pager_Angles.md))

See [SUBMISSION.md](SUBMISSION.md) for what to upload and what still needs a live Fleet screenshot.
