"""FastAPI entry point for the TrueID backend.

This file defines minimal placeholder endpoints that the frontend (Vaibhav) can call:

- **POST /tamper** – receives an uploaded image file, runs the tampering detection pipeline
  (`app.tampering.analyze_image`) and returns a JSON payload with the CNN confidence and
  paths to the generated ELA heat‑maps (saved under `static/`).
- **POST /face_verify** – receives a document image and a portrait image, runs the
  lightweight face verification stub (`app.face_verify.verify_face`) and returns a similarity score.
- **GET /dashboard-data** – stub returning an empty JSON; the real dashboard will fill this later.

The implementation deliberately avoids heavy dependencies – only `fastapi`, `uvicorn`,
`opencv-python`, and `numpy` are required (already in the virtual environment).
"""

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
import shutil
import os
import uuid
from pathlib import Path

app = FastAPI()

# Directory for temporary uploads and generated artefacts
BASE_DIR = Path(__file__).parent.parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)

@app.post("/tamper")
async def tamper_endpoint(image: UploadFile = File(...)):
    # Save uploaded image
    tmp_path = STATIC_DIR / f"{uuid.uuid4().hex}_{image.filename}"
    with tmp_path.open("wb") as f:
        shutil.copyfileobj(image.file, f)
    # Run analysis (import inside to avoid heavy import at start)
    try:
        from app.tampering import analyze_image
        result = analyze_image(str(tmp_path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    # Save ELA maps as PNG files for easy viewing
    ela_urls = {}
    for q, arr in result["ela_maps"].items():
        out_file = STATIC_DIR / f"{tmp_path.stem}_ela_{q}.png"
        # Convert BGR to RGB for PNG
        import cv2
        cv2.imwrite(str(out_file), arr)
        ela_urls[str(q)] = f"/static/{out_file.name}"
    # Clean up original upload (optional)
    tmp_path.unlink(missing_ok=True)
    return JSONResponse(content={
        "cnn_confidence": result["cnn_confidence"],
        "ela_maps": ela_urls,
        "noise_residual": f"/static/{tmp_path.stem}_noise.png"
    })

@app.post("/face_verify")
async def face_verify_endpoint(document: UploadFile = File(...), portrait: UploadFile = File(...)):
    doc_path = STATIC_DIR / f"{uuid.uuid4().hex}_{document.filename}"
    portrait_path = STATIC_DIR / f"{uuid.uuid4().hex}_{portrait.filename}"
    with doc_path.open("wb") as f:
        shutil.copyfileobj(document.file, f)
    with portrait_path.open("wb") as f:
        shutil.copyfileobj(pportrait.file, f)
    try:
        from app.face_verify import verify_face
        score = verify_face(str(doc_path), str(portrait_path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        doc_path.unlink(missing_ok=True)
        portrait_path.unlink(missing_ok=True)
    return {"face_similarity": score}

@app.get("/dashboard-data")
async def dashboard_data():
    # Placeholder – will be populated once all modules are complete
    return {"status": "placeholder"}
