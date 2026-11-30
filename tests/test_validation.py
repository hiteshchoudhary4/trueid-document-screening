"""
TrueID — Automated Unit Test Suite for Module 2: Document Validation Engine
Tests deterministic rules:
1. ICAO 9303 check digit calculation and verification (7-3-1 modulo 10).
2. Clean specimens from specimens_ground_truth.csv.
3. Edited date of birth (Scenario 2 from Project Workflow Guide).
4. Expired document (Scenario 4 from Project Workflow Guide).
5. Watchlist hit (Scenario 5 from Project Workflow Guide).
6. Cross-zone Visual Inspection Zone (VIZ) vs. MRZ mismatches (Mockup Page 1 case).
7. Invalid document type and bad character lengths.
"""

import os
import csv
import unittest
from datetime import date
from app.validation import DocumentValidator, calculate_check_digit, verify_check_digit

class TestDocumentValidation(unittest.TestCase):

    def setUp(self):
        self.validator = DocumentValidator(watchlist=["B5564891", "W9012345", "P9999999"])
        # Reference date matching capstone specimens (2026-11-01)
        self.ref_date = date(2026, 11, 1)

    def test_icao_check_digit_calculation(self):
        """Test standard ICAO 7-3-1 modulo-10 algorithm with known examples"""
        # Character values: A=10, 1=1, 2=2, etc.
        # "P1234567<" -> P(25)*7 + 1*3 + 2*1 + 3*7 + 4*3 + 5*1 + 6*7 + 7*3 + 0*1
        # = 175 + 3 + 2 + 21 + 12 + 5 + 42 + 21 + 0 = 281 -> modulo 10 = 1
        self.assertEqual(calculate_check_digit("P1234567<"), "1")
        self.assertTrue(verify_check_digit("P1234567<", "1"))
        self.assertFalse(verify_check_digit("P1234567<", "2"))

    def test_genuine_specimens_ground_truth(self):
        """Test all 60 baseline specimens from data/specimens_ground_truth.csv pass validation"""
        csv_path = os.path.join("data", "specimens_ground_truth.csv")
        self.assertTrue(os.path.exists(csv_path), "specimens_ground_truth.csv must exist")

        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                count += 1
                viz = {
                    "passport_no": row["passport_no"],
                    "surname": row["surname"],
                    "given": row["given"],
                    "dob": row["dob"],
                    "expiry": row["expiry"]
                }
                res = self.validator.validate_passport_td3(
                    row["mrz1"],
                    row["mrz2"],
                    viz_data=viz,
                    check_date=self.ref_date
                )
                self.assertTrue(
                    res.passed,
                    f"Specimen {row['id']} failed validation unexpectedly: {res.failures}"
                )
            self.assertEqual(count, 60, "Must validate all 60 specimens")

    def test_scenario_2_altered_dob_check_digit_failure(self):
        """Scenario 2: Passport with edited date of birth fails MRZ check digit"""
        # Real specimen MRZ line 2:
        # T5376518<8IND6204097M3508107<<<<<<<<<<<<<<02
        # Alter DOB from '620409' to '650409'
        mrz1 = "P<INDSHARMA<<RAHUL<<<<<<<<<<<<<<<<<<<<<<<<<<"
        mrz2_genuine = "T5376518<8IND6204097M3508107<<<<<<<<<<<<<<02"
        # Edit '620409' to '650409' (keep old check digit '7')
        mrz2_tampered = "T5376518<8IND6504097M3508107<<<<<<<<<<<<<<02"

        res = self.validator.validate_passport_td3(mrz1, mrz2_tampered, check_date=self.ref_date)
        self.assertFalse(res.passed, "Tampered DOB must fail validation")

        failed_checks = [f["check"] for f in res.failures]
        self.assertIn("MRZ_DOB_CHECKSUM", failed_checks)
        self.assertIn("MRZ_COMPOSITE_CHECKSUM", failed_checks)

    def test_scenario_4_expired_document(self):
        """Scenario 4: Expired document must be caught by date logic"""
        mrz1 = "P<INDGUPTA<<PRIYA<<<<<<<<<<<<<<<<<<<<<<<<<<<"
        # Expiry is 180520 (2018-05-20)
        # Check digit for '180520' is 1*7 + 8*3 + 0*1 + 5*7 + 2*3 + 0*1 = 7+24+0+35+6 = 72 -> 2
        mrz2_expired = "A1234567<1IND9001015F1805202<<<<<<<<<<<<<<06"

        res = self.validator.validate_passport_td3(mrz1, mrz2_expired, check_date=self.ref_date)
        self.assertFalse(res.passed, "Expired passport must fail")

        failed_checks = [f["check"] for f in res.failures]
        self.assertIn("DOCUMENT_NOT_EXPIRED", failed_checks)

    def test_scenario_5_watchlist_match(self):
        """Scenario 5: Document number in watchlist triggers alert"""
        # B5564891 is in the watchlist
        pno = "B5564891<"
        pno_cd = calculate_check_digit(pno)
        mrz1 = "P<INDKUMAR<<AMIT<<<<<<<<<<<<<<<<<<<<<<<<<<<<"
        # Valid DOB and Expiry for this test
        mrz2 = f"{pno}{pno_cd}IND9206153M3208157<<<<<<<<<<<<<<0"
        comp_cd = calculate_check_digit(mrz2[0:10] + mrz2[13:20] + mrz2[21:43])
        mrz2 = mrz2 + comp_cd

        res = self.validator.validate_passport_td3(mrz1, mrz2, check_date=self.ref_date)
        self.assertFalse(res.passed, "Watchlist passport must fail")

        failed_checks = [f["check"] for f in res.failures]
        self.assertIn("WATCHLIST_LOOKUP", failed_checks)

    def test_mockup_page_1_viz_mrz_mismatch(self):
        """Mockup Page 1 Case: Printed DOB differs from MRZ DOB (Visual: 11 JAN 1986 vs MRZ: 15 JAN 1986)"""
        mrz1 = "P<INDSHARMA<<NEHA<<<<<<<<<<<<<<<<<<<<<<<<<<<"
        # MRZ line 2 encodes DOB 860115 (15 Jan 1986)
        # Passport P3654776, expiry 330524
        mrz2 = "P3654776<1IND8601155F3305245<<<<<<<<<<<<<<04"
        viz_data = {
            "name": "NEHA SHARMA",
            "passport_no": "P3654776",
            "dob": "11 JAN 1986",  # Discrepancy! Visual is 11 Jan, MRZ is 15 Jan
            "expiry": "24 MAY 2033"
        }

        res = self.validator.validate_passport_td3(mrz1, mrz2, viz_data=viz_data, check_date=self.ref_date)
        self.assertFalse(res.passed, "VIZ-MRZ DOB discrepancy must be flagged")

        failed_checks = [f["check"] for f in res.failures]
        self.assertIn("VIZ_MRZ_DOB_MATCH", failed_checks)

    def test_invalid_mrz_dimensions(self):
        """Malformed or incomplete MRZ lines must be rejected immediately"""
        mrz1_short = "P<INDSHARMA<<NEHA"
        mrz2 = "P3654776<1IND8601155F3305245<<<<<<<<<<<<<<04"

        res = self.validator.validate_passport_td3(mrz1_short, mrz2, check_date=self.ref_date)
        self.assertFalse(res.passed)
        failed_checks = [f["check"] for f in res.failures]
        self.assertIn("MRZ_LENGTH", failed_checks)

if __name__ == "__main__":
    unittest.main()
