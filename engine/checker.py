"""Independent checker: re-derives what a proposal must satisfy, without calling evaluate().

It mirrors the independent-checker skill. It shares only the low-level helpers (check labels,
claimed value, payout formula) with the router, so a bug in the routing order or in a reason list
still shows up as a FAIL.
"""

from __future__ import annotations

import re
from typing import Iterable, Mapping

from .hhc01 import (
    EVIDENCE_SLOTS,
    PRESENT,
    ROUTES,
    claimed_value,
    label_checks,
    load_checks,
    load_config,
    payout_for,
)
from .lessons import LESSON_TRIGGERS

ACCUSATORY_WORDS = ("fraud", "fraudulent", "fake", "forged", "forgery", "lying", "liar", "scam", "dishonest", "cheat", "cheating")


def independent_check(
    claim: Mapping,
    decision: Mapping,
    active_lessons: Iterable[str] = (),
    cfg: Mapping | None = None,
    checks: Mapping | None = None,
    text: str | None = None,
) -> dict:
    """Return {check_status: PASS|FAIL, failed_checks: [...], slack_ready: bool}."""
    cfg = cfg or load_config()
    checks = checks or load_checks()
    failed: list[str] = []
    route = decision.get("route")
    reasons = list(decision.get("reasons") or [])
    codes = cfg["routes"]["reason_codes"]
    authority, policy = cfg["authority"], cfg["policy"]

    # 1. A known route, and reasons that belong to it.
    if route not in ROUTES:
        failed.append(f"route {route!r} is not one of {', '.join(ROUTES)}")
    for reason in reasons:
        base = "LESSON:<lesson_id>" if reason.startswith("LESSON:") else reason
        if route in codes and base not in codes[route]:
            failed.append(f"reason {reason} does not belong to {route}")
    if route in ("HUMAN_HANDOFF", "ADJUSTER_REVIEW", "REQUEST_EVIDENCE") and not reasons:
        failed.append(f"{route} needs at least one reason code")

    # 2. Big claims are never solved by the desk.
    value = claimed_value(claim)
    if value is not None and value > authority["high_value_stop_above_eur"] and route != "HUMAN_HANDOFF":
        failed.append(f"claimed value €{value:,.2f} is above €{authority['high_value_stop_above_eur']}: route must be HUMAN_HANDOFF")
    if route == "HUMAN_HANDOFF":
        handoff = decision.get("handoff") or {}
        if not handoff.get("notify"):
            failed.append("HUMAN_HANDOFF must name the person or group being paged")

    # 3. Money appears only under PROPOSE_PAYMENT, and always matches the formula.
    payout = decision.get("payout_eur")
    if route == "PROPOSE_PAYMENT":
        evidence = claim["evidence"]
        for slot in EVIDENCE_SLOTS:
            if evidence.get(slot) != PRESENT:
                failed.append(f"PROPOSE_PAYMENT with {slot} {evidence.get(slot)}")
        if claim.get("policy_version") not in policy["supported_versions"]:
            failed.append(f"PROPOSE_PAYMENT under unsupported policy {claim.get('policy_version')!r}")
        if claim.get("visual_check_performed", True) is False:
            failed.append("PROPOSE_PAYMENT although the photo was not inspected")
        total = (claim.get("receipt") or {}).get("total_eur")
        if total is None:
            failed.append("PROPOSE_PAYMENT without a receipt total")
        else:
            expected = payout_for(total, cfg)
            if payout is None or abs(float(payout) - expected) > 0.005:
                failed.append(f"payout {payout} does not match the formula ({expected})")
            if expected <= 0:
                failed.append("a €0 result must be ADJUSTER_REVIEW (ZERO_PAYOUT), not PROPOSE_PAYMENT")
            want = "SENIOR_ADJUSTER" if expected > authority["senior_approval_above_payout_eur"] else "ADJUSTER"
            if decision.get("approval") != want:
                failed.append(f"approval {decision.get('approval')} should be {want}")
            if (want == "SENIOR_ADJUSTER") != ("SENIOR_APPROVAL_REQUIRED" in reasons):
                failed.append("SENIOR_APPROVAL_REQUIRED must be listed exactly when a senior adjuster approves")
    elif payout is not None:
        failed.append(f"a payout is shown under {route}")

    # 4. Active lessons are cited whenever their trigger matches.
    if route in ("ADJUSTER_REVIEW", "REQUEST_EVIDENCE", "PROPOSE_PAYMENT"):
        labels, _ = label_checks(claim, checks)
        for lesson in active_lessons:
            trigger = LESSON_TRIGGERS.get(lesson)
            if trigger is None:
                failed.append(f"active lesson {lesson} has no compiled trigger")
            elif trigger(labels, claim) and f"LESSON:{lesson}" not in reasons:
                failed.append(f"active lesson {lesson} matches this claim but is not cited")

    # 5. Neutral language: describe inconsistencies, never accuse.
    if text:
        lowered = text.lower()
        for word in ACCUSATORY_WORDS:
            if re.search(rf"\b{word}\b", lowered):
                failed.append(f"accusatory word '{word}' in the message")

    return {"check_status": "FAIL" if failed else "PASS", "failed_checks": failed, "slack_ready": not failed}
