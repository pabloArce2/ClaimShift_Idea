"""Every demo claim routes as documented, before and after lesson HHC-01-L01, and passes the checker."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from helpers import CFG, CHECKS, REPO

from engine import evaluate, independent_check
from engine.catalog import LESSON_STATES, load_fixtures
from engine.render import render

FIXTURES = load_fixtures()
BY_ID = {f["claim"]["claim_id"]: f for f in FIXTURES}

# Reason codes covered by unit tests in test_policy_rules.py rather than by a demo claim.
COVERED_BY_UNIT_TESTS = {"CHECKS_INCOMPLETE", "MISSING_INCIDENT_DETAILS", "UNREADABLE_RECEIPT"}


class DemoClaims(unittest.TestCase):
    def test_there_are_22_claims_with_matching_folders(self):
        self.assertEqual(len(FIXTURES), 22)
        for fixture in FIXTURES:
            cid = fixture["claim"]["claim_id"]
            self.assertEqual(fixture["_dir"].name, cid)
            self.assertTrue(fixture["demo"]["slack_message"].startswith(f"@ClaimShift {cid}:"), cid)

    def test_each_claim_routes_as_expected_and_passes_the_checker(self):
        for fixture in FIXTURES:
            claim = fixture["claim"]
            for state, lessons in LESSON_STATES.items():
                with self.subTest(claim=claim["claim_id"], lessons=state):
                    decision = evaluate(claim, lessons, CFG, CHECKS)
                    expected = fixture["expected"][state]
                    self.assertEqual(decision["route"], expected["route"])
                    self.assertEqual(decision["reasons"], expected["reasons"])
                    self.assertEqual(decision["payout_eur"], expected["payout_eur"])
                    self.assertEqual(decision["approval"], expected["approval"])
                    text = render(claim, decision)
                    verdict = independent_check(claim, decision, lessons, CFG, CHECKS, text)
                    self.assertEqual(verdict["check_status"], "PASS", verdict["failed_checks"])
                    self.assertIn(decision["route"], text)
                    if decision["route"] not in ("PROPOSE_PAYMENT", "HUMAN_HANDOFF"):
                        self.assertIn("Not calculated", text)

    def test_learning_loop_changes_exactly_the_leak_claims(self):
        changed = {
            cid for cid, f in BY_ID.items()
            if f["expected"]["before_L01"] != f["expected"]["after_L01"]
        }
        self.assertEqual(changed, {"CLM-003", "CLM-004", "CLM-014"})
        self.assertEqual(BY_ID["CLM-004"]["expected"]["before_L01"]["route"], "PROPOSE_PAYMENT")
        self.assertEqual(BY_ID["CLM-004"]["expected"]["after_L01"]["reasons"], ["LESSON:HHC-01-L01"])
        for anchor, payout in (("CLM-002", 60.0), ("CLM-012", 70.0)):
            for state in LESSON_STATES:
                self.assertEqual(BY_ID[anchor]["expected"][state]["payout_eur"], payout)

    def test_regression_set_in_config_exists(self):
        for cid in CFG["memory"]["lesson_regression_set"]:
            self.assertIn(cid, BY_ID)

    def test_every_reason_code_is_exercised(self):
        seen = {
            reason.split(":")[0] if reason.startswith("LESSON:") else reason
            for f in FIXTURES for state in LESSON_STATES for reason in f["expected"][state]["reasons"]
        }
        seen = {"LESSON:<lesson_id>" if code == "LESSON" else code for code in seen}
        configured = {code for codes in CFG["routes"]["reason_codes"].values() for code in codes}
        self.assertEqual(configured - seen - COVERED_BY_UNIT_TESTS, set())

    def test_every_route_is_exercised(self):
        routes = {f["expected"][s]["route"] for f in FIXTURES for s in LESSON_STATES}
        self.assertEqual(routes, set(CFG["routes"]["priority"]))

    def test_attachments_exist_unless_listed_as_missing(self):
        for fixture in FIXTURES:
            demo = fixture["demo"]
            for name in demo.get("attach", []):
                path = (fixture["_dir"] / name).resolve()
                with self.subTest(claim=fixture["claim"]["claim_id"], file=name):
                    if name in demo.get("missing_assets", []):
                        self.assertFalse(path.exists(), "listed as missing but present: remove it from missing_assets")
                    else:
                        self.assertTrue(path.exists(), f"attachment not found: {path.relative_to(REPO)}")

    def test_receipts_on_disk_match_the_claim_facts(self):
        """Generated receipt PDFs carry the receipt ID and total from claim.json."""
        for fixture in FIXTURES:
            pdf = fixture["_dir"] / "purchase-receipt.pdf"
            receipt = fixture["claim"]["receipt"]
            if not pdf.exists() or receipt is None or fixture["claim"]["claim_id"] == "CLM-002":
                continue
            source = fixture["_dir"] / "receipt-source.html"
            with self.subTest(claim=fixture["claim"]["claim_id"]):
                self.assertTrue(source.exists(), "each generated receipt keeps its HTML source next to it")
                html = source.read_text(encoding="utf-8")
                self.assertIn(receipt["receipt_id"], html)
                self.assertIn(f"€{receipt['total_eur']:,.2f}", html)


if __name__ == "__main__":
    unittest.main()
