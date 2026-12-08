"""
Multi-State & Multi-High Court Jurisdiction Survey Generator.
Compares Indian statutory provisions, stamp duty rules, limitation periods,
and High Court practice directions across states in a structured matrix.
"""

from typing import Dict, List


def build_jurisdiction_survey_prompt(
    legal_issue: str,
    jurisdictions: List[str],
    questions: List[str],
) -> str:
    """
    Compiles a token-efficient prompt for side-by-side Indian state/HC comparison.
    """
    states_str = ", ".join(j.strip() for j in jurisdictions)
    q_lines = "\n".join(f"- {q.strip()}" for q in questions)
    return (
        f"TASK: INDIAN_JURISDICTION_SURVEY\n"
        f"ISSUE: {legal_issue.strip()}\n"
        f"JURISDICTIONS: {states_str}\n"
        f"CRITERIA:\n{q_lines}\n"
        "OUTPUT: Markdown table with Jurisdictions as rows and Criteria as columns. "
        "Cite exact State Act sections or High Court rules. Mark unverified cells '[VERIFY]'."
    )
