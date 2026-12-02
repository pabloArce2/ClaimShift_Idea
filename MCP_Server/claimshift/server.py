"""ClaimShift MCP server: the tools the Fleet agent uses in #claims-desk.

Run locally:   python -m claimshift.server
Endpoint:      http://localhost:8000/mcp   (streamable HTTP)
"""

from __future__ import annotations

import hmac
import os
from pathlib import Path
from typing import Any, Callable, Literal

import uvicorn
from mcp.server.mcpserver import MCPServer
from pydantic import BaseModel, Field
from starlette.requests import Request
from starlette.responses import JSONResponse

from .desk import Desk, DeskError

STATE_PATH = Path(os.environ.get("CLAIMSHIFT_STATE", Path(__file__).resolve().parent.parent / "state" / "desk_state.json"))

desk = Desk(STATE_PATH)

INSTRUCTIONS = """\
ClaimShift claims desk (fictional insurer, simulated payments).

Typical order for a claim:
1. get_claim (read the shared record first) or open_claim for a new Slack intake.
2. ask_system_one: typed yes/no and choice questions answered by the System One model,
   each with a probability and a band (act / review / human). Optionally locate_damage.
3. route_claim: code applies policy HHC-01 v1 and the approved lessons, and returns the
   outcome, the reasons and, for payments, the calculation.
4. record_agent_decision: record the outcome. Small, confident payments settle on their own;
   everything else waits for a named human.
5. record_adjuster_decision when an adjuster answers in Slack. Disagreements become corrections.
Learning loop: list_corrections -> propose_lesson (includes a backtest) -> a human approves
with approve_lesson -> new routings use it. desk_metrics gives the outcome signals.
Never invent tool results, probabilities, approvals or payments."""

mcp = MCPServer(name="claimshift", title="ClaimShift claims desk", instructions=INSTRUCTIONS, version="0.1.0")


def _call(fn: Callable[..., dict[str, Any]], *args: Any, **kwargs: Any) -> dict[str, Any]:
    try:
        return fn(*args, **kwargs)
    except DeskError as err:
        return err.as_dict()


Outcome = Literal["REQUEST_EVIDENCE", "PROPOSE_PAYMENT", "ADJUSTER_REVIEW"]
HumanDecision = Literal["APPROVE_PAYMENT", "REQUEST_EVIDENCE", "DECLINE", "ADJUSTER_REVIEW"]
Role = Literal["Intake", "Evidence", "Policy", "Checker", "Curator"]
EvidenceKind = Literal["description", "damage_photo", "receipt", "source_photo", "other"]
Status = Literal["OPEN", "AWAITING_CUSTOMER", "AWAITING_ADJUSTER", "SETTLED", "SETTLED_AUTO", "DECLINED"]
Check = Literal[
    "photo_usable",
    "visible_damage",
    "item_matches_receipt",
    "pre_existing_signs",
    "damage_type",
    "water_staining_visible",
    "timing_unverified",
]
DamageType = Literal["sudden_accident", "liquid_spill", "gradual_wear", "unclear"]


class Attachment(BaseModel):
    kind: EvidenceKind
    reference: str = Field(description="Slack file link or file name.")
    receipt_item: str | None = Field(None, description="Receipts only: item line as printed.")
    receipt_price_eur: float | None = Field(None, description="Receipts only: price paid, as printed.")
    receipt_date: str | None = Field(None, description="Receipts only: purchase date YYYY-MM-DD.")


class LessonCondition(BaseModel):
    answers_all: dict[Check, str] | None = Field(
        None,
        description="Match when every listed System One question has this answer, e.g. "
        '{"water_staining_visible": "yes", "timing_unverified": "yes"}. A question listed here is asked '
        "on every claim once the lesson is active.",
    )
    damage_type_in: list[DamageType] | None = Field(
        None, description="Match when System One's damage_type answer is one of these."
    )
    uncertain_checks_any: list[Check] | None = Field(
        None, description="Match when at least one of these checks is NOT in the act band."
    )
    evidence_missing_all: list[EvidenceKind] | None = Field(
        None, description="Match when none of these evidence kinds is on the claim yet."
    )


