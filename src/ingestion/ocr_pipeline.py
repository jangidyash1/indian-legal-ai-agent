"""
Local-First OCR & PDF Ingestion Pipeline for Indian Legal Documents.
Supports native PDFs and scanned Hindi/English court orders without cloud uploads.
"""

from pathlib import Path
from typing import Dict, List
import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io


def extract_document_pages(
    pdf_path: str,
    languages: str = "eng+hin",
    dpi: int = 300,
    min_native_chars: int = 40,
) -> List[Dict[str, str | int]]:
    """
    Extracts text page-by-page from a PDF.
    Falls back to local Tesseract OCR (English + Hindi) if a page is scanned.
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {pdf_path}")

    doc = fitz.open(str(path))
    extracted_pages: List[Dict[str, str | int]] = []

    for page_index in range(len(doc)):
        page = doc[page_index]
        native_text = page.get_text("text").strip()

        if len(native_text) >= min_native_chars:
            extracted_pages.append({
                "page_number": page_index + 1,
                "source_type": "native_text",
                "text": native_text,
            })
        else:
            # Render scanned page at 300 DPI for accurate Devanagari/English OCR
            pix = page.get_pixmap(dpi=dpi)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            ocr_text = pytesseract.image_to_string(img, lang=languages).strip()
            extracted_pages.append({
                "page_number": page_index + 1,
                "source_type": "local_ocr",
                "text": ocr_text,
            })

    return extracted_pages
