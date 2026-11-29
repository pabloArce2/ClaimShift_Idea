# ClaimShift MCP server

The tools `@ClaimShift` uses in `#claims-desk`. It is the desk's **shared claim record** (system of record for agents and humans), a **System One model** that answers typed questions about the evidence, **code that applies the policy**, and the **learning loop** that turns adjuster corrections into approved lessons.

Everything is fictional: the insurer, the customers, policy HHC-01 v1 and every payment.

## What is simulated

- **System One (d1).** `ask_system_one` returns typed answers with probabilities, but they come from [`claimshift/seed/model_answers.json`](claimshift/seed/model_answers.json), not from a real model. Every answer says `"source": "d1 (simulated)"`. To use a real model, replace `Desk._simulated_d1` in [`desk.py`](claimshift/desk.py): it gets the claim (state) and the question (type, instructions, criteria) and must return the same answer shape.
- **Payments.** A settled claim gets a reference like `SIM-PAY-0001`. Nothing is paid.
- **New claims** opened live with `open_claim` have no simulated answers, so their checks come back `NO_MODEL_OUTPUT` and the claim goes to an adjuster. The demo uses the seeded claims.

## How a claim moves

```
get_claim ─▶ ask_system_one ─▶ route_claim ─▶ record_agent_decision ─┬─▶ SETTLED_AUTO (small and confident)
              (typed answers,    (code applies                          ├─▶ AWAITING_CUSTOMER (evidence request)
               probability,       policy + approved                     └─▶ AWAITING_ADJUSTER ─▶ record_adjuster_decision
               band)              lessons)                                                          │
                                                                                     differs from the desk? ─▶ correction
list_corrections ─▶ propose_lesson (with backtest) ─▶ human approves (approve_lesson) ─▶ next routings use it
```

**Bands** (from the policy): probability ≥ 0.90 is `act`, ≥ 0.70 is `review` (the agent must look at the evidence itself), below that is `human`.

**Routing order** in `route_claim`: checks still pending → confident conflicts or exclusion signals go to `ADJUSTER_REVIEW` → missing or unusable evidence gives `REQUEST_EVIDENCE` → approved lessons → anything in the `human` band goes to `ADJUSTER_REVIEW` → otherwise `PROPOSE_PAYMENT`. A payment settles on its own only if every check is in the `act` band and the payout is at most **EUR 100**. Above that, a named human approves it.

**Guardrails in code, not only in the prompt:**
- `record_agent_decision` refuses an outcome that differs from `route_claim` (`ROUTE_MISMATCH`). The agent may always escalate to `ADJUSTER_REVIEW`, never the other way.
- Only a known human (in `policy.json`) can approve, decline or approve lessons (`UNKNOWN_HUMAN`, `NOT_ALLOWED`).
- A lesson can only ask for evidence or escalate. It can never pay or decline (`ROUTE_NOT_ALLOWED`).
- A lesson needs a passing backtest to be approved, unless the approver gives an `override_reason`.
- New evidence clears earlier model answers, so stale answers are never reused.

## The demo cases

| Claim | Case | What happens |
|---|---|---|
| CLM-002 | A: lamp, clear photo, receipt EUR 80 | All checks `act` → `PROPOSE_PAYMENT` EUR 60 → settles on its own |
| CLM-001 | B: rug burned by a candle, no receipt | `REQUEST_EVIDENCE` (receipt). After the receipt: EUR 130 → adjuster approves |
| CLM-003 | C: armchair, water stain, cause unclear | `pre_existing_signs` and `damage_type` in the `human` band → `ADJUSTER_REVIEW`. Sara Lind answers "ask for the spill source first" → correction COR-003 |
| CLM-004 | D: dining chair, juice spill | Before the lesson: `ADJUSTER_REVIEW`. After LES-001 is approved: `REQUEST_EVIDENCE` (source photo). With the source photo: EUR 100 → settles on its own |

Closed claims CLM-101 to CLM-106 are history. They feed `desk_metrics` and the backtests, and two of them (CLM-103, CLM-104) already have the same correction as case C, so the curator sees a recurring pattern.

### Demo script

