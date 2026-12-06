"""Rebuild ClaimShift_Fleet.zip (the hand-in bundle).

Contents: everything in Fleet_Agent/ at the root of the zip (AGENTS.md, config.json, SKILL.md,
tools.json, skills/, ...), plus the ClaimShift MCP server, the engine it runs, the script that
puts it online for Fleet, and the real Liquid d1 results. Unzipped, the server runs as is:

    pip install -r mcp_server/requirements.txt
    LIQUID_API_KEY=liquid_... scripts/serve_mcp_for_fleet.sh

The zip is reproducible: files are sorted and stamped with a fixed date, so rebuilding without
changes gives identical bytes. tests/test_package.py fails if the zip is out of date.

    python3 scripts/build_fleet_zip.py
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "Fleet_Agent"
TARGET = REPO / "ClaimShift_Fleet.zip"
FIXED_DATE = (2026, 12, 6, 0, 0, 0)
EXTRAS = (
    "mcp_server/README.md",
    "mcp_server/requirements.txt",
    "mcp_server/seed_records.json",
    "mcp_server/server.py",
    "scripts/serve_mcp_for_fleet.sh",
    "Demo_Claims/D1_RESULTS.md",
)
EXECUTABLE = {"scripts/serve_mcp_for_fleet.sh"}


def entries() -> dict[str, Path]:
    """Zip path -> file on disk."""
    found = {p.relative_to(SOURCE).as_posix(): p for p in SOURCE.rglob("*") if p.is_file() and p.name != ".DS_Store"}
    found.update({f"engine/{p.name}": p for p in (REPO / "engine").glob("*.py")})
    found.update({name: REPO / name for name in EXTRAS})
    return dict(sorted(found.items()))


def build() -> list[str]:
    files = entries()
    with zipfile.ZipFile(TARGET, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, path in files.items():
            info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name in EXECUTABLE else 0o644) << 16
            data = path.read_bytes()
            if path.suffix in {".md", ".json"}:
                data = data.replace(b"\r\n", b"\n")
            archive.writestr(info, data)
    return list(files)


if __name__ == "__main__":
    written = build()
    print(f"{TARGET.name}: {len(written)} files")
    for name in written:
        print(f"  {name}")
    sys.exit(0)