# --------------------------------------------------------------------- record


@mcp.tool(description="Policy HHC-01 v1, the desk rules (bands, auto-settle limit, humans) and the System One question catalogue.")
def get_policy() -> dict[str, Any]:
    return desk.get_policy()


@mcp.tool(description="List claims in the shared record, optionally filtered by status.")
def list_claims(status: Status | None = None) -> dict[str, Any]:
    return desk.list_claims(status)


@mcp.tool(description="Full shared record of one claim: evidence, model checks, proposals, human decisions, corrections, timeline.")
def get_claim(claim_id: str) -> dict[str, Any]:
    return _call(desk.get_claim, claim_id)


@mcp.tool(description="Open a new claim from a Slack intake. The description is stored as evidence; add photos and receipts as attachments.")
def open_claim(
    claimant: str,
    item: str,
    incident_date: str,
    description: str,
    claimed_amount_eur: float | None = None,
    attachments: list[Attachment] | None = None,
) -> dict[str, Any]:
    atts = [a.model_dump() for a in attachments or []]
    return _call(desk.open_claim, claimant, item, incident_date, description, claimed_amount_eur, atts)


@mcp.tool(description="Add evidence the customer sent (photo, receipt, source photo). Clears earlier model answers, which are now stale.")
def add_evidence(
    claim_id: str,
    kind: EvidenceKind,
    reference: str,
    text: str | None = None,
    receipt_item: str | None = None,
    receipt_price_eur: float | None = None,
    receipt_date: str | None = None,
) -> dict[str, Any]:
    return _call(desk.add_evidence, claim_id, kind, reference, text, receipt_item, receipt_price_eur, receipt_date)


# ----------------------------------------------------------------- System One


@mcp.tool(
    description="Ask the System One model typed questions about a claim's evidence. Each answer has a probability and a band "
    "(act / review / human). Leave questions empty to ask every check the desk needs (required checks plus questions "
    "active lessons depend on) that the evidence allows."
)
def ask_system_one(claim_id: str, questions: list[Check] | None = None) -> dict[str, Any]:
    return _call(desk.ask_system_one, claim_id, list(questions) if questions else None)


@mcp.tool(description="Bounding boxes around the damage in the claim's photo (fractions of image size), to show where the damage is.")
def locate_damage(claim_id: str) -> dict[str, Any]:
    return _call(desk.locate_damage, claim_id)


# ------------------------------------------------------------------ decisions


@mcp.tool(description="Deterministic payout from the receipt price: min(price, limit) minus deductible, never negative. Simulated.")
def compute_payout(claim_id: str) -> dict[str, Any]:
    return _call(desk.compute_payout, claim_id)


@mcp.tool(
    description="Apply the policy, the desk rules and the approved lessons to the claim's evidence and model answers. "
    "Returns the outcome, whether it can settle automatically, the reasons and any evidence to request."
)
def route_claim(claim_id: str) -> dict[str, Any]:
    return _call(desk.route_claim, claim_id)


@mcp.tool(
    description="Record the desk's decision on a claim. The outcome must match route_claim, except that the agent may always "
    "escalate to ADJUSTER_REVIEW. A confident payment under the auto-settle limit settles immediately (simulated)."
)
def record_agent_decision(claim_id: str, outcome: Outcome, role: Role, summary: str) -> dict[str, Any]:
    return _call(desk.record_agent_decision, claim_id, outcome, role, summary)


@mcp.tool(
    description="Record a named human's decision exactly as they gave it in Slack: APPROVE_PAYMENT, REQUEST_EVIDENCE, DECLINE, "
    "or ADJUSTER_REVIEW (the adjuster takes the claim for manual review). If it differs from the desk's proposal, "
    "a correction is stored as a candidate lesson. Use lesson_hint for what the desk should do next time."
)
def record_adjuster_decision(
    claim_id: str,
    adjuster: str,
    decision: HumanDecision,
    reason: str,
    lesson_hint: str | None = None,
    payout_eur: float | None = None,
) -> dict[str, Any]:
    return _call(desk.record_adjuster_decision, claim_id, adjuster, decision, reason, lesson_hint, payout_eur)


