# Contributing to Indian Legal AI Agent

Thank you for helping build open, auditable legal AI tooling for Indian practice. Because this project sits at the intersection of Indian law and software engineering, we welcome contributions across two tracks.

---

## Track 1: For Lawyers, Advocates, and Law Students (No Coding Required)

Domain expertise is the hardest part of legal AI. You can contribute directly via **GitHub Issues** or **Pull Requests** in plain text or Markdown:

1. **Court Formats & Practice Directions**
   - Share structural templates and registry defect checklists for specific courts (e.g., Delhi High Court Original Side rules, Bombay High Court formats, District Court bail applications, NCLT/DRT filings).
2. **Anonymised Litigation Tasks (Benchmarks)**
   - Submit realistic fact patterns and drafting prompts based on real practice.
   - **Strict Rule:** Remove all client names, party identifiers, FIR numbers, addresses, and confidential details before submitting.
3. **Statute Transition Mappings**
   - Help verify cross-references between legacy codes (**IPC, CrPC, Indian Evidence Act**) and the new criminal laws (**BNS, BNSS, BSA**).
4. **Regional & Hindi Legal Terminology**
   - Contribute standard translations and glossary mappings for Hindi and regional court terms (e.g., *vakalatnama*, *challan*, *roznamcha*, *jamabandi*).

---

## Track 2: For Software Developers & AI Researchers

1. **Privacy-First Architecture**
   - All document parsing, OCR, and inference workflows must support **local execution** (e.g., Ollama, vLLM, local embedding models) without requiring external cloud APIs for sensitive client files.
2. **Deterministic Verification**
   - Any citation or statutory lookup module must verify claims against authoritative primary sources rather than relying purely on LLM generation.
3. **Code Hygiene & Testing**
   - Fork the repository, create a feature branch (`feat/citation-verifier` or `docs/dhc-writ-format`), and open a Pull Request against `main`.
   - Include unit tests or evaluation cases for any new parsing or verification logic.

---

## Mandatory Submission Checklist

Before opening any Issue or Pull Request, confirm that:
- [ ] **No client PII or confidential material** is present anywhere in your text, code, or sample documents.
- [ ] **No unverified AI-generated case citations** are included in documentation or benchmarks.
