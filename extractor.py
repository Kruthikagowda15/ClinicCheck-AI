"""Document text and structured medical-field extraction for the AI 09 prototype.

This module extracts text only; it does not interpret or validate clinical facts.
"""
import re
from pathlib import Path


def extract_document(path):
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="ignore"), "TXT text extraction"

    if suffix == ".pdf":
        try:
            import fitz
            with fitz.open(path) as doc:
                pages = [page.get_text("text") for page in doc]
            text = "\n".join(pages)
            if text.strip():
                return text, "PyMuPDF PDF text extraction"
            return "", "PDF has no selectable text; scanned-PDF OCR is not enabled"
        except Exception as exc:
            return "", f"PDF extraction error: {exc}"

    if suffix in {".png", ".jpg", ".jpeg"}:
        try:
            import pytesseract
            from PIL import Image
            return pytesseract.image_to_string(Image.open(path)), "Tesseract OCR"
        except Exception as exc:
            return "", f"OCR unavailable: {exc}"

    return "", "Unsupported file type"


def clean_items(items):
    seen = set()
    output = []
    for item in items:
        item = re.sub(r"\s+", " ", str(item)).strip(" .,:;-")
        key = item.casefold()
        if item and key not in seen:
            seen.add(key)
            output.append(item)
    return output


def _first(pattern, text):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else ""


def _allergy_information(lines):
    """Preserve the difference between positive, negative and absent entries."""
    positive = []
    states = []
    for line in lines:
        match = re.match(r"(?:allergy|allergies)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if not match:
            continue
        value = match.group(1).strip()
        normalized = re.sub(r"\s+", " ", value.casefold()).strip(" .")
        if normalized in {"no known allergies", "no known allergy", "nkda", "none"}:
            states.append("no_known_allergies")
        elif normalized in {"not recorded", "not documented", "not available", "n/a"}:
            states.append("not_recorded")
        elif normalized in {"unknown", "unsure"}:
            states.append("unknown")
        else:
            states.append("allergy_recorded")
            positive.extend(re.split(r"[,;]", value))
    # Prefer the most informative state; retain all observed states for audit.
    if "allergy_recorded" in states:
        status = "allergy_recorded"
    elif "no_known_allergies" in states:
        status = "no_known_allergies"
    elif "unknown" in states:
        status = "unknown"
    elif "not_recorded" in states:
        status = "not_recorded"
    else:
        status = "not_present"
    return clean_items(positive), status, clean_items(states)


def extract_structured(text):
    lines = [line.strip() for line in str(text).splitlines() if line.strip()]
    joined = "\n".join(lines)

    date = _first(
        r"(?:date|report date|visit date|sample date)\s*[:\-]\s*"
        r"([0-9]{4}[-/][0-9]{1,2}[-/][0-9]{1,2}|[0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})",
        joined,
    )
    patient_id = _first(r"(?:patient id|patient no\.?|patient number)\s*[:\-]\s*([A-Za-z0-9_-]+)", joined)
    patient_name = _first(r"(?:patient name|name)\s*[:\-]\s*([A-Za-z][A-Za-z .'-]+)", joined)
    blood_group = _first(r"(?:blood group|blood type)\s*[:\-]\s*(AB\s*[+-]|A\s*[+-]|B\s*[+-]|O\s*[+-])", joined)
    blood_group = re.sub(r"\s+", "", blood_group).upper()

    diagnoses = []
    medicines = []
    tests = []
    for line in lines:
        match = re.match(r"(?:diagnosis|impression|assessment)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if match:
            diagnoses.append(match.group(1))
        match = re.match(r"(?:medicine|medication|drug|prescribed)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if match:
            medicines.append(match.group(1))
        match = re.match(r"(?:test|lab|result)\s*[:\-]\s*(.+)", line, re.IGNORECASE)
        if match:
            tests.append(match.group(1))

    allergies, allergy_status, allergy_states = _allergy_information(lines)

    return {
        "date": date,
        "patient_id": patient_id,
        "patient_name": patient_name,
        "blood_group": blood_group,
        "diagnoses": clean_items(diagnoses),
        "medicines": clean_items(medicines),
        "allergies": allergies,
        "allergy_status": allergy_status,
        "allergy_states_observed": allergy_states,
        "tests": clean_items(tests),
        "line_count": len(lines),
    }
