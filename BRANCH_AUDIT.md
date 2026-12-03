# ClaimShift branch audit — 3 December 2026

This compares every remote branch in the Module 4 repository after fetching `origin`. It records the actual state of the code, tests and published server. No feature branch or pull request was merged into `main` during the audit.

| Branch | Commit | Contents | Verification |
|---|---|---|---|
| `main` | `3c4c275` | Original Fleet package: five skills and four demo cases. No PDF deck or individual PDF. | This is GitHub's default branch. The local `main` worktree has been fast-forwarded to match it. |
| `Filippos` | `92764b1` | Expanded seven-skill design, 22 fictional fixtures, policy engine, optional MCP record server, pitch outline, reading map. | Its original Windows ZIP test had a path/newline mismatch; the fix is on `submission-prep`. |
| [`submission-prep`](https://github.com/pabloArce2/ClaimShift_Idea/tree/submission-prep) | `1202c83` at start of audit | Built on Filippos: four generated demo photos, 12-page deck PDF, Pablo's one-page PDF, export guide and Windows ZIP fix. | 73 tests pass locally; `python -m engine replay` shows the lesson's before/after routing. |
| `alvaro/mcp-server` | `1c4cdec` | Adds a separate `MCP_Server/` to the old `main`: 18 MCP tools, simulated d1 answers, claim record, policy routing, lessons and metrics. Open [PR #1](https://github.com/pabloArce2/ClaimShift_Idea/pull/1) targets `main`. | 10 tests pass locally. The deployed `/health` returned HTTP 200; live MCP `list_tools` exposed 18 tools and `get_policy` returned auto-settlement enabled up to €100. These were read-only checks. |

## Why the branches are not one working system yet

`git merge-tree` reports **no text-level merge conflict** between `submission-prep` and Alvaro's branch. The integration problems are in the behavior and contracts:

1. **Decision authority.** Filippos and the assignment demo say every outcome is proposed and a person decides. Its `claim_record_finalize` tool is set to **Ask**. Alvaro's server marks a confident €60 lamp payment `SETTLED_AUTO` under a €100 auto-settle limit. Its `approve_lesson` and `record_adjuster_decision` methods accept a name string; the code checks that the name is listed, but the server itself does not verify the caller's Slack identity. The optional bearer token authenticates a connection, not a particular adjuster.
2. **Different demo facts.** Filippos's CLM-003 is a linen cushion with a €45 receipt, producing a €25 proposal before the lesson; Alvaro's CLM-003 is decorative cushions with a €140 receipt, producing €120. Filippos's CLM-004 is a wool rug with a €120 receipt, producing €100; Alvaro's CLM-004 is another cushion with a €140 receipt. The generated CLM-004 rug photo and the Fleet demo script therefore do not match Alvaro's seed record.
3. **Different tool API.** Filippos's `Fleet_Agent/tools.json` names `claim_record_get`, `claim_record_append`, `claim_record_finalize`, `hhc01_route` and `independent_check`. Alvaro exposes `get_claim`, `record_agent_decision`, `route_claim` and others. Merely merging `MCP_Server/` leaves the Fleet configuration pointing at another API.
4. **Different lesson storage.** Filippos activates a lesson in Fleet memory after two human gates and replays its fixed regression set. Alvaro activates a lesson in server state after a named approval and its own backtest; Fleet memory is not updated. Pick one source of truth before claiming the learning loop works live end to end.
5. **Scope and handoffs.** Filippos defines `HUMAN_HANDOFF` for values above €500, safety issues, customer requests and out-of-scope causes. Alvaro's server routes only `REQUEST_EVIDENCE`, `PROPOSE_PAYMENT` or `ADJUSTER_REVIEW`; its seed has CLM-001 through CLM-004 plus closed history. The CLM-005 high-value TV and CLM-008 safety examples in Filippos are not seeded in that server.
6. **Model status.** Both lines simulate d1 or specify an LLM fallback. Alvaro's `ask_system_one` reads `model_answers.json`; Filippos's local engine reads typed fixture answers. Neither branch proves a real Liquid d1 or VFlash API call.

## Recommended course of action for the deadline

Use `submission-prep` for the group files and Pablo's individual PDF. Capture a real Fleet/Slack run separately. Treat Alvaro's deployed MCP server as an optional second demo until the team aligns authority, fixtures, tool names, lesson ownership and hard stops. If the team wants it as the single back end, disable automatic settlement first, then update its seeded claims and Fleet tool mapping, run both suites and recheck the complete Slack flow.
