# ClaimShift integration notes

The final `main` branch combines Filippos's expanded Fleet harness and 22-claim engine, Alvaro's extended MCP simulation, and the submission PDFs and demo photos. Alvaro's `MCP_Server/` was renamed to `alvaro_mcp_server/` because Windows treats `MCP_Server` and `mcp_server` as the same directory.

## Reconciled for the group demo

- The canonical Fleet path is `Fleet_Agent/` + `engine/` + `mcp_server/`. It owns the full 22-claim policy, the shared record, hard stops, approval tiers and the Fleet memory lesson.
- Alvaro's extended server remains runnable in `alvaro_mcp_server/`. It contributes simulated typed System One answers, its own claim timeline, lesson backtests and metrics. It is a second demonstration, **not a second record to connect to the same Fleet claim**.
- Automatic settlement was disabled in the extended server. Every new payment proposal waits for an adjuster; payouts above €150 require the senior adjuster.
- Its CLM-003 and CLM-004 seed records now match the group's linen cushion and wool rug, receipt values and generated photo paths. A cross-server test checks that CLM-001 through CLM-004 have the same route and proposed amount before the lesson.
- The extended server's water-stain/timing lesson and the canonical engine's water-from-another-unit lesson have distinct conditions. The canonical lesson is the one used in the pitch and Fleet configuration.

## Verification and remaining live step

The core suite passes 74 tests, including the cross-server check. The extended server passes 11 tests. These are local results. The existing Render URL was verified read-only during the audit but still serves Alvaro's pre-merge branch; it must be reconfigured to `main` with root `alvaro_mcp_server/` and redeployed before its new approval behavior is live. Fleet itself also needs a live Slack run and screenshots. Filippos added a real Liquid d1.2 API validation script and recorded a partial-photo run; d1 is not connected as a live Fleet tool. No VFlash API call is present.
