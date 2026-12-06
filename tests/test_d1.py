"""The Liquid d1 client (engine/d1.py) with d1 faked: no network, no API key.

    python3 -m unittest discover -s tests -p test_d1.py
"""

import pathlib
import struct
import sys
import unittest
import zlib
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import helpers  # noqa: F401  (puts the repo on sys.path)

from engine import d1, load_checks

CHECKS = load_checks()


def tiny_png() -> bytes:
    """A valid 2x2 white PNG, built with the standard library."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    raw = b"".join(b"\x00" + b"\xff\xff\xff" * 2 for _ in range(2))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


class Questions(unittest.TestCase):
    def test_each_type_becomes_a_d1_question(self):
        self.assertEqual(d1.question(CHECKS["safety_or_injury"]),
                         {"type": "noul", "instructions": CHECKS["safety_or_injury"]["instructions"]})
        choice = d1.question(CHECKS["claim_type"])
        self.assertEqual(choice["type"], "choice")
        self.assertEqual(list(choice["criteria"]), CHECKS["claim_type"]["choices"], "every option, in order")
        self.assertTrue(all(len(text) > 15 for text in choice["criteria"].values()), "options carry descriptions")
        score = d1.question(CHECKS["photo_quality"])
        self.assertEqual((score["type"], len(score["criteria"])), ("score", 5))

    def test_thresholds_never_leave_our_side(self):
        for check_id, spec in CHECKS.items():
            with self.subTest(check=check_id):
                sent = repr(d1.question(spec))
                for value in ("yes_at_or_above", "no_at_or_below", "min_confidence", "on_yes", "on_unsure"):
                    self.assertNotIn(value, sent)

    def test_photo_and_receipt_inputs_come_from_requires(self):
        photo = {c for c, spec in CHECKS.items() if d1.needs_photo(spec)}
        self.assertEqual(photo, {"photo_quality", "visible_damage", "damage_type", "item_matches_receipt", "item_matches_description"})
        receipt = {c for c, spec in CHECKS.items() if d1.needs_receipt(spec)}
        self.assertEqual(receipt, {"receipt_readable", "item_matches_receipt"})


class Answers(unittest.TestCase):
    def test_noul_and_choice(self):
        self.assertEqual(d1.to_observation(CHECKS["safety_or_injury"], {"noul": 0.123456}), {"p_yes": 0.1235})
        self.assertEqual(d1.to_observation(CHECKS["claim_type"], {"choice": "theft_or_burglary", "confidence": 0.91}),
                         {"choice": "theft_or_burglary", "p": 0.91})

    def test_score_confidence_is_about_the_usable_threshold(self):
        # A clear photo splits its mass between levels 4 and 5: still confidently usable.
        answer = {"score": 3.5, "probabilities": {"0": 0.0, "1": 0.02, "2": 0.03, "3": 0.5, "4": 0.45}}
        self.assertEqual(d1.to_observation(CHECKS["photo_quality"], answer), {"score": 5, "p": 0.98})
        blurry = {"score": 0.6, "probabilities": {"0": 0.5, "1": 0.4, "2": 0.1, "3": 0.0, "4": 0.0}}
        self.assertEqual(d1.to_observation(CHECKS["photo_quality"], blurry), {"score": 2, "p": 0.9})

    def test_run_checks_labels_and_effects_with_our_criteria(self):
        fake = {"answers": {"safety_or_injury": {"noul": 0.35},
                            "claim_type": {"choice": "accidental_damage", "confidence": 0.9}},
                "usage": {"input_tokens": 321}}
        with mock.patch.object(d1, "ask", return_value=fake) as ask:
            out = d1.run_checks(["safety_or_injury", "claim_type"], {"customer_message": "The charger sparked."}, key="test")
        state, questions = ask.call_args.args[0], ask.call_args.args[1]
        self.assertEqual(state, {"customer_message": "The charger sparked."})
        self.assertEqual(set(questions), {"safety_or_injury", "claim_type"})
        self.assertEqual(out["answered_by"], "liquid_d1")
        self.assertEqual(out["answers"]["safety_or_injury"],
                         {"type": "Noul", "p_yes": 0.35, "label": "unsure", "effect": "HUMAN_HANDOFF:SAFETY_OR_INJURY"},
                         "unsure on safety stops: the low threshold is ours, not d1's")
        self.assertEqual(out["answers"]["claim_type"]["label"], "accidental_damage")
        self.assertIsNone(out["answers"]["claim_type"]["effect"])

    def test_unknown_checks_and_missing_answers_are_errors(self):
        with self.assertRaises(ValueError):
            d1.run_checks(["is_it_covered"], {}, key="test")
        with mock.patch.object(d1, "ask", return_value={"answers": {}}), self.assertRaises(d1.D1Error):
            d1.run_checks(["safety_or_injury"], {}, key="test")

    def test_no_key_is_a_d1_error_not_a_crash(self):
        with mock.patch.object(d1, "api_key", return_value=None), self.assertRaises(d1.D1Error):
            d1.ask({}, {"safety_or_injury": d1.question(CHECKS["safety_or_injury"])})


class Images(unittest.TestCase):
    def test_image_types_are_sniffed_from_bytes(self):
        self.assertEqual(d1.image_type(tiny_png()), ("image/png", ".png"))
        self.assertEqual(d1.image_type(b"\xff\xd8\xff\xe0rest"), ("image/jpeg", ".jpg"))
        self.assertIsNone(d1.image_type(b"%PDF-1.7"))

    def test_data_url(self):
        url = d1.image_data_url(tiny_png())
        self.assertRegex(url, r"^data:image/(png|jpeg);base64,[A-Za-z0-9+/=]+$")
        with self.assertRaises(d1.D1Error):
            d1.image_data_url(b"%PDF-1.7 not an image")


if __name__ == "__main__":
    unittest.main()
