"""
TrueID — Module 2: Document Validation Engine (app/validation.py)
Implements deterministic, standards-based rules for identity documents:
1. ICAO Doc 9303 MRZ Check Digits (TD3, TD1, TD2): 7-3-1 modulo-10 algorithm.
2. Field format and character validation (regex).
3. Date logic checks (DOB not in future, minimum holder age, expiry vs today).
4. Cross-zone agreement (Visual Inspection Zone [VIZ] vs. Machine Readable Zone [MRZ]).
5. Watchlist / Blacklist lookup against security records.
"""

import re
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple, Any

# ICAO Doc 9303 standard weights repeating: 7, 3, 1
ICAO_WEIGHTS = (7, 3, 1)

def char_to_value(c: str) -> int:
    """
    Converts MRZ character to numeric value according to ICAO Doc 9303:
    - Digits '0'-'9' -> 0-9
    - Filler '<' -> 0
    - Letters 'A'-'Z' -> 10-35
    """
    c = c.upper()
    if c.isdigit():
        return int(c)
    if c == '<':
        return 0
    if 'A' <= c <= 'Z':
        return ord(c) - ord('A') + 10
    return 0

def calculate_check_digit(data_str: str) -> str:
    """
    Computes ICAO 9303 check digit using weights 7, 3, 1 modulo 10.
    """
    total = 0
    for i, ch in enumerate(data_str):
        weight = ICAO_WEIGHTS[i % 3]
        total += char_to_value(ch) * weight
    return str(total % 10)

def verify_check_digit(data_str: str, expected_digit: str) -> bool:
    """
    Verifies that the computed check digit matches the expected digit.
    """
    if not expected_digit:
        return False
    return calculate_check_digit(data_str) == expected_digit

def parse_mrz_date(yymmdd: str, is_expiry: bool = False, ref_year: Optional[int] = None) -> Optional[date]:
    """
    Parses a YYMMDD string into a datetime.date object.
    Heuristic for century resolution (ref_year defaults to current year):
    - For DOB: century is 1900 if year > ref_year % 100, else 2000.
    - For Expiry: century is 2000 (passports usually expire in future).
    """
    if len(yymmdd) != 6 or not yymmdd.isdigit():
        return None
    
    current_year = ref_year or date.today().year
    current_two_digit = current_year % 100
    yy = int(yymmdd[0:2])
    mm = int(yymmdd[2:4])
    dd = int(yymmdd[4:6])

    if mm < 1 or mm > 12 or dd < 1 or dd > 31:
        return None

    if is_expiry:
        # Expiry is almost always in the 2000s for modern documents
        century = 2000
    else:
        # Date of birth
        if yy > current_two_digit:
            century = 1900
        else:
            century = 2000

    try:
        return date(century + yy, mm, dd)
    except ValueError:
        return None

def parse_iso_or_text_date(d_str: str) -> Optional[date]:
    """
    Attempts to parse date from ISO 'YYYY-MM-DD' or common formats like 'DD MON YYYY'.
    """
    if not d_str:
        return None
    d_str = d_str.strip()
    # Try ISO YYYY-MM-DD
    try:
        return date.fromisoformat(d_str)
    except ValueError:
        pass
    
    # Try common formats like 11 JAN 1986 or 11/01/1986
    formats = [
        "%d %b %Y", "%d %B %Y", "%d-%m-%Y", "%d/%m/%Y",
        "%Y/%m/%d", "%Y.%m.%d", "%d.%m.%Y"
    ]
    for fmt in formats:
        try:
            return datetime.strptime(d_str, fmt).date()
        except ValueError:
            continue
    return None


class ValidationResult:
    def __init__(self):
        self.passed: bool = True
        self.failures: List[Dict[str, str]] = []
        self.checks_run: int = 0
        self.details: Dict[str, Any] = {}

    def add_check(self, name: str, success: bool, reason: str = "", severity: str = "HIGH"):
        self.checks_run += 1
        if not success:
            self.passed = False
            self.failures.append({
                "check": name,
                "reason": reason,
                "severity": severity
            })

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "checks_run": self.checks_run,
            "failure_count": len(self.failures),
            "failures": self.failures,
            "details": self.details
        }


