# STAGE 1
## Project Structure and Skeleton Report
### AI-Based Fake Identity & Document Screening System

| Project Platform | Project Directory | Academic Year | Repository Link |
| :--- | :--- | :--- | :--- |
| **TrueID** | `DocShield` | 2026–2027 | [github.com/hiteshchoudhary4/trueid-document-screening](https://github.com/hiteshchoudhary4/trueid-document-screening.git) |

---

### 1. Introduction
This report documents the completion of **Stage 1 — Project Structure and Skeleton** for **TrueID**, an AI-based system for fake identity and document screening. Following the foundation established in Stage 0 (Environment Setup), Stage 1 establishes the canonical modular architecture, initializes the test specimen repository, configures clean version control excluding local virtual environments and build artifacts, and pushes the codebase to a secure collaborative remote repository.

---

### 2. Directory Layout & Architecture
In accordance with Section 3 of the *Project Workflow Guide* and the *TrueID Officer Dashboard* mockups, the project repository was structured to decouple document intake, algorithmic verification, forensics, user-interface orchestration, and persistent auditing:

```
DocShield/
|-- app/
|   |-- __init__.py           Package initialization marker
|   |-- main.py               FastAPI application entry point (orchestrator) [Planned]
|   |-- preprocess.py         Shared preprocessing & image quality gate [Stage 2]
|   |-- ocr_module.py         Module 1: OCR text & MRZ extraction [Stage 2]
|   |-- validation.py         Module 2: Rule-based & ICAO 9303 checksum checks [Stage 3]
|   |-- tampering.py          Module 3: Image forensics, CNN inference & Grad-CAM [Stage 4]
|   |-- face_verify.py        Module 4: Face detection & biometric verification [Stage 5]
|   |-- risk_engine.py        Calibrated fusion engine (Low/Medium/High/Inconclusive) [Stage 6]
|   |-- database.py           SQLite models for masked audit trail & watchlists [Stage 6]
|-- dashboard/
|   |-- .gitkeep              Folder placeholder
|   |-- streamlit_app.py      TrueID Officer Dashboard (Streamlit UI) [Stage 6]
|-- data/
|   |-- genuine/              Folder for authentic source templates (.gitkeep)
|   |-- tampered/             Folder for generated tampered document images (.gitkeep)
|   |-- realistic_test/       Hand-made realistic forgeries from team (.gitkeep)
|   |-- specimens_test/       Held-out test specimens (60 synthetic TD3 passport images)
|   |-- specimens_ground_truth.csv Ground-truth attributes for test specimens
|-- docs/
|   |-- .gitkeep              Documentation & architecture specifications
|-- tests/
|   |-- .gitkeep              Automated unit tests & benchmark scripts
|-- training/
|   |-- .gitkeep              Model training utilities
|   |-- generate_specimens.py Synthetic TD3 passport & MRZ specimen generator script
|   |-- model/                Trained model weights storage (.gitkeep)
|-- .gitignore                Version control exclusions
|-- README.md                 Project description, modules, and setup guide
|-- requirements.txt          Locked dependency specifications
```

---

### 3. Test Specimens and Generator Integration
To establish a rigorous, reproducible evaluation baseline free from personal identifiable information (PII), the initial test dataset was integrated into `data/`:

1. **Synthetic Generator (`training/generate_specimens.py`):**
   - Implements a standards-compliant ICAO Doc 9303 TD3 data-page generator producing 1400×980 pixel images.
   - Computes exact ICAO 7-3-1 modulo-10 check digits for passport number, date of birth, date of expiry, and the composite check digit.
   - Synthesizes realistic document design elements: dual guilloche background wave patterns, synthetic portrait avatars with randomized skin tones and hair, ghost secondary photographs, and semi-transparent `SPECIMEN` watermark overlays.
2. **Test Baseline Dataset (`data/specimens_test/`):**
   - 60 distinct passport specimen images (`specimen_001.jpg` through `specimen_060.jpg`) were placed in `data/specimens_test/`.
   - The corresponding structured metadata was verified and saved as `data/specimens_ground_truth.csv` (10,233 bytes, 60 records detailing passport number, name, DOB, issue, expiry, and MRZ lines 1 & 2).
   - These 60 specimens serve exclusively as held-out test data and will **never** be used in training sets.

---

### 4. Version Control, Sanitization & Remote Sync
1. **Repository Configuration:**
   - Git tracking was configured with `.gitignore` explicitly excluding:
     ```gitignore
     venv/
     __pycache__/
     *.pyc
     .ipynb_checkpoints/
     training/model/*.h5
     *.sqlite
     *.db
     ```
2. **History Sanitization:**
   - An initial commit containing virtual environment libraries was stripped and rebuilt using a clean orphan branch, reducing repository storage footprint by >1.4 GB while preserving the local `venv/` environment.
   - Garbage collection (`git gc --prune=now`) compressed the active repository to 77 tracked Git objects (9.19 MiB total pack size).
3. **Remote Collaboration Setup:**
   - Remote `origin` was linked to `https://github.com/hiteshchoudhary4/trueid-document-screening.git`.
   - The sanitized `main` branch was pushed upstream.
   - Access control and collaborator instructions were formulated to allow seamless onboarding of all team members.

---

### 5. Completion Status

| Milestone Item | Status | Verification Detail |
| :--- | :--- | :--- |
| Modular Folder Structure | **Completed** | `app`, `dashboard`, `data`, `docs`, `tests`, `training` created |
| Module File Placeholders | **Completed** | `app/__init__.py` and `.gitkeep` files placed across empty directories |
| 60 Test Specimens Staged | **Completed** | Verified: 60 `.jpg` files in `data/specimens_test/` + ground-truth CSV in `data/` |
| Specimen Generator Script | **Completed** | `training/generate_specimens.py` integrated |
| Requirements & README | **Completed** | `requirements.txt` frozen; comprehensive `README.md` committed |
| Git Sanitization & Remote Push | **Completed** | `main` branch pushed to GitHub repository; clean tree |

---

### 6. Handover to Next Steps (Stage 2 / Module 1 & 2)
With the repository architecture, test specimens, and collaborative remote established, the project is ready to proceed to:
1. **Realistic Forgery Intake (`data/realistic_test/`):** Placing any handcrafted forgery files received from team members into the realistic evaluation partition.
2. **Implementation of Preprocessing & OCR Quality Gate (`app/preprocess.py`):** Implementing perspective correction, deskewing, and blur/brightness thresholding.
3. **Implementation of Module 2 Validation (`app/validation.py`):** Implementing the deterministic ICAO 9303 check digit algorithms and visual-zone vs. MRZ cross-consistency verification.
