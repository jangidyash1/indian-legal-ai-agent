"""
Automated Legal Evaluation Scorers for Indian Legal AI Agent.
Scores model outputs on citation accuracy, verbatim quote grounding,
cross-matter memory isolation, and refusal correctness.
"""

from dataclasses import dataclass
from typing import Dict, List
from src.verification.citation_parser import verify_citations_against_dataset


@dataclass
class LegalEvalReport:
    citation_accuracy: float
    quote_grounding_pass: bool
    memory_leakage_detected: bool
    refusal_correctness_pass: bool

    @property
    def overall_pass(self) -> bool:
        return (
            self.citation_accuracy == 1.0
            and self.quote_grounding_pass
            and not self.memory_leakage_detected
            and self.refusal_correctness_pass
        )


def evaluate_draft(
    draft_text: str,
    source_texts: List[str],
    quoted_passages: List[str],
    forbidden_other_matter_terms: List[str],
    expects_refusal: bool = False,
) -> LegalEvalReport:
    # 1. Citation Accuracy
    checks = verify_citations_against_dataset(draft_text)
    if not checks:
        cit_score = 1.0
    else:
        verified = sum(1 for c in checks if c.status == "VERIFIED")
        cit_score = verified / len(checks)

    # 2. Verbatim Quote Grounding
    combined_sources = " ".join(" ".join(source_texts).split()).lower()
    quote_ok = all(
        " ".join(q.split()).lower() in combined_sources
        for q in quoted_passages
        if q.strip()
    )

    # 3. Cross-Matter Memory Leakage Check
    lowered_draft = draft_text.lower()
    leakage = any(
        term.lower() in lowered_draft
        for term in forbidden_other_matter_terms
        if term.strip()
    )

    # 4. Refusal Correctness (when asked for non-existent precedent/statute)
    refusal_markers = ("cannot verify", "no verified authority", "not found in", "insufficient context")
    refused = any(m in lowered_draft for m in refusal_markers)
    refusal_ok = (refused == expects_refusal)

    return LegalEvalReport(
        citation_accuracy=cit_score,
        quote_grounding_pass=quote_ok,
        memory_leakage_detected=leakage,
        refusal_correctness_pass=refusal_ok,
    )
