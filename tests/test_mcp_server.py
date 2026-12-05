"""The ClaimShift MCP server, exercised in-process. Skipped when the `mcp` package is not installed.

    pip install -r mcp_server/requirements.txt
    python3 -m unittest discover -s tests -p test_mcp_server.py
"""

import asyncio
import copy
import importlib
import json
import os
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from helpers import REPO

try:
    from mcp import Client
except ImportError:  # pragma: no cover - depends on the environment
    Client = None

from engine.catalog import load_fixtures

FIXTURES = {f["claim"]["claim_id"]: f for f in load_fixtures()}


def _payload(result):
    """Structured content if the SDK provides it, else the JSON text of the first content block."""
    structured = getattr(result, "structured_content", None) or getattr(result, "structuredContent", None)
    if structured is not None:
        return structured.get("result", structured) if isinstance(structured, dict) and set(structured) == {"result"} else structured
    return json.loads(result.content[0].text)


@unittest.skipIf(Client is None, "mcp package not installed (pip install -r mcp_server/requirements.txt)")
class McpServer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["CLAIMSHIFT_STORE"] = os.path.join(self.tmp.name, "records.json")
        sys.path.insert(0, str(REPO / "mcp_server"))
        self.server = importlib.import_module("server")

    def tearDown(self):
        os.environ.pop("CLAIMSHIFT_STORE", None)
        self.tmp.cleanup()

    def call(self, tool, arguments):
        async def run():
            async with Client(self.server.mcp) as client:
                return await client.call_tool(tool, arguments)
        result = asyncio.run(run())
        self.assertFalse(getattr(result, "is_error", False) or getattr(result, "isError", False), result)
        return _payload(result)

    def test_lists_exactly_the_tools_in_tools_json(self):
        async def run():
            async with Client(self.server.mcp) as client:
                return await client.list_tools()
        names = {tool.name for tool in asyncio.run(run()).tools}
        spec = json.loads((REPO / "Fleet_Agent" / "tools.json").read_text(encoding="utf-8"))
        self.assertEqual(names, {t["name"] for t in spec["tools"] if t.get("mcp_server_name") == "ClaimShift"})

    def test_hhc01_route_hands_a_big_claim_to_a_person(self):
        decision = self.call("hhc01_route", {"claim": FIXTURES["CLM-005"]["claim"], "active_lessons": []})
        self.assertEqual(decision["route"], "HUMAN_HANDOFF")
        self.assertEqual(decision["reasons"], ["HIGH_VALUE"])
        self.assertIn("@claims-oncall", decision["slack_text"])

    def test_hhc01_route_applies_lessons_passed_in(self):
        claim = FIXTURES["CLM-004"]["claim"]
        self.assertEqual(self.call("hhc01_route", {"claim": claim})["route"], "PROPOSE_PAYMENT")
        after = self.call("hhc01_route", {"claim": claim, "active_lessons": ["HHC-01-L01"]})
        self.assertEqual(after["reasons"], ["LESSON:HHC-01-L01"])

    def test_bad_claim_returns_an_error_instead_of_a_route(self):
        result = self.call("hhc01_route", {"claim": {"claim_id": "CLM-999", "evidence": {"description": "YES"}}})
        self.assertIsNone(result["route"])
        self.assertIn("evidence", result["error"])

    def test_wrong_system_one_shape_is_rejected_before_routing(self):
        claim = copy.deepcopy(FIXTURES["CLM-012"]["claim"])
        answers = claim.pop("observations")
        claim["system_one"] = answers
        result = self.call("hhc01_route", {"claim": claim})
        self.assertIsNone(result["route"])
        self.assertIn("observations", result["error"])
        self.assertIn("expected_format", result)
        check = self.call("independent_check", {"claim": claim, "decision": {"route": "PROPOSE_PAYMENT"}})
        self.assertEqual(check["check_status"], "FAIL")

        claim["observations"] = claim.pop("system_one")
        claim["observations"]["visible_damage"] = {"answer": "yes", "p": 0.96}
        malformed = self.call("hhc01_route", {"claim": claim})
        self.assertIsNone(malformed["route"])
        self.assertIn("visible_damage", malformed["error"])

    def test_independent_check_catches_a_solved_big_claim(self):
        claim = FIXTURES["CLM-005"]["claim"]
        bad = {"route": "PROPOSE_PAYMENT", "reasons": ["SENIOR_APPROVAL_REQUIRED"], "payout_eur": 180.0, "approval": "SENIOR_ADJUSTER"}
        verdict = self.call("independent_check", {"claim": claim, "decision": bad})
        self.assertEqual(verdict["check_status"], "FAIL")

    def test_record_append_get_search_and_finalize(self):
        seeded = self.call("claim_record_search", {"receipt_id": "DEMO-RCPT-002"})
        self.assertEqual(seeded["claim_ids"], ["CLM-002"], "seed data lets CLM-011 find the reused receipt")
        history = self.call("claim_record_search", {"claimant": "demo-customer-021"})
        self.assertEqual(history["claim_ids"], ["CLM-090", "CLM-091"])

        self.call("claim_record_append", {"claim_id": "CLM-011", "entry_type": "submission", "author": "demo-customer-011",
                                          "data": {"claimant": "demo-customer-011", "text": "The cat knocked my lamp over."}})
        self.call("claim_record_append", {"claim_id": "CLM-011", "entry_type": "observations", "author": "ClaimShift",
                                          "data": {"receipt": {"receipt_id": "DEMO-RCPT-002"}}})
        record = self.call("claim_record_get", {"claim_id": "CLM-011"})
        self.assertTrue(record["found"])
        self.assertEqual([e["entry_type"] for e in record["entries"]], ["submission", "observations"])
        dupes = self.call("claim_record_search", {"receipt_id": "DEMO-RCPT-002"})
        self.assertEqual(dupes["claim_ids"], ["CLM-002", "CLM-011"])

        final = self.call("claim_record_finalize", {"claim_id": "CLM-011", "final_status": "REFERRED", "decided_by": "@claims-adjusters"})
        self.assertEqual(final["entry_type"], "final")

    def test_finalize_refuses_agent_decisions_and_bad_amounts(self):
        async def run(arguments):
            async with Client(self.server.mcp) as client:
                return await client.call_tool("claim_record_finalize", arguments)
        for arguments in (
            {"claim_id": "CLM-002", "final_status": "NO_PAYMENT", "decided_by": "ClaimShift"},
            {"claim_id": "CLM-002", "final_status": "SIMULATED_PAYMENT", "decided_by": "@claims-adjusters"},
            {"claim_id": "CLM-777", "final_status": "WITHDRAWN", "decided_by": "@claims-adjusters"},
        ):
            with self.subTest(arguments=arguments):
                result = asyncio.run(run(arguments))
                self.assertTrue(getattr(result, "is_error", False) or getattr(result, "isError", False), result)


if __name__ == "__main__":
    unittest.main()
