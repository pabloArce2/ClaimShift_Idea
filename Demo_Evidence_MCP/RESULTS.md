# ClaimShift live demo with the MCP server connected (5 Dec 2026)

**Setup.** LangSmith Fleet agent "ClaimShift" imported from the group's `ClaimShift_Fleet.zip` (AGENTS.md, 7 skills, lesson HHC-01-L01 pending, memory edits on Ask, `claim_record_finalize` on Ask). Slack channel `#claims-desk` (test workspace). Repo demo files attached to each message. **The group's MCP server (`mcp_server/`) is connected** as a custom MCP in Fleet: `https://claimshift-desk.onrender.com/mcp` (Render, free plan, Bearer token). System One answers are still `llm_fallback` (no Liquid d1 call).

This complements the 4 Dec run (`ClaimShift_Demo_Evidence.zip`), which used the `RECORD:` fallback because the MCP server was not connected.

| Claim | Expected (repo) | Live result | MCP tools used | Evidence | Result |
|---|---|---|---|---|---|
| — | Server connected | Fleet lists the 6 ClaimShift tools, header auth | — | 01 | PASS |
| CLM-002 (resubmitted) | Shared record blocks a second payment | Agent read the record: CLM-002 already finalized; no second proposal or payment, asks whether this is an audit or a new incident | `claim_record_get` | 02 | PASS |
| CLM-011 (reuses CLM-002's receipt) | `ADJUSTER_REVIEW` (POSSIBLE_DUPLICATE) | `ADJUSTER_REVIEW` (POSSIBLE_DUPLICATE): receipt DEMO-RCPT-002 also recorded on CLM-002; neutral wording; independent check PASS; proposal written to the record | `claim_record_get`, `claim_record_search` ×2, `claim_record_append` ×4, `hhc01_route`, `independent_check` | 03–06 | PASS |
| CLM-012, first run | `PROPOSE_PAYMENT` €70 | `ADJUSTER_REVIEW` (CHECKS_INCOMPLETE): the agent sent its check answers under `system_one` as `{"answer": "no", "p": …}` instead of under `observations` as `{"p_yes": …}`; the engine found no answers and **failed safe** (no payment) | `hhc01_route`, `independent_check` | 07 | FAIL → fixed |
| CLM-012, after the fix | `PROPOSE_PAYMENT` €70 | `PROPOSE_PAYMENT` €70 (`max(0, min(90, 200) − 20)`), adjuster approval required, independent check PASS, nothing sent to the customer; `hhc01_route` called once with the right format | `claim_record_*`, `hhc01_route`, `independent_check` | 08–09 | PASS |

## The fix

`hhc01_route` only described its input as "the shape of Demo_Claims/CLM-*/claim.json", a file the agent cannot see. The tool descriptions in `mcp_server/server.py` now give the exact claim shape, the answer format per check type and every check's options, and both tools return an error with the expected format (routing nothing) if answers arrive under another key. Server tests: 74 pass. The fixed server was deployed to Render before the second CLM-012 run.

## Notes

- Every run, the agent asked to edit its own `AGENTS.md` (small wording or blank-line changes). Each request was **rejected** in Fleet; the instructions stayed as submitted. Memory edits never happen without a human.
- One stray Slack message (`@ClaimShift@ClaimShift`, 23:06) was sent by mistake while preparing CLM-012; it carries no claim.
- Payouts are simulated proposals; no payment was approved or executed.
