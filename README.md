# Indian Legal AI Agent

[![tests](https://github.com/jangidyash1/indian-legal-ai-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/jangidyash1/indian-legal-ai-agent/actions/workflows/tests.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Early_Prototype-orange.svg)](#roadmap-first-6-months)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Domain](https://img.shields.io/badge/Domain-Indian_Law-indigo.svg)](#what-this-project-aims-to-build)

An open-source AI agent built for the way law is actually practised in India.

**▶ Try it in your browser, no installation: [jangidyash1.github.io/indian-legal-ai-agent/app](https://jangidyash1.github.io/indian-legal-ai-agent/app/)**: check a paperbook PDF for registry defects and add court-style bookmarks, build a List of Dates from the facts, check a draft for old IPC/CrPC references and personal data, or calculate a limitation deadline. Your text never leaves your device.

**Use it inside your AI assistant:** connect the project's [MCP server](docs/MCP.md) and ask Claude (or any MCP-compatible assistant) to check a draft or compute a deadline using these tested tools.

> **Status: early stage / design phase.** This repository is being set up in public from day one. Contributions, ideas and issues from lawyers, law students and developers are welcome.

---

## The Problem

India has well over a million enrolled advocates. Most work in small practices, district courts and tribunals, often in Hindi or a regional language. Yet most legal AI tools are:

- **Priced for large firms**, putting them out of reach of independent practitioners and junior advocates,
- **Built mainly around US/UK law**, ignoring Indian procedural codes, court rules, and filing conventions, and
- **Prone to inventing case law**, which is dangerous and sanctionable in court.

There is no open, auditable AI tooling built around Indian statutes, Indian court procedure, and Indian-language practice.

---

## What This Project Aims to Build

1. **Court-aware drafting** – Help draft and check pleadings (writ petitions, bail applications, replies, written statements) against the formats and practice directions of specific courts (Supreme Court, High Courts, district courts).
2. **Research with verifiable citations** – Research workflows over Indian statutes and judgments where every authority cited is checked against a trusted index of primary sources, and anything that cannot be matched is flagged for manual verification rather than passed through.
3. **Indian-language support** – Reading, summarising, and drafting Hindi and regional-language legal documents.
4. **Procedural checklists** – Limitation calculation, court fees, filing defects, and listing requirements.
5. **Privacy first** – Designed so client documents stay locally on the lawyer's own machine.

---

## Proposed Architecture

```mermaid
flowchart TD
    A[Local Client Documents & Briefs<br/>PDF / Scanned Orders / Hindi & English] --> B[Local Ingestion & OCR<br/>Zero External Data Upload]
    B --> C{Court & Task Router}
    C -->|Drafting| D[Court Format & Practice Direction Engine<br/>SC / High Courts / District Courts]
    C -->|Research| E[Statute & Case Law Retriever<br/>BNS / BNSS / BSA / IPC / CrPC / Judgments]
    D --> F[Draft Pleading & Procedural Checklist]
    E --> G[Deterministic Citation Verifier<br/>SCC / AIR / Neutral Citations]
    G -->|Verified Only| F
    G -->|Unverified / Hallucinated| H[Flagged & Blocked]
```

---

## What Works Today

This is an early prototype. Here is what each part does today:

| Component | Status |
| :--- | :--- |
| List of Dates generator: turns the facts of a matter into the List of Dates and Events for a petition, with paragraph sources and checks on ambiguous dates (`python -m src.cli dates`) | Working |
| **Filing check** (pilot: Delhi High Court, Supreme Court): finds pages that need OCR and makes a searchable copy, drafts court-style bookmarks with page ranges, and checks the paperbook for common registry defects (`python -m src.cli prepare`; guide in [docs/FILING.md](docs/FILING.md)) | Working pilot; rules partly pending lawyer review |
| **Supreme Court filing workspace** (pilot): reads a draft and prepares the Office Report on Limitation, Proforma for First Listing, cover page and Index as one Word file, with cross-checks (annexure sequence, List of Dates against the petition, delay against the condonation application, certified copy) (`python -m src.cli workspace draft.docx --out set.docx`; web app tab) | Working pilot; formats pending lawyer review |
| **Vakalatnama** (Supreme Court with memo of appearance, Delhi High Court, any court) and **professional fee invoice** (fees and expenses apart, advance and TDS set off, amount in words, GST note for legal services): forms in the web app that remember your own details in your browser, with live preview and checks; also MCP tools | Working; wording pending lawyer review |
| Command line (`dates`, `check`, `deadline`, `privacy`, `matter`, `ocr`, `bookmark`, `defects`, `prepare`, `workspace`; experimental `draft`) | Working |
| Local OCR for English/Hindi PDFs (PyMuPDF + Tesseract) | Working prototype |
| Local-first model routing (Ollama by default; cloud models blocked unless `STRICT_LOCAL_ONLY=false`) | Working prototype |
| Citation extraction (SCC, AIR, INSC neutral citations) | Working |
| Criminal-law transition linter: flags IPC/CrPC/Evidence Act references, shows the BNS/BNSS/BSA equivalent and which law applies by offence date (`python -m src.statutes.transition`) | Working; starter set of 26 mappings, pending lawyer verification |
| Limitation calculator: excludes the start day (s. 12), adds excluded time, applies the court-closed rule (s. 4) to dates you supply, and explains each step (`python -m src.limitation.engine`) | Working; 9 statutory presets with sources, pending lawyer verification |
| Privacy scanner: flags Aadhaar (checksum-validated), PAN, phone numbers and emails, and warns where the law bars identifying a victim or child (`python -m src.privacy.scanner`) | Working |
| Citation verification | **Seed index only.** Checks against a small local list in `evals/citation_verification_set.json`; every other citation is flagged `UNVERIFIED_BLOCKED` for manual checking. Building a real index from public judgment data is on the roadmap. |
| MCP server: lets AI assistants such as Claude Desktop call these tools directly instead of answering from memory (`python -m src.mcp_server`; setup in [docs/MCP.md](docs/MCP.md)) | Working; tested with MCP SDK 1.x and 2.x |
| Web app (`app/`): runs the three tools above in the browser using the same Python code | Working |
| Experimental modules (OCR, model routing, prompt refiner, monitors and others; see [src/README.md](src/README.md)) | **Untested scaffolding**; not yet covered by tests |
| Templates in `artifacts/` | Starting points for lawyers; must be checked against current law and court practice before use |

---

## Getting Started

Requirements: Python 3.10+, [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) with the Hindi language pack (for `ocr`), and [Ollama](https://ollama.com) with a local model (for `draft`).

```bash
git clone https://github.com/jangidyash1/indian-legal-ai-agent.git
cd indian-legal-ai-agent
pip install -r requirements.txt
cp .env.example .env

ollama pull llama3.2

# Create a local matter folder
python -m src.cli matter --id WP_1234_2026 --forum "Delhi High Court"

# OCR a local PDF (English + Hindi)
python -m src.cli ocr --pdf order.pdf

# Draft with prompt refinement and a citation audit
python -m src.cli draft --task WRIT_PETITION --goal "Challenge cancellation of trade licence"
```

The deterministic tools need no AI model and no extra packages:

```bash
# Flag old IPC/CrPC/Evidence Act references against the date of the offence
python -m src.statutes.transition --file draft.txt --offence-date 2024-09-10

# Last day to challenge an arbitral award received on 10 January 2026
python -m src.limitation.engine --preset ARB_34_3 --start 2026-01-10 --closed 2026-04-10
python -m src.limitation.engine --list

# Check a draft for personal data before sharing it
python -m src.privacy.scanner --file draft.txt

# Build the List of Dates and Events from the facts
python -m src.cli dates --file facts.txt

# Before e-filing: OCR, bookmark and defect-check a paperbook (needs pypdf; OCR needs OCRmyPDF)
python -m src.cli prepare --pdf petition.pdf --court DHC
```

Run the tests:

```bash
python -m unittest discover tests
```

---

## Roadmap (First 6 Months)

The full gap analysis and target architecture are in [docs/VISION.md](docs/VISION.md).

Lawyers can help verify the legal data using the checklist in [docs/VERIFY.md](docs/VERIFY.md).

- [ ] Define scope, architecture and evaluation criteria
- [ ] Build a test set of real (anonymised) Indian litigation tasks
- [ ] Citation-verification index built from public Supreme Court and High Court judgment data
- [ ] First end-to-end drafting workflow (writ petition before a High Court)
- [ ] Hindi document support beyond OCR (summarising and drafting)
- [ ] Documentation for lawyers with no coding background
- [ ] First public release

---

## Who Is Behind It

Maintained by **Yash Jangid**, Advocate (enrolled with the Bar Council of Rajasthan) and Barrister of England & Wales (Inner Temple), **unregistered barrister**: he does not hold a practising certificate from the Bar Standards Board and does not practise as a barrister in England & Wales. He is the author of a forthcoming monograph on arbitration and artificial intelligence (Springer Nature).

Professional titles are given for identification only. This repository is an open-source software and research project. It is **not an advertisement or a solicitation of work**, and nothing in it is an offer to provide legal services.

Related project: [indian-arbitration-ai-toolkit](https://github.com/jangidyash1/indian-arbitration-ai-toolkit) · Website: [yashjangid.in](https://yashjangid.in)

---

## Disclaimer

- This software and the templates in this repository are general tools for qualified lawyers. They are **not legal advice** and do not create a lawyer–client relationship with the maintainer or any contributor, including by using the software, opening an issue or contacting the maintainer.
- Every output, citation and template must be checked by a qualified lawyer against the current law and court practice before use.
- The software is provided "as is", without warranties or conditions of any kind, and the maintainer and contributors are not liable for its use, as set out in Sections 7 and 8 of the Apache License 2.0.

## Licence

[Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for copyright and trademark notices.
