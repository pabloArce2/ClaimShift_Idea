"""ClaimShift MCP server: the shared claim record and the HHC-01 rules, as tools for Fleet.

Tools (names match Fleet_Agent/tools.json):
    claim_record_get        read one claim's append-only record
    claim_record_append     add a dated entry (submission, intake, observations, proposal, ...)
    claim_record_search     find claims by receipt ID or claimant
    claim_record_finalize   write a person's final decision (set to Ask in Fleet)
    hhc01_route             deterministic routing via engine/ (same rules as AGENTS.md)
    independent_check       second-pass check of a proposed decision

Run locally (Python 3.10+):
    pip install -r mcp_server/requirements.txt
    CLAIMSHIFT_MCP_TOKEN=change-me python3 mcp_server/server.py          # http://127.0.0.1:8765/mcp

Fleet runs in the cloud, so expose the port over HTTPS (for example with a tunnel), add the
tunnel's host name to CLAIMSHIFT_ALLOWED_HOSTS, and add the server in Fleet's Connections drawer
(+ Add custom MCP, Static Headers: Authorization = Bearer <token>). Demo data only.
"""

from __future__ import annotations

import hmac
import json
import os
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO))

from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.server.transport_security import TransportSecuritySettings  # noqa: E402

from engine import ClaimError, evaluate, independent_check as run_check  # noqa: E402
from engine.render import render  # noqa: E402

SEED = HERE / "seed_records.json"
ENTRY_TYPES = ("submission", "intake", "observations", "proposal", "handoff", "adjuster_decision", "correction", "lesson_event")
FINAL_STATUSES = ("SIMULATED_PAYMENT", "NO_PAYMENT", "REFERRED", "WITHDRAWN")
_LOCK = threading.Lock()

mcp = MCPServer(
    name="ClaimShift",
    instructions=(
        "Shared claim record and HHC-01 v1 rules for the fictional ClaimShift claims desk (course demo). "
        "Read a record before writing to it. Entries are append-only. Payments are simulated."
    ),
)


# --------------------------------------------------------------------------- store


def _store_path() -> Path:
    return Path(os.environ.get("CLAIMSHIFT_STORE", HERE / "data" / "records.json"))


def _load() -> dict:
    path = _store_path()
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SEED.read_text(encoding="utf-8"), encoding="utf-8")
    return json.loads(path.read_text(encoding="utf-8"))


