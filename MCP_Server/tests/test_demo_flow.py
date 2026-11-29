"""End-to-end test of the four demo claims and the learning loop, run on the desk logic."""

from datetime import datetime, timedelta, timezone

import pytest

from claimshift.desk import Desk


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


SPILL_LESSON = dict(
    title="Ask for the spill source before escalating spill claims",
    rationale="Adjusters keep sending uncertain spill cases back to request a source photo and a stain close-up.",
    when={
        "damage_type_in": ["liquid_spill"],
        "uncertain_checks_any": ["pre_existing_signs", "damage_type"],
        "evidence_missing_all": ["source_photo"],
    },
    then_route="REQUEST_EVIDENCE",
    then_request="source_photo: a photo of what spilled and a close-up of the edge of the stain",
)


def test_case_a_lamp_settles_on_its_own(desk: Desk) -> None:
    desk.ask_system_one("CLM-002")
    routed = desk.route_claim("CLM-002")
    assert routed["outcome"] == "PROPOSE_PAYMENT"
    assert routed["approval"] == "AUTO"
    assert routed["payout"]["payout_eur"] == 60
    result = desk.record_agent_decision("CLM-002", "PROPOSE_PAYMENT", "Policy", "Lamp, receipt EUR 80.")
    assert result["status"] == "SETTLED_AUTO"
    assert desk.get_claim("CLM-002")["claim"]["payout_eur"] == 60


def test_case_b_rug_requests_receipt_then_goes_to_adjuster(desk: Desk) -> None:
    checks = desk.ask_system_one("CLM-001")
    assert "item_matches_receipt" not in {c["question"] for c in checks["checks"]}
    routed = desk.route_claim("CLM-001")
    assert routed["outcome"] == "REQUEST_EVIDENCE"
    assert any(r.startswith("receipt") for r in routed["evidence_requested"])
    desk.record_agent_decision("CLM-001", "REQUEST_EVIDENCE", "Intake", "Receipt missing.")
    desk.add_evidence("CLM-001", "receipt", "slack://receipt.pdf", receipt_item="Jute rug", receipt_price_eur=150)
    desk.ask_system_one("CLM-001")
    routed = desk.route_claim("CLM-001")
    assert routed["outcome"] == "PROPOSE_PAYMENT"
    assert routed["approval"] == "ADJUSTER"  # EUR 130 is above the EUR 100 auto-settle limit


def test_routing_refuses_before_checks(desk: Desk) -> None:
    routed = desk.route_claim("CLM-003")
    assert routed["status"] == "CHECKS_PENDING"
    refused = None
    try:
        desk.record_agent_decision("CLM-003", "ADJUSTER_REVIEW", "Evidence", "x")
    except Exception as err:  # DeskError
        refused = err.as_dict()
    assert refused and refused["error"] == "CHECKS_PENDING"


def test_agent_cannot_pay_what_policy_routes_elsewhere(desk: Desk) -> None:
    desk.ask_system_one("CLM-003")
    with pytest.raises(Exception) as info:
        desk.record_agent_decision("CLM-003", "PROPOSE_PAYMENT", "Policy", "Looks fine to me.")
    assert info.value.as_dict()["error"] == "ROUTE_MISMATCH"


