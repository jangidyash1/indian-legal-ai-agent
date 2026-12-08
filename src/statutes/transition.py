"""
Criminal-law transition linter.

Finds references to the legacy criminal laws (IPC 1860, CrPC 1973, Indian Evidence
Act 1872) in a draft, shows the corresponding provision of the new laws (BNS, BNSS,
BSA, in force from 1 July 2024), and flags which law is likely to apply.

Deterministic: no language model is used. Mappings come from
data/statute_transitions.json, and each finding reports whether its mapping has been
verified by a lawyer against the official text.

Usage:
    python -m src.statutes.transition --file draft.txt --offence-date 2024-08-15
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_DATASET = Path(__file__).resolve().parents[2] / "data" / "statute_transitions.json"
COMMENCEMENT = date(2024, 7, 1)

_SECTION = r"\d+[A-Z]{0,2}(?:\s*\(\d+[A-Za-z]?\))*"
_SECTION_LIST = rf"{_SECTION}(?:\s*(?:,|/|&|\band\b|\bor\b)\s*{_SECTION})*"
_ACTS = {
    "IPC": r"I\.?\s?P\.?\s?C\.?|Indian\s+Penal\s+Code(?:,?\s*1860)?",
    "CrPC": r"Cr\.?\s?P\.?\s?C\.?|Code\s+of\s+Criminal\s+Procedure(?:,?\s*1973)?",
    "IEA": r"(?:Indian\s+)?Evidence\s+Act(?:,?\s*1872)?|I\.?E\.?A\.?",
}
_ACT_ALT = "|".join(f"(?P<{k}>{v})" for k, v in _ACTS.items())
REFERENCE = re.compile(
    rf"(?:\b(?:sections?|secs?\.?|ss?\.|u/s\.?|r/w\.?)|\bread\s+with)\s*(?P<sections>{_SECTION_LIST})\s*"
    rf"(?:of\s+(?:the\s+)?)?(?:{_ACT_ALT})",
    re.IGNORECASE,
)
_SINGLE = re.compile(_SECTION, re.IGNORECASE)

PROCEDURAL_NOTE = {
    "CrPC": (
        "Procedure: the CrPC continues to govern proceedings pending on 1 July 2024 "
        "(savings provision, s. 531 BNSS); new proceedings are under the BNSS. "
        "Check which applies to this matter."
    ),
    "IEA": (
        "Evidence: check whether the Evidence Act or the BSA governs these proceedings "
        "under the BSA's repeal and savings provision."
    ),
}


@dataclass
class Finding:
    text: str
    start: int
    end: int
    old_act: str
    old_section: str
    new_act: Optional[str]
    new_section: Optional[str]
    subject: Optional[str]
    mapping_status: str  # verified | pending_lawyer_review | no_mapping_in_dataset
    level: str  # ERROR | CHECK | INFO
    message: str


def _normalise(section: str) -> str:
    return re.sub(r"\s+", "", section).upper()


def load_mappings(dataset_path: Optional[str] = None) -> Dict[Tuple[str, str], dict]:
    path = Path(dataset_path) if dataset_path else DEFAULT_DATASET
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        (m["old_act"], _normalise(m["old_section"])): m
        for m in data["mappings"]
    }


def _lookup(mappings: Dict[Tuple[str, str], dict], act: str, section: str) -> Optional[dict]:
    key = (act, _normalise(section))
    if key in mappings:
        return mappings[key]
    base = re.match(r"\d+[A-Z]{0,2}", _normalise(section))
    if base and (act, base.group(0)) in mappings:
        return mappings[(act, base.group(0))]
    return None


def _assess(act: str, mapping: Optional[dict], offence_date: Optional[date]) -> Tuple[str, str]:
    new_ref = (
        f"{mapping['new_act']} s. {mapping['new_section']}" if mapping else "no mapping in dataset"
    )
    if act == "IPC":
        if offence_date is None:
            return "CHECK", (
                f"Corresponds to {new_ref}. The date of the offence decides the law: IPC for "
                "offences committed before 1 July 2024, BNS on or after."
            )
        if offence_date >= COMMENCEMENT:
            return "ERROR", (
                f"Offence date {offence_date.isoformat()} is on or after 1 July 2024, so the IPC "
                f"does not apply. Cite {new_ref} instead."
            )
        return "INFO", (
            f"Offence date {offence_date.isoformat()} is before 1 July 2024, so the IPC applies. "
            f"Corresponding new provision: {new_ref}."
        )
    return "CHECK", f"Corresponds to {new_ref}. {PROCEDURAL_NOTE[act]}"


def lint(
    text: str,
    offence_date: Optional[date] = None,
    dataset_path: Optional[str] = None,
) -> List[Finding]:
    """Returns one finding per legacy section reference found in the text."""
    mappings = load_mappings(dataset_path)
    findings: List[Finding] = []
    for match in REFERENCE.finditer(text):
        act = next(k for k in _ACTS if match.group(k))
        for sec in _SINGLE.findall(match.group("sections")):
            mapping = _lookup(mappings, act, sec)
            level, message = _assess(act, mapping, offence_date)
            findings.append(
                Finding(
                    text=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    old_act=act,
                    old_section=_normalise(sec),
                    new_act=mapping["new_act"] if mapping else None,
                    new_section=mapping["new_section"] if mapping else None,
                    subject=mapping["subject"] if mapping else None,
                    mapping_status=mapping["verification_status"] if mapping else "no_mapping_in_dataset",
                    level=level,
                    message=message,
                )
            )
    return findings


def main() -> None:
    parser = argparse.ArgumentParser(description="Flag legacy IPC/CrPC/Evidence Act references")
    parser.add_argument("--file", required=True, help="Path to a plain-text draft")
    parser.add_argument("--offence-date", help="Date of the alleged offence, YYYY-MM-DD")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    offence_date = date.fromisoformat(args.offence_date) if args.offence_date else None
    text = Path(args.file).read_text(encoding="utf-8")
    findings = lint(text, offence_date)

    if args.json:
        print(json.dumps([asdict(f) for f in findings], indent=2, ensure_ascii=False))
        return
    if not findings:
        print("No legacy IPC/CrPC/Evidence Act references found.")
    for f in findings:
        print(f"[{f.level}] {f.old_act} s. {f.old_section} ({f.mapping_status}): {f.message}")


if __name__ == "__main__":
    main()
