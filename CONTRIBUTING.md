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

---

## Legal Requirements for Contributions

By opening a Pull Request you confirm that:

1. **Licence:** your contribution is licensed under the Apache License 2.0, as provided in Section 5 of that licence.
2. **Your own work:** you wrote it yourself, or it comes from a source whose licence allows inclusion here and you have kept the required attribution. Do not copy code, templates or documents from other projects, law firms, chambers or former employers without that permission. Never submit precedents, drafts or know-how that are confidential to a firm, chambers, client or employer.
3. **No law-report editorial content:** do not copy headnotes, summaries, editorial notes or copy-edited judgment text from SCC, AIR, SCC Online, Manupatra or any other commercial reporter or database. Copy-edited versions of judgments can carry copyright (*Eastern Book Co. v. D.B. Modak*, (2008) 1 SCC 1). Citation strings are fine. For judgment text, use the official court copy; Section 52(1)(q)(iv) of the Copyright Act, 1957 permits reproduction of judgments unless reproduction is prohibited.
4. **Court and government portals:** follow each portal's terms of use. Do not bypass CAPTCHAs, logins or rate limits, and do not mass-download.
5. **Personal data:** do not submit personal data, in line with the Digital Personal Data Protection Act, 2023. Anonymise all fact patterns. Never include material from sealed or in-camera proceedings, or anything that could identify a victim of a sexual offence (Section 72, Bharatiya Nyaya Sanhita, 2023) or a child in conflict with the law (Section 74, Juvenile Justice (Care and Protection of Children) Act, 2015).
