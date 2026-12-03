# Extended ClaimShift MCP simulation

This module preserves and improves Alvaro's PR #1 server inside the merged project. It offers 18 tools: a claim record, simulated System One questions, deterministic routing, adjuster corrections, lesson backtests and desk metrics. Its `claimshift/desk.py` logic has no MCP dependency, so it can be tested locally.

**Course-demo limits:** every customer, policy, claim and amount is fictional. `ask_system_one` reads typed answers from `claimshift/seed/model_answers.json` and labels them `d1 (simulated)`; it does not call Liquid AI. New claims without seed answers route to a person. No real payment is made.

## Role in the merged project

The main Fleet harness uses [`../mcp_server/`](../mcp_server/) for its six documented tools, the shared record and the full 22-claim HHC-01 engine. This extended server is a second, runnable demonstration of the System One and learning-loop components. Its `get_claim`/`route_claim` API and state store differ from the main harness's `claim_record_get`/`hhc01_route` API. Do not point Fleet at both record stores for one claim: that would create two sources of truth.

The integrated seed data for CLM-001 through CLM-004 now uses the same lamp, linen cushion and wool rug facts, photos and receipt values as [`../Demo_Claims/`](../Demo_Claims/). The extended server's lesson still tests a water-stain/timing pattern; the main harness's HHC-01-L01 tests water from another unit. Both send the affected claim to an adjuster, but they are **different lesson conditions**. The main harness is the source of truth for the group presentation.

## Approval rules

- `record_agent_decision` can request evidence or record a proposal. It cannot settle a new claim.
- Every `PROPOSE_PAYMENT` waits for `record_adjuster_decision`. A payout above **€150** requires the claims lead (senior adjuster).
- An agent may escalate to `ADJUSTER_REVIEW`, but cannot override `route_claim` toward payment.
- Lessons can only request evidence or route to an adjuster. They cannot pay or decline.
- The server checks a supplied adjuster name against `policy.json`; this is **demo-level role checking**, not identity authentication. In Fleet, keep approval for human-decision and lesson tools on **Ask**. For a real deployment, bind the caller to a verified Slack identity.

The main harness also has hard stops for >€500, safety, customer requests and out-of-scope claims. This extended server does not implement those stop routes. It should therefore be used for its seeded small-claim demonstration only, or after a human applies the main harness's escalation gate.

## Seeded demo

| Claim | Before lesson | After lesson |
|---|---|---|
| CLM-001: floor lamp, missing photo and receipt | `REQUEST_EVIDENCE` | same |
| CLM-002: ceramic lamp, €80 receipt | `PROPOSE_PAYMENT` €60, waits for adjuster | same |
| CLM-003: linen cushion, €45 receipt, water from above | `PROPOSE_PAYMENT` €25; adjuster corrects | `ADJUSTER_REVIEW` |
| CLM-004: wool rug, €120 receipt, water from above | `PROPOSE_PAYMENT` €100 | `ADJUSTER_REVIEW` after approved lesson |

The simulated model's optional checks are `water_staining_visible` and `timing_unverified`. The curator drafts HHC-01-L01 from corrections; the backtest re-asks those checks on historical claims. A named claims lead activates the lesson. This is separate from the main harness's Fleet-memory approval flow.

## Tool surface

`get_policy`, `list_claims`, `get_claim`, `open_claim`, `add_evidence`, `ask_system_one`, `locate_damage`, `compute_payout`, `route_claim`, `record_agent_decision`, `record_adjuster_decision`, `list_corrections`, `propose_lesson`, `approve_lesson`, `retire_lesson`, `list_lessons`, `desk_metrics`, `reset_demo`.

## Run locally

From this directory:

```bash
python -m venv .venv
# Activate the virtual environment for your shell
pip install -r requirements.txt pytest
python -m pytest -q tests
python -m claimshift.server
```

The server listens on `http://localhost:8000/mcp` and `http://localhost:8000/health`. State is stored in `state/desk_state.json` unless `CLAIMSHIFT_STATE` is set. `reset_demo(confirm=true)` resets that fictional state, so call it only when the team intends to restart the demo.

## Deployment status

The existing Render URL `https://claimshift-mcp.onrender.com/mcp` was verified read-only during the audit. It was still serving Alvaro's **pre-merge** code, including its earlier €100 auto-settlement rule. Pushing this repository does **not** update that service automatically. To deploy this integrated version, change the Render service to branch `main`, root directory `alvaro_mcp_server`, then manually deploy the latest commit. Before a class demo, verify `get_policy` reports `auto_settle.enabled=false` and `senior_approval_above_payout_eur=150`. Until then, do not connect that URL as the final Fleet record/policy tool.

The Render free-plan disk is ephemeral, so the state may return to seed data after a restart. `CLAIMSHIFT_TOKEN` can require a bearer token on `/mcp`; it is a shared connection secret, not adjuster identity verification.