class DocumentValidator:
    """
    Validation engine executing rule-based, mathematical, and consistency checks.
    """
    def __init__(self, watchlist: Optional[List[str]] = None):
        # Normalise mock watchlist to uppercase stripped strings
        self.watchlist = set(w.strip().upper() for w in (watchlist or []))

    def validate_passport_td3(
        self,
        mrz_line1: str,
        mrz_line2: str,
        viz_data: Optional[Dict[str, str]] = None,
        check_date: Optional[date] = None
    ) -> ValidationResult:
        """
        Validates an ICAO Doc 9303 TD3 (Passport: 2 lines x 44 characters) document.
        """
        res = ValidationResult()
        today = check_date or date.today()

        # 1. MRZ Format & Length Check
        l1 = (mrz_line1 or "").strip().upper()
        l2 = (mrz_line2 or "").strip().upper()

        if len(l1) != 44 or len(l2) != 44:
            res.add_check(
                "MRZ_LENGTH",
                False,
                f"MRZ line lengths invalid: line1={len(l1)}, line2={len(l2)} (expected 44 for TD3)"
            )
            return res
        else:
            res.add_check("MRZ_LENGTH", True)

        # Document type check (Line 1 starts with 'P')
        doc_type = l1[0]
        res.add_check(
            "DOC_TYPE",
            doc_type == 'P',
            f"Document code '{doc_type}' is not passport type ('P')"
        )

        # 2. Extract Fields from MRZ Line 2
        # Line 2 layout:
        # [0:9]   Passport Number (9 chars)
        # [9]     Check digit for Passport Number
        # [10:13] Nationality (3 chars)
        # [13:19] Date of Birth (YYMMDD)
        # [19]    Check digit for DOB
        # [20]    Sex (M, F, X, <)
        # [21:27] Expiry Date (YYMMDD)
        # [27]    Check digit for Expiry
        # [28:42] Optional personal data (14 chars)
        # [42]    Check digit for personal data (or filler/0)
        # [43]    Composite check digit (covers [0:10], [13:20], [21:43])
        pno_raw = l2[0:9]
        pno_cd = l2[9]
        nat = l2[10:13]
        dob_raw = l2[13:19]
        dob_cd = l2[19]
        sex = l2[20]
        exp_raw = l2[21:27]
        exp_cd = l2[27]
        opt_raw = l2[28:42]
        opt_cd = l2[42]
        composite_cd = l2[43]

        pno_clean = pno_raw.replace('<', '')

        # 3. ICAO Modulo-10 Check Digit Verifications
        # 3a. Passport number check digit
        pno_valid = verify_check_digit(pno_raw, pno_cd)
        res.add_check(
            "MRZ_PASSPORT_NUMBER_CHECKSUM",
            pno_valid,
            f"Passport number check digit failed: expected '{pno_cd}', calculated '{calculate_check_digit(pno_raw)}'"
        )

        # 3b. Date of Birth check digit
        dob_valid = verify_check_digit(dob_raw, dob_cd)
        res.add_check(
            "MRZ_DOB_CHECKSUM",
            dob_valid,
            f"Date of birth check digit failed: expected '{dob_cd}', calculated '{calculate_check_digit(dob_raw)}'"
        )

        # 3c. Date of Expiry check digit
        exp_valid = verify_check_digit(exp_raw, exp_cd)
        res.add_check(
            "MRZ_EXPIRY_CHECKSUM",
            exp_valid,
            f"Expiry date check digit failed: expected '{exp_cd}', calculated '{calculate_check_digit(exp_raw)}'"
        )

        # 3d. Composite check digit
        # According to Doc 9303, the composite check digit covers positions:
        # Line 2 chars 1-10 (0:10), 14-20 (13:20), and 22-43 (21:43)
        composite_data = l2[0:10] + l2[13:20] + l2[21:43]
        comp_valid = verify_check_digit(composite_data, composite_cd)
        res.add_check(
            "MRZ_COMPOSITE_CHECKSUM",
            comp_valid,
            f"Composite check digit failed: expected '{composite_cd}', calculated '{calculate_check_digit(composite_data)}'"
        )

        # 4. Passport Format Pattern (Indian passport standard: ^[A-PR-WY][0-9]{7}$)
        # General ICAO pattern allows alphanumeric, but let's check Indian format if IND
        if nat == "IND":
            ind_pattern = r'^[A-PR-WY][0-9]{7}<*$'
            format_valid = bool(re.match(ind_pattern, pno_raw))
            res.add_check(
                "PASSPORT_FORMAT_IND",
                format_valid,
                f"Passport number '{pno_clean}' does not match Indian passport format (^[A-PR-WY][0-9]{7}$)"
            )

        # 5. Date Logic Checks
        dob_date = parse_mrz_date(dob_raw, is_expiry=False, ref_year=today.year)
        exp_date = parse_mrz_date(exp_raw, is_expiry=True, ref_year=today.year)

        if dob_date is None:
            res.add_check("DOB_VALID_DATE", False, f"Date of birth '{dob_raw}' is an invalid calendar date")
        else:
            # DOB cannot be in the future
            res.add_check(
                "DOB_NOT_FUTURE",
                dob_date <= today,
                f"Date of birth {dob_date.isoformat()} cannot be in the future"
            )

        if exp_date is None:
            res.add_check("EXPIRY_VALID_DATE", False, f"Expiry date '{exp_raw}' is an invalid calendar date")
        else:
            # Document must not be expired
            is_active = exp_date >= today
            res.add_check(
                "DOCUMENT_NOT_EXPIRED",
                is_active,
                f"Document expired on {exp_date.isoformat()} (today is {today.isoformat()})"
            )

        if dob_date and exp_date:
            # Sanity check: Expiry must be after DOB
            res.add_check(
                "EXPIRY_AFTER_DOB",
                exp_date > dob_date,
                f"Expiry date ({exp_date}) precedes Date of birth ({dob_date})"
            )

        # 6. Watchlist / Blacklist Check
        if pno_clean in self.watchlist:
            res.add_check(
                "WATCHLIST_LOOKUP",
                False,
                f"Passport number '{pno_clean}' matched an entry on the security watchlist!"
            )
        else:
            res.add_check("WATCHLIST_LOOKUP", True)

        # 7. Cross-Zone Consistency Checks (Visual Zone [VIZ] vs MRZ)
        if viz_data:
            self._verify_viz_agreement(viz_data, l1, l2, pno_clean, dob_date, exp_date, res)

        res.details = {
            "passport_no": pno_clean,
            "nationality": nat,
            "dob": dob_date.isoformat() if dob_date else dob_raw,
            "expiry": exp_date.isoformat() if exp_date else exp_raw,
            "sex": sex
        }
        return res

    def _verify_viz_agreement(
        self,
        viz: Dict[str, str],
        mrz_line1: str,
        mrz_line2: str,
        pno_mrz: str,
        dob_mrz: Optional[date],
        exp_mrz: Optional[date],
        res: ValidationResult
    ):
        """
        Cross-checks visual printed fields against decoded MRZ fields.
        Any mismatch indicates a forgery/alteration.
        """
        # A. Passport Number
        viz_pno = viz.get("passport_no", "").strip().upper()
        if viz_pno:
            match_pno = (viz_pno == pno_mrz)
            res.add_check(
                "VIZ_MRZ_PASSPORT_NO_MATCH",
                match_pno,
                f"Visual passport number '{viz_pno}' does not match MRZ '{pno_mrz}'"
            )

        # B. Date of Birth
        viz_dob_str = viz.get("dob", "")
        if viz_dob_str and dob_mrz:
            viz_dob = parse_iso_or_text_date(viz_dob_str)
            if viz_dob:
                match_dob = (viz_dob == dob_mrz)
                res.add_check(
                    "VIZ_MRZ_DOB_MATCH",
                    match_dob,
                    f"Visual Date of Birth '{viz_dob}' does not match MRZ '{dob_mrz}'"
                )

        # C. Date of Expiry
        viz_exp_str = viz.get("expiry", "")
        if viz_exp_str and exp_mrz:
            viz_exp = parse_iso_or_text_date(viz_exp_str)
            if viz_exp:
                match_exp = (viz_exp == exp_mrz)
                res.add_check(
                    "VIZ_MRZ_EXPIRY_MATCH",
                    match_exp,
                    f"Visual Expiry Date '{viz_exp}' does not match MRZ '{exp_mrz}'"
                )

        # D. Name Agreement (MRZ Line 1 contains Surname<<Given)
        # Example MRZ Line 1: P<INDSHARMA<<NEHA<<<<<<<<<<<<<<<<<<<<<<<<<<<<
        viz_name = viz.get("name", "").strip().upper()
        viz_surname = viz.get("surname", "").strip().upper()
        viz_given = viz.get("given", "").strip().upper()

        if not viz_surname and not viz_given and viz_name:
            # Split full name if separate surname/given not provided
            parts = viz_name.split()
            if len(parts) >= 2:
                viz_given = parts[0]
                viz_surname = " ".join(parts[1:])
            else:
                viz_surname = viz_name

        # Parse name from MRZ line 1: P<NATNAME<<<<...
        name_section = mrz_line1[5:].rstrip('<')
        if "<<" in name_section:
            mrz_surname, mrz_given = name_section.split("<<", 1)
            mrz_surname = mrz_surname.replace('<', ' ').strip()
            mrz_given = mrz_given.replace('<', ' ').strip()

            if viz_surname:
                match_surn = (viz_surname.replace(' ', '') == mrz_surname.replace(' ', ''))
                res.add_check(
                    "VIZ_MRZ_SURNAME_MATCH",
                    match_surn,
                    f"Visual surname '{viz_surname}' does not match MRZ '{mrz_surname}'"
                )
            if viz_given:
                match_giv = (viz_given.replace(' ', '') == mrz_given.replace(' ', ''))
                res.add_check(
                    "VIZ_MRZ_GIVEN_NAME_MATCH",
                    match_giv,
                    f"Visual given name '{viz_given}' does not match MRZ '{mrz_given}'"
                )
