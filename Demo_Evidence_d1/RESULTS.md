# ClaimShift live demo with Liquid d1 inside Fleet (6 Dec 2026)

**Setup.** LangSmith Fleet agent "ClaimShift" imported from Filippos's Fleet ZIP (AGENTS.md, 7 skills, lesson HHC-01-L01 pending, memory edits on Ask). Slack channel `#claims-desk` (test workspace). The ClaimShift MCP server on Render (`https://claimshift-desk.onrender.com/mcp`, Bearer token) runs branch `oier/merge-d1-format-fix`: Filippos's `liquid_d1_system_one` tool, Álvaro's `hhc01_route` format fix, and photo shrinking with Pillow so d1 accepts the photos on Linux. `LIQUID_API_KEY` is set on the server; model `d1.2`.

This complements the 4 Dec run (no MCP server, `ClaimShift_Demo_Evidence.zip`) and the 5 Dec run (MCP connected, System One answers `llm_fallback`, [`Demo_Evidence_MCP/`](../Demo_Evidence_MCP/RESULTS.md)).

| Claim | Expected (repo) | Live result | Evidence | Result |
|---|---|---|---|---|
| CLM-004 (water from the flat above, wool rug, before lesson HHC-01-L01) | `PROPOSE_PAYMENT` €100, adjuster approval | `PROPOSE_PAYMENT` €100 = max(0, min(120, 200) − 20), approval ADJUSTER, independent check PASS. **All 11 System One checks `answered_by liquid_d1`**, including the photo checks (photo_quality 5, visible_damage yes, damage_type liquid_stain, item_matches_receipt yes, water_source leak_from_building_or_neighbour). Receipt not seen on another claim; 0 earlier claims in 12 months; submission, intake, observations and proposal written to the shared record. No customer message. | 01, 02 | PASS |

## What it shows

Liquid d1 runs as a tool inside the Fleet agent: the agent sends the typed checks and the claim photo to `liquid_d1_system_one` on the ClaimShift MCP server, d1 returns typed answers, and the policy code (`hhc01_route`) turns them into the route. Lesson HHC-01-L01 was still pending, so it was correctly not applied (once approved, this claim would go to `ADJUSTER_REVIEW`).

## Notes

- Earlier runs the same day (CLM-006, CLM-012) answered the stop checks with d1 but fell back to `llm_fallback` on the photo checks: d1 returned HTTP 413 because Render has no macOS `sips` to shrink the 3–4 MB photos. Fixed in commit `e8632d6` (Pillow, ~0.2–0.4 MB JPEG) before this run.
- Payouts are simulated proposals; no payment was approved or executed.