1. `reset_demo` with `confirm: true`.
2. **A:** `ask_system_one` CLM-002 → `route_claim` → `record_agent_decision` (`PROPOSE_PAYMENT`, role `Policy`).
3. **B:** same for CLM-001 → `REQUEST_EVIDENCE` (role `Intake`).
4. **C:** same for CLM-003 → `ADJUSTER_REVIEW` (role `Evidence`). An adjuster replies in Slack → `record_adjuster_decision` (`Sara Lind`, `REQUEST_EVIDENCE`, with a `lesson_hint`).
5. **Nightly curator** (run it by hand in the demo): `list_corrections` → `propose_lesson` with source corrections `COR-001`, `COR-002`, `COR-003` and
   ```json
   {
     "when": {
       "damage_type_in": ["liquid_spill"],
       "uncertain_checks_any": ["pre_existing_signs", "damage_type"],
       "evidence_missing_all": ["source_photo"]
     },
     "then_route": "REQUEST_EVIDENCE",
     "then_request": "source_photo: a photo of what spilled and a close-up of the edge of the stain"
   }
   ```
   The backtest changes CLM-103, CLM-104 and CLM-003, agrees with the humans on all three, and leaves the rest unchanged → `PASS`.
6. Jonas Berg approves in Slack → `approve_lesson` (`LES-001`, `Jonas Berg`).
7. **D:** `ask_system_one` CLM-004 → `route_claim` now says `REQUEST_EVIDENCE` with `lesson_applied: LES-001` → record it → `add_evidence` (`source_photo`) → ask again → route → `PROPOSE_PAYMENT` EUR 100, settles on its own.
8. `desk_metrics` for the weekly report.

## Tools

| Tool | What it does |
|---|---|
| `get_policy` | Policy HHC-01 v1, desk rules, humans, and the System One question catalogue (state, type, instructions, criteria) |
| `list_claims`, `get_claim` | Read the shared record |
| `open_claim`, `add_evidence` | Intake and new evidence from the customer |
| `ask_system_one` | Typed yes/no and choice questions → answer, probability, band |
| `locate_damage` | Bounding boxes around the damage in the photo |
| `compute_payout` | `max(0, min(price, 200) - 20)`, step by step |
| `route_claim` | Code applies policy and approved lessons |
| `record_agent_decision` | Records the desk's outcome; auto-settles when allowed |
| `record_adjuster_decision` | Records a named human's decision; detects corrections |
| `list_corrections`, `propose_lesson`, `approve_lesson`, `retire_lesson`, `list_lessons` | Learning loop |
| `desk_metrics` | Time to first decision, share settled without an adjuster, simulated amount paid, correction rate |
| `reset_demo` | Back to the seed data |

## Run and test locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest
python -m pytest tests
python -m claimshift.server        # http://localhost:8000/mcp, health check at /health
```

The live state is written to `state/desk_state.json` (ignored by git). Change the location with `CLAIMSHIFT_STATE`.

## Deploy (Render)

1. New **Web Service** from this GitHub repo, **Root Directory** `MCP_Server`, runtime **Docker**. Render sets `PORT`.
2. Health check path: `/health`.
3. Optional: set `CLAIMSHIFT_TOKEN` to require `Authorization: Bearer <token>` on `/mcp` (only if Fleet lets us send that header).
4. In Fleet, add the MCP server URL `https://<service>.onrender.com/mcp`.

On Render's free plan the disk is not kept between restarts, so the desk returns to the seed data after a redeploy or a sleep. Run `reset_demo` before every demo anyway.

## For the rest of the group

- **Demo files (Persona 4):** add the photos and receipts the seed points to: `Demo_Claims/CLM-001/damage-photo.jpg`, `Demo_Claims/CLM-003/damage-photo.jpg` and `purchase-receipt.pdf`, `Demo_Claims/CLM-004/damage-photo.jpg` and `purchase-receipt.pdf`, plus a source photo for CLM-003 and CLM-004. The receipt prices must match the seed (EUR 180 and EUR 120).
- **Agent (Pablo):** the current `AGENTS.md` says the adjuster makes every final decision. The server lets small, confident claims settle on their own (`auto_settle` in [`policy.json`](claimshift/seed/policy.json)); set `"enabled": false` there if the group decides against it. The humans' names are also in `policy.json`.
- **Skills:** each role in `record_agent_decision` (`Intake`, `Evidence`, `Policy`, `Checker`, `Curator`) can have its own `SKILL.md`.
