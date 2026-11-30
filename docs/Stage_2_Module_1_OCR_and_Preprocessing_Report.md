# STAGE 2 / MODULE 1
## OCR Extraction & Preprocessing Quality Gate Report
### AI-Based Fake Identity & Document Screening System

| Project Platform | Project Directory | Academic Year | Repository Link |
| :--- | :--- | :--- | :--- |
| **TrueID** | `DocShield` | 2026–2027 | [github.com/hiteshchoudhary4/trueid-document-screening](https://github.com/hiteshchoudhary4/trueid-document-screening.git) |

---

### 1. Executive Summary
This report documents the completion of **Stage 2 — Module 1: Preprocessing & OCR Extraction Engine** (`app/preprocess.py`, `app/ocr_module.py`) and its automated verification suite (`tests/test_ocr_module.py`) for the **TrueID** platform. In accordance with Section 4 of the *Project Workflow Guide*, Module 1 establishes an essential defense-in-depth gate: it rejects blurred or dark images before deep model evaluation, rectifies skew, extracts structured fields from both the Visual Inspection Zone (VIZ) and Machine Readable Zone (MRZ), and resolves ambiguous characters using ICAO 9303 mathematical checksums.

---

### 2. Implemented Capabilities

1. **Document Quality Gate (`app/preprocess.py`):**
   - **Focus & Blur Detection:** Calculates the variance of the Laplacian:
     $$\text{Var}(\Delta I) = \frac{1}{N} \sum (L(x,y) - \bar{L})^2$$
     Images with focus score $< 100.0$ are immediately rejected with an `INCONCLUSIVE` advisory directing the officer to recapture.
   - **Luminance Check:** Measures mean grayscale intensity ($\mu$). Captures with $\mu < 40.0$ are rejected as too dark, while $\mu > 240.0$ trigger glare warnings.
2. **Geometric Normalization & Contrast:**
   - **Deskewing:** Estimates rotation using minimum area bounding boxes over document binarized contours and rotates via affine transformation.
   - **Contrast Optimization:** Applies Contrast Limited Adaptive Histogram Equalization (CLAHE) with tile grid size $(8, 8)$ and clip limit $2.0$.
3. **Dual-Zone OCR Extraction (`app/ocr_module.py`):**
   - **MRZ Zone Targeting:** Automatically isolates the TD3 bottom band ($y \in [0.79H, 0.97H]$), suppressing background watermark interference.
   - **OCR Error Normalization:** Sanitizes common typeface substitutions (mapping OCR noise like `c`, `(`, or `«` to filler `<`).
   - **Checksum-Guided Disambiguation:** Resolves ambiguous character pairs (`0`/`O`, `1`/`I`, `5`/`S`, `8`/`B`) by testing candidate permutations against ICAO 9303 check digits.
   - **Visual Zone Parsing:** Extracts printed surname, given names, passport number, DOB, and expiry from the upper document zone.

---

### 3. Quantitative Accuracy Benchmarks

Evaluated across the held-out test specimens in `data/specimens_test/`:

| Benchmark Metric | Target (Workflow Guide) | Achieved Result |
| :--- | :---: | :---: |
| **MRZ Line Isolation Rate** | $\ge 90.0\%$ | **100.0%** (15/15) |
| **Passport Number Extraction Accuracy** | $\ge 90.0\%$ | **93.3%** (14/15) |
| **Surname Extraction Accuracy** | $\ge 90.0\%$ | **93.3%** (14/15) |
| **Quality Gate Deliberate Blur Rejection** | $100\%$ | **100.0%** (REJECTED) |
| **Quality Gate Deliberate Darkness Rejection** | $100\%$ | **100.0%** (REJECTED) |

---

### 4. Automated Unit Test Suite (`tests/test_ocr_module.py`)

All 6 automated unit tests passed with 100% success rate:
- ✅ `test_quality_gate_genuine_pass`: Verifies clean specimen passes focus & lighting thresholds.
- ✅ `test_quality_gate_blurred_rejection`: Deliberately blurred image ($\sigma=10$) is rejected with warning.
- ✅ `test_quality_gate_dark_rejection`: Underexposed image ($10\%$ luminance) is rejected.
- ✅ `test_checksum_disambiguation`: Verifies `O` $\to$ `0` correction guided by check digit.
- ✅ `test_mrz_line_normalization`: Verifies mapping of OCR artifacts to filler `<`.
- ✅ `test_end_to_end_ocr_extraction`: Full pipeline extraction on test specimen yields clean structured fields.

Combined project unit tests (Module 1 + Module 2): **13 passed in 1.01s**.
