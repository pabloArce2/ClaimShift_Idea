"""HHC-01 v1 routing: the reference implementation of AGENTS.md and the hhc01-claim-review skill.

The agent (or a System One model such as Liquid d1) answers small typed questions about a claim.
This module turns those answers into exactly one route with plain rules. It never reads free text
and never calls a model, so the same facts always give the same route.

Order of decisions (AGENTS.md "Routes"):
    1. HUMAN_HANDOFF     a stop rule fired: a person takes over, nothing is solved here
    2. ADJUSTER_REVIEW   within the desk's mandate, but uncertain, conflicting or lesson-bound
    3. REQUEST_EVIDENCE  something required is missing or unreadable
    4. PROPOSE_PAYMENT   everything checks out and the formula gives more than EUR 0
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

from . import paths
from .lessons import LESSON_EXPLANATIONS, LESSON_TRIGGERS

ROUTES = ("HUMAN_HANDOFF", "ADJUSTER_REVIEW", "REQUEST_EVIDENCE", "PROPOSE_PAYMENT")
PRESENT, MISSING, UNREADABLE, NOT_CHECKED = "PRESENT", "MISSING", "UNREADABLE", "NOT_CHECKED"
EVIDENCE_STATES = (PRESENT, MISSING, UNREADABLE, NOT_CHECKED)
EVIDENCE_SLOTS = ("description", "photo", "receipt")

# Labels a check can end up with.
YES, NO, UNSURE = "yes", "no", "unsure"
SKIPPED = "not_checked"  # its inputs were not available (e.g. no receipt), so it has no effect
ABSENT = "missing"  # its inputs were available but nobody answered it

_HANDOFF_DM_CODES = {"HIGH_VALUE", "SAFETY_OR_INJURY"}

_DETAILS = {
    ("safety_or_injury", "SAFETY_OR_INJURY"): "The message mentions an injury or a safety risk.",
    ("human_requested_or_complaint", "CUSTOMER_REQUEST"): "The customer asked for a person or raised a complaint.",
    ("claim_type", "OUT_OF_MANDATE"): "Claim type '{label}' is outside this desk's mandate (sudden accidental damage only).",
    ("claim_type", "LOW_CONFIDENCE"): "The claim type could not be classified with confidence.",
    ("photo_quality", "UNREADABLE_PHOTO"): "The photo is not clear enough to evaluate the item.",
    ("receipt_readable", "UNREADABLE_RECEIPT"): "The receipt's item, date or total cannot be read.",
    ("visible_damage", "SOURCE_CONFLICT"): "The photo does not show damage on the claimed item.",
    ("item_matches_receipt", "SOURCE_CONFLICT"): "The item in the photo does not match the item on the receipt ({receipt_item}).",
    ("item_matches_description", "SOURCE_CONFLICT"): "The photo does not match the customer's description.",
    ("onset", "EXCLUSION_QUESTION"): "{onset_text}",
}

_ONSET_TEXT = {
    "gradual_over_time": "The account describes damage that built up over time; HHC-01 excludes gradual wear and pre-existing damage.",
    "unclear": "The timing of the damage is unclear, so pre-existing damage cannot be ruled out.",
}

_CUSTOMER_ASKS = {
    "MISSING_INCIDENT_DETAILS": "a short description of what happened and when",
    "MISSING_PHOTO": "a photo that shows the damaged item",
    "UNREADABLE_PHOTO": "a clearer photo of the damaged item",
    "MISSING_RECEIPT": "the purchase receipt for the item (photo or PDF)",
    "UNREADABLE_RECEIPT": "a clearer copy of the receipt showing the item, date and total",
}


class ClaimError(ValueError):
    """The claim facts are malformed: unknown evidence state, bad probability, unknown choice..."""


# --------------------------------------------------------------------------- loading


def _load_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_config(path: Path | None = None) -> dict:
    return _load_json(path or paths.CONFIG)


def load_checks(files: Iterable[Path] | None = None) -> dict[str, dict]:
    """All System One checks in evaluation order: stop checks first, then evidence checks."""
    checks: dict[str, dict] = {}
    for file in files or paths.CHECK_FILES:
        for spec in _load_json(file)["checks"]:
            if spec["id"] in checks:
                raise ValueError(f"duplicate check id {spec['id']!r}")
            checks[spec["id"]] = spec
    return checks


# --------------------------------------------------------------------------- System One answers


def _probability(obs: Mapping, key: str, check_id: str, default: float | None = None) -> float:
    value = obs.get(key, default)
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0.0 <= value <= 1.0:
        raise ClaimError(f"{check_id}: '{key}' must be a probability between 0 and 1, got {value!r}")
    return float(value)


def interpret(spec: Mapping, obs: Mapping) -> str:
    """Apply a check's criteria to one typed answer and return its label."""
    kind, criteria, check_id = spec["type"], spec["criteria"], spec["id"]
    if not isinstance(obs, Mapping):
        raise ClaimError(f"{check_id}: answer must be an object, got {obs!r}")
    if kind == "Noul":
        p = _probability(obs, "p_yes", check_id)
        if p >= criteria["yes_at_or_above"]:
            return YES
        if p <= criteria["no_at_or_below"]:
            return NO
        return UNSURE
    if kind == "Choice":
        choice = obs.get("choice")
        if choice not in spec["choices"]:
            raise ClaimError(f"{check_id}: {choice!r} is not one of {spec['choices']}")
        return choice if _probability(obs, "p", check_id, 1.0) >= criteria["min_confidence"] else UNSURE
    if kind == "Score":
        low, high = spec["scale"]
        score = obs.get("score")
        if not isinstance(score, int) or isinstance(score, bool) or not low <= score <= high:
            raise ClaimError(f"{check_id}: score must be an integer from {low} to {high}, got {score!r}")
        if _probability(obs, "p", check_id, 1.0) < criteria["min_confidence"]:
            return UNSURE
        return YES if score >= criteria["usable_at_or_above"] else NO
    raise ValueError(f"{check_id}: unknown check type {kind!r}")


