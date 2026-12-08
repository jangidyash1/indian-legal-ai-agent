# Security & Client Confidentiality Policy

## Core Privacy Principle

Legal practitioners owe a strict duty of confidentiality and privilege to their clients. **Indian Legal AI Agent** is engineered around a **local-first architecture**:

- **Zero Mandatory Cloud Uploads:** Client briefs, pleadings, evidence, and court orders must remain on the practitioner's local machine by default.
- **No Telemetry or Data Harvesting:** The software will never transmit document contents, queries, or case metadata to third-party servers without explicit, opt-in configuration by the user.
- **Strict Repository Hygiene:** Contributors must never commit unredacted judgments, real client documents, API keys, or personally identifiable information (PII) to this repository.

## Reporting a Vulnerability

If you discover a security vulnerability, data leak vector, or privacy flaw in this repository:

1. **Do not** open a public GitHub Issue describing the exploit.
2. Report it privately via GitHub's **Security Advisories** tab (`Security` → `Advisories` → `Report a vulnerability`) or reach out directly via [yashjangid.in](https://yashjangid.in).
3. Include steps to reproduce the issue and its potential impact on local data security.
