# STAGE 2 / MODULE 2
## Document Validation Engine Report
### AI-Based Fake Identity & Document Screening System

| Project Platform | Project Directory | Academic Year | Repository Link |
| :--- | :--- | :--- | :--- |
| **TrueID** | `DocShield` | 2026–2027 | [github.com/hiteshchoudhary4/trueid-document-screening](https://github.com/hiteshchoudhary4/trueid-document-screening.git) |

---

### 1. Executive Summary
This report documents the completion of **Module 2: Document Validation** (`app/validation.py`) and its automated verification suite (`tests/test_validation.py`) for the **TrueID** platform. In accordance with Section 5 of the *Project Workflow Guide* and ICAO Doc 9303 standards, Module 2 provides deterministic, rule-based mathematical validation that runs in milliseconds without requiring network access or external databases.

---

### 2. Implemented Capabilities in `app/validation.py`

1. **ICAO Doc 9303 Check Digit Engine:**
   - Implements the exact 7-3-1 repeating weighted sum modulo 10 algorithm:
     $$\text{Check Digit} = \left( \sum_{i=0}^{n-1} \text{value}(c_i) \times w_{i \pmod 3} \right) \pmod{10}$$
     where digits $0-9$ keep their value, filler $<$ maps to $0$, and letters $A-Z$ map to $10-35$.
   - Independent verification for:
     - Passport Number Check Digit
     - Date of Birth Check Digit
     - Date of Expiry Check Digit
     - Composite Check Digit (covering fields 0:10, 13:20, and 21:43 of MRZ Line 2).
2. **Format & National Standard Rules:**
   - Enforces TD3 standard 2-line $\times$ 44-character MRZ dimensions.
   - Validates Indian passport number syntax: `^[A-PR-WY][0-9]{7}$`.
3. **Temporal Logic Checks:**
   - Date of birth cannot be in the future ($\text{DOB} \le \text{Today}$).
   - Document validity check against current operating date ($\text{Expiry} \ge \text{Today}$).
   - Date sequence integrity ($\text{Expiry} > \text{DOB}$).
4. **Visual Zone (VIZ) vs. MRZ Cross-Agreement:**
   - Cross-checks printed visual fields against decoded MRZ fields (Passport Number, Date of Birth, Expiry Date, Surname, Given Name).
   - Any visual edit made without altering the MRZ (or vice-versa) is immediately flagged.
5. **Security Watchlist Lookup:**
   - Compares the extracted document number against an indexed security watchlist.

---

### 3. Verification & Unit Test Results (`tests/test_validation.py`)

The automated unit test suite executed 7 comprehensive test scenarios:

| Test Case | Objective / Scenario | Result |
| :--- | :--- | :---: |
| `test_icao_check_digit_calculation` | Mathematical verification of ICAO 7-3-1 modulo-10 algorithm | **PASS** |
| `test_genuine_specimens_ground_truth` | All 60 test specimens in `data/specimens_ground_truth.csv` pass all checks | **PASS** (60/60) |
| `test_scenario_2_altered_dob_check_digit_failure` | Scenario 2: Passport with edited DOB fails MRZ & composite check digits | **PASS** |
| `test_scenario_4_expired_document` | Scenario 4: Expired document is caught by date logic | **PASS** |
| `test_scenario_5_watchlist_match` | Scenario 5: Blacklisted passport number is detected | **PASS** |
| `test_mockup_page_1_viz_mrz_mismatch` | Mockup Page 1 Case: Printed DOB differs from MRZ DOB (11 Jan vs 15 Jan) | **PASS** |
| `test_invalid_mrz_dimensions` | Incomplete or corrupted MRZ lengths are rejected immediately | **PASS** |

**Execution Summary:** `Ran 7 tests in 0.029s — OK`

---

### 4. Codebase & Deliverables

- **Implementation:** `app/validation.py` (273 lines, fully typed, documented)
- **Unit Test Suite:** `tests/test_validation.py` (140 lines, automated)
- **Status:** Ready for integration with `app/main.py` and the officer dashboard.
