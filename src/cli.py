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

Filing (needs pypdf; OCR also needs OCRmyPDF and Tesseract):
    python -m src.cli prepare --pdf petition.pdf --court DHC     # OCR + bookmarks + defect check
    python -m src.cli bookmark --pdf petition.pdf --dry-run       # show suggested bookmarks
    python -m src.cli defects --pdf petition.pdf --court SCI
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


def _out_path(src: str, suffix: str) -> str:
    p = Path(src)
    return str(p.with_name(f"{p.stem}_{suffix}{p.suffix}"))


def cmd_ocr(args):
    from src.filing.pdftext import ocr_pdf
    out = args.out or _out_path(args.pdf, "ocr")
    print(f"Searchable copy written to {ocr_pdf(args.pdf, out, args.lang)}")


def cmd_bookmark(args):
    from pypdf import PdfReader
    from src.filing.bookmarks import parse_manual, suggest_bookmarks, write_bookmarks
    from src.filing.pdftext import page_texts
    texts = page_texts(PdfReader(args.pdf))
    marks = parse_manual(_read(args.titles), len(texts)) if args.titles else suggest_bookmarks(texts)
    for m in marks:
        print(f"{m.start:>4}  {m.label()}")
    if args.dry_run:
        print("\nDry run: nothing written. Save the lines as 'Title | page' in a file and pass --titles to adjust.")
        return
    out = args.out or _out_path(args.pdf, "bookmarked")
    write_bookmarks(args.pdf, out, marks)
    print(f"\nBookmarked copy written to {out}")


def cmd_defects(args):
    from src.filing.defects import check_pdf, format_report
    print(format_report(check_pdf(args.pdf, args.court)))


def cmd_workspace(args):
    from src.filing import workspace as w
    text = w.text_from_docx(args.draft) if args.draft.lower().endswith(".docx") else open(args.draft, encoding="utf-8").read()
    ws = w.extract(text)
    if args.details:
        ws = w.apply_spec(ws, open(args.details, encoding="utf-8").read())
    elif args.save_details:
        open(args.save_details, "w", encoding="utf-8").write(w.to_spec(ws) + "\n")
        print(f"Details written to {args.save_details}. Correct them, then run again with --details.")
    out = w.build(ws)
    for c in out["checks"]:
        print(f"[{c['result']}] {c['title']}: {c['message']}")
    print("Limitation:", out["limitation"]["message"])
    if args.out:
        w.write_docx(ws, args.out)
        print(f"Filing set written to {args.out} (Office Report, Proforma, cover page, Index). Drafts: settle before filing.")


def cmd_prepare(args):
    from pypdf import PdfReader
    from src.filing.bookmarks import suggest_bookmarks, write_bookmarks
    from src.filing.defects import check_pdf, format_report
    from src.filing.pdftext import ocr_available, ocr_pdf, page_texts, pages_without_text
    src = args.pdf
    missing = pages_without_text(page_texts(PdfReader(src)))
    if missing:
        if ocr_available():
            src = ocr_pdf(src, _out_path(args.pdf, "ocr"), args.lang)
            print(f"OCR done for {len(missing)} page(s) without text.")
        else:
            print(f"{len(missing)} page(s) have no text and OCRmyPDF is not installed; continuing without OCR.")
    out = args.out or _out_path(args.pdf, "filing_ready")
    marks = suggest_bookmarks(page_texts(PdfReader(src)))
    write_bookmarks(src, out, marks)
    print(f"{len(marks)} bookmarks added. Review them in the PDF before filing.\n")
    print(format_report(check_pdf(out, args.court)))
    print(f"\nFiling copy: {out} (your original is unchanged)")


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

    p = sub.add_parser("ocr", help="Make a searchable (OCR) copy of a PDF")
    p.add_argument("--pdf", required=True)
    p.add_argument("--out")
    p.add_argument("--lang", default="eng", help="Tesseract languages, e.g. eng+hin")
    p.set_defaults(func=cmd_ocr)

    p = sub.add_parser("bookmark", help="Add court-style bookmarks with page ranges")
    p.add_argument("--pdf", required=True)
    p.add_argument("--out")
    p.add_argument("--titles", help="File of 'Title | start page' lines to use instead of the suggestions")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_bookmark)

    p = sub.add_parser("defects", help="Check a paperbook for common registry defects (pilot)")
    p.add_argument("--pdf", required=True)
    p.add_argument("--court", default="DHC", choices=["DHC", "SCI"])
    p.set_defaults(func=cmd_defects)

    p = sub.add_parser("workspace", help="SC filing workspace: index, office report, cover page, proforma from a draft (pilot)")
    p.add_argument("draft", help=".docx or .txt draft")
    p.add_argument("--details", help="corrected 'key: value' details file")
    p.add_argument("--save-details", help="write the extracted details here for correction")
    p.add_argument("--out", help="write the filing set as .docx")
    p.set_defaults(func=cmd_workspace)

    p = sub.add_parser("prepare", help="OCR, bookmark and defect-check a paperbook in one step")
    p.add_argument("--pdf", required=True)
    p.add_argument("--out")
    p.add_argument("--court", default="DHC", choices=["DHC", "SCI"])
    p.add_argument("--lang", default="eng")
    p.set_defaults(func=cmd_prepare)

    p = sub.add_parser("draft", help="Refine a prompt and generate a draft with a local model (experimental)")
    p.add_argument("--task", required=True, choices=["WRIT_PETITION", "BAIL_APPLICATION", "CONTRACT_REVIEW", "CASE_RESEARCH"])
    p.add_argument("--goal", required=True)
    p.add_argument("--model", default=None)
    p.set_defaults(func=cmd_draft)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
