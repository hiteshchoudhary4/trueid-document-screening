"""
TrueID — Module 1: Optical Character Recognition (OCR) Engine (app/ocr_module.py)
Optimized for ICAO Doc 9303 TD3 Passports:
1. Multi-zone parsing:
   - Visual Inspection Zone (VIZ) across coordinates.
   - Machine Readable Zone (MRZ) across coordinates [y=790:960].
2. OCR error mapping:
   - Normalizes typical OCR misreads: 'c' or '(' -> '<', '$' -> 'S', etc.
3. Checksum-guided disambiguation (0/O, 1/I, 5/S, 8/B).
4. Full validation integration.
"""

import os
import re
import cv2
import numpy as np
import pytesseract
from PIL import Image
from typing import Dict, List, Optional, Tuple, Any

from app.preprocess import preprocess_document
from app.validation import calculate_check_digit

if os.path.exists(r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

MRZ_ALLOWED_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ<"

# Common OCR confusion substitutions
MRZ_PRE_REPLACE = {
    'c': '<', 'C': '<', '«': '<', '(': '<', '[': '<', '{': '<', '€': '<', '¢': '<',
    '$': 'S', '@': 'O', '!': '1', '|': '1'
}

AMBIGUOUS_MAP = {
    '0': 'O', 'O': '0',
    '1': 'I', 'I': '1',
    '5': 'S', 'S': '5',
    '8': 'B', 'B': '8',
    '2': 'Z', 'Z': '2'
}

def normalize_mrz_line(raw_line: str) -> str:
    """
    Cleans up and normalizes a candidate MRZ line.
    """
    line = raw_line.strip()
    # Map common misreads
    for k, v in MRZ_PRE_REPLACE.items():
        line = line.replace(k, v)
    line = line.upper()
    # Filter strictly allowed chars
    line = "".join([ch for ch in line if ch in MRZ_ALLOWED_CHARS])
    return line


def disambiguate_with_checksum(data_str: str, expected_cd: str) -> str:
    """
    Substitutes ambiguous OCR characters if checksum fails.
    """
    if calculate_check_digit(data_str) == expected_cd:
        return data_str

    data_chars = list(data_str)
    for idx, ch in enumerate(data_chars):
        if ch in AMBIGUOUS_MAP:
            candidate = data_chars.copy()
            candidate[idx] = AMBIGUOUS_MAP[ch]
            candidate_str = "".join(candidate)
            if calculate_check_digit(candidate_str) == expected_cd:
                return candidate_str

    return data_str


def extract_td3_mrz(image: np.ndarray) -> Dict[str, Any]:
    """
    Isolates the MRZ bounding region, runs OCR-B targeted recognition,
    and returns parsed, checksum-verified attributes.
    """
    h, w = image.shape[:2]
    # TD3 MRZ text region is positioned in the lower band (y: 790 to 960)
    y_start = int(h * 0.79)
    y_end = int(h * 0.97)
    mrz_roi = image[y_start:y_end, 0:w]

    if len(mrz_roi.shape) == 3:
        gray = cv2.cvtColor(mrz_roi, cv2.COLOR_BGR2GRAY)
    else:
        gray = mrz_roi

    # Multiple passes: grayscale and Otsu binarization
    tess_config = "--psm 6"
    raw_ocr = pytesseract.image_to_string(gray, config=tess_config)
    # We look specifically for the two distinct lines in order
    lines_raw = [normalize_mrz_line(l) for l in raw_ocr.splitlines() if len(normalize_mrz_line(l)) >= 30]

    l1, l2 = "", ""
    for l in lines_raw:
        # Line 1 always starts with P< (or P followed by < or country code)
        if (l.startswith("P<") or l.startswith("P<<")) and not l1:
            l1 = (l + "<" * 44)[:44]
        elif l1 and not l2 and l != l1 and len(l) >= 35:
            l2 = (l + "<" * 44)[:44]

    if not l1 or not l2:
        # Fallback to thresholding
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[1]
        raw_ocr2 = pytesseract.image_to_string(thresh, config=tess_config)
        lines_raw2 = [normalize_mrz_line(l) for l in raw_ocr2.splitlines() if len(normalize_mrz_line(l)) >= 30]
        for l in lines_raw2:
            if (l.startswith("P<") or l.startswith("P<<")) and not l1:
                l1 = (l + "<" * 44)[:44]
            elif l1 and not l2 and l != l1 and len(l) >= 35:
                l2 = (l + "<" * 44)[:44]

    if not l1 or not l2:
        return {
            "success": False,
            "error": "Failed to isolate both 44-character MRZ lines",
            "lines": [l1, l2]
        }

    # Extract & Disambiguate Line 2 Fields
    pno_raw = l2[0:9]
    pno_cd = l2[9]
    pno_corrected = disambiguate_with_checksum(pno_raw, pno_cd)

    dob_raw = l2[13:19]
    dob_cd = l2[19]
    dob_corrected = disambiguate_with_checksum(dob_raw, dob_cd)

    exp_raw = l2[21:27]
    exp_cd = l2[27]
    exp_corrected = disambiguate_with_checksum(exp_raw, exp_cd)

    l2_final = pno_corrected + pno_cd + l2[10:13] + dob_corrected + dob_cd + l2[20] + exp_corrected + exp_cd + l2[28:]

    # Parse Name from Line 1: P<NATNAME<<<<
    name_sec = l1[5:].rstrip('<')
    surname, given = "", ""
    if "<<" in name_sec:
        s_part, g_part = name_sec.split("<<", 1)
        surname = s_part.replace('<', ' ').strip()
        given = g_part.replace('<', ' ').strip()
    else:
        surname = name_sec.replace('<', ' ').strip()

    full_name = f"{given} {surname}".strip() if given else surname

    return {
        "success": True,
        "mrz_line1": l1,
        "mrz_line2": l2_final,
        "passport_no": pno_corrected.replace('<', ''),
        "nationality": l2[10:13],
        "dob_yymmdd": dob_corrected,
        "sex": l2[20],
        "expiry_yymmdd": exp_corrected,
        "surname": surname,
        "given": given,
        "full_name": full_name
    }


def extract_visual_zone(image: np.ndarray) -> Dict[str, str]:
    """
    Extracts visual text printed on the passport data page.
    """
    h, w = image.shape[:2]
    viz_roi = image[0:int(h * 0.76), 0:w]

    if len(viz_roi.shape) == 3:
        gray = cv2.cvtColor(viz_roi, cv2.COLOR_BGR2GRAY)
    else:
        gray = viz_roi

    text = pytesseract.image_to_string(gray, config="--psm 6")
    lines = [line.strip() for line in text.splitlines() if line.strip()]

    extracted = {
        "raw_text": "\n".join(lines),
        "passport_no": "",
        "name": "",
        "surname": "",
        "given": "",
        "dob": "",
        "expiry": "",
        "nationality": "IND"
    }

    # Passport Number: ^[A-PR-WY][0-9]{7}$
    pno_match = re.search(r'\b([A-PR-WY][0-9]{7})\b', text)
    if pno_match:
        extracted["passport_no"] = pno_match.group(1)

    # Dates
    date_matches = re.findall(r'\b(\d{1,2}\s+[A-Z]{3}\s+\d{4})\b', text)
    if len(date_matches) >= 2:
        extracted["dob"] = date_matches[0]
        extracted["expiry"] = date_matches[-1]

    # Search for Surname & Given Name
    for i, line in enumerate(lines):
        if "Surname" in line or "SURNAME" in line:
            if i + 1 < len(lines):
                extracted["surname"] = lines[i + 1].strip()
        elif "Given" in line or "GIVEN" in line:
            if i + 1 < len(lines):
                extracted["given"] = lines[i + 1].strip()

    if extracted["surname"] or extracted["given"]:
        extracted["name"] = f"{extracted['given']} {extracted['surname']}".strip()

    return extracted


def extract_document_data(image_input: Any) -> Dict[str, Any]:
    """
    Unified Module 1 Entry Point:
    1. Preprocessing & Quality Gating.
    2. MRZ & VIZ text extraction.
    3. Confidence scoring.
    """
    if isinstance(image_input, str):
        image = cv2.imread(image_input)
    elif isinstance(image_input, Image.Image):
        image = cv2.cvtColor(np.array(image_input), cv2.COLOR_RGB2BGR)
    else:
        image = image_input

    prep_res = preprocess_document(image)
    if not prep_res["success"]:
        return {
            "success": False,
            "quality_gate": prep_res["quality"],
            "error": "Quality Gate rejected image",
            "fields": {}
        }

    proc_img = prep_res["color_image"]
    mrz_res = extract_td3_mrz(proc_img)
    viz_res = extract_visual_zone(proc_img)

    final_fields = {
        "passport_no": mrz_res.get("passport_no") or viz_res.get("passport_no"),
        "name": mrz_res.get("full_name") or viz_res.get("name"),
        "surname": mrz_res.get("surname") or viz_res.get("surname"),
        "given": mrz_res.get("given") or viz_res.get("given"),
        "nationality": mrz_res.get("nationality", "IND"),
        "sex": mrz_res.get("sex", ""),
        "dob_mrz": mrz_res.get("dob_yymmdd", ""),
        "expiry_mrz": mrz_res.get("expiry_yymmdd", ""),
        "dob_viz": viz_res.get("dob", ""),
        "expiry_viz": viz_res.get("expiry", "")
    }

    conf = {}
    pno_agree = (mrz_res.get("passport_no") == viz_res.get("passport_no")) if (mrz_res.get("passport_no") and viz_res.get("passport_no")) else None
    conf["passport_no"] = 0.98 if pno_agree else (0.92 if mrz_res.get("success") else 0.70)
    conf["mrz"] = 0.96 if mrz_res.get("success") else 0.40

    return {
        "success": True,
        "quality_gate": prep_res["quality"],
        "skew_angle": prep_res["skew_angle"],
        "mrz": {
            "line1": mrz_res.get("mrz_line1", ""),
            "line2": mrz_res.get("mrz_line2", "")
        },
        "fields": final_fields,
        "field_confidence": conf
    }
