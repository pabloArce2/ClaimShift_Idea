"""Render a decision as the Slack message ClaimShift posts (AGENTS.md "Output for a claim")."""

from __future__ import annotations

from typing import Mapping

from .hhc01 import ABSENT, SKIPPED, eur

_STOP_LABEL = {
    "G1_after_intake": "stopped at G1: right after intake, before any inspection",
    "G2_after_inspection": "stopped at G2: after the receipt was read",
}


def _checks_line(labels: Mapping[str, str]) -> str:
    shown = [f"{check} {label}" for check, label in labels.items() if label not in (SKIPPED,)]
    skipped = [check for check, label in labels.items() if label == SKIPPED]
    line = " · ".join(shown) if shown else "none run"
    if skipped:
        line += f" (not checked, inputs missing: {', '.join(skipped)})"
    if any(label == ABSENT for label in labels.values()):
        line += " (some checks were not answered)"
    return line


def render(claim: Mapping, decision: Mapping) -> str:
    """Slack mrkdwn for one claim. HUMAN_HANDOFF uses the shorter handoff block."""
    cid = decision["claim_id"]
    policy = decision.get("policy_version") or "policy not stated"
    reasons = ", ".join(decision["reasons"]) if decision["reasons"] else "none"

    if decision["route"] == "HUMAN_HANDOFF":
        handoff = decision["handoff"]
        dm = " (private message sent)" if handoff["private_message"] else ""
        lines = [
            f"*HUMAN_HANDOFF · {cid} · {policy}* — {_STOP_LABEL[decision['stopped_at']]}",
            f"*Why:* {reasons}. " + " ".join(decision["basis"]),
            f"*Not done, by design:* {', '.join(handoff['not_done'])}.",
            f"*Paging:* {handoff['notify']}{dm} · backup after {handoff['ack_sla_hours']} h: {handoff['backup']}",
            f"*Customer notice:* \"{decision['customer_message']}\"",
            f"*Next:* {decision['next_step']}",
        ]
        return "\n".join(lines)

    evidence = decision["evidence"]
    evidence_line = " · ".join(f"{slot} {evidence[slot]}" for slot in ("description", "photo", "receipt"))
    payout = decision["payout_eur"]
    payout_line = eur(payout) + " (simulated)" if payout is not None else "Not calculated"
    basis = " ".join(decision["basis"])
    if decision.get("also_missing"):
        basis += f" Also missing: {', '.join(decision['also_missing'])}."
    lessons = ", ".join(decision["lessons_applied"]) or "none"
    approval = f" Approval level: {decision['approval']}." if decision.get("approval") else ""
    lines = [
        f"*1. Claim* — {cid} · {policy}",
        f"*2. Evidence* — {evidence_line}",
        f"*3. Checks* — {_checks_line(decision['check_labels'])}",
        f"*4. Proposed outcome* — {decision['route']}" + (f" ({reasons})" if decision["reasons"] else ""),
        f"*5. Decision basis* — {basis} Lessons applied: {lessons}.",
        f"*6. Simulated payout* — {payout_line}",
        f"*7. Adjuster action* — {decision['next_step']}{approval}",
    ]
    if decision.get("customer_message"):
        lines.append(f"_Customer reply posted:_ \"{decision['customer_message']}\"")
    return "\n".join(lines)


def summary(decision: Mapping) -> str:
    """One-line route summary, e.g. 'PROPOSE_PAYMENT €60.00' or 'HUMAN_HANDOFF (HIGH_VALUE)'."""
    route = decision["route"]
    if route == "PROPOSE_PAYMENT":
        text = f"PROPOSE_PAYMENT {eur(decision['payout_eur'])}"
        if decision["approval"] == "SENIOR_ADJUSTER":
            text += " (senior approval)"
        return text
    return f"{route} ({', '.join(decision['reasons'])})"
