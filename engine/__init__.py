"""ClaimShift reference engine: the HHC-01 v1 routing rules as plain, testable Python.

The Fleet agent follows AGENTS.md and its skills in natural language. This package is the same
rulebook as code, so the team can test it, demo it locally, and (through mcp_server/) let the agent
call it instead of re-deriving a route in free text. Standard library only.
"""

from .checker import independent_check
from .hhc01 import ROUTES, ClaimError, claimed_value, evaluate, label_checks, load_checks, load_config, payout_for
from .lessons import LESSON_TRIGGERS, active_index, approved_lessons, lesson_statuses

__all__ = [
    "ROUTES",
    "ClaimError",
    "LESSON_TRIGGERS",
    "active_index",
    "approved_lessons",
    "claimed_value",
    "evaluate",
    "independent_check",
    "label_checks",
    "lesson_statuses",
    "load_checks",
    "load_config",
    "payout_for",
]
