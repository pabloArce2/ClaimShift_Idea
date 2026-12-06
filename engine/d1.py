"""Liquid d1 (System One) client: ClaimShift checks in, typed answers out.

Each ClaimShift check (stop_checks.json, system_one_checks.json) becomes one d1 question;
d1's answer becomes the observation the rules read ({p_yes}, {choice, p} or {score, p}), and
ClaimShift's own criteria turn it into a label and an effect. The thresholds stay on our side.

    POST https://api.liquid.ai/decisions/v1/systemone
    {model, state, questions: {id: {type: noul|choice|score, instructions, criteria}}, images: [data URLs]}

Used by scripts/run_d1_checks.py and by the liquid_d1_system_one tool in mcp_server/.
Photos are shrunk to a JPEG of at most 1024 px before sending: with macOS `sips` when available,
else with Pillow (installed on the server), else the original is sent.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Iterable, Mapping

from . import paths
from .hhc01 import _effect, interpret, load_checks

ENDPOINT = "https://api.liquid.ai/decisions/v1/systemone"
DEFAULT_MODEL = "d1.2"
PHOTO_INPUTS = frozenset({"photo_file", "photo_usable"})
RECEIPT_INPUTS = frozenset({"receipt_file", "receipt_readable"})
MAX_IMAGE_BYTES = 10 * 1024 * 1024
SCORE_LEVELS = [
    "1: the item and its condition cannot be evaluated",
    "2: poor: blurry, dark or the item is barely visible",
    "3: usable: the item and the damage can be seen",
    "4: clear",
    "5: very clear, close-up of the item and the damage",
]
_IMAGE_TYPES = ((b"\x89PNG\r\n\x1a\n", "image/png", ".png"), (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
                (b"GIF87a", "image/gif", ".gif"), (b"GIF89a", "image/gif", ".gif"))


class D1Error(RuntimeError):
    """d1 could not answer: no API key, a network problem, or an error from the API."""


def model() -> str:
    return os.environ.get("LIQUID_D1_MODEL", DEFAULT_MODEL)


def api_key(env_file: Path | None = None) -> str | None:
    """LIQUID_API_KEY from the environment, else from the git-ignored .env file in the repo root."""
    key = os.environ.get("LIQUID_API_KEY", "").strip()
    env_file = env_file or paths.REPO / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("LIQUID_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    return key or None


def needs_photo(spec: Mapping) -> bool:
    return bool(PHOTO_INPUTS & set(spec.get("requires", ())))


def needs_receipt(spec: Mapping) -> bool:
    return bool(RECEIPT_INPUTS & set(spec.get("requires", ())))


def question(spec: Mapping) -> dict:
    """Translate a ClaimShift check into a d1 question."""
    q = {"type": spec["type"].lower(), "instructions": spec["instructions"]}
    if spec["type"] == "Choice":
        descriptions = spec.get("choice_descriptions", {})
        q["criteria"] = {choice: descriptions.get(choice, choice.replace("_", " ")) for choice in spec["choices"]}
    elif spec["type"] == "Score":
        q["criteria"] = SCORE_LEVELS
    return q


def to_observation(spec: Mapping, answer: Mapping) -> dict:
    """Translate a d1 answer into the observation format the rules read."""
    if spec["type"] == "Noul":
        return {"p_yes": round(float(answer["noul"]), 4)}
    if spec["type"] == "Choice":
        return {"choice": answer["choice"], "p": round(float(answer.get("confidence", 1.0)), 4)}
    position = float(answer["score"])  # probability-weighted position, 0-indexed
    low, high = spec["scale"]
    score = max(low, min(high, round(position) + low))
    # p = probability of being on the same side of the usable threshold as the score,
    # not the confidence in the exact level (a clear photo splits its mass between 4 and 5).
    threshold = spec["criteria"]["usable_at_or_above"]
    probabilities = {int(level) + low: float(value) for level, value in (answer.get("probabilities") or {}).items()}
    if probabilities:
        usable = sum(v for level, v in probabilities.items() if level >= threshold)
        p = usable if score >= threshold else 1.0 - usable
    else:
        p = float(answer.get("confidence", 1.0))
    return {"score": score, "p": round(p, 4)}


def image_type(data: bytes) -> tuple[str, str] | None:
    """(mime type, extension) of a PNG, JPEG, GIF or WebP image, else None."""
    for magic, mime, ext in _IMAGE_TYPES:
        if data.startswith(magic):
            return mime, ext
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp", ".webp"
    return None


def image_data_url(data: bytes, max_side: int = 1024) -> str:
    """Return an image as a data URL, shrunk to a JPEG of at most max_side px (sips, else Pillow)."""
    kind = image_type(data)
    if kind is None:
        raise D1Error("not a PNG, JPEG, GIF or WebP image")
    if len(data) > MAX_IMAGE_BYTES:
        raise D1Error(f"image is larger than {MAX_IMAGE_BYTES // (1024 * 1024)} MB")
    sips = shutil.which("sips")
    if sips:
        with tempfile.TemporaryDirectory() as tmp:
            source, small = Path(tmp) / f"photo{kind[1]}", Path(tmp) / "small.jpg"
            source.write_bytes(data)
            done = subprocess.run([sips, "-Z", str(max_side), "-s", "format", "jpeg", str(source), "--out", str(small)],
                                  capture_output=True)
            if done.returncode == 0 and small.exists():
                return "data:image/jpeg;base64," + base64.b64encode(small.read_bytes()).decode("ascii")
    try:  # Linux servers (e.g. Render) have no sips: a full-size photo makes d1 answer HTTP 413
        import io

        from PIL import Image

        with Image.open(io.BytesIO(data)) as image:
            image.thumbnail((max_side, max_side))
            out = io.BytesIO()
            image.convert("RGB").save(out, format="JPEG", quality=85)
        return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode("ascii")
    except Exception:  # Pillow missing or the image cannot be decoded: send the original
        pass
    return f"data:{kind[0]};base64," + base64.b64encode(data).decode("ascii")


def ask(state: Mapping | str, questions: Mapping, images: Iterable[str] = (), key: str | None = None,
        timeout: float = 90) -> dict:
    """One d1 request. Raises D1Error instead of returning a partial answer."""
    key = key or api_key()
    if not key:
        raise D1Error("LIQUID_API_KEY is not set")
    body: dict = {"model": model(), "state": state, "questions": dict(questions)}
    images = list(images)
    if images:
        body["images"] = images
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise D1Error(f"d1 returned HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:400]}") from None
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise D1Error(f"could not reach d1: {exc}") from None
    if not isinstance(payload.get("answers"), dict):
        raise D1Error("d1 response has no answers")
    return payload


def run_checks(check_ids: Iterable[str], state: Mapping | str, images: Iterable[str] = (),
               checks: Mapping[str, Mapping] | None = None, key: str | None = None) -> dict:
    """Ask d1 the named ClaimShift checks in one request.

    Returns each answer as the observation the rules read, plus its label and effect under
    ClaimShift's criteria (for example label "unsure", effect "HUMAN_HANDOFF:SAFETY_OR_INJURY").
    """
    checks = checks or load_checks()
    ids = list(dict.fromkeys(check_ids))
    unknown = [c for c in ids if c not in checks]
    if unknown:
        raise ValueError(f"unknown check ids {unknown}; known: {sorted(checks)}")
    if not ids:
        raise ValueError("no checks to ask")
    response = ask(state, {c: question(checks[c]) for c in ids}, images, key)
    answers = {}
    for check_id in ids:
        raw = response["answers"].get(check_id)
        if raw is None:
            raise D1Error(f"d1 did not answer {check_id}")
        spec = checks[check_id]
        observation = to_observation(spec, raw)
        label = interpret(spec, observation)
        answers[check_id] = {"type": spec["type"], **observation, "label": label, "effect": _effect(spec, label)}
    return {"answered_by": "liquid_d1", "model": model(), "answers": answers, "usage": response.get("usage", {})}
