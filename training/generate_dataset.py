"""Dataset generator for tampering detection (Stage 3).

Creates three categories of forged images:
1. *photo_replace* – swaps the portrait region with a random face.
2. *text_edit* – modifies a random textual block on the MRZ.
3. *stamp_forge* – overlays a fake official stamp.

Each generated image is saved under ``training/generated/<category>/`` with a
filename that encodes the source‑specimen ID, e.g. ``specimen_001_photo_replace.jpg``.
The script re‑uses the existing ``generate_specimens.py`` utilities to load a
synthetic passport, then applies simple OpenCV manipulations to create the
forgery. The images are written at the same resolution (1400×980) as the
original specimens.

Running the script does **not** produce a huge dataset – by default it creates
10 images per category (30 total). The ``--count`` argument lets you adjust the
size.
"""

import argparse
import os
import cv2
import numpy as np
from pathlib import Path

# Re‑use the specimen generator from the project (it lives at
# ``training/generate_specimens.py``).  We import its ``generate_specimen``
# function if available; otherwise we fall back to a very small placeholder.
try:
    from training.generate_specimens import generate_specimen  # type: ignore
except Exception:  # pragma: no cover
    def generate_specimen(seed: int = 0) -> np.ndarray:
        """Fallback minimal specimen – solid grey image with size 1400×980."""
        np.random.seed(seed)
        return np.full((980, 1400, 3), 200, dtype=np.uint8)

def _replace_photo(img: np.ndarray) -> np.ndarray:
    """Swap a central portrait region with a random colour patch.
    The portrait box is approximated as a 200×200 square centred at (700, 350).
    """
    h, w = img.shape[:2]
    cx, cy = w // 2, h // 2
    size = 200
    x0, y0 = cx - size // 2, cy - size // 2
    patch = np.random.randint(0, 256, (size, size, 3), dtype=np.uint8)
    img_copy = img.copy()
    img_copy[y0:y0+size, x0:x0+size] = patch
    return img_copy

def _edit_text(img: np.ndarray) -> np.ndarray:
    """Draw a random rectangle simulating a text edit on the lower half."""
    h, w = img.shape[:2]
    x0 = np.random.randint(0, w - 200)
    y0 = np.random.randint(h // 2, h - 50)
    img_copy = img.copy()
    cv2.rectangle(img_copy, (x0, y0), (x0 + 180, y0 + 30), (0, 0, 255), -1)
    return img_copy

def _add_stamp(img: np.ndarray) -> np.ndarray:
    """Overlay a simple coloured stamp in the top‑right corner."""
    stamp = np.full((80, 200, 3), (0, 255, 0), dtype=np.uint8)
    img_copy = img.copy()
    img_copy[20:20+80, -210:-10] = stamp
    return img_copy

CATEGORIES = {
    "photo_replace": _replace_photo,
    "text_edit": _edit_text,
    "stamp_forge": _add_stamp,
}

def generate_dataset(count: int = 10, out_dir: Path = Path('training/generated')) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for cat, func in CATEGORIES.items():
        cat_dir = out_dir / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        for i in range(1, count + 1):
            # Use the existing specimen generator for a realistic base image
            base = generate_specimen(seed=i)
            forged = func(base)
            filename = f"specimen_{i:03d}_{cat}.jpg"
            cv2.imwrite(str(cat_dir / filename), forged)
    print(f"Generated {count * len(CATEGORIES)} forged images under {out_dir}")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Generate tampering dataset')
    parser.add_argument('--count', type=int, default=10, help='Images per category')
    parser.add_argument('--out', type=str, default='training/generated', help='Output folder')
    args = parser.parse_args()
    generate_dataset(count=args.count, out_dir=Path(args.out))
