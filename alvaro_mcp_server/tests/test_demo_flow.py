"""End-to-end test of the four demo claims and the learning loop, run on the desk logic.

Story (matches Demo_Claims/ and Fleet_Agent/Learning_Loop.md):
  CLM-001 floor lamp, no photo, no receipt      -> REQUEST_EVIDENCE
  CLM-002 table lamp, photo + receipt EUR 80     -> PROPOSE_PAYMENT EUR 60, adjuster approves
  CLM-003 linen cushion, water from above         -> desk proposes payment, adjuster corrects to ADJUSTER_REVIEW
  curator: HHC-01-L01 "water stain + unclear timing -> adjuster", backtest, human approval
  CLM-004 wool rug, water from above              -> ADJUSTER_REVIEW citing HHC-01-L01
"""

import copy
from datetime import datetime, timedelta, timezone

import pytest

from claimshift.desk import Desk, DeskError


class Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, minutes: int) -> None:
        self.now += timedelta(minutes=minutes)


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def desk(clock: Clock) -> Desk:
    return Desk(state_path=None, clock=clock)


WATER_LESSON = dict(
    title="Water stain does not prove sudden accidental cover",
    rationale="Adjusters keep overruling payments for water stains where the customer cannot say when the damage started.",
    when={"answers_all": {"water_staining_visible": "yes", "timing_unverified": "yes"}},
    then_route="ADJUSTER_REVIEW",
    then_instruction="Visible water staining does not establish sudden accidental damage under HHC-01 v1. "
    "Photo and receipt do not override this.",
)


def error_of(call, *args, **kwargs) -> str:
    with pytest.raises(DeskError) as info:
        call(*args, **kwargs)
    return info.value.code


def test_case_b_lamp_waits_for_adjuster(desk: Desk) -> None:
    desk.ask_system_one("CLM-002")
    routed = desk.route_claim("CLM-002")
    assert routed["outcome"] == "PROPOSE_PAYMENT"
    assert routed["approval"] == "ADJUSTER"
    assert routed["payout"]["payout_eur"] == 60
    result = desk.record_agent_decision("CLM-002", "PROPOSE_PAYMENT", "Policy", "Lamp, receipt EUR 80.")
    assert result["status"] == "AWAITING_ADJUSTER"
    assert desk.get_claim("CLM-002")["claim"]["payout_eur"] is None
    approved = desk.record_adjuster_decision("CLM-002", "Sara Lind", "APPROVE_PAYMENT", "Evidence and policy agree.")
    assert approved["status"] == "SETTLED"
    assert desk.get_claim("CLM-002")["claim"]["payout_eur"] == 60


def test_senior_adjuster_gate_for_eur_180_proposal(desk: Desk) -> None:
    desk.ask_system_one("CLM-002")
    checked = copy.deepcopy(desk._claim("CLM-002")["checks"])
    opened = desk.open_claim(
        "Demo Customer", "Espresso machine", "2026-12-01", "I dropped the machine yesterday.", 249,
        [
            {"kind": "damage_photo", "reference": "slack://espresso.png"},
            {"kind": "receipt", "reference": "slack://espresso.pdf", "receipt_price_eur": 249},
        ],
    )
    claim_id = opened["claim_id"]
    desk._claim(claim_id)["checks"] = checked
    routed = desk.route_claim(claim_id)
    assert routed["payout"]["payout_eur"] == 180
    assert routed["approval"] == "SENIOR_ADJUSTER"
    desk.record_agent_decision(claim_id, "PROPOSE_PAYMENT", "Policy", "Simulated €180 proposal.")
    assert error_of(desk.record_adjuster_decision, claim_id, "Sara Lind", "APPROVE_PAYMENT", "Looks covered") == "SENIOR_APPROVAL_REQUIRED"
    approved = desk.record_adjuster_decision(claim_id, "Jonas Berg", "APPROVE_PAYMENT", "Looks covered")
    assert approved["status"] == "SETTLED"


