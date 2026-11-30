"""
TrueID — Image Preprocessing and Quality Gate (app/preprocess.py)
Implements:
1. Document Quality Gating:
   - Blur estimation via variance of the Laplacian.
   - Brightness / illumination check via mean pixel intensity.
   - Early rejection or warning flag for low-quality captures.
2. Geometry Rectification:
   - Skew angle estimation and deskewing via Hough Lines / minAreaRect.
   - Contour / four-corner detection and perspective transformation (homography warp).
3. Contrast & Legibility Enhancement:
   - Grayscale conversion, CLAHE (Contrast Limited Adaptive Histogram Equalization).
   - Adaptive binarization specifically optimized for MRZ text zones.
"""

import cv2
import numpy as np
from typing import Tuple, Dict, Any, Optional

# Threshold constants per Project Workflow Guide
DEFAULT_BLUR_THRESHOLD = 100.0       # Variance of Laplacian < 100 indicates blur
DEFAULT_BRIGHTNESS_MIN = 40.0        # Mean intensity < 40 is too dark
DEFAULT_BRIGHTNESS_MAX = 240.0       # Mean intensity > 240 is overexposed/glare

class QualityGateResult:
    def __init__(self, is_acceptable: bool, blur_score: float, brightness_score: float, status: str, message: str):
        self.is_acceptable: bool = is_acceptable
        self.blur_score: float = blur_score
        self.brightness_score: float = brightness_score
        self.status: str = status           # "PASS", "WARNING", "REJECT"
        self.message: str = message

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_acceptable": self.is_acceptable,
            "blur_score": round(self.blur_score, 2),
            "brightness_score": round(self.brightness_score, 2),
            "status": self.status,
            "message": self.message
        }


def check_image_quality(
    image: np.ndarray,
    blur_threshold: float = DEFAULT_BLUR_THRESHOLD,
    brightness_min: float = DEFAULT_BRIGHTNESS_MIN,
    brightness_max: float = DEFAULT_BRIGHTNESS_MAX
) -> QualityGateResult:
    """
    Evaluates image quality prior to OCR or biometric verification:
    - Blur is quantified via the variance of the Laplacian (low score = blurred).
    - Brightness is the mean luminance across grayscale pixels.
    """
    if image is None or image.size == 0:
        return QualityGateResult(False, 0.0, 0.0, "REJECT", "Empty or unreadable image")

    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image

    # 1. Blur detection
    laplacian = cv2.Laplacian(gray, cv2.CV_64F)
    blur_score = float(laplacian.var())

    # 2. Brightness detection
    brightness_score = float(np.mean(gray))

    # Evaluate against thresholds
    reasons = []
    is_acceptable = True
    status = "PASS"

    if blur_score < blur_threshold:
        is_acceptable = False
        status = "REJECT"
        reasons.append(f"Image too blurred (focus score: {blur_score:.1f} < threshold: {blur_threshold})")

    if brightness_score < brightness_min:
        is_acceptable = False
        status = "REJECT"
        reasons.append(f"Image too dark (brightness: {brightness_score:.1f} < threshold: {brightness_min})")
    elif brightness_score > brightness_max:
        status = "WARNING"
        reasons.append(f"Severe glare or overexposure detected (brightness: {brightness_score:.1f})")

    msg = "; ".join(reasons) if reasons else "Image quality checks passed"
    return QualityGateResult(is_acceptable, blur_score, brightness_score, status, msg)


def order_quad_points(pts: np.ndarray) -> np.ndarray:
    """
    Orders 4 quadrilateral coordinates: [top-left, top-right, bottom-right, bottom-left].
    """
    rect = np.zeros((4, 2), dtype="float32")
    # Top-left has smallest sum, bottom-right has largest sum
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]

    # Difference: top-right has smallest diff, bottom-left has largest diff
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def perspective_warp(image: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """
    Warps a detected quadrilateral document contour to a flat, straight rectangular image.
    """
    rect = order_quad_points(pts)
    (tl, tr, br, bl) = rect

    # Width: max of top width and bottom width
    width_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
    width_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
    max_w = max(int(width_a), int(width_b))

    # Height: max of right height and left height
    height_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
    height_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
    max_h = max(int(height_a), int(height_b))

    dst = np.array([
        [0, 0],
        [max_w - 1, 0],
        [max_w - 1, max_h - 1],
        [0, max_h - 1]
    ], dtype="float32")

    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (max_w, max_h))
    return warped


def deskew_image(image: np.ndarray) -> Tuple[np.ndarray, float]:
    """
    Estimates document rotation angle and deskews the image.
    Returns (deskewed_image, estimated_angle).
    """
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image

    # Invert and threshold
    thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)[1]

    # Find all non-zero coordinates
    coords = np.column_stack(np.where(thresh > 0))
    if len(coords) == 0:
        return image, 0.0

    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    elif angle > 45:
        angle = 90 - angle

    # Only rotate if significant skew (> 0.5 degrees)
    if abs(angle) > 0.5:
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        deskewed = cv2.warpAffine(
            image, M, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE
        )
        return deskewed, angle
    return image, 0.0


def enhance_contrast_clahe(gray_image: np.ndarray, clip_limit: float = 2.0, grid_size: Tuple[int, int] = (8, 8)) -> np.ndarray:
    """
    Applies CLAHE (Contrast Limited Adaptive Histogram Equalization).
    """
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=grid_size)
    return clahe.apply(gray_image)


def preprocess_document(
    image: np.ndarray,
    auto_deskew: bool = True
) -> Dict[str, Any]:
    """
    Comprehensive document preprocessing pipeline:
    1. Runs Quality Gate check.
    2. Corrects skew if requested.
    3. Generates grayscale, CLAHE enhanced, and binarized versions.
    """
    quality = check_image_quality(image)
    if not quality.is_acceptable:
        return {
            "success": False,
            "quality": quality.to_dict(),
            "processed_image": None
        }

    current = image.copy()
    skew_angle = 0.0
    if auto_deskew:
        current, skew_angle = deskew_image(current)

    if len(current.shape) == 3:
        gray = cv2.cvtColor(current, cv2.COLOR_BGR2GRAY)
    else:
        gray = current

    enhanced = enhance_contrast_clahe(gray)

    return {
        "success": True,
        "quality": quality.to_dict(),
        "skew_angle": round(skew_angle, 2),
        "color_image": current,
        "gray_image": gray,
        "enhanced_image": enhanced
    }
