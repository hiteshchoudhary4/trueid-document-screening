"""Tampering detection module (Stage 4).

Provides three classic forensic analyses:
1. Error Level Analysis (ELA) at three JPEG quality levels (70, 85, 95).
2. Noise‑residual extraction (wavelet‑based).
3. A stub Convolutional Neural Network that returns a confidence score.

All functions are pure‑Python and depend only on ``opencv-python`` and ``numpy``.
The ``analyze_image`` helper runs the three analyses and returns a dict:
```
{
    "ela_maps": {"70": <np.ndarray>, "85": <np.ndarray>, "95": <np.ndarray>},
    "noise_residual": <np.ndarray>,
    "cnn_confidence": float,
}
```
The maps are normalised to ``[0, 255]`` uint8 for easy visualisation.
"""

import cv2
import numpy as np
import os
from typing import Dict, Any

def _encode_decode(img: np.ndarray, quality: int) -> np.ndarray:
    """Encode ``img`` to JPEG with the given ``quality`` and decode back.
    Returns the decoded image as ``np.ndarray``.
    """
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    _, buffer = cv2.imencode('.jpg', img, encode_param)
    dec_img = cv2.imdecode(np.frombuffer(buffer.tobytes(), np.uint8), cv2.IMREAD_COLOR)
    return dec_img

def compute_ela(image_path: str, qualities: tuple = (70, 85, 95)) -> Dict[int, np.ndarray]:
    """Perform Error Level Analysis (ELA).

    For each JPEG ``quality`` the image is saved and re‑loaded; the absolute
    difference between the original and the recompressed version highlights
    regions that were edited after the original compression.

    Returns a mapping ``quality -> ela_map`` where the map is a ``uint8``
    image scaled to 0‑255 for visualisation.
    """
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Image not found: {image_path}")
    ela_maps = {}
    for q in qualities:
        recompressed = _encode_decode(img, q)
        diff = cv2.absdiff(img, recompressed)
        # Scale the diff for visibility – multiply by a factor based on max diff
        max_diff = diff.max()
        if max_diff == 0:
            scale = 1
        else:
            scale = 255.0 / max_diff
        ela = (diff * scale).clip(0, 255).astype(np.uint8)
        ela_maps[q] = ela
    return ela_maps

def noise_residual(image_path: str) -> np.ndarray:
    """Extract a simple noise residual using a high‑pass filter.

    A 3×3 Laplacian kernel acts as a high‑pass filter; the absolute result is
    returned as a grayscale ``uint8`` image.
    """
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise FileNotFoundError(f"Image not found: {image_path}")
    lap = cv2.Laplacian(img, cv2.CV_64F)
    residual = np.abs(lap).clip(0, 255).astype(np.uint8)
    return residual

def cnn_stub_predict(image_path: str) -> float:
    """Placeholder CNN prediction.

    In a real system a trained model would be loaded; here we simply return a
    deterministic pseudo‑random confidence based on the file name hash so the
    output is reproducible across runs.
    """
    seed = sum(ord(c) for c in os.path.basename(image_path)) % 1000
    np.random.seed(seed)
    return float(np.random.rand())

def analyze_image(image_path: str) -> Dict[str, Any]:
    """Run the full tampering pipeline on ``image_path``.

    Returns a dictionary with ELA maps, noise residual and the CNN confidence.
    """
    ela = compute_ela(image_path)
    noise = noise_residual(image_path)
    cnn_conf = cnn_stub_predict(image_path)
    return {"ela_maps": ela, "noise_residual": noise, "cnn_confidence": cnn_conf}

if __name__ == "__main__":
    import json, sys
    if len(sys.argv) != 2:
        print("Usage: python -m app.tampering <image_path>")
        sys.exit(1)
    result = analyze_image(sys.argv[1])
    # Convert numpy arrays to simple shapes for JSON printing
    printable = {
        "ela_maps": {str(k): v.shape for k, v in result["ela_maps"].items()},
        "noise_residual_shape": result["noise_residual"].shape,
        "cnn_confidence": result["cnn_confidence"],
    }
    print(json.dumps(printable, indent=2))
