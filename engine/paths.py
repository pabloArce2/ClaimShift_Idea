"""Where the engine finds the Fleet package and the demo claims."""

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
# In the repo the Fleet files live in Fleet_Agent/; in the unzipped hand-in (ClaimShift_Fleet.zip)
# they sit at the root, next to engine/ and mcp_server/.
FLEET = REPO / "Fleet_Agent" if (REPO / "Fleet_Agent").is_dir() else REPO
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
