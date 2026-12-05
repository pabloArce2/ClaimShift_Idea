"""Build ClaimShift_Fleet_import.zip: Fleet_Agent/ in the exact layout of a Fleet "Download ZIP" export.

The layout and field names follow a real export from the team's earlier Fleet agent
(Kaj_Freight_Desk.zip): AGENTS.md, config.json, tools.json and skills/<name>/ (SKILL.md plus
resource files). config.json and tools.json are reduced to the fields that export uses; the
design documents and spec-only fields stay in ClaimShift_Fleet.zip, the hand-in bundle.

    python3 scripts/build_fleet_import_zip.py                     # roles fall back to the @handles
    python3 scripts/build_fleet_import_zip.py --roster U0123ABCD  # one Slack member plays every role

Organisation IDs, the Slack OAuth provider and trigger IDs are left out: Fleet sets them when the
agent is imported and Slack is connected.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "Fleet_Agent"
TARGET = REPO / "ClaimShift_Fleet_import.zip"
FIXED_DATE = (2026, 12, 6, 0, 0, 0)
FLEET_TOOL_FIELDS = ("name", "mcp_server_url", "mcp_server_name", "display_name")
ROSTER_PLACEHOLDER = "- (roster not set: every role uses the handles above)"


def fleet_config() -> dict:
    spec = json.loads((SOURCE / "config.json").read_text(encoding="utf-8"))
    return {
        "name": spec["name"],
        "description": spec["description"],
        "metadata": {},
        "config": {
            "configurable": {
                "should_trace_inputs_outputs": True,
                "skip_memory_write_protection": False,  # keep memory edits on Ask (second lesson gate)
                "llm_model_config": spec["config"]["configurable"]["llm_model_config"],
                "backend_type": "default",
                "sandbox_snapshot_id": "",
                "visibility_scope": "user",
                "triggers_paused": False,
            }
        },
        "triggers": [],
        "cron_schedules": [schedule["cron"] for schedule in spec["schedules"]],
    }


def fleet_tools() -> dict:
    """Fleet's own Slack tools only; add the optional ClaimShift MCP tools in the Connections drawer."""
    spec = json.loads((SOURCE / "tools.json").read_text(encoding="utf-8"))
    tools = [{k: t[k] for k in FLEET_TOOL_FIELDS} for t in spec["tools"] if t.get("mcp_server_name") == "Fleet"]
    return {"tools": tools, "interrupt_config": {}}


def agents_md(roster_id: str | None) -> bytes:
    text = (SOURCE / "AGENTS.md").read_text(encoding="utf-8")
    if roster_id:
        line = (f"- `{roster_id}` (`<@{roster_id}>`): adjuster, senior adjuster, on-call adjuster and claims ops lead. "
                "In this demo one person plays every role; page them wherever the instructions say a handle.")
        assert ROSTER_PLACEHOLDER in text, "AGENTS.md roster placeholder not found"
        text = text.replace(ROSTER_PLACEHOLDER, line)
    return text.encode("utf-8")


def build(roster_id: str | None = None) -> list[str]:
    entries: dict[str, bytes] = {
        "AGENTS.md": agents_md(roster_id),
        "config.json": (json.dumps(fleet_config(), indent=2) + "\n").encode("utf-8"),
        "tools.json": (json.dumps(fleet_tools(), indent=2) + "\n").encode("utf-8"),
    }
    for path in sorted((SOURCE / "skills").rglob("*")):
        if path.is_file() and path.name != ".DS_Store":
            entries[path.relative_to(SOURCE).as_posix()] = path.read_bytes()
    with zipfile.ZipFile(TARGET, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, entries[name])
    return sorted(entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--roster", metavar="SLACK_MEMBER_ID", help="Slack member ID that plays every human role")
    args = parser.parse_args()
    names = build(args.roster)
    print(f"{TARGET.name}: {len(names)} files" + (f" (roster: {args.roster})" if args.roster else ""))
    for name in names:
        print(f"  {name}")
    sys.exit(0)
