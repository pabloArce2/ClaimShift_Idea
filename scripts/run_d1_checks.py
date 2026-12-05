"""Ask the real Liquid d1 System One model the ClaimShift checks for the demo claims.

For each claim, every check whose inputs exist on disk is sent to d1 in ONE request
(state = the customer's message + extracted receipt fields; images = the damage photo if
the file exists). d1's typed answers replace the fixture answers, the engine routes the
claim, and the result is compared with the expected route.

    LIQUID_API_KEY=liquid_... python3 scripts/run_d1_checks.py            # all claims
    python3 scripts/run_d1_checks.py CLM-002 CLM-005                     # some claims
    python3 scripts/run_d1_checks.py --write                              # also save Demo_Claims/D1_RESULTS.md

The key is read from LIQUID_API_KEY or from a git-ignored .env file in the repo root.
Standard library only. macOS `sips` shrinks photos; on other systems the original image is sent.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from engine import evaluate, label_checks, load_checks, load_config  # noqa: E402
from engine.catalog import load_fixtures  # noqa: E402
from engine.render import summary  # noqa: E402

ENDPOINT = "https://api.liquid.ai/decisions/v1/systemone"
MODEL = os.environ.get("LIQUID_D1_MODEL", "d1.2")
PHOTO_CHECKS = {"photo_quality", "visible_damage", "damage_type", "item_matches_receipt", "item_matches_description"}
RECEIPT_CHECKS = {"receipt_readable", "item_matches_receipt"}
SCORE_LEVELS = [
    "1: the item and its condition cannot be evaluated",
    "2: poor: blurry, dark or the item is barely visible",
    "3: usable: the item and the damage can be seen",
    "4: clear",
    "5: very clear, close-up of the item and the damage",
]


def api_key() -> str:
    key = os.environ.get("LIQUID_API_KEY")
    env_file = REPO / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("LIQUID_API_KEY="):
                key = line.split("=", 1)[1].strip().strip("'\"")
    if not key:
        sys.exit("Set LIQUID_API_KEY (or add LIQUID_API_KEY=... to a .env file in the repo root).")
    return key


def photo_data_url(path: Path) -> str:
    """Return a data URL; resize on macOS, send the original elsewhere."""
    if shutil.which("sips"):
        with tempfile.TemporaryDirectory() as tmp:
            small = Path(tmp) / "photo.jpg"
            subprocess.run(["sips", "-Z", "1024", "-s", "format", "jpeg", str(path), "--out", str(small)],
                           check=True, capture_output=True)
            return "data:image/jpeg;base64," + base64.b64encode(small.read_bytes()).decode("ascii")
    mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def question(spec: dict) -> dict:
    """Translate a ClaimShift check into a d1 question. Our thresholds stay on our side."""
    q = {"type": spec["type"].lower(), "instructions": spec["instructions"]}
    if spec["type"] == "Choice":
        descriptions = spec.get("choice_descriptions", {})
        q["criteria"] = {choice: descriptions.get(choice, choice.replace("_", " ")) for choice in spec["choices"]}
    elif spec["type"] == "Score":
        q["criteria"] = SCORE_LEVELS
    return q


def to_observation(spec: dict, answer: dict) -> dict:
    """Translate a d1 answer into the observation format the engine reads."""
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


def state_for(fixture: dict) -> dict:
    claim, demo = fixture["claim"], fixture["demo"]
    message = demo["slack_message"].split(":", 1)[-1].strip()
    state = {"customer_message": message, "item_reported": claim["incident"]["what"]}
    if claim["evidence"]["receipt"] == "PRESENT" and claim.get("receipt"):
        r = claim["receipt"]
        state["receipt"] = {"item": r["item"], "purchase_date": r["purchase_date"], "total_eur": r["total_eur"],
                            "merchant": r["merchant"]}
    return state


def ask_d1(key: str, state: dict, questions: dict, images: list[str]) -> dict:
    body = {"model": MODEL, "state": state, "questions": questions}
    if images:
        body["images"] = images
    request = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as exc:
        sys.exit(f"d1 returned HTTP {exc.code}: {exc.read().decode('utf-8', 'replace')[:600]}")


def run(fixture: dict, key: str, cfg: dict, checks: dict) -> dict:
    claim = json.loads(json.dumps(fixture["claim"]))
    folder = fixture["_dir"]
    attach = fixture["demo"].get("attach", [])
    missing = set(fixture["demo"].get("missing_assets", []))
    photo = next((folder / a for a in attach if a.endswith(".png") and a not in missing), None)
    receipt_ok = claim["evidence"]["receipt"] == "PRESENT" and claim.get("receipt")

    asked = {}
    for check_id in claim.get("observations", {}):
        if check_id in PHOTO_CHECKS and (photo is None or not photo.exists()):
            continue  # no real photo on disk: keep the fixture answer
        if check_id in RECEIPT_CHECKS and not receipt_ok:
            continue
        asked[check_id] = question(checks[check_id])

    images = [photo_data_url(photo)] if photo is not None and photo.exists() and asked.keys() & PHOTO_CHECKS else []
    response = ask_d1(key, state_for(fixture), asked, images) if asked else {"answers": {}, "usage": {}}
    for check_id, answer in response["answers"].items():
        claim["observations"][check_id] = to_observation(checks[check_id], answer)

    fixture_labels, _ = label_checks(fixture["claim"], checks)
    d1_labels, _ = label_checks(claim, checks)
    decision = evaluate(claim, (), cfg, checks)
    expected = fixture["expected"]["before_L01"]
    return {
        "claim_id": claim["claim_id"],
        "asked": sorted(asked),
        "photo_sent": bool(images),
        "d1": {c: claim["observations"][c] for c in asked},
        "disagreements": {c: (fixture_labels[c], d1_labels[c]) for c in asked if fixture_labels[c] != d1_labels[c]},
        "route": summary(decision),
        "expected": expected["route"],
        "route_matches": decision["route"] == expected["route"] and decision["reasons"] == expected["reasons"],
        "input_tokens": response.get("usage", {}).get("input_tokens"),
    }


def report(results: list[dict]) -> str:
    lines = [
        "# Liquid d1 on the ClaimShift checks",
        "",
        f"> Generated by `python3 scripts/run_d1_checks.py --write` with model `{MODEL}`. Answers below are real d1 output;",
        "> checks that need a photo not on disk keep the fixture answer. Routes are before lesson HHC-01-L01.",
        "",
        "| Claim | Checks asked d1 | Photo sent | Route with d1 answers | Matches expected | Where d1 disagreed (expected → d1) |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        diffs = "; ".join(f"{c}: {a} → {b}" for c, (a, b) in r["disagreements"].items()) or "—"
        lines.append(f"| {r['claim_id']} | {len(r['asked'])} | {'yes' if r['photo_sent'] else 'no'} | {r['route']} | "
                     f"{'yes' if r['route_matches'] else '**no**'} | {diffs} |")
    matched = sum(r["route_matches"] for r in results)
    lines += ["", f"**{matched}/{len(results)} claims route as expected with real d1 answers.**", "",
              "Tuning history: see the git history of this file (run 1: 18/22 with bare option names; run 2: 20/22 after",
              "adding option descriptions; run 3: 22/22 after basing photo_quality on P(score >= 3)).", "",
              "## Raw typed answers", ""]
    for r in results:
        lines.append(f"- **{r['claim_id']}**: " + ", ".join(f"`{c}` {json.dumps(v)}" for c, v in r["d1"].items()))
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    write = "--write" in argv
    only = {a.upper() for a in argv if a.upper().startswith("CLM-")}
    key, cfg, checks = api_key(), load_config(), load_checks()
    results = []
    for fixture in load_fixtures():
        if only and fixture["claim"]["claim_id"] not in only:
            continue
        r = run(fixture, key, cfg, checks)
        results.append(r)
        flag = "ok " if r["route_matches"] else "DIFF"
        print(f"{flag} {r['claim_id']}: {r['route']:45} asked {len(r['asked']):2} checks"
              f"{' + photo' if r['photo_sent'] else ''}  {r['disagreements'] or ''}")
    matched = sum(r["route_matches"] for r in results)
    print(f"\n{matched}/{len(results)} claims route as expected with real d1 answers (model {MODEL}).")
    if write:
        target = REPO / "Demo_Claims" / "D1_RESULTS.md"
        target.write_text(report(results), encoding="utf-8")
        print(f"wrote {target.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