def _save(store: dict) -> None:
    path = _store_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(store, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _check_claim_id(claim_id: str) -> str:
    if not (isinstance(claim_id, str) and claim_id.startswith("CLM-") and claim_id[4:].isdigit() and len(claim_id) >= 7):
        raise ValueError(f"claim_id must look like CLM-123, got {claim_id!r}")
    return claim_id


def _append(store: dict, claim_id: str, entry_type: str, data: dict, author: str) -> dict:
    record = store["claims"].setdefault(claim_id, {"claim_id": claim_id, "claimant": None, "receipt_ids": [], "entries": []})
    entry = {"seq": len(record["entries"]) + 1, "at": _now(), "entry_type": entry_type, "author": author, "data": data}
    record["entries"].append(entry)
    claimant = data.get("claimant")
    if claimant and not record["claimant"]:
        record["claimant"] = claimant
    receipt = data.get("receipt") if isinstance(data.get("receipt"), dict) else {}
    receipt_id = receipt.get("receipt_id") or data.get("receipt_id")
    if receipt_id and receipt_id not in record["receipt_ids"]:
        record["receipt_ids"].append(receipt_id)
    return entry


# --------------------------------------------------------------------------- record tools


@mcp.tool()
def claim_record_get(claim_id: str) -> dict:
    """Read one claim's shared record: every dated entry, the claimant and the receipt IDs seen."""
    claim_id = _check_claim_id(claim_id)
    with _LOCK:
        record = _load()["claims"].get(claim_id)
    if record is None:
        return {"found": False, "claim_id": claim_id}
    return {"found": True, **record}


@mcp.tool()
def claim_record_append(
    claim_id: str,
    entry_type: Literal["submission", "intake", "observations", "proposal", "handoff", "adjuster_decision", "correction", "lesson_event"],
    data: dict,
    author: str,
) -> dict:
    """Append one dated entry to a claim record (creating the record if needed). Entries are never edited.

    Include 'claimant' and 'receipt': {'receipt_id': ...} in data when known, so search can find them.
    """
    claim_id = _check_claim_id(claim_id)
    if entry_type not in ENTRY_TYPES:
        raise ValueError(f"entry_type must be one of {ENTRY_TYPES}")
    if not isinstance(data, dict):
        raise ValueError("data must be an object")
    with _LOCK:
        store = _load()
        entry = _append(store, claim_id, entry_type, data, author or "unknown")
        _save(store)
    return {"claim_id": claim_id, "seq": entry["seq"], "at": entry["at"], "entry_type": entry_type}


@mcp.tool()
def claim_record_search(receipt_id: str | None = None, claimant: str | None = None, within_days: int = 365) -> dict:
    """Find claims by receipt ID (duplicate check) or claimant (history within N days). No filter lists all claims."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, within_days))
    with _LOCK:
        claims = _load()["claims"]
    matches = []
    for record in claims.values():
        if receipt_id and receipt_id not in record["receipt_ids"]:
            continue
        if claimant and record.get("claimant") != claimant:
            continue
        stamps = [e["at"] for e in record["entries"]] or [_now()]
        last = datetime.fromisoformat(max(stamps).replace("Z", "+00:00"))
        if claimant and last < cutoff:
            continue
        matches.append({
            "claim_id": record["claim_id"],
            "claimant": record.get("claimant"),
            "receipt_ids": record["receipt_ids"],
            "first_at": min(stamps),
            "last_at": max(stamps),
        })
    matches.sort(key=lambda m: m["claim_id"])
    return {"matches": matches, "claim_ids": [m["claim_id"] for m in matches]}


@mcp.tool()
def claim_record_finalize(
    claim_id: str,
    final_status: Literal["SIMULATED_PAYMENT", "NO_PAYMENT", "REFERRED", "WITHDRAWN"],
    decided_by: str,
    amount_eur: float | None = None,
    note: str = "",
) -> dict:
    """Write the final decision a person made. Set this tool to Ask in Fleet. Payments are simulated."""
    claim_id = _check_claim_id(claim_id)
    if final_status not in FINAL_STATUSES:
        raise ValueError(f"final_status must be one of {FINAL_STATUSES}")
    if not decided_by or decided_by.strip().lower() in {"claimshift", "@claimshift", "agent"}:
        raise ValueError("decided_by must be the person who decided, not ClaimShift")
    if final_status == "SIMULATED_PAYMENT":
        if amount_eur is None or amount_eur <= 0:
            raise ValueError("SIMULATED_PAYMENT needs a positive amount_eur")
    elif amount_eur not in (None, 0, 0.0):
        raise ValueError(f"{final_status} cannot carry an amount")
    with _LOCK:
        store = _load()
        if claim_id not in store["claims"]:
            raise ValueError(f"{claim_id} has no record; read and append before finalizing")
        if any(e["entry_type"] == "final" for e in store["claims"][claim_id]["entries"]):
            raise ValueError(f"{claim_id} is already final; append a correction instead")
        data = {"final_status": final_status, "amount_eur": amount_eur, "decided_by": decided_by, "note": note, "simulated": True}
        entry = _append(store, claim_id, "final", data, decided_by)
        _save(store)
    return {"claim_id": claim_id, "seq": entry["seq"], "at": entry["at"], "entry_type": "final"}


# --------------------------------------------------------------------------- rules tools


@mcp.tool()
def hhc01_route(claim: dict, active_lessons: list[str] | None = None) -> dict:
    """Route a claim with the HHC-01 v1 rules: facts + System One answers + active lessons → one route.

    'claim' has the shape of the 'claim' object in Demo_Claims/CLM-*/claim.json (see tools.json ClaimFacts).
    Returns the route, reasons, basis, payout, approval level, handoff details and ready-to-post Slack text.
    """
    try:
        decision = evaluate(claim, active_lessons or [])
    except ClaimError as exc:
        return {"error": str(exc), "route": None}
    decision["slack_text"] = render(claim, decision)
    return decision


@mcp.tool()
def independent_check(claim: dict, decision: dict, active_lessons: list[str] | None = None, slack_text: str | None = None) -> dict:
    """Second-pass check of a proposed decision: route and reasons, the €500 stop, payout formula,
    approval tier, lesson citations and neutral language. Post only on PASS."""
    try:
        return run_check(claim, decision, active_lessons or [], text=slack_text)
    except ClaimError as exc:
        return {"check_status": "FAIL", "failed_checks": [str(exc)], "slack_ready": False}


# --------------------------------------------------------------------------- HTTP app


class BearerAuth:
    """Require 'Authorization: Bearer <token>' on every HTTP request when a token is configured."""

    def __init__(self, app: Any, token: str | None) -> None:
        self.app, self.token = app, token

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and self.token:
            headers = dict(scope.get("headers") or [])
            supplied = headers.get(b"authorization", b"").decode("latin-1")
            if not hmac.compare_digest(supplied, f"Bearer {self.token}"):
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json"), (b"www-authenticate", b"Bearer")]})
                await send({"type": "http.response.body", "body": b'{"error": "unauthorized"}'})
                return
        await self.app(scope, receive, send)


def build_app(token: str | None = None, allowed_hosts: list[str] | None = None) -> Any:
    hosts = allowed_hosts or ["127.0.0.1:*", "localhost:*"]
    security = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=hosts, allowed_origins=[])
    return BearerAuth(mcp.streamable_http_app(transport_security=security), token)


def main() -> None:
    import uvicorn

    token = os.environ.get("CLAIMSHIFT_MCP_TOKEN")
    if not token:
        print("warning: CLAIMSHIFT_MCP_TOKEN is not set; anyone who can reach this port can use the tools", file=sys.stderr)
    extra = [h.strip() for h in os.environ.get("CLAIMSHIFT_ALLOWED_HOSTS", "").split(",") if h.strip()]
    port = int(os.environ.get("PORT", "8765"))
    uvicorn.run(build_app(token, ["127.0.0.1:*", "localhost:*", *extra]), host=os.environ.get("HOST", "127.0.0.1"), port=port)


if __name__ == "__main__":
    main()
