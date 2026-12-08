"""
Command-line interface for the Indian Legal AI Agent.

The checking tools (dates, check, privacy, deadline, matter) use only the Python standard
library. The ocr and draft commands need the optional packages in requirements.txt and are
imported only when used.

Examples:
    python -m src.cli dates --file facts.txt
    python -m src.cli check --file draft.txt --offence-date 2024-09-10
    python -m src.cli deadline --preset ARB_34_3 --start 2026-01-10 --closed 2026-04-10
    python -m src.cli privacy --file draft.txt
    python -m src.cli matter --id WP_1234_2026 --forum "Delhi High Court"
"""

import argparse
from datetime import date
from pathlib import Path


def _read(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def cmd_dates(args):
    from src.chronology.builder import build_list_of_dates, to_court_text, to_markdown
    events = build_list_of_dates(_read(args.file))
    if not events:
        print("No dates found.")
        return
    print(to_markdown(events) if args.markdown else to_court_text(events))
    for ev in (e for e in events if e.flags):
        print(f"! {ev.display_date} ({ev.source}): {' '.join(ev.flags)}")


def cmd_check(args):
    from src.statutes.transition import lint
    d = date.fromisoformat(args.offence_date) if args.offence_date else None
    findings = lint(_read(args.file), d)
    if not findings:
        print("No IPC / CrPC / Evidence Act references found.")
    for f in findings:
        print(f"[{f.level}] {f.old_act} s. {f.old_section} ({f.mapping_status}): {f.message}")


def cmd_privacy(args):
    from src.privacy.scanner import scan
    findings = scan(_read(args.file))
    if not findings:
        print("Nothing detected. A lawyer should still review the document.")
    for f in findings:
        print(f"[{f.kind}] {f.masked}: {f.message}")


def cmd_deadline(args):
    from src.limitation.engine import Period, compute_deadline, compute_from_preset
    start = date.fromisoformat(args.start)
    closed = [date.fromisoformat(c) for c in args.closed]
    if args.preset:
        r = compute_from_preset(args.preset, start, (), closed)
    else:
        r = compute_deadline(start, Period(args.years, args.months, args.days), (), closed)
    for s in r.steps:
        print(f"- {s}")
    print(f"\nLAST DAY: {r.last_day.isoformat()}")
    for w in r.warnings:
        print(f"! {w}")


def cmd_matter(args):
    from src.matters.matter_folder import LocalMatterFolder
    path = LocalMatterFolder().create_or_open(args.id, args.forum, args.parties)
    print(f"Matter folder ready at: {path}")


def cmd_ocr(args):
    from src.ingestion.ocr_pipeline import extract_document_pages
    for p in extract_document_pages(args.pdf, languages=args.lang):
        print(f"\n--- Page {p['page_number']} ({p['source_type']}) ---")
        print(p["text"][:500])


def cmd_draft(args):
    from src.llm.provider_router import generate_legal_response
    from src.prompting.refiner import build_compact_prompt, get_clarifying_questions
    from src.verification.citation_parser import verify_citations_against_dataset

    answers = {q["key"]: input(f"• {q['question']} ").strip() for q in get_clarifying_questions(args.task)}
    refined = build_compact_prompt(task_type=args.task, raw_goal=args.goal, answers=answers)
    draft = generate_legal_response(prompt=refined.optimized_prompt, model=args.model)
    print("\n" + draft + "\n\n--- Citation audit ---")
    checks = verify_citations_against_dataset(draft)
    if not checks:
        print("No case citations detected.")
    for c in checks:
        print(f"[{c.status}] {c.citation} ({c.reporter_type}) - {c.notes}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Indian Legal AI Agent")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("dates", help="Build a List of Dates and Events from the facts")
    p.add_argument("--file", required=True)
    p.add_argument("--markdown", action="store_true", help="Output a Markdown table")
    p.set_defaults(func=cmd_dates)

    p = sub.add_parser("check", help="Flag old IPC/CrPC/Evidence Act references")
    p.add_argument("--file", required=True)
    p.add_argument("--offence-date", help="YYYY-MM-DD")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("privacy", help="Scan for personal data and protected identities")
    p.add_argument("--file", required=True)
    p.set_defaults(func=cmd_privacy)

    p = sub.add_parser("deadline", help="Compute a limitation deadline")
    p.add_argument("--start", required=True, help="YYYY-MM-DD")
    p.add_argument("--preset")
    p.add_argument("--years", type=int, default=0)
    p.add_argument("--months", type=int, default=0)
    p.add_argument("--days", type=int, default=0)
    p.add_argument("--closed", action="append", default=[], help="Court closed date (repeatable)")
    p.set_defaults(func=cmd_deadline)

    p = sub.add_parser("matter", help="Create or open an isolated local matter folder")
    p.add_argument("--id", required=True, help="Matter ID, e.g. WP_1234_2026")
    p.add_argument("--forum", default="", help="Court or tribunal")
    p.add_argument("--parties", default="", help="Cause title / parties")
    p.set_defaults(func=cmd_matter)

    p = sub.add_parser("ocr", help="Extract text from a native or scanned PDF (experimental)")
    p.add_argument("--pdf", required=True)
    p.add_argument("--lang", default="eng+hin")
    p.set_defaults(func=cmd_ocr)

    p = sub.add_parser("draft", help="Refine a prompt and generate a draft with a local model (experimental)")
    p.add_argument("--task", required=True, choices=["WRIT_PETITION", "BAIL_APPLICATION", "CONTRACT_REVIEW", "CASE_RESEARCH"])
    p.add_argument("--goal", required=True)
    p.add_argument("--model", default=None)
    p.set_defaults(func=cmd_draft)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