def test_case_a_missing_photo_and_receipt(desk: Desk) -> None:
    asked = desk.ask_system_one("CLM-001")
    assert asked["checks"] == []  # nothing can be asked without a photo
    routed = desk.route_claim("CLM-001")
    assert routed["outcome"] == "REQUEST_EVIDENCE"
    requested = " ".join(routed["evidence_requested"])
    assert "damage_photo" in requested and "receipt" in requested
    desk.record_agent_decision("CLM-001", "REQUEST_EVIDENCE", "Intake", "Photo and receipt missing.")
    assert desk.get_claim("CLM-001")["claim"]["status"] == "AWAITING_CUSTOMER"
    # Customer sends both; the desk can now decide.
    desk.add_evidence("CLM-001", "damage_photo", "slack://lamp.jpg")
    desk.add_evidence("CLM-001", "receipt", "slack://r.pdf", receipt_item="Floor lamp", receipt_price_eur=95)
    desk.ask_system_one("CLM-001")
    routed = desk.route_claim("CLM-001")
    assert routed["outcome"] == "PROPOSE_PAYMENT" and routed["payout"]["payout_eur"] == 75


def test_routing_refuses_before_checks(desk: Desk) -> None:
    assert desk.route_claim("CLM-003")["status"] == "CHECKS_PENDING"
    assert error_of(desk.record_agent_decision, "CLM-003", "ADJUSTER_REVIEW", "Evidence", "x") == "CHECKS_PENDING"


def test_agent_cannot_pick_another_outcome(desk: Desk) -> None:
    desk.ask_system_one("CLM-001")
    assert error_of(desk.record_agent_decision, "CLM-001", "PROPOSE_PAYMENT", "Policy", "x") == "ROUTE_MISMATCH"


def test_learning_loop_c_then_d(desk: Desk, clock: Clock) -> None:
    # Before any lesson the desk would propose paying D too (the mistake the lesson fixes).
    desk.ask_system_one("CLM-004")
    before = desk.route_claim("CLM-004")
    assert before["outcome"] == "PROPOSE_PAYMENT" and before["approval"] == "ADJUSTER"
    assert before["payout"]["payout_eur"] == 100
    assert "timing_unverified" not in desk.get_claim("CLM-004")["claim"]["checks"]

    # C: the desk proposes EUR 25, and every proposal waits for a human.
    desk.ask_system_one("CLM-003")
    routed = desk.route_claim("CLM-003")
    assert routed["outcome"] == "PROPOSE_PAYMENT" and routed["payout"]["payout_eur"] == 25
    proposal = desk.record_agent_decision("CLM-003", "PROPOSE_PAYMENT", "Policy", "Stain, photo and receipt present.")
    assert proposal["status"] == "AWAITING_ADJUSTER"

    # The adjuster corrects it to manual review.
    clock.advance(30)
    decision = desk.record_adjuster_decision(
        "CLM-003",
        "Sara Lind",
        "ADJUSTER_REVIEW",
        "Visible water staining does not prove sudden accidental damage. The photo does not verify timing.",
        lesson_hint="Water stain plus unclear timing should come to me.",
    )
    assert decision["status"] == "AWAITING_ADJUSTER"
    assert decision["correction"]["kind"] == "PAYMENT_OVERRULED"
    assert decision["correction"]["correction_id"] == "COR-003"
    # While the adjuster has it, the agent cannot decide again.
    assert error_of(desk.record_agent_decision, "CLM-003", "ADJUSTER_REVIEW", "Evidence", "x") == "WAITING_FOR_ADJUSTER"

    # Curator: three corrections of the same kind (two in history, one live).
    unused = desk.list_corrections()["corrections"]
    assert {c["correction_id"] for c in unused} == {"COR-001", "COR-002", "COR-003"}
    lesson = desk.propose_lesson(source_correction_ids=["COR-001", "COR-002", "COR-003"], **WATER_LESSON)["lesson"]
    assert lesson["lesson_id"] == "HHC-01-L01"
    assert lesson["status"] == "CANDIDATE"
    backtest = lesson["backtest"]
    assert backtest["verdict"] == "PASS"
    assert backtest["questions_asked_again"] == ["timing_unverified", "water_staining_visible"]
    assert {c["claim_id"] for c in backtest["changed"]} == {"CLM-103", "CLM-104", "CLM-003"}
    assert all(c["after"] == "ADJUSTER_REVIEW" for c in backtest["changed"])

    # A candidate has no effect yet, and an adjuster without lesson rights cannot approve it.
    assert desk.route_claim("CLM-004")["outcome"] == "PROPOSE_PAYMENT"
    assert error_of(desk.approve_lesson, "HHC-01-L01", "Sara Lind") == "NOT_ALLOWED"
    desk.approve_lesson("HHC-01-L01", "Jonas Berg")

    # D: the active lesson adds two questions, then sends the claim to an adjuster itself.
    routed = desk.route_claim("CLM-004")
    assert routed["status"] == "CHECKS_PENDING"
    assert set(routed["pending_checks"]) == {"water_staining_visible", "timing_unverified"}
    asked = desk.ask_system_one("CLM-004")
    assert {c["question"] for c in asked["checks"]} == {"water_staining_visible", "timing_unverified"}
    routed = desk.route_claim("CLM-004")
    assert routed["outcome"] == "ADJUSTER_REVIEW"
    assert routed["lesson_applied"] == "HHC-01-L01"
    assert any("CLM-003" in r for r in routed["reasons"])
    recorded = desk.record_agent_decision("CLM-004", "ADJUSTER_REVIEW", "Policy", "Applied HHC-01-L01.")
    assert recorded["status"] == "AWAITING_ADJUSTER"

    # Regression: the lamp still pays EUR 60 with the lesson active.
    desk.ask_system_one("CLM-002")
    routed = desk.route_claim("CLM-002")
    assert routed["outcome"] == "PROPOSE_PAYMENT" and routed["payout"]["payout_eur"] == 60
    assert routed["lesson_applied"] is None

    metrics = desk.desk_metrics()
    assert metrics["lessons_active"] == 1
    assert metrics["corrections"] == 3


