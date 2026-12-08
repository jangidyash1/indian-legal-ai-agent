# Vision: What "Best in Class" Means for Indian Legal AI

This document sets out the gaps commonly found in legal AI tools used in India and how this project intends to close each one. It is a design commitment, not a claim that every part is built today. The current status of each component is in the README's "What Works Today" table.

## Design principles

1. **Every claim carries its source.** No statement of law, citation or deadline reaches the user without a pointer to the primary source it came from, and a status: verified, unverified, or not found.
2. **Fail closed.** If the system cannot verify something, it says so and flags it. It never fills the gap with a confident guess.
3. **Indian law first.** Start from Indian statutes, court rules, procedure and languages, not from a US/UK tool adapted later.
4. **Local first.** Client documents stay on the lawyer's machine by default.
5. **Deterministic where possible, AI where needed.** Dates, section mappings, limitation and court fees are calculated by code with tests; the language model is used for drafting and summarising, inside those guard-rails.
6. **Lawyer in control.** Every output is a draft for a qualified lawyer to check, with an audit trail of what the system did.

## Common gaps and how this project addresses them

| # | Common gap in legal AI tools | What this project does | Status |
|:--|:--|:--|:--|
| 1 | Invented or misattributed case citations | Citation extraction plus a fail-closed verifier: anything not matched to a trusted index is blocked for manual checking | Prototype (seed index) |
| 2 | Confusion between the old and new criminal laws (IPC/CrPC/Evidence Act vs BNS/BNSS/BSA, in force from 1 July 2024) | A transition linter that finds legacy section references in a draft, shows the corresponding new provision, and flags which law applies based on the date of the offence | **First version built** |
| 3 | Bad law: relying on judgments that were overruled, reversed or stayed | Treatment tracking (followed / distinguished / overruled) attached to each citation in the index | Planned |
| 4 | Stale statutes: amendments, notifications and state amendments missed | Statute store with "as on date" versions and a regulatory change monitor | Partial (monitor prototype) |
| 5 | Generic drafting that ignores court-specific formats and registry defects | Court profiles (format, filing sequence, common defects) per High Court and the Supreme Court, contributed and verified by practitioners | **Defect checker pilot built** (Delhi High Court, Supreme Court), with court-style bookmarking |
| 6 | Limitation and deadlines computed by the model rather than by rules | Deterministic limitation and deadline engine (Limitation Act, 1963; Arbitration Act timelines; court vacations) with tests | **First version built** |
| 7 | Weak Hindi and regional-language support, and mixed-script court records | Local OCR for English and Hindi now; bilingual glossary and drafting next | Partial |
| 8 | Client confidentiality: documents sent to third-party clouds | Local models by default; cloud use blocked unless the user switches it on; matter-level isolation | Prototype |
| 9 | No way to tell where an answer came from | Provenance on every output (document, page, paragraph, statute section) and an audit log | Partial (audit logger) |
| 10 | Closed benchmarks: no one can test the claims | Open evaluation sets of anonymised Indian legal tasks, published with results | Started |
| 11 | Prohibited or unsafe outputs (identifying sexual-offence victims or juveniles, sealed material) | Privacy scanner run before any output is saved or shared | **First version built** |
| 12 | Cost: tools priced for large firms only | Open source, runs on a laptop with free local models | Built in |

## Architecture (target)

```
Documents ──► Local ingestion & OCR ──► Matter folder (isolated per matter)
                                              │
User task ──► Task router ──► Deterministic engines ──────────┐
                  │            (transition linter, limitation, │
                  │             court fees, citation verifier) │
                  ▼                                            ▼
              Language model (local by default) ──► Draft ──► Verification gate ──► Lawyer review
                                                                │
                                                     Provenance + audit log
```

## Build order

1. Transition linter (old → new criminal laws) — first version in `src/statutes/`.
2. Real citation index built from official Supreme Court judgment data, with treatment tracking.
3. Limitation and deadline engine with test cases — first version in `src/limitation/`.
4. Court profiles for the Supreme Court, Delhi High Court and Rajasthan High Court.
5. Open benchmark of anonymised tasks and published results.

Each step ships with tests and is marked verified only after a qualified lawyer has checked it against the primary source.
