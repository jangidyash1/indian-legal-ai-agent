# Workflow Spec: Local Contract Redlining & Playbook Audit

## Objective
Audit incoming agreements (MSAs, NDAs, Lease Deeds, SHAs) locally against an advocate's standard clause playbook, flagging risky deviations and generating suggested redlines with Indian statutory context.

## Pipeline Steps

1. **Clause Segmentation (`src/ingestion/`)**
   - Split native `.docx` or `.pdf` agreements into numbered clauses and schedules while preserving exact section headings.
2. **Playbook Comparison (`src/redlining/`)**
   - Compare each extracted clause against user-defined Indian legal benchmarks (e.g., *Dispute Resolution Seat & Venue*, *Indemnity Caps*, *Unilateral Termination*, *Force Majeure*).
3. **Risk Scoring & Redline Output**
   - Categorise deviations as `CRITICAL`, `MODERATE`, or `ACCEPTABLE`.
   - Output exact replacement wording alongside a brief rationale citing relevant Indian provisions (e.g., *Section 28 of the Indian Contract Act, 1872* on restraint of legal proceedings).
