# ClaimShift hand-in and export guide

Deadline in the assignment brief: **Sunday 6 December 2026**. All claims, customers, receipts and payouts here are fictional. The four newly added damage photos are AI-generated demo assets.

## Files to use

| Submission | File | Status |
|---|---|---|
| Group agentic design | [`ClaimShift_Fleet.zip`](ClaimShift_Fleet.zip) | Ready. Contains `AGENTS.md`, `config.json`, `tools.json`, the root `SKILL.md`, seven specialist `SKILL.md` files, policy and lesson resources. |
| Group pitch deck | [`Pitch/ClaimShift_Pitch_Deck.pdf`](Pitch/ClaimShift_Pitch_Deck.pdf) | Ready, 12 pages. The market slide labels assumptions; the d1.2 offline run and remaining Fleet bridge are distinguished. |
| Pablo's individual LMS upload | [`Pitch/Pablo_Individual_One_Pager.pdf`](Pitch/Pablo_Individual_One_Pager.pdf) | Ready, exactly one A4 page. Upload this PDF **by itself** to the individual one-page slot. |
| Each other group member's individual upload | Their own one-page PDF | Still needed. Use [`Pitch/One_Pager_Angles.md`](Pitch/One_Pager_Angles.md) for distinct arguments; do not reuse Pablo's text as another person's submission. |

The source for both PDFs is [`scripts/build_pdfs.py`](scripts/build_pdfs.py). Rebuild with `python scripts/build_pdfs.py` after editing it; this needs ReportLab. The group design ZIP is rebuilt with `python scripts/build_fleet_zip.py`.

## Live Fleet evidence

- **4 Dec, without the MCP server** (`RECORD:` fallback): 8 claims including the full learning loop, all as expected (`ClaimShift_Demo_Evidence.zip`, kept outside the repo).
- **5 Dec, with the MCP server connected** (`https://claimshift-desk.onrender.com/mcp`): shared-record duplicate blocking (CLM-002, CLM-011) and a code-routed payment proposal (CLM-012, €70). See [`Demo_Evidence_MCP/RESULTS.md`](Demo_Evidence_MCP/RESULTS.md).

### Original checklist

The repository proves the **local** routing and replay, not a live Fleet integration. Before presenting, run at least one claim in the actual Slack `#claims-desk` channel and capture screenshots or a screen recording of:

1. CLM-002: evidence check and simulated €60 `PROPOSE_PAYMENT`, with human approval visible.
2. CLM-005 or CLM-008: `HUMAN_HANDOFF` and on-call notification.
3. CLM-004 before HHC-01-L01, then CLM-003 correction, lesson draft and approvals, then CLM-004 after; CLM-012 should remain a payment proposal.

The message text and expected results are in [`Demo_Claims/README.md`](Demo_Claims/README.md). To use the photos, attach the `damage-photo.png` and `purchase-receipt.pdf` files from each claim folder to its Slack message. Map placeholder handles such as `@claims-oncall` to actual teammates in Fleet/Slack first. If the optional MCP connection is not configured, the Fleet agent can use `RECORD:` blocks in the thread as its fallback record; describe this honestly in the presentation.

## Model claim to make accurately

The repository defines 11 typed System One checks and now includes [`scripts/run_d1_checks.py`](scripts/run_d1_checks.py), which calls the Liquid d1.2 API. [Filippos's recorded run](Demo_Claims/D1_RESULTS.md) routed 22/22 claims as expected using real d1 answers for available inputs and fixture answers where photos were missing. Only three photos were transmitted; the four new demo photos have not been retested with d1. A live d1 tool inside Fleet still needs an MCP bridge, so Fleet's instructions currently specify an LLM fallback. VFlash is an inspiration for structured visual perception, not an installed model in this prototype.

## GitHub and export

The final integrated project is on [`main`](https://github.com/pabloArce2/ClaimShift_Idea). It contains Filippos's expanded harness, Alvaro's extended MCP simulation, the canonical 22-claim engine, the PDFs and the generated demo photos. On GitHub, select `main`, then **Code → Download ZIP** to export the whole project. Alvaro's original [PR #1](https://github.com/pabloArce2/ClaimShift_Idea/pull/1) is included in the merge history; its server was moved to `alvaro_mcp_server/` to avoid a Windows filename collision with `mcp_server/`.

See [BRANCH_AUDIT.md](BRANCH_AUDIT.md) for the integration choices and the remaining difference between the two runnable servers. Both servers run on Render (free plan): the group's `mcp_server/` at `https://claimshift-desk.onrender.com/mcp` (Bearer token) and the extended server at `https://claimshift-mcp.onrender.com/mcp` (built from `main`, `alvaro_mcp_server/`).

## Local verification

```powershell
.venv\Scripts\python.exe -m unittest discover -s tests
.venv\Scripts\python.exe -m engine replay
cd alvaro_mcp_server
..\.venv\Scripts\python.exe -m pytest -q tests
```

The 74 core tests and 11 extended-server tests pass on Windows. The replay shows CLM-003 and CLM-004 routed to `ADJUSTER_REVIEW` after HHC-01-L01 while CLM-002 and CLM-012 keep their payment proposals. This is a fixture-level proof of the learning rule, not evidence that real claims outcomes improved.
