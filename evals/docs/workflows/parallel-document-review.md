# Workflow Spec: Local Parallel Document & Annexure Review

## Problem Statement
In Indian litigation and due diligence, advocates routinely review 20–100+ scanned annexures, lease deeds, board resolutions, or share purchase agreements to extract specific clauses (e.g., arbitration seats, lock-in periods, termination triggers, liability caps) with exact page references.

## Local-First Pipeline Design

1. **Local Ingestion (`src/ingestion/`)**
   - Parse native PDFs and run local OCR (PaddleOCR / Tesseract with Devanagari + English support) on scanned exhibits.
   - Preserve exact **PDF page numbers** and **Annexure labels** (e.g., `Annexure P-4, p. 42`).

2. **Schema-Guided Extraction (`src/extraction/`)**
   - User defines columns (e.g., `Document Name`, `Governing Law & Seat`, `Termination Notice Period`, `Source Page`).
   - Local LLM extracts verbatim quotes alongside structured summaries.

3. **Deterministic Grounding Check (`src/verification/`)**
   - Every extracted cell must link back to a verified substring on the cited page.
   - If the quote cannot be matched in the OCR text layer, the cell is flagged `[UNVERIFIED - CHECK SOURCE]`.

4. **Export**
   - Outputs a clean Markdown table or `.csv` / `.xlsx` review matrix ready for court chronology notes or due diligence reports.
