"""ClaimShift desk logic.

This module holds everything the MCP tools do, as plain Python with no MCP
dependency, so it can be tested directly:

- the shared claim record (system of record for agents and humans),
- the simulated System One model (typed yes/no, choice and box answers),
- deterministic routing and payout calculation (code applies the policy),
- corrections, lessons, backtests and approvals (the learning loop),
- desk metrics (the outcome signals).
"""

from __future__ import annotations

import copy
import json
import os
import re
import statistics
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

SEED_DIR = Path(__file__).parent / "seed"

OUTCOMES = ("REQUEST_EVIDENCE", "PROPOSE_PAYMENT", "ADJUSTER_REVIEW")
HUMAN_DECISIONS = ("APPROVE_PAYMENT", "REQUEST_EVIDENCE", "DECLINE", "ADJUSTER_REVIEW")
AGENT_ROLES = ("Intake", "Evidence", "Policy", "Checker", "Curator")
EVIDENCE_KINDS = ("description", "damage_photo", "receipt", "source_photo", "other")
OPEN_STATUSES = ("OPEN", "AWAITING_CUSTOMER", "AWAITING_ADJUSTER")
CLOSED_STATUSES = ("SETTLED", "SETTLED_AUTO", "DECLINED")
LESSON_CONDITION_KEYS = ("answers_all", "damage_type_in", "uncertain_checks_any", "evidence_missing_all")

# What the desk should have done, given the human's first action on a claim.
# The desk can never decline, so a human DECLINE means "should have gone to an adjuster".
# A human ADJUSTER_REVIEW means "I take this claim for manual review".
HUMAN_ACTION_TO_DESK_OUTCOME = {
    "APPROVE_PAYMENT": "PROPOSE_PAYMENT",
    "REQUEST_EVIDENCE": "REQUEST_EVIDENCE",
    "DECLINE": "ADJUSTER_REVIEW",
    "ADJUSTER_REVIEW": "ADJUSTER_REVIEW",
}


# --------------------------------------------------------------------------- time


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


_RELATIVE = re.compile(r"^@now-(\d+)([mhd])$")


def _resolve_relative(value: Any, now: datetime) -> Any:
    """Turn seed placeholders like '@now-40m' into timestamps and '@now-2d' into dates."""
    if isinstance(value, str):
        match = _RELATIVE.match(value)
        if not match:
            return value
        amount, unit = int(match.group(1)), match.group(2)
        if unit == "d":
            return (now - timedelta(days=amount)).date().isoformat()
        delta = timedelta(minutes=amount) if unit == "m" else timedelta(hours=amount)
        return iso(now - delta)
    if isinstance(value, list):
        return [_resolve_relative(v, now) for v in value]
    if isinstance(value, dict):
        return {k: _resolve_relative(v, now) for k, v in value.items()}
    return value


# -------------------------------------------------------------------------- errors


class DeskError(Exception):
    """A refusal the agent should read and act on (not a crash)."""

    def __init__(self, code: str, message: str, **extra: Any) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = extra

    def as_dict(self) -> dict[str, Any]:
        return {"ok": False, "error": self.code, "message": self.message, **self.extra}


# --------------------------------------------------------------------------- helpers


