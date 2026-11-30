# TrueID: AI-Based Fake Identity & Document Screening System

TrueID is an integrated, privacy-preserving document screening system designed to assist verification officers at border checkpoints, public service counters, and KYC gates in detecting fraudulent, altered, or impersonated identity documents.

## Core Modules

1. **Module 1 — Text Extraction & OCR (`app/ocr_module.py`)**
   - Preprocessing with perspective rectification, deskewing, and image quality gating (blur & illumination thresholding).
   - Dual-engine OCR (PP-OCR with Tesseract fallback) optimized for ICAO Doc 9303 Machine Readable Zone (MRZ) and visual inspection zones (VIZ).
   - Ambiguous character disambiguation using ICAO check digits.

2. **Module 2 — Rule-Based Standards Validation (`app/validation.py`)**
   - ICAO Doc 9303 TD3/TD1/TD2 mathematical checksum verification (7-3-1 modulo-10 algorithm for doc number, DOB, expiry, and composite check digit).
   - Cross-field consistency checks (VIZ vs. MRZ agreement, date sanity, minimum age logic).
   - Watchlist & blacklist lookup against indexed security records.

3. **Module 3 — Forensics & Deep-Learning Tampering Detection (`app/tampering.py`)**
   - Classical forensic baselines (Error Level Analysis across multiple quality factors, resampling traces, noise residual inconsistencies).
   - Fine-tuned deep CNN (Xception backbone) for manipulation detection.
   - Spatial explainability via Grad-CAM heatmaps localized to specific document zones (photo area, name field, dates, stamps).

4. **Module 4 — Biometric Face Verification (`app/face_verify.py`)**
   - MTCNN face detection and facial landmark alignment on both document photo and live webcam capture.
   - Deep metric embeddings (FaceNet / ArcFace) with data-driven FAR/FRR thresholding.

5. **Risk Scoring Engine & Officer Dashboard (`app/risk_engine.py`, `dashboard/streamlit_app.py`)**
   - Calibrated multi-modal risk score fusion with hard overrides for critical violations.
   - Support for `LOW`, `MEDIUM`, `HIGH`, and `INCONCLUSIVE` (demanding manual review) verdicts.
   - Privacy-first audit trail logging into SQLite without persistent raw biometric or document image retention.

## Getting Started

### Prerequisites
- Python 3.10+ (tested on Python 3.11)
- Tesseract OCR engine installed and added to PATH
- Git

### Installation
```bash
git clone https://github.com/hiteshchoudhary4/trueid-document-screening.git
cd trueid-document-screening

# Create and activate virtual environment
python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```
