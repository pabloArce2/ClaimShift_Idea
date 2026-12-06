"""Harness checks: the Fleet package, the config, the code and the docs all say the same thing."""

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from helpers import CFG, CHECKS, REPO

from engine import active_index, approved_lessons, lesson_statuses, paths
from engine.catalog import case_readme, index_readme, load_fixtures
from engine.lessons import LESSON_TRIGGERS

AGENTS = paths.AGENTS.read_text(encoding="utf-8")
TOOLS = json.loads(paths.TOOLS.read_text(encoding="utf-8"))
TOOL_NAMES = {tool["name"] for tool in TOOLS["tools"]}
CHECK_TOKENS = {"description", "photo_file", "photo_usable", "receipt_file", "receipt_readable"}
_spec = importlib.util.spec_from_file_location("build_fleet_zip", REPO / "scripts" / "build_fleet_zip.py")
BUILD_ZIP = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BUILD_ZIP)


def skill_text(name: str) -> str:
    return (paths.SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def frontmatter(text: str) -> dict:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        return {}
    return dict(line.split(": ", 1) for line in match.group(1).splitlines() if ": " in line)


class Skills(unittest.TestCase):
    def test_installed_skills_exist_with_valid_frontmatter(self):
        on_disk = {p.name for p in paths.SKILLS.iterdir() if p.is_dir()}
        self.assertEqual(on_disk, set(CFG["skills_installed"]), "config.json skills_installed must match skills/ folders")
        for name in CFG["skills_installed"]:
            with self.subTest(skill=name):
                meta = frontmatter(skill_text(name))
                self.assertEqual(meta.get("name"), name)
                self.assertGreater(len(meta.get("description", "")), 60, "Fleet routes on the description alone: make it say when to use the skill")
                self.assertTrue(meta["description"].startswith("Use "), "write descriptions as instructions for when to use the skill")
                self.assertIn(f"**{name}", AGENTS, "AGENTS.md must mention every skill in bold")

    def test_workflow_uses_installed_skills(self):
        self.assertLessEqual(set(CFG["workflow_order"]), set(CFG["skills_installed"]))
        for schedule in CFG["schedules"]:
            self.assertIn(schedule["skill"], CFG["skills_installed"])

    def test_skill_resource_files_are_referenced_from_their_skill(self):
        for folder in paths.SKILLS.iterdir():
            for resource in folder.iterdir():
                if resource.name != "SKILL.md" and resource.is_file():
                    with self.subTest(resource=resource.name):
                        self.assertIn(resource.name, skill_text(folder.name), "Fleet loads resource files only when SKILL.md references them")


class Checks(unittest.TestCase):
    def test_every_check_has_state_type_instructions_criteria(self):
        for check_id, spec in CHECKS.items():
            with self.subTest(check=check_id):
                for key in ("state", "type", "instructions", "criteria", "criteria_text", "requires"):
                    self.assertIn(key, spec)
                self.assertIn(spec["type"], CFG["system_one"]["question_types"])
                self.assertLessEqual(set(spec["requires"]), CHECK_TOKENS)
                if spec["type"] == "Choice":
                    self.assertLessEqual(len(spec["choices"]), 255)

    def test_effects_point_to_configured_routes_and_reasons(self):
        codes = CFG["routes"]["reason_codes"]
        for check_id, spec in CHECKS.items():
            effects = [spec.get("on_yes"), spec.get("on_no"), spec.get("on_unsure"), *spec.get("on_choice", {}).values()]
            for effect in filter(None, effects):
                with self.subTest(check=check_id, effect=effect):
                    kind, value = effect.split(":", 1)
                    if kind == "TREAT_AS":
                        self.assertIn(value, spec["choices"])
                    else:
                        self.assertIn(value, codes[kind])
            for choice in spec.get("on_choice", {}):
                self.assertIn(choice, spec["choices"])

    def test_checks_are_documented_in_their_skills(self):
        gate, inspector = skill_text("escalation-gate"), skill_text("evidence-inspector")
        for check_id in CHECKS:
            self.assertTrue(f"`{check_id}`" in gate or f"`{check_id}`" in inspector, check_id)


class AgentsAndConfig(unittest.TestCase):
    def test_agents_md_documents_every_reason_code(self):
        for route, codes in CFG["routes"]["reason_codes"].items():
            self.assertIn(f"`{route}`", AGENTS)
            for code in codes:
                with self.subTest(code=code):
                    self.assertIn(f"`{code}`", AGENTS)

    def test_thresholds_in_agents_md_match_config(self):
        authority, policy = CFG["authority"], CFG["policy"]
        expected = {
            "high value stop": (authority["high_value_stop_above_eur"], "above **€500**"),
            "senior approval": (authority["senior_approval_above_payout_eur"], "Above €150"),
            "policy limit": (policy["per_claim_limit_eur"], "min(receipt total, €200)"),
            "deductible": (policy["deductible_eur"], "− €20)"),
            "handoff SLA": (authority["handoff_ack_sla_hours"], "within 4 hours"),
        }
        values = {"high value stop": 500, "senior approval": 150, "policy limit": 200, "deductible": 20, "handoff SLA": 4}
        for name, (value, phrase) in expected.items():
            with self.subTest(rule=name):
                self.assertEqual(value, values[name], "config.json changed: update AGENTS.md, the skills and this test together")
                self.assertIn(phrase, AGENTS)

    def test_schedules_are_valid_and_documented(self):
        for schedule in CFG["schedules"]:
            self.assertEqual(len(schedule["cron"].split()), 5, schedule["id"])
            self.assertEqual(schedule["timezone"], "UTC")
        for time in ("22:00", "07:00", "10:00, 13:00 and 16:00"):
            self.assertIn(time, AGENTS)

    def test_regression_set_is_spelled_out_where_fleet_can_read_it(self):
        """Fleet never loads config.json, so the agent-facing files repeat the regression set."""
        claims = CFG["memory"]["lesson_regression_set"]
        listed = ", ".join(claims[:-1]) + " and " + claims[-1]
        self.assertIn(listed, AGENTS)
        self.assertIn(listed, skill_text("claims-curator"))
        for claim_id in claims:
            self.assertIn(claim_id, skill_text("independent-checker"))

    def test_agent_facing_files_only_reference_what_fleet_has(self):
        texts = {"AGENTS.md": AGENTS, "lessons": paths.LESSONS.read_text(encoding="utf-8")}
        texts.update({name: skill_text(name) for name in CFG["skills_installed"]})
        for name, text in texts.items():
            for outside in ("config.json", "engine/", "tests/", "Demo_Claims", "python3", "mcp_server", "../"):
                with self.subTest(file=name, reference=outside):
                    self.assertNotIn(outside, text)

    def test_people_handles_are_used_consistently(self):
        for key in ("adjusters", "oncall", "senior_adjuster", "ops_lead"):
            self.assertIn(f"`{CFG['people'][key]}`", AGENTS)


class LessonsState(unittest.TestCase):
    def test_index_matches_approved_lessons(self):
        self.assertEqual(active_index(), approved_lessons(), "AGENTS.md Active lessons must list exactly the APPROVED lessons")

    def test_every_lesson_has_a_status_and_a_compiled_trigger(self):
        statuses = lesson_statuses()
        self.assertIn("HHC-01-L01", statuses)
        for lesson, status in statuses.items():
            self.assertIn(status, {"PENDING", "APPROVED", "REJECTED", "RETIRED"}, lesson)
            self.assertIn(lesson, LESSON_TRIGGERS)

    def test_l01_text_matches_its_compiled_trigger(self):
        text = paths.LESSONS.read_text(encoding="utf-8")
        for token in ("`damage_type` = `liquid_stain`", "`leak_from_building_or_neighbour`", "`unknown`", "spill_by_insured"):
            self.assertIn(token, text)

    def test_base_policy_skill_has_no_hidden_lesson(self):
        """The learning loop only proves something if the base rules do not already contain the lesson."""
        review = skill_text("hhc01-claim-review").lower()
        for leak_word in ("leak", "water stain", "water_source", "upstairs"):
            self.assertNotIn(leak_word, review)


class Tools(unittest.TestCase):
    def test_tools_referenced_in_instructions_exist(self):
        referenced = set()
        texts = [AGENTS] + [skill_text(name) for name in CFG["skills_installed"]]
        for text in texts:
            referenced |= set(re.findall(r"`((?:claim_record|hhc01|independent|liquid|vlm|receipt)_[a-z0-9_]+)`", text))
        referenced -= {"receipt_id", "receipt_readable", "receipt_id_seen_in", "receipt_file"}
        self.assertLessEqual(referenced, TOOL_NAMES)

    def test_tool_entries_are_well_formed(self):
        self.assertEqual(len(TOOL_NAMES), len(TOOLS["tools"]), "tool names must be unique")
        for tool in TOOLS["tools"]:
            self.assertIn(tool.get("approval_mode"), {"auto", "ask"}, tool["name"])
        modes = {tool["name"]: tool["approval_mode"] for tool in TOOLS["tools"]}
        self.assertEqual(modes["claim_record_finalize"], "ask", "final decisions must need a human Approve click")
        self.assertEqual(modes["slack_write_private_message"], "auto", "handoff pages must not wait for approval")

    def test_mcp_server_implements_every_claimshift_tool(self):
        source = (REPO / "mcp_server" / "server.py").read_text(encoding="utf-8")
        defined = set(re.findall(r"@mcp\.tool\(\)\s*\n\s*(?:async\s+)?def (\w+)\(", source))
        claimshift = {tool["name"] for tool in TOOLS["tools"] if tool.get("mcp_server_name") == "ClaimShift"}
        self.assertEqual(claimshift, defined)


class GeneratedFiles(unittest.TestCase):
    def test_demo_readmes_are_current(self):
        fixtures = load_fixtures()
        for fixture in fixtures:
            with self.subTest(claim=fixture["claim"]["claim_id"]):
                current = (fixture["_dir"] / "README.md").read_text(encoding="utf-8")
                self.assertEqual(current, case_readme(fixture), "run: python3 -m engine docs")
        index = (paths.DEMO / "README.md").read_text(encoding="utf-8")
        self.assertEqual(index, index_readme(fixtures), "run: python3 -m engine docs")

    def test_fleet_zip_matches_the_folder(self):
        with zipfile.ZipFile(paths.ZIP) as archive:
            zipped = {name: archive.read(name) for name in archive.namelist() if not name.endswith("/")}
        on_disk = {name: path.read_bytes() for name, path in BUILD_ZIP.entries().items()}
        fleet = {p.relative_to(paths.FLEET).as_posix() for p in paths.FLEET.rglob("*") if p.is_file() and p.name != ".DS_Store"}
        self.assertLessEqual(fleet, set(on_disk), "every Fleet_Agent file is in the hand-in")
        self.assertLessEqual({"AGENTS.md", "config.json", "SKILL.md", "tools.json", "mcp_server/server.py", "engine/d1.py"}, set(on_disk))
        self.assertEqual(sorted(zipped), sorted(on_disk), "run: python3 scripts/build_fleet_zip.py")
        for name, content in on_disk.items():
            if pathlib.PurePosixPath(name).suffix in {".md", ".json"}:
                content = content.replace(b"\r\n", b"\n")
            self.assertEqual(zipped[name], content, f"{name} changed: run python3 scripts/build_fleet_zip.py")

    def test_unzipped_hand_in_runs_the_rules_on_its_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(paths.ZIP) as archive:
                archive.extractall(tmp)
            claim = json.dumps(next(f["claim"] for f in load_fixtures() if f["claim"]["claim_id"] == "CLM-005"))
            code = ("import json, sys; sys.path.insert(0, sys.argv[2]); from engine import evaluate, d1, paths; "
                    "assert paths.FLEET == paths.REPO, paths.FLEET; "
                    "print(evaluate(json.loads(sys.argv[1]), [])['route'])")
            done = subprocess.run([sys.executable, "-I", "-c", code, claim, tmp], cwd=tmp, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.strip(), "HUMAN_HANDOFF", "CLM-005 from the unzipped copy")

    def test_json_files_parse(self):
        for path in list(paths.FLEET.rglob("*.json")) + list(paths.DEMO.rglob("*.json")):
            with self.subTest(file=str(path.relative_to(REPO))):
                json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
