# Indian Legal AI Agent

An open-source AI agent built for the way law is actually practised in India.

> **Status: early stage / design phase.** This repository is being set up in public from day one. Contributions, ideas and issues from lawyers, law students and developers are welcome.

## The problem

India has well over a million enrolled advocates. Most work in small practices, district courts and tribunals, often in Hindi or a regional language. Yet most legal AI tools are:

- priced for large firms,
- built mainly around US/UK law, and
- prone to inventing case law, which is dangerous in court.

There is no open, auditable AI tooling built around Indian statutes, Indian court procedure and Indian-language practice.

## What this project aims to build

1. **Court-aware drafting** – help draft and check pleadings (writ petitions, bail applications, replies, written statements) against the formats and practice directions of specific courts (Supreme Court, High Courts, district courts).
2. **Research with verifiable citations** – research workflows over Indian statutes and judgments where every authority cited can be checked against its source; no unverified citations.
3. **Indian-language support** – reading, summarising and drafting Hindi and regional-language legal documents.
4. **Procedural checklists** – limitation, court fees, filing defects and listing requirements.
5. **Privacy first** – designed so client documents can stay on the lawyer's own machine.

## Roadmap (first 6 months)

- [ ] Define scope, architecture and evaluation criteria
- [ ] Build a test set of real (anonymised) Indian litigation tasks
- [ ] Citation-verification module
- [ ] First drafting workflow (e.g. writ petition before a High Court)
- [ ] Hindi document support
- [ ] Documentation for lawyers with no coding background
- [ ] First public release

## Who is behind it

Maintained by **Yash Jangid**, an advocate practising before the Supreme Court of India, the Delhi High Court and the Rajasthan High Court, and a barrister of England & Wales (Inner Temple). Yash's practice covers enforcement and financial-crime litigation and arbitration, and he is authoring a forthcoming monograph on arbitration and artificial intelligence (Springer Nature).

Website: [yashjangid.in](https://yashjangid.in)

## Disclaimer

This tool is meant to assist lawyers, not replace legal advice or professional judgment. Every output must be checked by a qualified lawyer before use.

## Licence

[Apache License 2.0](LICENSE)
