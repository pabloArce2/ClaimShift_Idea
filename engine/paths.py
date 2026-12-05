"""Where the engine finds the Fleet package and the demo claims."""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FLEET = REPO / "Fleet_Agent"
DEMO = REPO / "Demo_Claims"
CONFIG = FLEET / "config.json"
AGENTS = FLEET / "AGENTS.md"
TOOLS = FLEET / "tools.json"
SKILLS = FLEET / "skills"
LESSONS = SKILLS / "hhc01-claim-review" / "HHC-01-active.md"
CHECK_FILES = (
    SKILLS / "escalation-gate" / "stop_checks.json",
    SKILLS / "evidence-inspector" / "system_one_checks.json",
)
ZIP = REPO / "ClaimShift_Fleet.zip"
