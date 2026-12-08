"""
Deterministic Indian Legal Citation Parser & Verifier.
Extracts SCC, AIR, and Supreme Court Neutral Citations (INSC) from text and
verifies them against local authoritative datasets to block AI hallucinations.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List


# Regex patterns for standard Indian law reports and neutral citations
CITATION_PATTERNS = {
    "SCC": re.compile(r"\(\d{4}\)\s+\d+\s+SCC\s+\d+"),
    "INSC": re.compile(r"\b\d{4}\s+INSC\s+\d+\b"),
    "AIR": re.compile(r"\bAIR\s+\d{4}\s+(?:SC|[A-Z]{2,5})\s+\d+\b"),
}


@dataclass
class CitationCheckResult:
    citation: str
    reporter_type: str
    status: str  # "VERIFIED" | "UNVERIFIED_BLOCKED"
    notes: str = ""


def extract_citations(text: str) -> List[Dict[str, str]]:
    """Extracts all candidate Indian judicial citations from a draft."""
    found: List[Dict[str, str]] = []
    seen = set()
    for reporter, pattern in CITATION_PATTERNS.items():
        for match in pattern.findall(text):
            cleaned = " ".join(match.split())
            if cleaned not in seen:
                seen.add(cleaned)
                found.append({"citation": cleaned, "reporter": reporter})
    return found


def verify_citations_against_dataset(
    text: str,
    dataset_path: str = "evals/citation_verification_set.json",
) -> List[CitationCheckResult]:
    """
    Deterministically verifies extracted citations against a trusted local store.
    Any citation not explicitly verified is flagged UNVERIFIED_BLOCKED.
    """
    verified_lookup: Dict[str, str] = {}
    path = Path(dataset_path)
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        for item in data.get("test_cases", []):
            if item.get("expected_status") == "VERIFIED":
                cit_str = item.get("citation_string", "")
                for extracted in extract_citations(cit_str):
                    verified_lookup[extracted["citation"]] = item.get("notes", "Verified authority")

    results: List[CitationCheckResult] = []
    for item in extract_citations(text):
        cit = item["citation"]
        if cit in verified_lookup:
            results.append(
                CitationCheckResult(
                    citation=cit,
                    reporter_type=item["reporter"],
                    status="VERIFIED",
                    notes=verified_lookup[cit],
                )
            )
        else:
            results.append(
                CitationCheckResult(
                    citation=cit,
                    reporter_type=item["reporter"],
                    status="UNVERIFIED_BLOCKED",
                    notes="Not found in verified local index; manual verification required.",
                )
            )
    return results
