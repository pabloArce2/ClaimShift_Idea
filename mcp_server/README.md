# ClaimShift MCP server

Gives the Fleet agent a real **shared claim record**, the **HHC-01 routing engine** and **Liquid d1 as its System One model**, as tools. Routes are computed by tested code instead of re-derived in free text, and every typed check (Noul, Choice, Score) is answered by d1 with calibrated probabilities. Demo data only: fictional claims, simulated payments.

| Tool | Approval in Fleet | What it does |
|---|---|---|
| `claim_record_get` | Auto | Read one claim's append-only record |
| `claim_record_append` | Auto | Add a dated entry (submission, intake, observations, proposal, handoff, adjuster_decision, correction, lesson_event) |
| `claim_record_search` | Auto | Find claims by receipt ID (duplicates) or claimant (history) |
| `claim_record_finalize` | **Ask** | Write a person's final decision; refuses `decided_by: ClaimShift` |
| `hhc01_route` | Auto | Facts + System One answers + active lessons → route, reasons, payout, approval, Slack text |
| `independent_check` | Auto | Second-pass check of a proposed decision |
| `liquid_d1_system_one` | Auto | Asks Liquid d1 (`d1.2`) the named checks from `stop_checks.json` / `system_one_checks.json` in one request; returns each typed answer with its label and effect under ClaimShift's own thresholds. Attaches the claim photo from the evidence store (`CLAIMSHIFT_EVIDENCE`, default `Demo_Claims/<claim_id>/`) or `image_urls`. Without `LIQUID_API_KEY` it returns `error` and the agent falls back to `llm_fallback` |

## Put it online for Fleet (one command)

```bash
brew install cloudflared                                   # once; no Cloudflare account needed
python3 -m venv .venv && .venv/bin/pip install -r mcp_server/requirements.txt   # once
LIQUID_API_KEY=liquid_... scripts/serve_mcp_for_fleet.sh
```

It opens a Cloudflare quick tunnel, starts the server with a fresh bearer token and prints the URL and header to paste into Fleet (see *Connect it to Fleet*, step 3). The d1 key stays on your machine: Fleet only ever sees the tunnel URL and the token. Ctrl-C stops both; the next run gets a new URL and token, so re-add the connection in Fleet.

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate      # Python 3.10+
pip install -r mcp_server/requirements.txt
LIQUID_API_KEY=liquid_... CLAIMSHIFT_MCP_TOKEN=pick-a-long-random-token python3 mcp_server/server.py
# → http://127.0.0.1:8765/mcp  (requests without "Authorization: Bearer <token>" get 401)
```

The record store is `mcp_server/data/records.json` (git-ignored), created from [`seed_records.json`](seed_records.json) on first run. The seed holds CLM-002 (so CLM-011's reused receipt is found) and two earlier claims by demo-customer-021 (so CLM-021 trips `CLAIM_FREQUENCY`). Delete the file to reset the demo.

Tests (in-process, no network): `python3 -m unittest discover -s tests -p test_mcp_server.py`

## Connect it to Fleet

Fleet runs in the cloud, so it needs an HTTPS URL that reaches your machine for the length of the demo:

1. Start a tunnel to port 8765, for example `cloudflared tunnel --url http://localhost:8765`, and note the `https://….trycloudflare.com` host (`scripts/serve_mcp_for_fleet.sh` does steps 1–2 for you).
2. Start the server with a token: `LIQUID_API_KEY=<key> CLAIMSHIFT_MCP_TOKEN=<token> python3 mcp_server/server.py`. With a token set, every request needs it, so the tunnel's host name does not have to be listed.
3. In Fleet: Connections drawer → **Add connection** → **+ Add custom MCP** → URL `https://<that-host>/mcp`, authentication **Static Headers**, key `Authorization`, value `Bearer <token>`.
4. Add the seven tools and set `claim_record_finalize` to **Ask**.
5. Stop the tunnel after the demo. Fleet stores tool references by URL, so a new tunnel URL means re-adding the tools.

Without the server, ClaimShift still works: it posts `RECORD:` blocks in the claim thread, applies the rules from its skills and answers the typed checks itself, labelled `answered_by: llm_fallback`.

Checked end to end through a tunnel on 6 December 2026: 401 without the token; 7 tools listed; G1 on CLM-008 (charger sparks) → d1 `safety_or_injury` yes → `HUMAN_HANDOFF:SAFETY_OR_INJURY`; CLM-002's photo from the evidence store → `photo_quality` 5 (p 0.99), `visible_damage` 0.99, `damage_type` break_or_crack 0.99.
