"""Build ClaimShift_Fleet_import.zip: Fleet_Agent/ trimmed to the layout of a Fleet agent export.

A Fleet "Download ZIP" export contains AGENTS.md, config.json, tools.json, subagents/ and
skills/. This zip keeps exactly those (plus lessons/HHC-01-active.md as a memory file), with
config.json and tools.json reduced to the fields Fleet's own export uses. The design documents
(DEMO_POLICY.md, Learning_Loop.md, the index SKILL.md) and the spec-only fields stay in
ClaimShift_Fleet.zip, the hand-in bundle.

    python3 scripts/build_fleet_import_zip.py
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "Fleet_Agent"
TARGET = REPO / "ClaimShift_Fleet_import.zip"
FIXED_DATE = (2026, 12, 6, 0, 0, 0)
FLEET_TOOL_FIELDS = ("name", "mcp_server_url", "mcp_server_name", "display_name")
VERIFIED_FLEET_TOOLS = {
    "slack_send_channel_message",
    "slack_reply_to_message",
    "slack_read_channel_history",
    "slack_read_thread_messages",
}


def fleet_config() -> dict:
    spec = json.loads((SOURCE / "config.json").read_text(encoding="utf-8"))
    return {
        "name": spec["name"],
        "description": spec["description"],
        "metadata": {"agent_type": spec["metadata"]["agent_type"]},
        "config": {"configurable": {
            "llm_model_config": spec["config"]["configurable"]["llm_model_config"],
            "triggers_paused": spec["config"]["configurable"]["triggers_paused"],
        }},
    }


def fleet_tools() -> dict:
    """Only Fleet's own Slack tools with known names; add the rest in the Connections drawer."""
    spec = json.loads((SOURCE / "tools.json").read_text(encoding="utf-8"))
    tools = [{k: t[k] for k in FLEET_TOOL_FIELDS} for t in spec["tools"] if t["name"] in VERIFIED_FLEET_TOOLS]
    return {"tools": tools}


def build() -> list[str]:
    entries: dict[str, bytes] = {
        "AGENTS.md": (SOURCE / "AGENTS.md").read_bytes(),
        "config.json": (json.dumps(fleet_config(), indent=2) + "\n").encode("utf-8"),
        "tools.json": (json.dumps(fleet_tools(), indent=2) + "\n").encode("utf-8"),
        "lessons/HHC-01-active.md": (SOURCE / "lessons" / "HHC-01-active.md").read_bytes(),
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
    names = build()
    print(f"{TARGET.name}: {len(names)} files")
    for name in names:
        print(f"  {name}")
    sys.exit(0)
