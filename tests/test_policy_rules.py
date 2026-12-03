"""Edge cases of the HHC-01 v1 rules: money, authority, hard stops, priorities and System One criteria."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from helpers import CFG, CHECKS, clean_claim, route, with_obs

from engine import ClaimError, independent_check, payout_for
from engine.render import render

L01 = ("HHC-01-L01",)


class Money(unittest.TestCase):
    def test_payout_formula(self):
        cases = {80: 60, 45: 25, 200: 180, 249: 180, 1299: 180, 20: 0, 15: 0, 0: 0, 20.01: 0.01, 170: 150}
        for total, expected in cases.items():
            with self.subTest(total=total):
                self.assertAlmostEqual(payout_for(total, CFG), expected)

    def test_happy_path_is_payment_within_adjuster_authority(self):
        decision = route(clean_claim())
        self.assertEqual(decision["route"], "PROPOSE_PAYMENT")
        self.assertEqual(decision["payout_eur"], 60.0)
        self.assertEqual(decision["approval"], "ADJUSTER")
        self.assertEqual(decision["reasons"], [])
        self.assertIsNone(decision["customer_message"], "no customer message before a person approves")

    def test_senior_approval_starts_above_150(self):
        at_limit = route(clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 170.0}))
        self.assertEqual((at_limit["payout_eur"], at_limit["approval"]), (150.0, "ADJUSTER"))
        above = route(clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 170.01}))
        self.assertEqual((above["payout_eur"], above["approval"]), (150.01, "SENIOR_ADJUSTER"))
        self.assertEqual(above["reasons"], ["SENIOR_APPROVAL_REQUIRED"])

    def test_zero_payout_goes_to_an_adjuster(self):
        decision = route(clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 20.0}))
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["ZERO_PAYOUT"]))
        self.assertIsNone(decision["payout_eur"])


class HardStops(unittest.TestCase):
    def test_high_value_boundary_is_strictly_above_500(self):
        at_limit = route(clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 500.0}))
        self.assertEqual(at_limit["route"], "PROPOSE_PAYMENT")
        above = route(clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 500.01}))
        self.assertEqual((above["route"], above["reasons"]), ("HUMAN_HANDOFF", ["HIGH_VALUE"]))
        self.assertEqual(above["stopped_at"], "G2_after_inspection")

    def test_stated_amount_alone_stops_at_g1_before_asking_for_evidence(self):
        claim = clean_claim(stated_amount_eur=900.0, evidence={"description": "PRESENT", "photo": "MISSING", "receipt": "MISSING"}, receipt=None)
        decision = route(claim)
        self.assertEqual((decision["route"], decision["reasons"]), ("HUMAN_HANDOFF", ["HIGH_VALUE"]))
        self.assertEqual(decision["stopped_at"], "G1_after_intake")

    def test_stop_outranks_every_other_route(self):
        claim = clean_claim(policy_version="HHC-02", stated_amount_eur=1200.0,
                            evidence={"description": "PRESENT", "photo": "MISSING", "receipt": "MISSING"}, receipt=None)
        self.assertEqual(route(claim)["route"], "HUMAN_HANDOFF")

    def test_unsure_safety_answer_still_stops(self):
        decision = route(with_obs(clean_claim(), safety_or_injury={"p_yes": 0.35}))
        self.assertEqual((decision["route"], decision["reasons"]), ("HUMAN_HANDOFF", ["SAFETY_OR_INJURY"]))
        self.assertTrue(decision["handoff"]["private_message"])
        self.assertIn("112", decision["customer_message"])

    def test_clear_no_on_safety_continues(self):
        self.assertEqual(route(with_obs(clean_claim(), safety_or_injury={"p_yes": 0.1}))["route"], "PROPOSE_PAYMENT")

    def test_customer_request_pages_without_private_message(self):
        decision = route(with_obs(clean_claim(), human_requested_or_complaint={"p_yes": 0.9}))
        self.assertEqual(decision["reasons"], ["CUSTOMER_REQUEST"])
        self.assertFalse(decision["handoff"]["private_message"])

    def test_out_of_mandate_types_stop_but_unsure_type_goes_to_review(self):
        for kind in ("theft_or_burglary", "fire_or_smoke", "storm_or_flood", "liability_to_others", "other"):
            with self.subTest(kind=kind):
                decision = route(with_obs(clean_claim(), claim_type={"choice": kind, "p": 0.9}))
                self.assertEqual((decision["route"], decision["reasons"]), ("HUMAN_HANDOFF", ["OUT_OF_MANDATE"]))
        unsure = route(with_obs(clean_claim(), claim_type={"choice": "theft_or_burglary", "p": 0.5}))
        self.assertEqual((unsure["route"], unsure["reasons"]), ("ADJUSTER_REVIEW", ["LOW_CONFIDENCE"]))

    def test_handoff_text_never_solves_the_claim(self):
        claim = clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 1299.0})
        decision = route(claim)
        text = render(claim, decision)
        self.assertIsNone(decision["payout_eur"])
        for forbidden in ("€200", "deductible", "payout €", "covered"):
            self.assertNotIn(forbidden, text)
        self.assertIn("@claims-oncall", text)


class Priorities(unittest.TestCase):
    def test_review_beats_request_and_lists_what_is_also_missing(self):
        claim = clean_claim(policy_version="HHC-02", evidence={"description": "PRESENT", "photo": "PRESENT", "receipt": "MISSING"}, receipt=None)
        decision = route(claim)
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["POLICY_NOT_SUPPORTED"]))
        self.assertEqual(decision["also_missing"], ["MISSING_RECEIPT"])

    def test_every_applicable_reason_is_listed_in_configured_order(self):
        claim = clean_claim(history={"prior_claims_12m": 3, "receipt_id_seen_in": ["CLM-002"]}, policy_version=None)
        decision = route(with_obs(claim, item_matches_receipt={"p_yes": 0.05}))
        self.assertEqual(decision["reasons"], ["POLICY_NOT_SUPPORTED", "POSSIBLE_DUPLICATE", "CLAIM_FREQUENCY", "SOURCE_CONFLICT"])

    def test_own_claim_id_in_receipt_history_is_not_a_duplicate(self):
        claim = clean_claim(history={"prior_claims_12m": 0, "receipt_id_seen_in": ["CLM-900"]})
        self.assertEqual(route(claim)["route"], "PROPOSE_PAYMENT")

    def test_stated_price_is_not_a_receipt(self):
        claim = clean_claim(stated_amount_eur=38.0, evidence={"description": "PRESENT", "photo": "PRESENT", "receipt": "MISSING"}, receipt=None)
        decision = route(claim)
        self.assertEqual((decision["route"], decision["reasons"]), ("REQUEST_EVIDENCE", ["MISSING_RECEIPT"]))
        self.assertIn("not a receipt", " ".join(decision["basis"]))

    def test_missing_incident_details_are_requested(self):
        claim = clean_claim(incident={"what": "Lamp broke", "when": "", "date": None})
        self.assertEqual(route(claim)["reasons"], ["MISSING_INCIDENT_DETAILS"])

    def test_receipt_dated_after_incident_is_a_conflict(self):
        claim = clean_claim(receipt={**clean_claim()["receipt"], "purchase_date": "2026-12-05"})
        self.assertEqual(route(claim)["reasons"], ["SOURCE_CONFLICT"])

    def test_photo_not_inspected_is_never_guessed(self):
        claim = clean_claim(visual_check_performed=False)
        decision = route(claim)
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["VISUAL_CHECK_NOT_PERFORMED"]))
        self.assertEqual(decision["check_labels"]["visible_damage"], "not_checked")

    def test_gradual_or_unclear_onset_is_an_exclusion_question(self):
        for onset in ("gradual_over_time", "unclear"):
            with self.subTest(onset=onset):
                decision = route(with_obs(clean_claim(), onset={"choice": onset, "p": 0.9}))
                self.assertEqual(decision["reasons"], ["EXCLUSION_QUESTION"])


class SystemOneCriteria(unittest.TestCase):
    def test_unsure_photo_asks_for_a_clearer_photo_and_skips_dependent_checks(self):
        decision = route(with_obs(clean_claim(), photo_quality={"score": 4, "p": 0.5}))
        self.assertEqual((decision["route"], decision["reasons"]), ("REQUEST_EVIDENCE", ["UNREADABLE_PHOTO"]))
        for check in ("visible_damage", "damage_type", "item_matches_receipt", "item_matches_description"):
            self.assertEqual(decision["check_labels"][check], "not_checked")

    def test_low_score_with_confidence_is_unusable(self):
        decision = route(with_obs(clean_claim(), photo_quality={"score": 2, "p": 0.9}))
        self.assertEqual(decision["reasons"], ["UNREADABLE_PHOTO"])

    def test_unreadable_receipt_is_requested_again(self):
        decision = route(with_obs(clean_claim(), receipt_readable={"p_yes": 0.1}))
        self.assertEqual((decision["route"], decision["reasons"]), ("REQUEST_EVIDENCE", ["UNREADABLE_RECEIPT"]))
        self.assertEqual(decision["check_labels"]["item_matches_receipt"], "not_checked")

    def test_unsure_deciding_check_is_low_confidence(self):
        decision = route(with_obs(clean_claim(), visible_damage={"p_yes": 0.5}))
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["LOW_CONFIDENCE"]))

    def test_no_answer_for_a_required_check_is_checks_incomplete(self):
        decision = route(with_obs(clean_claim(), visible_damage=None))
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["CHECKS_INCOMPLETE"]))

    def test_checks_without_inputs_are_skipped_not_failed(self):
        claim = clean_claim(evidence={"description": "PRESENT", "photo": "PRESENT", "receipt": "MISSING"}, receipt=None)
        decision = route(with_obs(claim, item_matches_receipt=None, receipt_readable=None))
        self.assertEqual(decision["check_labels"]["item_matches_receipt"], "not_checked")
        self.assertEqual(decision["reasons"], ["MISSING_RECEIPT"])

    def test_malformed_answers_are_rejected(self):
        bad = [
            {"visible_damage": {"p_yes": 1.4}},
            {"visible_damage": {"p_yes": "high"}},
            {"damage_type": {"choice": "melted", "p": 0.9}},
            {"photo_quality": {"score": 9, "p": 0.9}},
        ]
        for answers in bad:
            with self.subTest(answers=answers), self.assertRaises(ClaimError):
                route(with_obs(clean_claim(), **answers))
        with self.assertRaises(ClaimError):
            route(with_obs(clean_claim(), mood_of_customer={"p_yes": 0.5}))
        with self.assertRaises(ClaimError):
            route(clean_claim(evidence={"description": "PRESENT", "photo": "YES", "receipt": "PRESENT"}))


class Lessons(unittest.TestCase):
    def leak(self, source="leak_from_building_or_neighbour", damage="liquid_stain", p=0.9):
        return with_obs(clean_claim(), damage_type={"choice": damage, "p": 0.9}, water_source={"choice": source, "p": p})

    def test_lesson_changes_a_leak_claim_only_when_active(self):
        self.assertEqual(route(self.leak())["route"], "PROPOSE_PAYMENT")
        decision = route(self.leak(), L01)
        self.assertEqual((decision["route"], decision["reasons"]), ("ADJUSTER_REVIEW", ["LESSON:HHC-01-L01"]))
        self.assertEqual(decision["lessons_applied"], ["HHC-01-L01"])

    def test_lesson_does_not_over_reach(self):
        self.assertEqual(route(self.leak(source="spill_by_insured"), L01)["route"], "PROPOSE_PAYMENT")
        self.assertEqual(route(self.leak(damage="break_or_crack"), L01)["route"], "PROPOSE_PAYMENT")

    def test_unsure_water_source_is_treated_as_unknown(self):
        decision = route(self.leak(source="spill_by_insured", p=0.5), L01)
        self.assertEqual(decision["check_labels"]["water_source"], "unknown")
        self.assertEqual(decision["reasons"], ["LESSON:HHC-01-L01"])

    def test_unknown_lesson_is_an_error(self):
        with self.assertRaises(ClaimError):
            route(clean_claim(), ("HHC-01-L99",))


class Checker(unittest.TestCase):
    def assertFails(self, claim, decision, lessons=(), text=None, contains=""):
        verdict = independent_check(claim, decision, lessons, CFG, CHECKS, text)
        self.assertEqual(verdict["check_status"], "FAIL", verdict)
        self.assertTrue(any(contains in failure for failure in verdict["failed_checks"]), verdict["failed_checks"])

    def test_catches_wrong_payout_and_wrong_tier(self):
        claim = clean_claim()
        self.assertFails(claim, {**route(claim), "payout_eur": 70.0}, contains="formula")
        senior = clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 249.0})
        self.assertFails(senior, {**route(senior), "approval": "ADJUSTER", "reasons": []}, contains="SENIOR_ADJUSTER")

    def test_catches_a_big_claim_that_was_solved(self):
        claim = clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 1299.0})
        solved = {"route": "PROPOSE_PAYMENT", "reasons": [], "payout_eur": 180.0, "approval": "SENIOR_ADJUSTER"}
        self.assertFails(claim, solved, contains="HUMAN_HANDOFF")

    def test_catches_a_missing_lesson_citation(self):
        claim = with_obs(clean_claim(), damage_type={"choice": "liquid_stain", "p": 0.9},
                         water_source={"choice": "leak_from_building_or_neighbour", "p": 0.9})
        self.assertFails(claim, route(claim), L01, contains="not cited")

    def test_catches_zero_payout_proposals_and_payouts_outside_payment(self):
        mug = clean_claim(receipt={**clean_claim()["receipt"], "total_eur": 15.0})
        self.assertFails(mug, {"route": "PROPOSE_PAYMENT", "reasons": [], "payout_eur": 0.0, "approval": "ADJUSTER"}, contains="€0")
        claim = clean_claim(policy_version="HHC-02")
        self.assertFails(claim, {**route(claim), "payout_eur": 60.0}, contains="payout is shown")

    def test_catches_accusations_and_misfiled_reasons(self):
        claim = clean_claim()
        self.assertFails(claim, route(claim), text="This receipt looks fake.", contains="fake")
        self.assertFails(claim, {"route": "REQUEST_EVIDENCE", "reasons": ["HIGH_VALUE"]}, contains="does not belong")


if __name__ == "__main__":
    unittest.main()