def _load_json(name: str) -> Any:
    with open(SEED_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def answer_probability(answer: dict[str, Any] | None) -> float | None:
    """Probability of the chosen answer, for yes/no and choice questions alike."""
    if not answer or answer.get("answer") is None:
        return None
    if "probability" in answer:
        return answer["probability"]
    return answer.get("probabilities", {}).get(answer["answer"])


def payout_for(price: float, valuation: dict[str, Any]) -> dict[str, Any]:
    limit = valuation["limit_eur"]
    deductible = valuation["deductible_eur"]
    capped = min(price, limit)
    amount = max(0.0, capped - deductible)
    amount = round(amount, 2)
    return {
        "receipt_price_eur": price,
        "limit_eur": limit,
        "deductible_eur": deductible,
        "steps": [
            f"Item value from receipt: EUR {price:g}",
            f"Apply the per-claim limit: min({price:g}, {limit:g}) = {capped:g}",
            f"Subtract the deductible: max(0, {capped:g} - {deductible:g}) = {amount:g}",
        ],
        "payout_eur": amount,
        "simulated": True,
    }


# ----------------------------------------------------------------------------- desk


class Desk:
    def __init__(self, state_path: Path | None = None, clock: Callable[[], datetime] = utcnow) -> None:
        self.clock = clock
        self.state_path = state_path
        self.lock = threading.RLock()
        self.policy: dict[str, Any] = _load_json("policy.json")
        self.questions: dict[str, dict[str, Any]] = {q["id"]: q for q in _load_json("questions.json")}
        answers = _load_json("model_answers.json")
        answers.pop("_note", None)
        self.model_answers: dict[str, list[dict[str, Any]]] = answers
        if state_path is not None and state_path.exists():
            with open(state_path, encoding="utf-8") as fh:
                self.state = json.load(fh)
        else:
            self.state = self._fresh_state()
            self._save()

    # ----------------------------------------------------------------- state

    def _fresh_state(self) -> dict[str, Any]:
        now = self.clock()
        seed = _resolve_relative(_load_json("claims.json"), now)
        claims: dict[str, dict[str, Any]] = {}
        correction_numbers = [0]
        for raw in seed["claims"]:
            claim = {
                "checks": {},
                "proposals": [],
                "decisions": [],
                "corrections": [],
                "payout_eur": None,
                "payment_ref": None,
                "first_pass": None,
                "evidence_requested": [],
                **raw,
            }
            if "timeline" not in raw:
                kinds = ", ".join(e["kind"] for e in claim["evidence"])
                claim["timeline"] = [
                    {
                        "at": claim["reported_at"],
                        "actor": "customer",
                        "event": "OPENED",
                        "details": f"Claim opened from Slack intake. Evidence: {kinds}.",
                    }
                ]
            for corr in claim["corrections"]:
                correction_numbers.append(int(corr["correction_id"].split("-")[1]))
            claims[claim["claim_id"]] = claim
        demo_numbers = [int(cid.split("-")[1]) for cid in claims if int(cid.split("-")[1]) < 100]
        return {
            "seeded_at": iso(now),
            "claims": claims,
            "lessons": [],
            "counters": {
                "claim": max(demo_numbers, default=0),
                "correction": max(correction_numbers),
                "lesson": 0,
                "payment": 0,
            },
        }

    def _save(self) -> None:
        if self.state_path is None:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.state_path.parent, prefix=".desk-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(self.state, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, self.state_path)

    def reset(self) -> dict[str, Any]:
        with self.lock:
            self.state = self._fresh_state()
            self._save()
            return {
                "ok": True,
                "message": "Desk reset to the seed data. Demo claims CLM-001 to CLM-004 are open again and all lessons are removed.",
                "seeded_at": self.state["seeded_at"],
            }

    def _next(self, counter: str) -> int:
        self.state["counters"][counter] += 1
        return self.state["counters"][counter]

    def _now(self) -> str:
        return iso(self.clock())

    # ---------------------------------------------------------------- lookups

    def _claim(self, claim_id: str) -> dict[str, Any]:
        claim = self.state["claims"].get(claim_id.strip().upper())
        if claim is None:
            raise DeskError("UNKNOWN_CLAIM", f"No claim with id {claim_id}.", known=sorted(self.state["claims"]))
        return claim

    def _open_claim_or_fail(self, claim: dict[str, Any]) -> None:
        if claim["status"] in CLOSED_STATUSES:
            raise DeskError(
                "CLAIM_CLOSED",
                f"{claim['claim_id']} is closed with status {claim['status']}. Closed claims cannot change.",
            )

    def _human(self, name: str) -> dict[str, Any]:
        for person in self.policy["humans"]:
            if person["name"].lower() == name.strip().lower():
                return person
        raise DeskError(
            "UNKNOWN_HUMAN",
            f"{name} is not a known adjuster or claims lead. Only a named human can make this decision.",
            known=[p["name"] for p in self.policy["humans"]],
        )

    def _event(self, claim: dict[str, Any], actor: str, event: str, details: str, role: str | None = None) -> None:
        entry = {"at": self._now(), "actor": actor, "event": event, "details": details}
        if role:
            entry["role"] = role
        claim["timeline"].append(entry)

    @staticmethod
    def evidence_kinds(claim: dict[str, Any]) -> set[str]:
        return {e["kind"] for e in claim["evidence"]}

    @staticmethod
    def receipt_price(claim: dict[str, Any], kinds: set[str] | None = None) -> float | None:
        if kinds is not None and "receipt" not in kinds:
            return None
        receipts = [e for e in claim["evidence"] if e["kind"] == "receipt"]
        if not receipts:
            return None
        return receipts[-1].get("receipt", {}).get("price_eur")

    def mandatory_state(self, question_id: str) -> list[str]:
        """Evidence a question cannot be asked without (optional evidence is used when present)."""
        required = self.policy["required_evidence"]
        return [k for k in self.questions[question_id]["state"] if k in required]

    def band(self, probability: float | None) -> str:
        bands = self.policy["desk_rules"]["bands"]
        if probability is None:
            return "human"
        if probability >= bands["act_min_probability"]:
            return "act"
        if probability >= bands["review_min_probability"]:
            return "review"
        return "human"

    # ------------------------------------------------------------- System One

    def _simulated_d1(
        self, claim: dict[str, Any], question_id: str, kinds: set[str] | None = None
    ) -> dict[str, Any] | None:
        """Stand-in for a typed decision model such as Liquid AI d1.

        Answers come from seed/model_answers.json. Replace this method to call a
        real model: it receives the claim (state) and the question (type,
        instructions, criteria) and must return the same answer shape.
        `kinds` limits the evidence to what the desk had at an earlier moment (backtests).
        """
        layers = self.model_answers.get(claim["claim_id"])
        if not layers:
            return None
        present = self.evidence_kinds(claim) if kinds is None else kinds
        result = None
        for layer in layers:
            if set(layer["requires"]) <= present and question_id in layer["answers"]:
                result = layer["answers"][question_id]
        return copy.deepcopy(result)

    def ask_system_one(self, claim_id: str, questions: list[str] | None = None) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            self._open_claim_or_fail(claim)
            present = self.evidence_kinds(claim)
            typed = [q for q, spec in self.questions.items() if spec["type"] != "box"]
            if not questions:
                questions = [
                    q
                    for q in self.checks_needed(self._active_lessons())
                    if q not in claim["checks"] and set(self.mandatory_state(q)) <= present
                ]
                if not questions:
                    return {
                        "ok": True,
                        "claim_id": claim["claim_id"],
                        "checks": [],
                        "message": "Every check that the current evidence allows has already been answered.",
                    }
            results, skipped = [], []
            for qid in questions:
                if qid not in typed:
                    raise DeskError(
                        "UNKNOWN_QUESTION",
                        f"{qid} is not a yes/no or choice question. Use locate_damage for boxes.",
                        questions=typed,
                    )
                missing = [k for k in self.mandatory_state(qid) if k not in present]
                if missing:
                    skipped.append({"question": qid, "reason": f"Needs evidence not on the claim: {', '.join(missing)}"})
                    continue
                spec = self.questions[qid]
                raw = self._simulated_d1(claim, qid)
                if raw is None:
                    check = {
                        "question": qid,
                        "type": spec["type"],
                        "answer": None,
                        "probability": None,
                        "band": "human",
                        "source": "NO_MODEL_OUTPUT",
                        "note": "The simulated model has no answer for this claim. A human must judge it.",
                    }
                else:
                    probability = answer_probability(raw)
                    check = {
                        "question": qid,
                        "type": spec["type"],
                        "answer": raw["answer"],
                        "probability": probability,
                        "band": self.band(probability),
                        "source": "d1 (simulated)",
                    }
                    if "probabilities" in raw:
                        check["probabilities"] = raw["probabilities"]
                check["asked_at"] = self._now()
                check["evidence_kinds"] = sorted(present)
                claim["checks"][qid] = check
                results.append(check)
                shown = "no model output" if check["answer"] is None else f"{check['answer']} ({check['probability']})"
                self._event(claim, "System One", "MODEL_CHECK", f"{qid}: {shown}, band {check['band']}")
            self._save()
            return {
                "ok": True,
                "claim_id": claim["claim_id"],
                "checks": results,
                "skipped": skipped,
                "bands": self.policy["desk_rules"]["bands"]["meaning"],
            }

    def locate_damage(self, claim_id: str) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            if "damage_photo" not in self.evidence_kinds(claim):
                raise DeskError("STATE_MISSING", "There is no damage photo on this claim to locate damage in.")
            raw = self._simulated_d1(claim, "damage_region")
            if raw is None:
                return {
                    "ok": True,
                    "claim_id": claim["claim_id"],
                    "boxes": [],
                    "source": "NO_MODEL_OUTPUT",
                    "note": "The simulated model has no boxes for this claim.",
                }
            check = {
                "question": "damage_region",
                "type": "box",
                "boxes": raw["boxes"],
                "source": "d1 (simulated)",
                "asked_at": self._now(),
                "coordinates": "x, y, w, h as fractions of image width and height, origin top-left",
            }
            claim["checks"]["damage_region"] = check
            self._event(claim, "System One", "MODEL_CHECK", f"damage_region: {len(raw['boxes'])} box(es)")
            self._save()
            return {"ok": True, "claim_id": claim["claim_id"], **check}

    # ---------------------------------------------------------------- routing

    def route(
        self,
        kinds: set[str],
        answers: dict[str, dict[str, Any]],
        receipt_price: float | None,
        lessons: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Apply the policy and desk rules. Pure function: used live and by backtests."""
        rules = self.policy["desk_rules"]
        required_checks = self.checks_needed(lessons)
        askable = [q for q in required_checks if set(self.mandatory_state(q)) <= kinds]
        pending = [q for q in askable if q not in answers]
        if pending:
            return {
                "outcome": None,
                "status": "CHECKS_PENDING",
                "pending_checks": pending,
                "reasons": ["Ask System One these questions before routing: " + ", ".join(pending)],
            }

        bands = {q: self.band(answer_probability(answers[q])) for q in askable}
        values = {q: answers[q].get("answer") for q in askable}

        def confident(q: str, value: str) -> bool:
            return bands.get(q) == "act" and values.get(q) == value

        result: dict[str, Any] = {"bands": bands, "lesson_applied": None, "evidence_requested": [], "payout": None}

        conflicts = []
        if confident("visible_damage", "no"):
            conflicts.append("The photo does not show the damage the customer describes (visible_damage = no).")
        if confident("item_matches_receipt", "no"):
            conflicts.append("The pictured item does not match the receipt (item_matches_receipt = no).")
        if confident("pre_existing_signs", "yes"):
            conflicts.append("Signs that the damage is older than the incident: possible pre-existing damage exclusion.")
        if confident("damage_type", "gradual_wear"):
            conflicts.append("The damage looks like gradual wear: possible exclusion.")
        if confident("damage_type", "unclear"):
            conflicts.append("System One cannot tell how the damage happened.")
        if conflicts:
            return {**result, "outcome": "ADJUSTER_REVIEW", "approval": "ADJUSTER", "reasons": conflicts}

        requests = []
        if confident("photo_usable", "no"):
            requests.append("damage_photo: a new, sharp photo that shows the whole damaged item")
        required_evidence = self.policy["required_evidence"]
        for kind, meaning in required_evidence.items():
            if kind not in kinds:
                requests.append(f"{kind}: {meaning}")
        if requests:
            return {
                **result,
                "outcome": "REQUEST_EVIDENCE",
                "approval": None,
                "evidence_requested": requests,
                "reasons": ["Required evidence is missing or unusable. No conflict found in the evidence available."],
            }

        for lesson in lessons:
            if self._lesson_matches(lesson["when"], kinds, values, bands):
                then = lesson["then"]
                reasons = [f"Lesson {lesson['lesson_id']} ({lesson['status'].lower()}): {lesson['title']}"]
                sources = ", ".join(lesson.get("source_claims", []))
                if sources:
                    reasons.append(f"Learned from {sources}.")
                if then["route"] == "ADJUSTER_REVIEW" and then.get("instruction"):
                    reasons.append(then["instruction"])
                return {
                    **result,
                    "outcome": then["route"],
                    "approval": "ADJUSTER" if then["route"] == "ADJUSTER_REVIEW" else None,
                    "lesson_applied": lesson["lesson_id"],
                    "evidence_requested": [then["instruction"]] if then["route"] == "REQUEST_EVIDENCE" else [],
                    "reasons": reasons,
                }

        uncertain = [q for q in required_checks if bands.get(q) == "human"]
        if uncertain:
            details = ", ".join(f"{q} = {values[q]} ({answer_probability(answers[q])})" for q in uncertain)
            return {
                **result,
                "outcome": "ADJUSTER_REVIEW",
                "approval": "ADJUSTER",
                "reasons": [f"Too uncertain for the desk to decide alone: {details}."],
            }

        if receipt_price is None:
            return {
                **result,
                "outcome": "ADJUSTER_REVIEW",
                "approval": "ADJUSTER",
                "reasons": ["The receipt has no readable price, so the payout cannot be calculated."],
            }

        payout = payout_for(receipt_price, self.policy["valuation"])
        auto = rules["auto_settle"]
        review = [q for q in required_checks if bands.get(q) == "review"]
        reasons = ["All required evidence present, no conflict, every check answered with enough confidence."]
        if review:
            reasons.append("System Two must look at the evidence for: " + ", ".join(review) + " (review band).")
        if payout["payout_eur"] > auto["max_payout_eur"]:
            reasons.append(
                f"Payout EUR {payout['payout_eur']:g} is above the EUR {auto['max_payout_eur']:g} auto-settle limit."
            )
        approval = (
            "AUTO"
            if auto["enabled"] and not review and payout["payout_eur"] <= auto["max_payout_eur"]
            else "ADJUSTER"
        )
        return {**result, "outcome": "PROPOSE_PAYMENT", "approval": approval, "payout": payout, "reasons": reasons}

    def checks_needed(self, lessons: list[dict[str, Any]]) -> list[str]:
        """Required checks, plus any question an active lesson depends on.

        This is how a lesson can teach the desk to ask a new question.
        """
        needed = list(self.policy["desk_rules"]["required_checks"])
        for lesson in lessons:
            when = lesson["when"]
            for q in list(when.get("answers_all", {})) + list(when.get("uncertain_checks_any", [])):
                if q not in needed:
                    needed.append(q)
        return needed

    @staticmethod
    def _lesson_matches(when: dict[str, Any], kinds: set[str], values: dict[str, Any], bands: dict[str, str]) -> bool:
        for question, expected in when.get("answers_all", {}).items():
            if values.get(question) != expected:
                return False
        if "damage_type_in" in when and values.get("damage_type") not in when["damage_type_in"]:
            return False
        if "uncertain_checks_any" in when and not any(bands.get(q) != "act" for q in when["uncertain_checks_any"]):
            return False
        if "evidence_missing_all" in when and any(k in kinds for k in when["evidence_missing_all"]):
            return False
        return True

    def _active_lessons(self, exclude: str | None = None) -> list[dict[str, Any]]:
        return [l for l in self.state["lessons"] if l["status"] == "ACTIVE" and l["lesson_id"] != exclude]

    def _live_route(self, claim: dict[str, Any]) -> dict[str, Any]:
        answers = {q: c for q, c in claim["checks"].items() if c.get("type") != "box"}
        return self.route(self.evidence_kinds(claim), answers, self.receipt_price(claim), self._active_lessons())

    def route_claim(self, claim_id: str) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            routed = self._live_route(claim)
            return {"ok": True, "claim_id": claim["claim_id"], "status": claim["status"], **routed}

    def compute_payout(self, claim_id: str) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            if "receipt" not in self.evidence_kinds(claim):
                raise DeskError("RECEIPT_MISSING", "No receipt on this claim. The payout is based on the receipt price.")
            price = self.receipt_price(claim)
            if price is None:
                raise DeskError("RECEIPT_PRICE_UNKNOWN", "The receipt on this claim has no price recorded.")
            return {"ok": True, "claim_id": claim["claim_id"], **payout_for(price, self.policy["valuation"])}

    # -------------------------------------------------------------- decisions

    def record_agent_decision(
        self,
        claim_id: str,
        outcome: str,
        role: str,
        summary: str,
    ) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            self._open_claim_or_fail(claim)
            if outcome not in OUTCOMES:
                raise DeskError("BAD_OUTCOME", f"Outcome must be one of {', '.join(OUTCOMES)}.")
            if role not in AGENT_ROLES:
                raise DeskError("BAD_ROLE", f"Role must be one of {', '.join(AGENT_ROLES)}.")
            if claim["status"] == "AWAITING_ADJUSTER":
                raise DeskError(
                    "WAITING_FOR_ADJUSTER",
                    f"{claim['claim_id']} is waiting for an adjuster. Only a human decision can move it on now.",
                )
            routed = self._live_route(claim)
            if routed["outcome"] is None:
                raise DeskError("CHECKS_PENDING", routed["reasons"][0], pending_checks=routed["pending_checks"])
            escalated = False
            if outcome != routed["outcome"]:
                if outcome != "ADJUSTER_REVIEW":
                    raise DeskError(
                        "ROUTE_MISMATCH",
                        f"The policy routes this claim to {routed['outcome']}, not {outcome}. "
                        "The agent may always escalate to ADJUSTER_REVIEW, but cannot pick another outcome.",
                        expected=routed["outcome"],
                        reasons=routed["reasons"],
                    )
                escalated = True

            proposal = {
                "at": self._now(),
                "role": role,
                "outcome": outcome,
                "route_outcome": routed["outcome"],
                "escalated_by_agent": escalated,
                "approval": "ADJUSTER" if escalated else routed.get("approval"),
                "lesson_applied": routed.get("lesson_applied"),
                "reasons": routed["reasons"],
                "summary": summary,
                "payout_eur": routed["payout"]["payout_eur"] if routed.get("payout") and not escalated else None,
                "evidence_kinds": sorted(self.evidence_kinds(claim)),
            }
            claim["proposals"].append(proposal)
            if claim["first_pass"] is None:
                claim["first_pass"] = {
                    "evidence_kinds": proposal["evidence_kinds"],
                    "answers": {
                        q: {k: v for k, v in c.items() if k in ("answer", "probability", "probabilities")}
                        for q, c in claim["checks"].items()
                        if c.get("type") != "box"
                    },
                    "agent_outcome": outcome,
                    "human_first_action": None,
                }

            detail = f"{outcome}"
            if proposal["payout_eur"] is not None:
                detail += f", EUR {proposal['payout_eur']:g}"
            if proposal["lesson_applied"]:
                detail += f" (lesson {proposal['lesson_applied']})"
            if escalated:
                detail += f" (agent escalated; policy route was {routed['outcome']})"
            self._event(claim, "ClaimShift", "AGENT_DECISION", f"{detail}. {summary}", role=role)

            next_step: str
            if outcome == "REQUEST_EVIDENCE":
                claim["status"] = "AWAITING_CUSTOMER"
                claim["evidence_requested"] = routed["evidence_requested"]
                next_step = "Ask the customer for: " + "; ".join(routed["evidence_requested"])
            elif outcome == "PROPOSE_PAYMENT" and proposal["approval"] == "AUTO":
                ref = f"SIM-PAY-{self._next('payment'):04d}"
                claim.update(status="SETTLED_AUTO", payout_eur=proposal["payout_eur"], payment_ref=ref)
                self._event(claim, "ClaimShift", "SETTLED_AUTO", f"Simulated payment EUR {proposal['payout_eur']:g} ({ref}).")
                next_step = (
                    f"Settled automatically within the desk's limits. Tell the customer EUR {proposal['payout_eur']:g} "
                    f"is on its way (simulated, {ref}) and post a one-line note in #claims-desk."
                )
            else:
                claim["status"] = "AWAITING_ADJUSTER"
                adjusters = [p["name"] for p in self.policy["humans"]]
                next_step = (
                    f"Post the case in #claims-desk for an adjuster ({' or '.join(adjusters)}) with the evidence, "
                    "the System One answers and the reasons, and ask for one decision."
                )
            self._save()
            return {
                "ok": True,
                "claim_id": claim["claim_id"],
                "status": claim["status"],
                "proposal": proposal,
                "evidence_requested": claim["evidence_requested"] if outcome == "REQUEST_EVIDENCE" else [],
                "payment_ref": claim["payment_ref"],
                "next_step": next_step,
            }

    def record_adjuster_decision(
        self,
        claim_id: str,
        adjuster: str,
        decision: str,
        reason: str,
        lesson_hint: str | None = None,
        payout_eur: float | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            self._open_claim_or_fail(claim)
            person = self._human(adjuster)
            if decision not in HUMAN_DECISIONS:
                raise DeskError("BAD_DECISION", f"Decision must be one of {', '.join(HUMAN_DECISIONS)}.")
            if decision not in person["decides"]:
                raise DeskError("NOT_ALLOWED", f"{person['name']} cannot make the decision {decision}.")

            latest = claim["proposals"][-1] if claim["proposals"] else None
            agent_outcome = latest["outcome"] if latest else None

            amount = None
            if decision == "APPROVE_PAYMENT":
                if payout_eur is None:
                    amount = self.compute_payout(claim["claim_id"])["payout_eur"]
                else:
                    limit = self.policy["valuation"]["limit_eur"]
                    if payout_eur < 0 or payout_eur > limit:
                        raise DeskError("BAD_AMOUNT", f"An approved payout must be between EUR 0 and EUR {limit:g}.")
                    amount = round(float(payout_eur), 2)

            kind = None
            if agent_outcome == "ADJUSTER_REVIEW" and decision == "REQUEST_EVIDENCE":
                kind = "UNNEEDED_ESCALATION"
            elif agent_outcome == "PROPOSE_PAYMENT" and decision in ("DECLINE", "REQUEST_EVIDENCE"):
                kind = "PAYMENT_OVERRULED"
            elif agent_outcome == "PROPOSE_PAYMENT" and decision == "APPROVE_PAYMENT" and latest.get("payout_eur") != amount:
                kind = "AMOUNT_CHANGED"
            elif agent_outcome == "PROPOSE_PAYMENT" and decision == "ADJUSTER_REVIEW":
                kind = "PAYMENT_OVERRULED"
            elif agent_outcome == "REQUEST_EVIDENCE" and decision == "APPROVE_PAYMENT":
                kind = "UNNEEDED_REQUEST"
            elif agent_outcome == "REQUEST_EVIDENCE" and decision in ("DECLINE", "ADJUSTER_REVIEW"):
                kind = "MISSED_REVIEW"
            if lesson_hint and kind is None:
                kind = "ADJUSTER_NOTE"

            record = {
                "at": self._now(),
                "adjuster": person["name"],
                "role": person["role"],
                "decision": decision,
                "reason": reason,
                "payout_eur": amount,
                "agent_outcome": agent_outcome,
            }
            claim["decisions"].append(record)

            if claim["first_pass"] is None:
                claim["first_pass"] = {
                    "evidence_kinds": sorted(self.evidence_kinds(claim)),
                    "answers": {
                        q: {k: v for k, v in c.items() if k in ("answer", "probability", "probabilities")}
                        for q, c in claim["checks"].items()
                        if c.get("type") != "box"
                    },
                    "agent_outcome": None,
                    "human_first_action": decision,
                }
            elif claim["first_pass"]["human_first_action"] is None:
                claim["first_pass"]["human_first_action"] = decision

            detail = decision + (f" EUR {amount:g}" if amount is not None else "") + f": {reason}"
            self._event(claim, person["name"], "ADJUSTER_DECISION", detail, role=person["role"])

            correction = None
            if kind:
                correction = {
                    "correction_id": f"COR-{self._next('correction'):03d}",
                    "claim_id": claim["claim_id"],
                    "at": record["at"],
                    "kind": kind,
                    "agent_outcome": agent_outcome,
                    "adjuster_decision": decision,
                    "adjuster": person["name"],
                    "reason": reason,
                    "lesson_hint": lesson_hint,
                    "used_by_lessons": [],
                }
                claim["corrections"].append(correction)
                self._event(
                    claim, "ClaimShift", "CORRECTION", f"{correction['correction_id']} ({kind}) recorded as a candidate lesson."
                )

            if decision == "APPROVE_PAYMENT":
                ref = f"SIM-PAY-{self._next('payment'):04d}"
                claim.update(status="SETTLED", payout_eur=amount, payment_ref=ref)
                self._event(claim, "ClaimShift", "SETTLED", f"Simulated payment EUR {amount:g} ({ref}).")
                next_step = f"Tell the customer EUR {amount:g} is on its way (simulated, {ref})."
            elif decision == "REQUEST_EVIDENCE":
                claim["status"] = "AWAITING_CUSTOMER"
                claim["evidence_requested"] = [reason]
                next_step = f"Ask the customer for what {person['name']} requested: {reason}"
            elif decision == "ADJUSTER_REVIEW":
                claim["status"] = "AWAITING_ADJUSTER"
                claim["assigned_to"] = person["name"]
                next_step = (
                    f"{person['name']} is reviewing {claim['claim_id']} manually. Do not propose an outcome; "
                    "tell the customer the claim is with an adjuster."
                )
            else:
                claim.update(status="DECLINED", payout_eur=0)
                next_step = (
                    "Tell the customer the claim was reviewed by an adjuster and is not covered, "
                    "with the policy reason and how to appeal. Do not mention internal model scores."
                )
            self._save()
            return {
                "ok": True,
                "claim_id": claim["claim_id"],
                "status": claim["status"],
                "decision": record,
                "correction": correction,
                "next_step": next_step,
            }

    # --------------------------------------------------------------- intake

    def _evidence_entry(self, kind: str, reference: str, *, text: str | None = None,
                        receipt_item: str | None = None, receipt_price_eur: float | None = None,
                        receipt_date: str | None = None) -> dict[str, Any]:
        if kind not in EVIDENCE_KINDS:
            raise DeskError("BAD_EVIDENCE_KIND", f"Evidence kind must be one of {', '.join(EVIDENCE_KINDS)}.")
        entry: dict[str, Any] = {"kind": kind, "reference": reference, "added_at": self._now()}
        if text:
            entry["text"] = text
        if kind == "receipt":
            if receipt_price_eur is not None and receipt_price_eur < 0:
                raise DeskError("BAD_AMOUNT", "A receipt price cannot be negative.")
            entry["receipt"] = {"item": receipt_item, "purchase_date": receipt_date, "price_eur": receipt_price_eur}
        return entry

    def open_claim(
        self,
        claimant: str,
        item: str,
        incident_date: str,
        description: str,
        claimed_amount_eur: float | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            try:
                datetime.strptime(incident_date, "%Y-%m-%d")
            except ValueError as exc:
                raise DeskError("BAD_DATE", "incident_date must be YYYY-MM-DD.") from exc
            number = self._next("claim")
            claim_id = f"CLM-{number:03d}"
            while claim_id in self.state["claims"]:
                number = self._next("claim")
                claim_id = f"CLM-{number:03d}"
            evidence = [self._evidence_entry("description", "Slack intake message", text=description)]
            for att in attachments or []:
                evidence.append(
                    self._evidence_entry(
                        att.get("kind", ""),
                        att.get("reference", ""),
                        receipt_item=att.get("receipt_item"),
                        receipt_price_eur=att.get("receipt_price_eur"),
                        receipt_date=att.get("receipt_date"),
                    )
                )
            claim = {
                "claim_id": claim_id,
                "policy_id": self.policy["policy_id"],
                "policy_version": self.policy["version"],
                "claimant": claimant,
                "item": item,
                "incident_date": incident_date,
                "reported_at": self._now(),
                "claimed_amount_eur": claimed_amount_eur,
                "status": "OPEN",
                "evidence": evidence,
                "checks": {},
                "proposals": [],
                "decisions": [],
                "corrections": [],
                "payout_eur": None,
                "payment_ref": None,
                "first_pass": None,
                "evidence_requested": [],
                "timeline": [],
            }
            kinds = ", ".join(e["kind"] for e in evidence)
            self._event(claim, "customer", "OPENED", f"Claim opened from Slack intake. Evidence: {kinds}.")
            self.state["claims"][claim_id] = claim
            self._save()
            return {
                "ok": True,
                "claim_id": claim_id,
                "status": "OPEN",
                "evidence": [e["kind"] for e in evidence],
                "note": "New claims have no simulated System One answers, so model checks return NO_MODEL_OUTPUT "
                "and the claim will go to an adjuster.",
            }

    def add_evidence(
        self,
        claim_id: str,
        kind: str,
        reference: str,
        text: str | None = None,
        receipt_item: str | None = None,
        receipt_price_eur: float | None = None,
        receipt_date: str | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            claim = self._claim(claim_id)
            self._open_claim_or_fail(claim)
            entry = self._evidence_entry(
                kind, reference, text=text, receipt_item=receipt_item,
                receipt_price_eur=receipt_price_eur, receipt_date=receipt_date,
            )
            claim["evidence"].append(entry)
            cleared = sorted(claim["checks"])
            claim["checks"] = {}
            claim["status"] = "OPEN"
            claim["evidence_requested"] = []
            self._event(claim, "customer", "EVIDENCE_ADDED", f"{kind}: {reference}")
            self._save()
            return {
                "ok": True,
                "claim_id": claim["claim_id"],
                "status": "OPEN",
                "evidence": [e["kind"] for e in claim["evidence"]],
                "checks_cleared": cleared,
                "next_step": "New evidence makes earlier model answers stale. Ask System One again, then route the claim.",
            }

    # ---------------------------------------------------------------- reading

    def list_claims(self, status: str | None = None) -> dict[str, Any]:
        with self.lock:
            rows = []
            for claim in self.state["claims"].values():
                if status and claim["status"] != status:
                    continue
                last = claim["timeline"][-1] if claim["timeline"] else {}
                rows.append(
                    {
                        "claim_id": claim["claim_id"],
                        "claimant": claim["claimant"],
                        "item": claim["item"],
                        "status": claim["status"],
                        "reported_at": claim["reported_at"],
                        "payout_eur": claim.get("payout_eur"),
                        "last_event": f"{last.get('event', '')}: {last.get('details', '')}".strip(": "),
                    }
                )
            rows.sort(key=lambda r: r["claim_id"])
            return {"ok": True, "count": len(rows), "claims": rows}

    def get_claim(self, claim_id: str) -> dict[str, Any]:
        with self.lock:
            claim = copy.deepcopy(self._claim(claim_id))
            claim.pop("demo_case", None)
            return {"ok": True, "claim": claim}

    def get_policy(self) -> dict[str, Any]:
        return {"ok": True, "policy": self.policy, "questions": list(self.questions.values())}

    # ---------------------------------------------------------------- lessons

    def list_corrections(self, unused_only: bool = True) -> dict[str, Any]:
        with self.lock:
            rows = []
            for claim in self.state["claims"].values():
                for corr in claim["corrections"]:
                    if unused_only and corr["used_by_lessons"]:
                        continue
                    rows.append({**corr, "first_pass": claim.get("first_pass")})
            rows.sort(key=lambda r: r["at"])
            return {"ok": True, "count": len(rows), "corrections": rows}

    def _validate_lesson(self, when: dict[str, Any], route: str, instruction: str | None) -> dict[str, Any]:
        when = {k: v for k, v in (when or {}).items() if v}
        unknown = [k for k in when if k not in LESSON_CONDITION_KEYS]
        if unknown or not when:
            raise DeskError(
                "BAD_CONDITION",
                "A lesson needs at least one condition, using only: " + ", ".join(LESSON_CONDITION_KEYS),
            )
        for question, answer in when.get("answers_all", {}).items():
            spec = self.questions.get(question)
            if spec is None or spec["type"] == "box":
                raise DeskError("BAD_CONDITION", f"{question} is not a yes/no or choice question in the catalogue.")
            if answer not in spec["criteria"]:
                raise DeskError(
                    "BAD_CONDITION", f"{answer} is not a possible answer to {question}: {list(spec['criteria'])}."
                )
        options = list(self.questions["damage_type"]["criteria"])
        for value in when.get("damage_type_in", []):
            if value not in options:
                raise DeskError("BAD_CONDITION", f"damage_type_in values must be among {options}.")
        for value in when.get("uncertain_checks_any", []):
            if value not in self.questions or self.questions[value]["type"] == "box":
                raise DeskError("BAD_CONDITION", f"{value} is not a yes/no or choice question in the catalogue.")
        for value in when.get("evidence_missing_all", []):
            if value not in EVIDENCE_KINDS:
                raise DeskError("BAD_CONDITION", f"{value} is not an evidence kind.")
        allowed = self.policy["desk_rules"]["lesson_routes_allowed"]
        if route not in allowed:
            raise DeskError(
                "ROUTE_NOT_ALLOWED",
                f"A lesson can only route to {', '.join(allowed)}. {self.policy['desk_rules']['lesson_rule']}",
            )
        if route == "REQUEST_EVIDENCE" and not instruction:
            raise DeskError(
                "INSTRUCTION_MISSING", "A REQUEST_EVIDENCE lesson must say exactly what to ask the customer for."
            )
        return when

    def _replay_answers(self, claim: dict[str, Any], fp: dict[str, Any], lessons: list[dict[str, Any]]) -> tuple[dict[str, Any], list[str]]:
        """First-pass answers, plus System One answers to any question the lessons add,
        asked again over the evidence the desk had at the time."""
        kinds = set(fp["evidence_kinds"])
        answers = dict(fp["answers"])
        replayed = []
        for q in self.checks_needed(lessons):
            if q in answers or not set(self.mandatory_state(q)) <= kinds:
                continue
            raw = self._simulated_d1(claim, q, kinds)
            answers[q] = raw if raw is not None else {"answer": None}
            replayed.append(q)
        return answers, replayed

    def backtest(self, lesson: dict[str, Any]) -> dict[str, Any]:
        """Replay every claim the desk has already handled, with and without the lesson.

        If the lesson depends on a question the desk did not ask at the time, System One
        is asked that question again over the evidence the desk had then.
        """
        baseline_lessons = self._active_lessons(exclude=lesson["lesson_id"])
        changed, unchanged = [], 0
        replayed_questions: set[str] = set()
        for claim in self.state["claims"].values():
            fp = claim.get("first_pass")
            if not fp:
                continue
            kinds = set(fp["evidence_kinds"])
            price = self.receipt_price(claim, kinds)
            before = self.route(kinds, fp["answers"], price, baseline_lessons)
            answers, replayed = self._replay_answers(claim, fp, baseline_lessons + [lesson])
            replayed_questions.update(replayed)
            after = self.route(kinds, answers, price, baseline_lessons + [lesson])
            if before["outcome"] == after["outcome"]:
                unchanged += 1
                continue
            human = fp.get("human_first_action")
            expected = HUMAN_ACTION_TO_DESK_OUTCOME.get(human) if human else fp.get("agent_outcome")
            changed.append(
                {
                    "claim_id": claim["claim_id"],
                    "item": claim["item"],
                    "before": before["outcome"],
                    "after": after["outcome"],
                    "what_the_human_did_first": human,
                    "expected_desk_outcome": expected,
                    "agrees": after["outcome"] == expected,
                }
            )
        agreed = sum(1 for c in changed if c["agrees"])
        disagreed = len(changed) - agreed
        verdict = "PASS" if changed and disagreed == 0 else ("NO_EFFECT" if not changed else "FAIL")
        return {
            "replayed_claims": unchanged + len(changed),
            "questions_asked_again": sorted(replayed_questions),
            "unchanged": unchanged,
            "changed": changed,
            "agreed_with_humans": agreed,
            "disagreed_with_humans": disagreed,
            "verdict": verdict,
            "ran_at": self._now(),
        }

    def propose_lesson(
        self,
        title: str,
        rationale: str,
        source_correction_ids: list[str],
        when: dict[str, Any],
        then_route: str,
        then_instruction: str | None = None,
    ) -> dict[str, Any]:
        with self.lock:
            all_corrections = {
                c["correction_id"]: c for claim in self.state["claims"].values() for c in claim["corrections"]
            }
            missing = [cid for cid in source_correction_ids if cid not in all_corrections]
            if not source_correction_ids or missing:
                raise DeskError(
                    "UNKNOWN_CORRECTION",
                    "A lesson must cite the corrections it comes from. Unknown: " + ", ".join(missing or ["(none given)"]),
                )
            clean_when = self._validate_lesson(when, then_route, then_instruction)
            lesson = {
                "lesson_id": f"{self.policy['policy_id']}-L{self._next('lesson'):02d}",
                "title": title,
                "rationale": rationale,
                "status": "CANDIDATE",
                "source_corrections": source_correction_ids,
                "source_claims": sorted({all_corrections[c]["claim_id"] for c in source_correction_ids}),
                "when": clean_when,
                "then": {"route": then_route, "instruction": then_instruction},
                "proposed_at": self._now(),
                "proposed_by": "ClaimShift [Curator]",
                "approved_by": None,
                "approved_at": None,
            }
            lesson["backtest"] = self.backtest(lesson)
            self.state["lessons"].append(lesson)
            for cid in source_correction_ids:
                all_corrections[cid]["used_by_lessons"].append(lesson["lesson_id"])
            self._save()
            approvers = [p["name"] for p in self.policy["humans"] if p["approves_lessons"]]
            return {
                "ok": True,
                "lesson": lesson,
                "next_step": f"Post the lesson and its backtest in #claims-desk and ask {' or '.join(approvers)} to approve it. "
                "It has no effect until a human approves it.",
            }

    def _lesson(self, lesson_id: str) -> dict[str, Any]:
        for lesson in self.state["lessons"]:
            if lesson["lesson_id"].upper() == lesson_id.strip().upper():
                return lesson
        raise DeskError("UNKNOWN_LESSON", f"No lesson with id {lesson_id}.")

    def approve_lesson(self, lesson_id: str, approved_by: str, override_reason: str | None = None) -> dict[str, Any]:
        with self.lock:
            lesson = self._lesson(lesson_id)
            person = self._human(approved_by)
            if not person["approves_lessons"]:
                raise DeskError("NOT_ALLOWED", f"{person['name']} cannot approve lessons.")
            if lesson["status"] != "CANDIDATE":
                raise DeskError("NOT_A_CANDIDATE", f"{lesson['lesson_id']} is {lesson['status']}, not CANDIDATE.")
            lesson["backtest"] = self.backtest(lesson)
            if lesson["backtest"]["verdict"] != "PASS" and not override_reason:
                raise DeskError(
                    "BACKTEST_NOT_PASSED",
                    f"The backtest verdict is {lesson['backtest']['verdict']}. Approve only with an override_reason.",
                    backtest=lesson["backtest"],
                )
            lesson.update(status="ACTIVE", approved_by=person["name"], approved_at=self._now())
            if override_reason:
                lesson["override_reason"] = override_reason
            self._save()
            return {"ok": True, "lesson": lesson, "message": f"{lesson['lesson_id']} is now active for every new routing."}

    def retire_lesson(self, lesson_id: str, retired_by: str, reason: str) -> dict[str, Any]:
        with self.lock:
            lesson = self._lesson(lesson_id)
            person = self._human(retired_by)
            if not person["approves_lessons"]:
                raise DeskError("NOT_ALLOWED", f"{person['name']} cannot retire lessons.")
            lesson.update(status="RETIRED", retired_by=person["name"], retired_at=self._now(), retired_reason=reason)
            self._save()
            return {"ok": True, "lesson": lesson}

    def list_lessons(self, status: str | None = None) -> dict[str, Any]:
        with self.lock:
            rows = [l for l in self.state["lessons"] if not status or l["status"] == status]
            return {"ok": True, "count": len(rows), "lessons": copy.deepcopy(rows)}

    # ---------------------------------------------------------------- metrics

    def desk_metrics(self) -> dict[str, Any]:
        with self.lock:
            claims = list(self.state["claims"].values())
            by_status: dict[str, int] = {}
            minutes_to_first_decision = []
            adjuster_decisions = corrections = 0
            for claim in claims:
                by_status[claim["status"]] = by_status.get(claim["status"], 0) + 1
                decisions = [e for e in claim["timeline"] if e["event"] in ("AGENT_DECISION", "ADJUSTER_DECISION")]
                if decisions:
                    delta = parse_iso(decisions[0]["at"]) - parse_iso(claim["reported_at"])
                    minutes_to_first_decision.append(delta.total_seconds() / 60)
                adjuster_decisions += sum(1 for e in claim["timeline"] if e["event"] == "ADJUSTER_DECISION")
                corrections += len(claim["corrections"])
            settled = [c for c in claims if c["status"] in ("SETTLED", "SETTLED_AUTO")]
            auto = [c for c in settled if c["status"] == "SETTLED_AUTO"]
            paid = sum(c.get("payout_eur") or 0 for c in settled)
            lessons = self.state["lessons"]
            return {
                "ok": True,
                "claims_total": len(claims),
                "claims_by_status": by_status,
                "median_minutes_to_first_decision": round(statistics.median(minutes_to_first_decision), 1)
                if minutes_to_first_decision
                else None,
                "settled": len(settled),
                "settled_without_adjuster": len(auto),
                "share_settled_without_adjuster": round(len(auto) / len(settled), 2) if settled else None,
                "simulated_paid_eur": round(paid, 2),
                "adjuster_decisions": adjuster_decisions,
                "corrections": corrections,
                "correction_rate": round(corrections / adjuster_decisions, 2) if adjuster_decisions else None,
                "lessons_active": sum(1 for l in lessons if l["status"] == "ACTIVE"),
                "lessons_candidate": sum(1 for l in lessons if l["status"] == "CANDIDATE"),
                "note": "Simulated payments only. The honest signal is the amount actually paid, plus claims reopened or appealed.",
            }
