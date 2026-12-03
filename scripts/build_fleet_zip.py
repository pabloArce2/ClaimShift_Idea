"""Rebuild ClaimShift_Fleet.zip (the hand-in bundle) from Fleet_Agent/.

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


def build() -> list[str]:
    files = sorted(p for p in SOURCE.rglob("*") if p.is_file() and p.name != ".DS_Store")
    names = []
    with zipfile.ZipFile(TARGET, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            name = path.relative_to(SOURCE).as_posix()
            info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            data = path.read_bytes()
            if path.suffix in {".md", ".json"}:
                data = data.replace(b"\r\n", b"\n")
            archive.writestr(info, data)
            names.append(name)
    return names


if __name__ == "__main__":
    written = build()
    print(f"{TARGET.name}: {len(written)} files")
    for name in written:
        print(f"  {name}")
    sys.exit(0)