def _effect(spec: Mapping, label: str) -> str | None:
    if label == UNSURE:
        return spec.get("on_unsure")
    if spec["type"] == "Choice":
        return spec.get("on_choice", {}).get(label)
    return spec.get(f"on_{label}")


def _availability(claim: Mapping, labels: Mapping[str, str]) -> dict[str, bool]:
    evidence = claim["evidence"]
    photo_file = evidence["photo"] == PRESENT and claim.get("visual_check_performed", True) is not False
    receipt_file = evidence["receipt"] == PRESENT
    return {
        "description": evidence["description"] == PRESENT,
        "photo_file": photo_file,
        "photo_usable": photo_file and labels.get("photo_quality") == YES,
        "receipt_file": receipt_file,
        "receipt_readable": receipt_file and labels.get("receipt_readable") == YES,
    }


def label_checks(claim: Mapping, checks: Mapping[str, Mapping] | None = None) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """Label every check and collect its effects as (route, reason_code, check_id)."""
    checks = checks or load_checks()
    observations = claim.get("observations") or {}
    unknown = set(observations) - set(checks)
    if unknown:
        raise ClaimError(f"unknown checks in observations: {sorted(unknown)}")
    labels: dict[str, str] = {}
    effects: list[tuple[str, str, str]] = []
    for check_id, spec in checks.items():
        available = _availability(claim, labels)
        if not all(available[need] for need in spec["requires"]):
            labels[check_id] = SKIPPED
            continue
        if check_id not in observations:
            labels[check_id] = ABSENT
            effects.append(("ADJUSTER_REVIEW", "CHECKS_INCOMPLETE", check_id))
            continue
        label = interpret(spec, observations[check_id])
        effect = _effect(spec, label)
        if effect and effect.startswith("TREAT_AS:"):
            label = effect.split(":", 1)[1]
            effect = spec.get("on_choice", {}).get(label)
        labels[check_id] = label
        if effect:
            route, code = effect.split(":", 1)
            effects.append((route, code, check_id))
    return labels, effects


# --------------------------------------------------------------------------- money


