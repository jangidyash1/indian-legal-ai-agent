# Indian Legal AI Agent

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Design_Phase-orange.svg)](#roadmap-first-6-months)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Domain](https://img.shields.io/badge/Domain-Indian_Law-indigo.svg)](#what-this-project-aims-to-build)

An open-source AI agent built for the way law is actually practised in India.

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
2. **Research with verifiable citations** – Research workflows over Indian statutes and judgments where every authority cited can be deterministically checked against its source; **no unverified citations**.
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
