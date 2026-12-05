"""Approved lessons: compiled triggers plus parsers for the two places a lesson's state lives.

* ``Fleet_Agent/skills/hhc01-claim-review/HHC-01-active.md`` holds every lesson with its ``status``.
* ``Fleet_Agent/AGENTS.md`` holds the *Active lessons* index that Fleet loads on every run.

A lesson is active only when it is APPROVED in the lessons file *and* listed in the index;
``tests/test_package.py`` fails when the two disagree.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Mapping

from . import paths

Labels = Mapping[str, str]


def _hhc01_l01(labels: Labels, claim: Mapping) -> bool:
    """HHC-01-L01: a liquid stain where the water came from a leak elsewhere (or nobody says where)."""
    return labels.get("damage_type") == "liquid_stain" and labels.get("water_source") in {
        "leak_from_building_or_neighbour",
        "unknown",
    }


LESSON_TRIGGERS: dict[str, Callable[[Labels, Mapping], bool]] = {
    "HHC-01-L01": _hhc01_l01,
}

LESSON_TITLES = {
    "HHC-01-L01": "Water from a leak elsewhere needs an adjuster",
}

LESSON_EXPLANATIONS = {
    "HHC-01-L01": (
        "Approved lesson HHC-01-L01 (from CLM-003): a stain photo shows that water reached the item, "
        "not when or how fast it arrived, and water from another flat or the building may be another "
        "insurer's responsibility. An adjuster checks the source."
    ),
}

_LESSON_HEADING = re.compile(r"^##\s+(HHC-\d{2}-L\d{2})\b", re.M)
_STATUS_ROW = re.compile(r"^\|\s*\*\*status\*\*\s*\|\s*`([A-Z_]+)`", re.M)
_INDEX_HEADING = re.compile(r"^##\s+Active lessons\b.*$", re.M)
_INDEX_ITEM = re.compile(r"^-\s+`?(HHC-\d{2}-L\d{2})`?", re.M)


def lesson_statuses(path: Path | None = None) -> dict[str, str]:
    """Map each lesson id in the lessons file to its status (APPROVED, PENDING, REJECTED, RETIRED...)."""
    text = Path(path or paths.LESSONS).read_text(encoding="utf-8")
    headings = list(_LESSON_HEADING.finditer(text))
    statuses: dict[str, str] = {}
    for i, match in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(text)
        status = _STATUS_ROW.search(text, match.start(), end)
        statuses[match.group(1)] = status.group(1) if status else "UNKNOWN"
    return statuses


def approved_lessons(path: Path | None = None) -> set[str]:
    return {lesson for lesson, status in lesson_statuses(path).items() if status == "APPROVED"}


def active_index(path: Path | None = None) -> set[str]:
    """Lesson ids listed under '## Active lessons' in AGENTS.md (the index Fleet loads every run)."""
    text = Path(path or paths.AGENTS).read_text(encoding="utf-8")
    heading = _INDEX_HEADING.search(text)
    if heading is None:
        raise ValueError("AGENTS.md has no '## Active lessons' section")
    rest = text[heading.end():]
    next_heading = re.search(r"^##\s", rest, re.M)
    section = rest[: next_heading.start()] if next_heading else rest
    return set(_INDEX_ITEM.findall(section))