def test_lessons_cannot_pay(desk: Desk) -> None:
    code = error_of(
        desk.propose_lesson, source_correction_ids=["COR-001"], **{**WATER_LESSON, "then_route": "PROPOSE_PAYMENT"}
    )
    assert code == "ROUTE_NOT_ALLOWED"


def test_lesson_conditions_are_validated(desk: Desk) -> None:
    bad = {**WATER_LESSON, "when": {"answers_all": {"timing_unverified": "maybe"}}}
    assert error_of(desk.propose_lesson, source_correction_ids=["COR-001"], **bad) == "BAD_CONDITION"


def test_new_claim_without_model_output_goes_to_adjuster(desk: Desk) -> None:
    opened = desk.open_claim(
        "Test Person",
        "Mirror",
        "2026-12-02",
        "The mirror fell off the wall.",
        90,
        [
            {"kind": "damage_photo", "reference": "slack://mirror.jpg"},
            {"kind": "receipt", "reference": "slack://r.pdf", "receipt_price_eur": 90},
        ],
    )
    claim_id = opened["claim_id"]
    assert claim_id == "CLM-005"
    checks = desk.ask_system_one(claim_id)["checks"]
    assert all(c["source"] == "NO_MODEL_OUTPUT" and c["band"] == "human" for c in checks)
    assert desk.route_claim(claim_id)["outcome"] == "ADJUSTER_REVIEW"


def test_metrics_from_history(desk: Desk) -> None:
    metrics = desk.desk_metrics()
    assert metrics["settled"] == 3
    assert metrics["settled_without_adjuster"] == 0
    assert metrics["simulated_paid_eur"] == 25 + 180 + 40
    assert metrics["corrections"] == 2


def test_reset_restores_seed(desk: Desk) -> None:
    desk.ask_system_one("CLM-002")
    desk.record_agent_decision("CLM-002", "PROPOSE_PAYMENT", "Policy", "x")
    desk.reset()
    assert desk.get_claim("CLM-002")["claim"]["status"] == "OPEN"