def test_learning_loop_c_then_d(desk: Desk, clock: Clock) -> None:
    # Before any lesson, D would go to the adjuster.
    desk.ask_system_one("CLM-004")
    assert desk.route_claim("CLM-004")["outcome"] == "ADJUSTER_REVIEW"

    # C: uncertain spill goes to the adjuster, who corrects the desk.
    desk.ask_system_one("CLM-003")
    assert desk.route_claim("CLM-003")["outcome"] == "ADJUSTER_REVIEW"
    desk.record_agent_decision("CLM-003", "ADJUSTER_REVIEW", "Evidence", "Cause and timing of the stain uncertain.")
    clock.advance(30)
    decision = desk.record_adjuster_decision(
        "CLM-003",
        "Sara Lind",
        "REQUEST_EVIDENCE",
        "Photo of the vase that tipped over and a close-up of the stain edge.",
        lesson_hint="Ask for the spill source first on spill claims.",
    )
    assert decision["correction"]["kind"] == "UNNEEDED_ESCALATION"
    new_id = decision["correction"]["correction_id"]
    assert new_id == "COR-003"

    # Nightly curator: three corrections of the same kind (two from history, one live).
    unused = desk.list_corrections()["corrections"]
    assert {c["correction_id"] for c in unused} == {"COR-001", "COR-002", "COR-003"}
    proposed = desk.propose_lesson(source_correction_ids=["COR-001", "COR-002", "COR-003"], **SPILL_LESSON)
    lesson = proposed["lesson"]
    assert lesson["status"] == "CANDIDATE"
    backtest = lesson["backtest"]
    assert backtest["verdict"] == "PASS"
    assert {c["claim_id"] for c in backtest["changed"]} == {"CLM-103", "CLM-104", "CLM-003"}

    # A candidate lesson has no effect yet, and an adjuster cannot approve it.
    assert desk.route_claim("CLM-004")["outcome"] == "ADJUSTER_REVIEW"
    with pytest.raises(Exception) as info:
        desk.approve_lesson(lesson["lesson_id"], "Sara Lind")
    assert info.value.as_dict()["error"] == "NOT_ALLOWED"
    desk.approve_lesson(lesson["lesson_id"], "Jonas Berg")

    # D: the desk now asks for the right evidence itself, then settles without the adjuster.
    routed = desk.route_claim("CLM-004")
    assert routed["outcome"] == "REQUEST_EVIDENCE"
    assert routed["lesson_applied"] == lesson["lesson_id"]
    desk.record_agent_decision("CLM-004", "REQUEST_EVIDENCE", "Intake", "Applied LES-001.")
    desk.add_evidence("CLM-004", "source_photo", "slack://jug.jpg")
    desk.ask_system_one("CLM-004")
    routed = desk.route_claim("CLM-004")
    assert routed["outcome"] == "PROPOSE_PAYMENT" and routed["approval"] == "AUTO"
    settled = desk.record_agent_decision("CLM-004", "PROPOSE_PAYMENT", "Policy", "Fresh juice spill, receipt EUR 120.")
    assert settled["status"] == "SETTLED_AUTO"
    assert desk.get_claim("CLM-004")["claim"]["payout_eur"] == 100

    # C after its source photo: EUR 160 still needs the adjuster.
    desk.add_evidence("CLM-003", "source_photo", "slack://vase.jpg")
    desk.ask_system_one("CLM-003")
    routed = desk.route_claim("CLM-003")
    assert routed["outcome"] == "PROPOSE_PAYMENT" and routed["approval"] == "ADJUSTER"

    metrics = desk.desk_metrics()
    assert metrics["lessons_active"] == 1
    assert metrics["corrections"] == 3


def test_lessons_cannot_pay(desk: Desk) -> None:
    with pytest.raises(Exception) as info:
        desk.propose_lesson(
            source_correction_ids=["COR-001"],
            **{**SPILL_LESSON, "then_route": "PROPOSE_PAYMENT"},
        )
    assert info.value.as_dict()["error"] == "ROUTE_NOT_ALLOWED"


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
    assert metrics["settled"] == 4
    assert metrics["settled_without_adjuster"] == 2
    assert metrics["simulated_paid_eur"] == 25 + 180 + 110 + 40
    assert metrics["corrections"] == 2


def test_reset_restores_seed(desk: Desk) -> None:
    desk.ask_system_one("CLM-002")
    desk.record_agent_decision("CLM-002", "PROPOSE_PAYMENT", "Policy", "x")
    desk.reset()
    assert desk.get_claim("CLM-002")["claim"]["status"] == "OPEN"
