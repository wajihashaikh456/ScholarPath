import io
import re
import zipfile
from xml.etree import ElementTree

import fitz
from docx import Document
from PIL import Image
import pytesseract


MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".webp"}


def extract_document(filename: str, content: bytes) -> str:
    if len(content) > MAX_UPLOAD_BYTES:
        raise ValueError("File is larger than the 10 MB limit")
    suffix = "." + filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError("Upload a PDF, DOCX, PNG, JPG, or WEBP file")
    if suffix == ".pdf":
        with fitz.open(stream=content, filetype="pdf") as document:
            return "\n".join(page.get_text() for page in document)[:200_000]
    if suffix == ".docx":
        document = Document(io.BytesIO(content))
        return "\n".join(paragraph.text for paragraph in document.paragraphs)[:200_000]
    try:
        return pytesseract.image_to_string(Image.open(io.BytesIO(content)))[:200_000]
    except Exception as exc:
        raise ValueError("Image OCR is unavailable; install the Tesseract OCR application") from exc


def suggest_profile_fields(text: str) -> dict:
    suggestions: dict = {}
    patterns = {
        "email": r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "phone": r"(?:\+?\d[\d ()-]{7,}\d)",
    }
    for key, pattern in patterns.items():
        found = re.search(pattern, text)
        if found:
            suggestions[key] = found.group(0).strip()
    # Numeric degree scores are suggestions only and are never silently saved.
    gpa = re.search(r"(?:CGPA|GPA)\s*[:=-]?\s*(\d(?:\.\d{1,2})?)\s*(?:/|out of)\s*(\d(?:\.\d)?)", text, re.I)
    if gpa:
        suggestions["cgpa"] = {"value": float(gpa.group(1)), "scale": gpa.group(2)}
    graduation = re.search(r"(?:graduat(?:ed|ion)|degree awarded)[^\d]{0,20}(20\d{2})", text, re.I)
    if graduation:
        suggestions["graduation_year"] = int(graduation.group(1))
    return suggestions
