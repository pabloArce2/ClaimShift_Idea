"""The merged extended server must agree with the group's four core demo fixtures."""

import json
import unittest

from alvaro_mcp_server.claimshift.desk import Desk
from engine import paths


class MergedServerAgreement(unittest.TestCase):
    def test_seeded_demo_matches_group_fixtures(self):
        desk = Desk(state_path=None)
        for claim_id in ("CLM-001", "CLM-002", "CLM-003", "CLM-004"):
            with self.subTest(claim=claim_id):
                fixture = json.loads((paths.DEMO / claim_id / "claim.json").read_text(encoding="utf-8"))
                desk.ask_system_one(claim_id)
                routed = desk.route_claim(claim_id)
                expected = fixture["expected"]["before_L01"]
                self.assertEqual(routed["outcome"], expected["route"])
                self.assertEqual((routed.get("payout") or {}).get("payout_eur"), expected["payout_eur"])

                seeded = desk.get_claim(claim_id)["claim"]
                receipt = next((e.get("receipt") for e in seeded["evidence"] if e["kind"] == "receipt"), None)
                expected_receipt = fixture["claim"].get("receipt")
                if expected_receipt:
                    self.assertEqual(receipt["price_eur"], expected_receipt["total_eur"])
                    self.assertIn(expected_receipt["item"].lower(), receipt["item"].lower())
                for evidence in seeded["evidence"]:
                    if evidence["kind"] == "damage_photo":
                        self.assertTrue((paths.REPO / evidence["reference"]).is_file())


if __name__ == "__main__":
    unittest.main()
