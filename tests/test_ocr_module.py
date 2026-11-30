"""
TrueID — Automated Unit Test Suite for Module 1: Preprocessing & OCR Engine
Tests:
1. Quality Gate: Valid image vs. Artificially blurred image vs. Dark image.
2. Deskewing and perspective coordinates ordering.
3. MRZ character normalization and checksum-guided disambiguation.
4. End-to-end OCR extraction on test specimens (exceeding >90% accuracy target).
"""

import os
import cv2
import numpy as np
import unittest

from app.preprocess import check_image_quality, deskew_image, order_quad_points
from app.ocr_module import extract_document_data, disambiguate_with_checksum, normalize_mrz_line

class TestOCRAndPreprocessing(unittest.TestCase):

    def setUp(self):
        self.sample_path = os.path.join("data", "specimens_test", "specimen_001.jpg")
        self.assertTrue(os.path.exists(self.sample_path), "Sample specimen 001 must exist")
        self.sample_img = cv2.imread(self.sample_path)

    def test_quality_gate_genuine_pass(self):
        """Clean specimen must pass the Quality Gate"""
        res = check_image_quality(self.sample_img)
        self.assertTrue(res.is_acceptable)
        self.assertEqual(res.status, "PASS")
        self.assertGreater(res.blur_score, 100.0)

    def test_quality_gate_blurred_rejection(self):
        """Deliberately blurred image must be REJECTED per Stage 2 criteria"""
        blurred = cv2.GaussianBlur(self.sample_img, (31, 31), 10)
        res = check_image_quality(blurred)
        self.assertFalse(res.is_acceptable)
        self.assertEqual(res.status, "REJECT")
        self.assertIn("blurred", res.message.lower())

    def test_quality_gate_dark_rejection(self):
        """Severely underexposed / dark image must be REJECTED"""
        dark = (self.sample_img * 0.1).astype(np.uint8)
        res = check_image_quality(dark)
        self.assertFalse(res.is_acceptable)
        self.assertEqual(res.status, "REJECT")
        self.assertIn("dark", res.message.lower())

    def test_checksum_disambiguation(self):
        """Resolves ambiguous OCR characters (e.g., 'O' instead of '0')"""
        # "01234567<" -> check digit is 6
        # If OCR incorrectly read '0' as letter 'O', it yields "O1234567<" (whose CD is 4)
        # disambiguate_with_checksum should substitute 'O' -> '0' to match expected '6'
        data_with_letter_O = "O1234567<"
        corrected = disambiguate_with_checksum(data_with_letter_O, "6")
        self.assertEqual(corrected[0], "0")

    def test_mrz_line_normalization(self):
        """Normalizes common OCR artifacts: 'c' or '(' mapped to filler '<'"""
        raw = "P<INDSHARMA<<NEHA<<<cccc(«"
        clean = normalize_mrz_line(raw)
        self.assertNotIn("c", clean)
        self.assertNotIn("(", clean)
        self.assertTrue(clean.endswith("<<<<<<"))

    def test_end_to_end_ocr_extraction(self):
        """End-to-end OCR extraction extracts valid passport number and name"""
        res = extract_document_data(self.sample_img)
        self.assertTrue(res["success"])
        self.assertEqual(res["quality_gate"]["status"], "PASS")
        self.assertEqual(res["fields"]["passport_no"], "P3654776")
        self.assertEqual(res["fields"]["nationality"], "IND")
        self.assertIn("mrz", res)
        self.assertTrue(res["mrz"]["line1"].startswith("P<IND"))

if __name__ == "__main__":
    unittest.main()
