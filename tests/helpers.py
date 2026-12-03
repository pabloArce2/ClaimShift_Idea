"""Shared helpers for the ClaimShift tests (standard library only)."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from engine import evaluate, load_checks, load_config  # noqa: E402

CFG = load_config()
CHECKS = load_checks()

_CLEAN = {
    "claim_id": "CLM-900",
    "policy_version": "HHC-01 v1",
    "claimant": "demo-customer-900",
    "incident": {"what": "Ceramic table lamp knocked over; the base broke", "when": "yesterday", "date": "2026-12-01"},
    "stated_amount_eur": None,
    "evidence": {"description": "PRESENT", "photo": "PRESENT", "receipt": "PRESENT"},
    "visual_check_performed": True,
    "receipt": {"receipt_id": "DEMO-RCPT-900", "merchant": "Nord Home Demo (fictional)", "item": "Ceramic table lamp",
                "purchase_date": "2026-10-10", "total_eur": 80.0},
    "history": {"prior_claims_12m": 0, "receipt_id_seen_in": []},
    "observations": {
        "safety_or_injury": {"p_yes": 0.03},
        "human_requested_or_complaint": {"p_yes": 0.02},
        "claim_type": {"choice": "accidental_damage", "p": 0.95},
        "photo_quality": {"score": 5, "p": 0.93},
        "receipt_readable": {"p_yes": 0.98},
        "visible_damage": {"p_yes": 0.96},
        "damage_type": {"choice": "break_or_crack", "p": 0.92},
        "item_matches_receipt": {"p_yes": 0.93},
        "item_matches_description": {"p_yes": 0.94},
        "water_source": {"choice": "not_water", "p": 0.97},
        "onset": {"choice": "sudden_single_event", "p": 0.9},
    },
}


def clean_claim(**changes) -> dict:
    """A complete, clean claim (like CLM-002). Keyword changes replace top-level keys."""
    claim = copy.deepcopy(_CLEAN)
    claim.update(copy.deepcopy(changes))
    return claim


def with_obs(claim: dict, **answers) -> dict:
    """Replace System One answers; pass None to delete an answer."""
    for key, value in answers.items():
        if value is None:
            claim["observations"].pop(key, None)
        else:
            claim["observations"][key] = value
    return claim


def route(claim: dict, lessons=()) -> dict:
    return evaluate(claim, lessons, CFG, CHECKS)
