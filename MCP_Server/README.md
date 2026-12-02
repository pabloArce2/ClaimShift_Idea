# ClaimShift MCP server

The tools `@ClaimShift` uses in `#claims-desk`. It is the desk's **shared claim record** (system of record for agents and humans), a **System One model** that answers typed questions about the evidence, **code that applies the policy**, and the **learning loop** that turns adjuster corrections into approved lessons.

Live at **`https://claimshift-mcp.onrender.com/mcp`** (health check: `/health`).

Everything is fictional: the insurer, the customers, policy HHC-01 v1 and every payment. The demo cases match [`Demo_Claims/`](../Demo_Claims) and [`Fleet_Agent/Learning_Loop.md`](../Fleet_Agent/Learning_Loop.md).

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

**Routing order** in `route_claim`: checks still pending → confident conflicts or exclusion signals go to `ADJUSTER_REVIEW` → missing or unusable evidence gives `REQUEST_EVIDENCE` → active lessons → anything in the `human` band goes to `ADJUSTER_REVIEW` → otherwise `PROPOSE_PAYMENT`. A payment settles on its own only if every check is in the `act` band and the payout is at most **EUR 100**. Above that, a named human approves it.

**Guardrails in code, not only in the prompt:**
- `record_agent_decision` refuses an outcome that differs from `route_claim` (`ROUTE_MISMATCH`). The agent may always escalate to `ADJUSTER_REVIEW`, never the other way.
- Only a known human (in `policy.json`) can approve, decline, take a claim for review or approve lessons (`UNKNOWN_HUMAN`, `NOT_ALLOWED`).
- A lesson can only ask for evidence or send the claim to an adjuster. It can never pay or decline (`ROUTE_NOT_ALLOWED`).
- A lesson needs a passing backtest to be approved, unless the approver gives an `override_reason`.
- New evidence clears earlier model answers, so stale answers are never reused.

## System One questions

| Question | Type | Asked |
|---|---|---|
| `photo_usable`, `visible_damage`, `item_matches_receipt`, `pre_existing_signs` | yes/no | always (when the evidence exists) |
| `damage_type` | choice: `sudden_accident`, `liquid_spill`, `gradual_wear`, `unclear` | always |
| `water_staining_visible`, `timing_unverified` | yes/no | only once an active lesson depends on them |
| `damage_region` | boxes (`locate_damage`) | optional, to show where the damage is |

Each question is defined in [`questions.json`](claimshift/seed/questions.json) with its **state** (which evidence it reads), **type**, **instructions** and **criteria**. A lesson that uses a new question makes the desk start asking it: the desk literally learns to ask something it did not ask before.

## The demo cases

| Claim | Case | What happens |
|---|---|---|
| CLM-001 | A: floor lamp, no photo, no receipt | `REQUEST_EVIDENCE` (photo and receipt) |
| CLM-002 | B: table lamp, clear photo, receipt EUR 80 | All checks `act` → `PROPOSE_PAYMENT` EUR 60 → settles on its own |
| CLM-003 | C: cushion, stain from an upstairs leak, "not sure when it started" | System One is confident it is a spill → `PROPOSE_PAYMENT` EUR 120 (waits for an adjuster). Sara Lind corrects it to `ADJUSTER_REVIEW` → correction COR-003 |
| CLM-004 | D: cushion, radiator drip "for a few weeks" | Before the lesson: same mistake (`PROPOSE_PAYMENT`). With HHC-01-L01 active: the desk asks `water_staining_visible` and `timing_unverified`, then routes `ADJUSTER_REVIEW` citing HHC-01-L01 and CLM-003 |

Closed claims CLM-101 to CLM-106 are history. They feed `desk_metrics` and the backtests. Two of them (CLM-103 armchair, CLM-104 rug) already have the same correction as case C, so the curator sees a pattern, not a one-off.

### Demo script

1. `reset_demo` with `confirm: true`.
2. **A:** `ask_system_one` CLM-001 (nothing to ask without a photo) → `route_claim` → `record_agent_decision` (`REQUEST_EVIDENCE`, role `Intake`).
3. **B:** `ask_system_one` CLM-002 → `route_claim` → `record_agent_decision` (`PROPOSE_PAYMENT`, role `Policy`) → `SETTLED_AUTO`, EUR 60.
4. **C:** same for CLM-003 → `PROPOSE_PAYMENT` EUR 120, `AWAITING_ADJUSTER`. The adjuster replies in Slack → `record_adjuster_decision` (`Sara Lind`, `ADJUSTER_REVIEW`, reason, `lesson_hint`).
5. **Nightly curator** (`@ClaimShift review lessons` in the demo): `list_corrections` → `propose_lesson` with source corrections `COR-001`, `COR-002`, `COR-003` and
   ```json
   {
     "title": "Water stain does not prove sudden accidental cover",
     "when": { "answers_all": { "water_staining_visible": "yes", "timing_unverified": "yes" } },
     "then_route": "ADJUSTER_REVIEW",
     "then_instruction": "Visible water staining does not establish sudden accidental damage under HHC-01 v1. Photo and receipt do not override this."
   }
   ```
   The result is lesson **HHC-01-L01**. Its backtest asks System One the two new questions again over the evidence the desk had for every past claim, changes CLM-103, CLM-104 and CLM-003 to `ADJUSTER_REVIEW`, agrees with the humans on all three, and leaves the rest unchanged → `PASS`.
