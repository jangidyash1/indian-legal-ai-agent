"""
Unified Command-Line Interface for Indian Legal AI Agent.
Connects Matter Vaults, Local OCR, Interactive Prompt Refinement,
Local/BYOK LLM Routing, and Deterministic Citation Verification.
"""

import argparse
from src.vault.matter_vault import LocalMatterVault
from src.ingestion.ocr_pipeline import extract_document_pages
from src.prompting.refiner import get_clarifying_questions, build_compact_prompt
from src.llm.provider_router import generate_legal_response
from src.verification.citation_parser import verify_citations_against_dataset


def run_interactive_draft(task_type: str, goal: str, model: str | None = None) -> None:
    print(f"\n--- Refining {task_type.upper()} Prompt (0 LLM Tokens Used) ---")
    questions = get_clarifying_questions(task_type)
    answers = {}
    for q in questions:
        answers[q["key"]] = input(f"• {q['question']} ").strip()

    refined = build_compact_prompt(task_type=task_type, raw_goal=goal, answers=answers)
    print(
        f"\n[Token Optimizer] Compiled prompt (~{refined.estimated_tokens} tokens; "
        f"saved ~{refined.tokens_saved_estimate} tokens)."
    )

    print("\n--- Generating Draft ---")
    draft = generate_legal_response(prompt=refined.optimized_prompt, model=model)
    print("\n" + draft)

    print("\n--- Deterministic Citation Audit ---")
    checks = verify_citations_against_dataset(draft)
    if not checks:
        print("No case citations detected in output.")
    for c in checks:
        print(f"[{c.status}] {c.citation} ({c.reporter_type}) - {c.notes}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Indian Legal AI Agent CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # 1. Create or open a Matter Vault
    vault_cmd = subparsers.add_parser("vault", help="Create or open an isolated local Matter Vault")
    vault_cmd.add_argument("--matter", required=True, help="Matter ID (e.g., WP_1234_2026)")
    vault_cmd.add_argument("--forum", default="Delhi High Court", help="Court or Tribunal")
    vault_cmd.add_argument("--parties", default="", help="Cause title / parties")

    # 2. Run local OCR on a PDF
    ocr_cmd = subparsers.add_parser("ocr", help="Extract text locally from native/scanned PDF")
    ocr_cmd.add_argument("--pdf", required=True, help="Path to local PDF file")
    ocr_cmd.add_argument("--lang", default="eng+hin", help="Tesseract languages (default: eng+hin)")

    # 3. Interactive prompt refinement + drafting + citation check
    draft_cmd = subparsers.add_parser("draft", help="Refine prompt and generate verified legal draft")
    draft_cmd.add_argument(
        "--task",
        required=True,
        choices=["WRIT_PETITION", "BAIL_APPLICATION", "CONTRACT_REVIEW", "CASE_RESEARCH"],
    )
    draft_cmd.add_argument("--goal", required=True, help="Brief objective of the draft")
    draft_cmd.add_argument("--model", default=None, help="Optional model override (e.g., ollama/llama3.2)")

    args = parser.parse_args()

    if args.command == "vault":
        vault = LocalMatterVault()
        path = vault.create_or_open_vault(args.matter, args.forum, args.parties)
        print(f"Matter Vault ready at: {path}")

    elif args.command == "ocr":
        pages = extract_document_pages(args.pdf, languages=args.lang)
        for p in pages:
            print(f"\n--- Page {p['page_number']} ({p['source_type']}) ---")
            print(p["text"][:500])

    elif args.command == "draft":
        run_interactive_draft(task_type=args.task, goal=args.goal, model=args.model)


if __name__ == "__main__":
    main()
