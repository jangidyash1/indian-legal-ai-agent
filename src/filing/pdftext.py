"""
Shared PDF helpers for the filing tools: page text, searchable-text check and OCR.

pypdf (BSD licence) reads and writes PDFs. OCR uses OCRmyPDF and Tesseract if they are
installed on the user's machine; nothing is uploaded anywhere.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import List

from pypdf import PdfReader

MIN_TEXT_CHARS = 25  # a page with less text than this is treated as not searchable


def page_texts(reader: PdfReader) -> List[str]:
    texts = []
    for page in reader.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:  # damaged page: treat as having no text layer
            texts.append("")
    return texts


def pages_without_text(texts: List[str]) -> List[int]:
    """1-based page numbers whose text layer is missing or nearly empty (need OCR)."""
    return [i for i, t in enumerate(texts, 1) if len(t.strip()) < MIN_TEXT_CHARS]


def ocr_available() -> bool:
    return shutil.which("ocrmypdf") is not None


def ocr_pdf(src: str, dst: str, languages: str = "eng") -> str:
    """
    Makes a searchable copy of src at dst using OCRmyPDF. --redo-ocr re-OCRs pages that
    already carry a partial or poor text layer instead of skipping them. The original file
    is never modified.
    """
    if not ocr_available():
        raise RuntimeError(
            "OCRmyPDF is not installed. Install it (pip install ocrmypdf, plus Tesseract with "
            "the Hindi pack for Hindi documents) and run again."
        )
    if Path(src).resolve() == Path(dst).resolve():
        raise ValueError("Output must be a different file from the original.")
    cmd = ["ocrmypdf", "--redo-ocr", "-l", languages, "--output-type", "pdf", src, dst]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"OCR failed: {result.stderr.strip()[-500:]}")
    return dst