6. Jonas Berg replies `APPROVE_LESSON HHC-01-L01` → `approve_lesson` (`HHC-01-L01`, `Jonas Berg`).
7. **D:** `route_claim` CLM-004 says `CHECKS_PENDING` for the two new questions → `ask_system_one` → `route_claim` → `ADJUSTER_REVIEW` with `lesson_applied: HHC-01-L01` → `record_agent_decision`.
8. Regression: CLM-002 still routes to `PROPOSE_PAYMENT` EUR 60 with the lesson active.
9. `desk_metrics` for the weekly report.

## Tools

| Tool | What it does |
|---|---|
| `get_policy` | Policy HHC-01 v1, desk rules, humans, and the System One question catalogue |
| `list_claims`, `get_claim` | Read the shared record |
| `open_claim`, `add_evidence` | Intake and new evidence from the customer |
| `ask_system_one` | Typed yes/no and choice questions → answer, probability, band |
| `locate_damage` | Bounding boxes around the damage in the photo |
| `compute_payout` | `max(0, min(price, 200) - 20)`, step by step |
| `route_claim` | Code applies policy and active lessons |
| `record_agent_decision` | Records the desk's outcome; auto-settles when allowed |
| `record_adjuster_decision` | Records a named human's decision (`APPROVE_PAYMENT`, `REQUEST_EVIDENCE`, `DECLINE`, `ADJUSTER_REVIEW`); detects corrections |
| `list_corrections`, `propose_lesson`, `approve_lesson`, `retire_lesson`, `list_lessons` | Learning loop |
| `desk_metrics` | Time to first decision, share settled without an adjuster, simulated amount paid, correction rate |
| `reset_demo` | Back to the seed data |

## Connecting it in Fleet

Add an MCP server in Fleet with the URL `https://claimshift-mcp.onrender.com/mcp`, then select the tools. In `tools.json` they replace the `demo_optional` placeholders (`claim_record_read`, `claim_record_write`, `liquid_d1_system_one`, `vlm_inspect_image`, `receipt_extract`). Each entry looks like:

```json
{ "name": "route_claim", "mcp_server_url": "https://claimshift-mcp.onrender.com/mcp", "mcp_server_name": "claimshift", "display_name": "route_claim" }
```

Which skill uses which tool:

| Skill | Tools |
|---|---|
| `claim-intake` | `get_claim`, `open_claim`, `add_evidence` |
| `evidence-inspector` | `ask_system_one`, `locate_damage` |
| `hhc01-claim-review` | `route_claim`, `compute_payout`, `record_agent_decision` |
| `independent-checker` | `get_claim`, `route_claim` (the recommendation must match the route) |
| `claims-curator` | `list_corrections`, `propose_lesson`, `list_lessons`, `approve_lesson` (only after the Slack approval), `desk_metrics` |
| Adjuster replies in Slack | `record_adjuster_decision` |

Lessons now live in the server (`list_lessons`) instead of being edited by hand in `Fleet_Agent/lessons/HHC-01-active.md`. That file can stay as the human-readable copy for the hand-in.

`Fleet_Agent/config.json` says approval is required above EUR 150; the server's auto-settle limit is **EUR 100** (`auto_settle` in [`policy.json`](claimshift/seed/policy.json)). Change one of them so they agree.

## Run and test locally

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt pytest
python -m pytest tests
python -m claimshift.server        # http://localhost:8000/mcp, health check at /health
```

The live state is written to `state/desk_state.json` (ignored by git). Change the location with `CLAIMSHIFT_STATE`.

## Deploy (Render)

The service `claimshift-mcp` is a Docker web service on Render's free plan, built from branch `alvaro/mcp-server`, root directory `MCP_Server`, health check `/health`.

- **Redeploying:** Render does not redeploy on push for this repo. After pushing, use **Manual Deploy → Deploy latest commit** in the Render dashboard.
- **Free plan:** the service sleeps when idle (the first call can take about 50 seconds) and its disk is not kept, so the desk returns to the seed data after a restart. Before a demo, open `/health` to wake it, then run `reset_demo`.
- **Optional token:** set `CLAIMSHIFT_TOKEN` to require `Authorization: Bearer <token>` on `/mcp` (only if Fleet lets us send that header).

## Still needed from the group

- **Demo files:** real water-stain photos for CLM-003 and CLM-004 (the current `water-stain-photo-placeholder.png` files are copies of the lamp photo), and cushion receipts at **EUR 140** (the current receipts are copies of the EUR 80 lamp receipt).
- **Fleet:** replace the placeholder tools in `tools.json` with the tools above, add one line per skill saying which tools it calls, and align the EUR 100 / EUR 150 limit.
