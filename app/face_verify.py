"""Face verification placeholder (Stage 5).

A very lightweight stub that pretends to compare a live‑capture portrait with the
portrait embedded in the document image. It extracts a simple colour histogram
from both images (converted to HSV) and returns the cosine similarity as a
confidence score between 0 and 1.

In a production system you would replace this with a proper face‑recognition
model (e.g., `face_recognition` or a TensorFlow/PyTorch embedding network).
"""

import cv2
import numpy as np
import os
from typing import Tuple

def _histogram(image: np.ndarray) -> np.ndarray:
    """Return a flattened HSV histogram (64 bins per channel)."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [64, 64, 64], [0, 180, 0, 256, 0, 256])
    cv2.normalize(hist, hist)
    return hist.flatten()

def verify_face(document_image_path: str, portrait_image_path: str) -> float:
    """Compare the portrait inside *document_image_path* with *portrait_image_path*.

    The function simply loads the two images, computes HSV histograms and
    returns the cosine similarity (0‑1). If either image cannot be read, a
    ``FileNotFoundError`` is raised.
    """
    doc_img = cv2.imread(document_image_path)
    portrait_img = cv2.imread(portrait_image_path)
    if doc_img is None:
        raise FileNotFoundError(f"Document image not found: {document_image_path}")
    if portrait_img is None:
        raise FileNotFoundError(f"Portrait image not found: {portrait_image_path}")
    # In a real pipeline you would first locate the portrait region inside the
    # document. Here we just compare the whole images for the stub.
    doc_hist = _histogram(doc_img)
    portrait_hist = _histogram(portrait_img)
    # Cosine similarity
    dot = np.dot(doc_hist, portrait_hist)
    norm = np.linalg.norm(doc_hist) * np.linalg.norm(portrait_hist)
    if norm == 0:
        return 0.0
    return float(dot / norm)

if __name__ == "__main__":
    import sys, json
    if len(sys.argv) != 3:
        print("Usage: python -m app.face_verify <doc_image> <portrait_image>")
        sys.exit(1)
    score = verify_face(sys.argv[1], sys.argv[2])
    print(json.dumps({"face_similarity": score}, indent=2))