def claimed_value(claim: Mapping) -> float | None:
    """The higher of the customer's stated amount and the receipt total (when a receipt is present)."""
    values = []
    if claim.get("stated_amount_eur") is not None:
        values.append(float(claim["stated_amount_eur"]))
    receipt = claim.get("receipt") or {}
    if claim["evidence"]["receipt"] == PRESENT and receipt.get("total_eur") is not None:
        values.append(float(receipt["total_eur"]))
    return max(values) if values else None


def payout_for(receipt_total: float, cfg: Mapping) -> float:
    policy = cfg["policy"]
    return round(max(0.0, min(float(receipt_total), policy["per_claim_limit_eur"]) - policy["deductible_eur"]), 2)


def eur(amount: float) -> str:
    return f"€{amount:,.2f}"


# --------------------------------------------------------------------------- routing


def _validate(claim: Mapping) -> None:
    if not isinstance(claim, Mapping):
        raise ClaimError("claim must be an object")
    for key in ("claim_id", "evidence"):
        if key not in claim:
            raise ClaimError(f"claim is missing '{key}'")
    for slot in EVIDENCE_SLOTS:
        if claim["evidence"].get(slot) not in EVIDENCE_STATES:
            raise ClaimError(f"evidence.{slot} must be one of {EVIDENCE_STATES}")


def _detail(check_id: str, code: str, label: str, claim: Mapping) -> str:
    template = _DETAILS.get((check_id, code))
    if template is None:
        if code == "LOW_CONFIDENCE":
            return f"The '{check_id}' check was unsure (below its criteria)."
        if code == "CHECKS_INCOMPLETE":
            return f"The '{check_id}' check was not run although its inputs were available."
        return f"{code} from the '{check_id}' check."
    receipt = claim.get("receipt") or {}
    return template.format(
        label=label,
        receipt_item=receipt.get("item", "receipt item"),
        onset_text=_ONSET_TEXT.get(label, "The timing of the damage raises an exclusion question."),
    )


def _ordered(codes: list[tuple[str, str]], order: list[str]) -> tuple[list[str], list[str]]:
    """Deduplicate (code, detail) pairs and sort them by the order configured in config.json."""
    def rank(code: str) -> int:
        return order.index("LESSON:<lesson_id>" if code.startswith("LESSON:") else code)

    seen: dict[str, list[str]] = {}
    for code, detail in codes:
        seen.setdefault(code, [])
        if detail and detail not in seen[code]:
            seen[code].append(detail)
    ordered = sorted(seen, key=lambda code: (rank(code), code))
    return ordered, [detail for code in ordered for detail in seen[code]]


def _parse_date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise ClaimError(f"bad ISO date {value!r}") from exc


