"""Generate the fictional demo receipts from each Demo_Claims/CLM-*/claim.json.

For every claim that attaches its own `purchase-receipt.pdf` (and does not list it as missing),
this writes `receipt-source.html` next to claim.json and prints it to PDF with headless Chrome.
Every receipt is marked as a sample from a fictional store.

    python3 scripts/make_receipts.py            # all claims
    python3 scripts/make_receipts.py CLM-005    # one claim

Set CHROME=/path/to/chrome if Chrome is not in the default macOS location.
CLM-002 keeps its original receipt and is skipped.
"""

from __future__ import annotations

import html
import os
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from engine.catalog import load_fixtures  # noqa: E402

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
KEEP_ORIGINAL = {"CLM-002"}

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Sample receipt {receipt_id} (fictional)</title>
<style>
  @page {{ size: 120mm 187mm; margin: 0; }}
  html, body {{ margin: 0; padding: 0; }}
  body {{ background: #f6f8fb; font-family: Arial, Helvetica, sans-serif; color: #1f2937;
         -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
  .page {{ width: 120mm; height: 187mm; box-sizing: border-box; padding: 7mm; }}
  .card {{ background: #fff; border-radius: 4mm; height: 100%; box-sizing: border-box; padding: 10mm 7mm; }}
  h1 {{ font-weight: 400; color: #1e3a5f; font-size: 19pt; margin: 0 0 2mm; }}
  .sub {{ color: #1e3a5f; font-size: 8.5pt; margin-bottom: 5mm; }}
  hr {{ border: 0; border-top: 1px solid #cbd5e1; margin: 4.5mm 0; }}
  .row, .item, .total {{ display: flex; justify-content: space-between; }}
  .row {{ font-size: 9pt; margin: 2.5mm 0; color: #374151; }}
  .item {{ font-size: 11pt; color: #111827; margin-top: 1mm; }}
  .total {{ font-size: 13pt; color: #111827; margin-top: 1mm; }}
  .muted {{ color: #4b5563; font-size: 8.5pt; margin: 1.8mm 0; }}
  .warn {{ color: #8b1a3a; font-size: 11pt; margin: 1mm 0 2.5mm; }}
</style>
</head>
<body>
<div class="page"><div class="card">
  <h1>{store}</h1>
  <div class="sub">Fictional store &nbsp;|&nbsp; Training receipt</div>
  <hr>
  <div class="row"><span>RECEIPT ID</span><span>{receipt_id}</span></div>
  <div class="row"><span>PURCHASE DATE</span><span>{purchase_date}</span></div>
  <hr>
  <div class="item"><span>{item}</span><span>{total}</span></div>
  <div class="muted">Quantity: 1</div>
  <hr>
  <div class="total"><span>TOTAL PAID</span><span>{total}</span></div>
  <div class="muted">Includes applicable taxes</div>
  <div class="muted">Payment method: simulated card</div>
  <hr>
  <div class="warn">SAMPLE — NOT A REAL TRANSACTION</div>
  <div class="muted">Created for fictional ClaimShift case {claim_id}.</div>
  <div class="muted">No real customer or purchase is represented.</div>
</div></div>
</body>
</html>
"""


def receipt_html(claim: dict) -> str:
    receipt = claim["receipt"]
    store = receipt["merchant"].replace("(fictional)", "").strip().upper()
    purchased = date.fromisoformat(receipt["purchase_date"])
    return TEMPLATE.format(
        store=html.escape(store),
        receipt_id=html.escape(receipt["receipt_id"]),
        purchase_date=f"{purchased.day} {purchased:%B %Y}",
        item=html.escape(receipt["item"]),
        total=f"€{receipt['total_eur']:,.2f}",
        claim_id=html.escape(claim["claim_id"]),
    )


def print_pdf(source: Path, target: Path) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-pdf-header-footer",
                f"--user-data-dir={profile}",
                f"--print-to-pdf={target}",
                source.resolve().as_uri(),
            ],
            check=True,
            capture_output=True,
            timeout=60,
        )


def main(only: list[str]) -> int:
    made = 0
    for fixture in load_fixtures():
        claim, demo = fixture["claim"], fixture["demo"]
        cid = claim["claim_id"]
        wants = "purchase-receipt.pdf" in demo.get("attach", []) and "purchase-receipt.pdf" not in demo.get("missing_assets", [])
        if not wants or cid in KEEP_ORIGINAL or claim.get("receipt") is None or (only and cid not in only):
            continue
        source = fixture["_dir"] / "receipt-source.html"
        source.write_text(receipt_html(claim), encoding="utf-8")
        print_pdf(source, fixture["_dir"] / "purchase-receipt.pdf")
        print(f"{cid}: {claim['receipt']['receipt_id']} {claim['receipt']['item']} €{claim['receipt']['total_eur']:,.2f}")
        made += 1
    print(f"{made} receipt(s) written")
    return 0


if __name__ == "__main__":
    sys.exit(main([arg.upper() for arg in sys.argv[1:]]))
