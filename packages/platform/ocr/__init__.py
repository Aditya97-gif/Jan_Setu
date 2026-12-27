"""
Jan Setu · OCR Adapter
───────────────────────
Text extraction from PDFs and images.
Mock mode: returns fixture text. Real mode: Tesseract / cloud OCR.
"""
from __future__ import annotations

import os


class OCRAdapter:
    """Extract text from document files."""

    _MOCK_TEXT = """STATE SCHOLARSHIP SCHEME 2026
Notification No. ED/SCH/2026/001
Ministry of Education, Government of India

1. INTRODUCTION
This scheme provides financial assistance to students from SC/ST/OBC categories
pursuing post-matric education. Students with annual family income below ₹8,00,000
are eligible to apply.

2. ELIGIBILITY CRITERIA
2.1 The student must belong to SC, ST or OBC category.
2.2 Annual family income must not exceed ₹8,00,000.
2.3 The student must have passed Class 10 or above.
2.4 Age must not exceed 25 years at time of application.
2.5 The student must be enrolled in a recognized institution.

3. BENEFITS
3.1 Annual scholarship amount: Up to ₹50,000
3.2 Paid directly to student's bank account via DBT.
3.3 Renewable annually subject to satisfactory academic performance.

4. HOW TO APPLY
4.1 Apply online at the National Scholarship Portal.
4.2 Upload required documents: Aadhaar, income certificate, caste certificate, marksheet.
4.3 Deadline: 30 November 2026.

5. APPEAL MECHANISM
Rejected applicants may appeal within 30 days of rejection notice.

Issued by: Secretary, Department of Social Justice and Empowerment
Date: 1 April 2026
"""

    def __init__(self):
        self._mock = os.environ.get("MOCK_OCR", "true").lower() != "false"

    async def extract(self, file_bytes: bytes, filename: str = "") -> str:
        """Extract text from file bytes. Returns plain text."""
        if self._mock:
            return self._MOCK_TEXT

        filename_lower = filename.lower()
        # Try PyMuPDF for PDFs
        if filename_lower.endswith(".pdf"):
            try:
                import fitz  # PyMuPDF
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                text = "\n\n".join(page.get_text() for page in doc)
                doc.close()
                if text.strip():
                    return text
            except ImportError:
                pass

        # Try pytesseract for images
        if any(filename_lower.endswith(e) for e in (".png", ".jpg", ".jpeg", ".tiff", ".bmp")):
            try:
                import pytesseract
                from PIL import Image
                import io
                img = Image.open(io.BytesIO(file_bytes))
                return pytesseract.image_to_string(img, lang="eng+hin")
            except (ImportError, Exception):
                pass

        # Fallback: try to decode as UTF-8 text
        try:
            return file_bytes.decode("utf-8", errors="replace")
        except Exception:
            return self._MOCK_TEXT
