# ClaimShift MCP server (optional)

Gives the Fleet agent a real **shared claim record** and the **HHC-01 routing engine** as tools, so routes are computed by tested code instead of re-derived in free text. Demo data only: fictional claims, simulated payments.

| Tool | Approval in Fleet | What it does |
|---|---|---|
| `claim_record_get` | Auto | Read one claim's append-only record |
| `claim_record_append` | Auto | Add a dated entry (submission, intake, observations, proposal, handoff, adjuster_decision, correction, lesson_event) |
| `claim_record_search` | Auto | Find claims by receipt ID (duplicates) or claimant (history) |
| `claim_record_finalize` | **Ask** | Write a person's final decision; refuses `decided_by: ClaimShift` |
| `hhc01_route` | Auto | Facts + System One answers + active lessons → route, reasons, payout, approval, Slack text |
| `independent_check` | Auto | Second-pass check of a proposed decision |

## Run locally

```bash
python3 -m venv .venv && source .venv/bin/activate      # Python 3.10+
pip install -r mcp_server/requirements.txt
CLAIMSHIFT_MCP_TOKEN=pick-a-long-random-token python3 mcp_server/server.py
# → http://127.0.0.1:8765/mcp  (requests without "Authorization: Bearer <token>" get 401)
```

The record store is `mcp_server/data/records.json` (git-ignored), created from [`seed_records.json`](seed_records.json) on first run. The seed holds CLM-002 (so CLM-011's reused receipt is found) and two earlier claims by demo-customer-021 (so CLM-021 trips `CLAIM_FREQUENCY`). Delete the file to reset the demo.

Tests (in-process, no network): `python3 -m unittest discover -s tests -p test_mcp_server.py`

## Connect it to Fleet

Fleet runs in the cloud, so it needs an HTTPS URL that reaches your machine for the length of the demo:

1. Start a tunnel to port 8765, for example `cloudflared tunnel --url http://localhost:8765`, and note the `https://….trycloudflare.com` host.
2. Restart the server with that host allowed:
   `CLAIMSHIFT_ALLOWED_HOSTS=<that-host> CLAIMSHIFT_MCP_TOKEN=<token> python3 mcp_server/server.py`
3. In Fleet: Connections drawer → **Add connection** → **+ Add custom MCP** → URL `https://<that-host>/mcp`, authentication **Static Headers**, key `Authorization`, value `Bearer <token>`.
4. Add the six tools and set `claim_record_finalize` to **Ask**.
5. Stop the tunnel after the demo. Fleet stores tool references by URL, so a new tunnel URL means re-adding the tools.

Without the server, ClaimShift still works: it posts `RECORD:` blocks in the claim thread and applies the rules from its skills.