def evaluate(
    claim: Mapping,
    active_lessons: Iterable[str] = (),
    cfg: Mapping | None = None,
    checks: Mapping[str, Mapping] | None = None,
) -> dict:
    """Route one claim. Returns a JSON-ready decision."""
    cfg = cfg or load_config()
    checks = checks or load_checks()
    _validate(claim)
    active = sorted(set(active_lessons))
    for lesson in active:
        if lesson not in LESSON_TRIGGERS:
            raise ClaimError(f"active lesson {lesson!r} has no compiled trigger in engine/lessons.py")

    labels, effects = label_checks(claim, checks)
    evidence = claim["evidence"]
    receipt = claim.get("receipt") or {}
    authority, people, codes = cfg["authority"], cfg["people"], cfg["routes"]["reason_codes"]
    value = claimed_value(claim)

    decision: dict[str, Any] = {
        "claim_id": claim["claim_id"],
        "policy_version": claim.get("policy_version"),
        "route": None,
        "reasons": [],
        "basis": [],
        "also_missing": [],
        "payout_eur": None,
        "approval": None,
        "lessons_applied": [],
        "claimed_value_eur": value,
        "stopped_at": None,
        "handoff": None,
        "evidence": dict(evidence),
        "check_labels": labels,
        "customer_message": None,
        "next_step": None,
    }

    # 1. Stop rules: contact a person, do not solve.
    stops: list[tuple[str, str]] = []
    stopped_early = False
    limit = authority["high_value_stop_above_eur"]
    if value is not None and value > limit:
        stops.append(("HIGH_VALUE", f"Claimed value {eur(value)} is above the {eur(limit)} limit for automated handling."))
        stated = claim.get("stated_amount_eur")
        stopped_early = stated is not None and float(stated) > limit
    for route, code, check_id in effects:
        if route == "HUMAN_HANDOFF":
            stops.append((code, _detail(check_id, code, labels[check_id], claim)))
            stopped_early = stopped_early or checks[check_id]["requires"] == ["description"]
    if stops:
        reasons, basis = _ordered(stops, codes["HUMAN_HANDOFF"])
        cid = claim["claim_id"]
        notice = f"Thanks, we have received claim {cid}. A claims specialist will contact you directly."
        if "SAFETY_OR_INJURY" in reasons:
            notice += " If anyone is hurt or in danger, call your local emergency number (112 in the EU) first."
        decision.update(
            route="HUMAN_HANDOFF",
            reasons=reasons,
            basis=basis,
            stopped_at="G1_after_intake" if stopped_early else "G2_after_inspection",
            handoff={
                "notify": people["oncall"],
                "private_message": bool(_HANDOFF_DM_CODES & set(reasons)),
                "backup": people["ops_lead"],
                "ack_sla_hours": authority["handoff_ack_sla_hours"],
                "not_done": ["coverage assessment", "payout calculation", "outcome message to the customer"],
            },
            customer_message=notice,
            next_step=(
                f"{people['oncall']}: reply TAKEOVER {cid} to own this claim, or RETURN_TO_AGENT {cid} <note> "
                f"if the stop was a mistake. Backup after {authority['handoff_ack_sla_hours']} h: {people['ops_lead']}."
            ),
        )
        return decision

    # 2. Reasons for an adjuster to look.
    review: list[tuple[str, str]] = []
    policy_version = claim.get("policy_version")
    if policy_version not in cfg["policy"]["supported_versions"]:
        review.append((
            "POLICY_NOT_SUPPORTED",
            f"Policy '{policy_version or 'not stated'}' is not supported; this desk applies {', '.join(cfg['policy']['supported_versions'])} only.",
        ))
    if evidence["photo"] == PRESENT and claim.get("visual_check_performed", True) is False:
        review.append(("VISUAL_CHECK_NOT_PERFORMED", "A photo was supplied but could not be opened or inspected."))
    if NOT_CHECKED in evidence.values():
        missing_slots = [slot for slot in EVIDENCE_SLOTS if evidence[slot] == NOT_CHECKED]
        review.append(("CHECKS_INCOMPLETE", f"Evidence not yet evaluated: {', '.join(missing_slots)}."))
    history = claim.get("history") or {}
    seen_in = [other for other in history.get("receipt_id_seen_in", []) if other != claim["claim_id"]]
    if seen_in:
        review.append((
            "POSSIBLE_DUPLICATE",
            f"Receipt {receipt.get('receipt_id', '(no id)')} is also attached to {', '.join(seen_in)}. "
            "This may have an innocent explanation; an adjuster should compare the claims.",
        ))
    prior = int(history.get("prior_claims_12m", 0))
    if prior >= authority["claimant_review_at_prior_claims_12m"]:
        review.append(("CLAIM_FREQUENCY", f"This claimant has {prior} earlier claims in the last 12 months; an adjuster reviews repeat claims."))
    incident_date = _parse_date((claim.get("incident") or {}).get("date"))
    purchase_date = _parse_date(receipt.get("purchase_date")) if evidence["receipt"] == PRESENT else None
    if incident_date and purchase_date and purchase_date > incident_date:
        review.append(("SOURCE_CONFLICT", f"The receipt is dated {purchase_date}, after the reported incident on {incident_date}."))
    for route, code, check_id in effects:
        if route == "ADJUSTER_REVIEW":
            review.append((code, _detail(check_id, code, labels[check_id], claim)))
    for lesson in active:
        if LESSON_TRIGGERS[lesson](labels, claim):
            review.append((f"LESSON:{lesson}", LESSON_EXPLANATIONS[lesson]))
            decision["lessons_applied"].append(lesson)

    # 3. Evidence the customer still has to send.
    request: list[tuple[str, str]] = []
    incident = claim.get("incident") or {}
    if evidence["description"] != PRESENT or not incident.get("what") or not incident.get("when"):
        request.append(("MISSING_INCIDENT_DETAILS", "The description must say what happened and when."))
    if evidence["photo"] == MISSING:
        request.append(("MISSING_PHOTO", "No damage photo was supplied."))
    if evidence["photo"] == UNREADABLE:
        request.append(("UNREADABLE_PHOTO", "The photo could not be used."))
    if evidence["receipt"] == MISSING:
        note = " The customer's own statement of the price is not a receipt." if claim.get("stated_amount_eur") is not None else ""
        request.append(("MISSING_RECEIPT", "No purchase receipt was supplied." + note))
    if evidence["receipt"] == UNREADABLE:
        request.append(("UNREADABLE_RECEIPT", "The receipt could not be used."))
    if labels.get("receipt_readable") == YES and receipt.get("total_eur") is None:
        request.append(("UNREADABLE_RECEIPT", "No total could be read on the receipt."))
    for route, code, check_id in effects:
        if route == "REQUEST_EVIDENCE":
            request.append((code, _detail(check_id, code, labels[check_id], claim)))

    request_codes, request_basis = _ordered(request, codes["REQUEST_EVIDENCE"])
    cid = claim["claim_id"]

    if review:
        reasons, basis = _ordered(review, codes["ADJUSTER_REVIEW"])
        decision.update(
            route="ADJUSTER_REVIEW",
            reasons=reasons,
            basis=basis,
            also_missing=request_codes,
            customer_message=f"Thanks, we have received claim {cid}. A claims adjuster is reviewing it and will get back to you.",
            next_step=f"{people['adjusters']}: review the evidence and reply with your decision, or CORRECTION {cid} <route> <reason>.",
        )
        return decision

    if request_codes:
        asks = "; ".join(_CUSTOMER_ASKS[code] for code in request_codes)
        decision.update(
            route="REQUEST_EVIDENCE",
            reasons=request_codes,
            basis=request_basis,
            customer_message=f"Thanks, we have received claim {cid}. To continue we need: {asks}.",
            next_step="No adjuster action yet: ClaimShift has asked the customer for the missing items and re-runs the claim when they reply.",
        )
        return decision

    # 4. Everything checks out: calculate the simulated payout.
    total = float(receipt["total_eur"])
    payout = payout_for(total, cfg)
    policy = cfg["policy"]
    formula = f"max(0, min({eur(total)}, {eur(policy['per_claim_limit_eur'])}) − {eur(policy['deductible_eur'])})"
    if payout <= 0:
        decision.update(
            route="ADJUSTER_REVIEW",
            reasons=["ZERO_PAYOUT"],
            basis=[
                f"The receipt total {eur(total)} is at or below the {eur(policy['deductible_eur'])} deductible, so {formula} = {eur(0)}. "
                "A no-payment outcome is a decision for an adjuster to make and explain."
            ],
            customer_message=f"Thanks, we have received claim {cid}. A claims adjuster is reviewing it and will get back to you.",
            next_step=f"{people['adjusters']}: decide and explain the outcome to the customer (the formula gives {eur(0)}).",
        )
        return decision

    senior = payout > authority["senior_approval_above_payout_eur"]
    basis = [
        f"{policy['id']} {policy['version']} covers sudden accidental damage. The photo shows damage that matches the receipt "
        "and the description, and nothing in the evidence raises an exclusion question.",
        f"Simulated payout {eur(payout)} = {formula}.",
    ]
    if senior:
        basis.append(
            f"The payout is above {eur(authority['senior_approval_above_payout_eur'])}, so a senior adjuster must approve it."
        )
    approver = people["senior_adjuster"] if senior else people["adjusters"]
    decision.update(
        route="PROPOSE_PAYMENT",
        reasons=["SENIOR_APPROVAL_REQUIRED"] if senior else [],
        basis=basis,
        payout_eur=payout,
        approval="SENIOR_ADJUSTER" if senior else "ADJUSTER",
        customer_message=None,
        next_step=(
            f"{approver}: approve the simulated {eur(payout)} (Approve on claim_record_finalize, or reply APPROVE_PAYMENT {cid}), "
            f"or reply CORRECTION {cid} <route> <reason>. No customer message until a person approves."
        ),
    )
    return decision
