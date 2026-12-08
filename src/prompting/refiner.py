"""
Interactive Legal Prompt Refiner & Token Optimizer.
Asks targeted Indian procedural questions before LLM execution to improve specificity
and minimize prompt/completion token consumption.
"""

from dataclasses import dataclass, field
from typing import Dict, List


TASK_CLARIFICATION_QUESTIONS: Dict[str, List[Dict[str, str]]] = {
    "WRIT_PETITION": [
        {"key": "forum", "question": "Which High Court or Supreme Court bench (e.g., Delhi HC, Rajasthan HC)?"},
        {"key": "article", "question": "Article 226, Article 227, or Article 32?"},
        {"key": "impugned_order", "question": "Date and authority of the impugned order/action challenged?"},
        {"key": "interim_relief", "question": "Specific interim stay/direction sought on first listing?"},
    ],
    "BAIL_APPLICATION": [
        {"key": "forum", "question": "Court forum (Sessions Court, High Court, or Special Court)?"},
        {"key": "provision", "question": "Regular or Anticipatory Bail (e.g., BNSS Sec. 483 / 482 or CrPC Sec. 439 / 438)?"},
        {"key": "custody_status", "question": "FIR number, police station, offences alleged, and days in custody?"},
        {"key": "grounds", "question": "Primary grounds (parity, delay in trial, absence of recovery, medical)?"},
    ],
    "CONTRACT_REVIEW": [
        {"key": "agreement_type", "question": "Agreement type (MSA, Lease Deed, SHA, NDA, Employment)?"},
        {"key": "client_side", "question": "Which party do you represent (e.g., Lessor/Lessee, Vendor/Client)?"},
        {"key": "focus_clauses", "question": "Specific clauses to audit (e.g., Arbitration Seat, Indemnity, Termination)?"},
    ],
    "CASE_RESEARCH": [
        {"key": "proposition", "question": "Exact legal proposition or statutory section to verify?"},
        {"key": "jurisdiction", "question": "Binding court preference (Supreme Court only, or specific High Court)?"},
        {"key": "cutoff_year", "question": "Restrict to judgments after a specific year/amendment (e.g., post-BNS 2024)?"},
    ],
}


@dataclass
class RefinedPromptResult:
    task_type: str
    answers: Dict[str, str]
    optimized_prompt: str
    estimated_tokens: int
    tokens_saved_estimate: int
    missing_fields: List[str] = field(default_factory=list)


def get_clarifying_questions(task_type: str) -> List[Dict[str, str]]:
    """Returns targeted procedural questions for the selected Indian legal task."""
    normalized = task_type.strip().upper()
    if normalized not in TASK_CLARIFICATION_QUESTIONS:
        raise ValueError(
            f"Unsupported task_type '{task_type}'. Choose from: {list(TASK_CLARIFICATION_QUESTIONS.keys())}"
        )
    return TASK_CLARIFICATION_QUESTIONS[normalized]


def build_compact_prompt(
    task_type: str,
    raw_goal: str,
    answers: Dict[str, str],
    context_snippets: List[str] | None = None,
) -> RefinedPromptResult:
    """
    Compiles user answers into a terse, high-signal prompt that minimizes input/output tokens.
    """
    questions = get_clarifying_questions(task_type)
    missing = [q["key"] for q in questions if not answers.get(q["key"], "").strip()]

    # Compact key-value header avoids verbose conversational filler
    kv_lines = [f"- {k}: {v.strip()}" for k, v in answers.items() if v.strip()]
    context_block = ""
    if context_snippets:
        # Deduplicate and trim whitespace to save context window tokens
        cleaned = list(dict.fromkeys(s.strip() for s in context_snippets if s.strip()))
        context_block = "\nCONTEXT:\n" + "\n".join(f"[{i+1}] {c}" for i, c in enumerate(cleaned))

    optimized = (
        f"TASK: {task_type.upper()}\n"
        f"GOAL: {raw_goal.strip()}\n"
        f"PARAMS:\n" + "\n".join(kv_lines) +
        f"{context_block}\n"
        "RULES: Cite verified Indian authorities only (SCC/AIR/INSC). "
        "Output concise bullet points or court-ready skeleton. Omit filler prose."
    )

    # Approximate token count (~4 chars/token) vs. unoptimized conversational prompt
    est_tokens = max(1, len(optimized) // 4)
    unoptimized_baseline = est_tokens + 180  # Typical multi-turn verbose prompt overhead
    saved = max(0, unoptimized_baseline - est_tokens)

    return RefinedPromptResult(
        task_type=task_type.upper(),
        answers=answers,
        optimized_prompt=optimized,
        estimated_tokens=est_tokens,
        tokens_saved_estimate=saved,
        missing_fields=missing,
    )