# --------------------------------------------------------------- learning loop


@mcp.tool(description="Corrections made by humans, with the model answers the desk had at the time. By default only those no lesson uses yet.")
def list_corrections(unused_only: bool = True) -> dict[str, Any]:
    return desk.list_corrections(unused_only)


@mcp.tool(
    description="Draft a lesson (id like HHC-01-L01) from one or more corrections. A lesson can only make the desk ask for "
    "evidence or send the claim to an adjuster, never pay or decline. then_instruction is what to ask the customer for "
    "(REQUEST_EVIDENCE) or what to tell the adjuster (ADJUSTER_REVIEW). The result includes a backtest over every claim "
    "already handled. Inactive until a human approves."
)
def propose_lesson(
    title: str,
    rationale: str,
    source_correction_ids: list[str],
    when: LessonCondition,
    then_route: Literal["REQUEST_EVIDENCE", "ADJUSTER_REVIEW"],
    then_instruction: str | None = None,
) -> dict[str, Any]:
    return _call(
        desk.propose_lesson,
        title,
        rationale,
        source_correction_ids,
        when.model_dump(exclude_none=True),
        then_route,
        then_instruction,
    )


@mcp.tool(description="Activate a candidate lesson. Only call after the named human approved it in Slack. Re-runs the backtest.")
def approve_lesson(lesson_id: str, approved_by: str, override_reason: str | None = None) -> dict[str, Any]:
    return _call(desk.approve_lesson, lesson_id, approved_by, override_reason)


@mcp.tool(description="Retire an active lesson, for example when the policy changes. Only on a named human's request.")
def retire_lesson(lesson_id: str, retired_by: str, reason: str) -> dict[str, Any]:
    return _call(desk.retire_lesson, lesson_id, retired_by, reason)


@mcp.tool(description="List lessons, optionally by status (CANDIDATE, ACTIVE, RETIRED).")
def list_lessons(status: Literal["CANDIDATE", "ACTIVE", "RETIRED"] | None = None) -> dict[str, Any]:
    return desk.list_lessons(status)


@mcp.tool(description="Desk outcome signals: claims by status, time to first decision, share settled without an adjuster, simulated amount paid, correction rate, lessons.")
def desk_metrics() -> dict[str, Any]:
    return desk.desk_metrics()


@mcp.tool(description="Reset the desk to the seed data before a demo run. Only when a human asks for it. Removes lessons and live changes.")
def reset_demo(confirm: bool) -> dict[str, Any]:
    if not confirm:
        return {"ok": False, "error": "NOT_CONFIRMED", "message": "Call again with confirm=true to reset the desk."}
    return desk.reset()


# ---------------------------------------------------------------------- http


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> JSONResponse:
    return JSONResponse({"ok": True, "service": "claimshift-mcp"})


class BearerToken:
    """Optional shared-secret check on /mcp, enabled by setting CLAIMSHIFT_TOKEN."""

    def __init__(self, app: Any, token: str) -> None:
        self.app = app
        self.expected = f"Bearer {token}".encode()

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http" and scope["path"].startswith("/mcp"):
            given = dict(scope.get("headers") or []).get(b"authorization", b"")
            if not hmac.compare_digest(given, self.expected):
                await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
                return
        await self.app(scope, receive, send)


def build_app() -> Any:
    app = mcp.streamable_http_app(host="0.0.0.0", stateless_http=True, json_response=True)
    token = os.environ.get("CLAIMSHIFT_TOKEN")
    return BearerToken(app, token) if token else app


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(build_app(), host="0.0.0.0", port=port, log_level="info")


if __name__ == "__main__":
    main()
