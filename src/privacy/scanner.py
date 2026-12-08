"""
Privacy and protected-identity scanner.

Checks a draft before it is shared, filed or sent to any external service, and flags:
- personal identifiers: Aadhaar numbers (validated with the Verhoeff checksum UIDAI uses),
  PAN, Indian mobile numbers and email addresses; and
- matters where the law restricts disclosing a person's identity: sexual offences
  (s. 72, Bharatiya Nyaya Sanhita, 2023; s. 228A, IPC), offences against children
  (s. 23, POCSO Act, 2012) and children in conflict with the law (s. 74, Juvenile Justice
  (Care and Protection of Children) Act, 2015).

The scanner never prints a full identifier: matches are masked in its output.
It is a safety net, not a guarantee; a lawyer must still review the document.

Usage:
    python -m src.privacy.scanner --file draft.txt
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

# Verhoeff checksum tables
_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2], [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0], [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5], [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def verhoeff_valid(number: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(number)):
        c = _D[c][_P[i % 8][int(ch)]]
    return c == 0


AADHAAR = re.compile(r"(?<!\d)([2-9]\d{3})[ -]?(\d{4})[ -]?(\d{4})(?!\d)")
PAN = re.compile(r"\b[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]\b")
MOBILE = re.compile(r"(?<![\d+])(?:\+91[ -]?|0)?([6-9]\d{4})[ -]?(\d{5})(?!\d)")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")

PROTECTED_MATTERS = [
    (
        re.compile(
            r"\b(?:sections?|s\.|u/s\.?)\s*(?:376[A-E]{0,2}(?:\(\d\))?|354[A-D]?)\s*(?:of\s+(?:the\s+)?)?(?:IPC|I\.P\.C\.?|Indian\s+Penal\s+Code)"
            r"|\b(?:sections?|s\.|u/s\.?)\s*(?:6[3-9]|7[0-9])(?:\(\d+\))?\s*(?:of\s+(?:the\s+)?)?(?:BNS|Bharatiya\s+Nyaya\s+Sanhita)"
            r"|\brape\b|\bsexual\s+(?:assault|harassment|offence)",
            re.IGNORECASE,
        ),
        "Possible sexual-offence matter: do not disclose the name or any detail that could identify "
        "the victim (s. 72 BNS; s. 228A IPC for older matters). Check the anonymisation.",
    ),
    (
        re.compile(r"\bPOCSO\b|Protection\s+of\s+Children\s+from\s+Sexual\s+Offences", re.IGNORECASE),
        "POCSO matter: the child's identity must not be disclosed (s. 23, POCSO Act). Check the anonymisation.",
    ),
    (
        re.compile(r"\bjuvenile\b|child\s+in\s+conflict\s+with\s+(?:the\s+)?law|Juvenile\s+Justice", re.IGNORECASE),
        "Juvenile matter: the child's identity must not be disclosed (s. 74, JJ Act, 2015). Check the anonymisation.",
    ),
]


@dataclass
class PrivacyFinding:
    kind: str
    masked: str
    start: int
    end: int
    message: str


def _mask(value: str, keep: int = 4) -> str:
    chars = [c for c in value if not c.isspace() and c != "-"]
    return "*" * max(len(chars) - keep, 0) + "".join(chars[-keep:])


def scan(text: str) -> List[PrivacyFinding]:
    findings: List[PrivacyFinding] = []
    taken: List[range] = []

    def overlaps(a: int, b: int) -> bool:
        return any(a < r.stop and b > r.start for r in taken)

    for m in AADHAAR.finditer(text):
        digits = "".join(m.groups())
        if verhoeff_valid(digits):
            taken.append(range(m.start(), m.end()))
            findings.append(PrivacyFinding("AADHAAR", _mask(digits), m.start(), m.end(),
                                           "Aadhaar number (checksum valid). Remove or mask before sharing."))
    for m in PAN.finditer(text):
        findings.append(PrivacyFinding("PAN", _mask(m.group(0)), m.start(), m.end(),
                                       "PAN. Remove or mask before sharing."))
    for m in MOBILE.finditer(text):
        if overlaps(m.start(), m.end()):
            continue
        findings.append(PrivacyFinding("MOBILE", _mask("".join(m.groups())), m.start(), m.end(),
                                       "Mobile number. Remove or mask before sharing."))
    for m in EMAIL.finditer(text):
        local, _, domain = m.group(0).partition("@")
        findings.append(PrivacyFinding("EMAIL", f"{local[:1]}***@{domain}", m.start(), m.end(),
                                       "Email address. Remove or mask before sharing."))
    for pattern, message in PROTECTED_MATTERS:
        m = pattern.search(text)
        if m:
            findings.append(PrivacyFinding("PROTECTED_IDENTITY", m.group(0), m.start(), m.end(), message))
    return sorted(findings, key=lambda f: f.start)


def main() -> None:
    parser = argparse.ArgumentParser(description="Scan a draft for personal data and protected identities")
    parser.add_argument("--file", required=True, help="Path to a plain-text document")
    args = parser.parse_args()
    findings = scan(Path(args.file).read_text(encoding="utf-8"))
    if not findings:
        print("No identifiers or protected-identity matters detected. A lawyer should still review the document.")
    for f in findings:
        print(f"[{f.kind}] {f.masked}: {f.message}")


if __name__ == "__main__":
    main()
