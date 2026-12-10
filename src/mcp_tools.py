"""
Plain-Python functions behind the MCP server.

Kept separate from the server so they can be tested without the MCP library installed.
Every function returns JSON-serialisable data and says which results are verified.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import List, Optional

from src.chronology.builder import build_list_of_dates, to_court_text, to_markdown
from src.limitation.engine import Period, compute_deadline, compute_from_preset, load_presets
from src.privacy.scanner import scan
from src.statutes.transition import lint
from src.verification.citation_parser import verify_citations_against_dataset

NOTICE = (
    "Calculation and checking aid for qualified lawyers; not legal advice. Entries marked "
    "'pending_lawyer_review' have not yet been verified against the official text."
)


def _parse_date(value: Optional[str], field: str) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format, got {value!r}") from exc


def check_criminal_law_references(text: str, offence_date: Optional[str] = None) -> dict:
    findings = lint(text, _parse_date(offence_date, "offence_date"))
    return {"findings": [asdict(f) for f in findings], "count": len(findings), "notice": NOTICE}


def list_limitation_presets() -> dict:
    presets = [
        {k: p[k] for k in ("id", "description", "source", "period", "starts_from", "verification_status")}
        for p in load_presets().values()
    ]
    return {"presets": presets, "notice": NOTICE}


def calculate_limitation(
    start_date: str,
    preset_id: Optional[str] = None,
    years: int = 0,
    months: int = 0,
    days: int = 0,
    court_closed_dates: Optional[List[str]] = None,
    excluded_periods: Optional[List[List[str]]] = None,
) -> dict:
    start = _parse_date(start_date, "start_date")
    closed = [_parse_date(d, "court_closed_dates") for d in (court_closed_dates or [])]
    ranges = []
    for pair in excluded_periods or []:
        if len(pair) != 2:
            raise ValueError("each excluded period must be [start, end]")
        ranges.append((_parse_date(pair[0], "excluded_periods"), _parse_date(pair[1], "excluded_periods")))

    if preset_id:
        presets = load_presets()
        if preset_id not in presets:
            raise ValueError(f"unknown preset_id {preset_id!r}; use list_limitation_presets")
        result = compute_from_preset(preset_id, start, ranges, closed)
    else:
        if not (years or months or days):
            raise ValueError("give a preset_id or a period in years, months or days")
        result = compute_deadline(start, Period(years, months, days), ranges, closed)

    return {
        "last_day": result.last_day.isoformat(),
        "period_end_before_court_closure": result.period_end.isoformat(),
        "excluded_days": result.excluded_days,
        "steps": result.steps,
        "warnings": result.warnings,
        "source": result.source,
        "verification_status": result.verification_status,
        "notice": NOTICE,
    }


def scan_for_personal_data(text: str) -> dict:
    findings = scan(text)
    return {"findings": [asdict(f) for f in findings], "count": len(findings), "notice": NOTICE}


def build_list_of_dates_and_events(text: str) -> dict:
    events = build_list_of_dates(text)
    return {
        "events": [asdict(e) for e in events],
        "court_format": to_court_text(events) if events else "",
        "markdown": to_markdown(events) if events else "",
        "flagged": sum(1 for e in events if e.flags),
        "notice": "Draft aid: every date and event is taken from the text as written; check each against the record before filing.",
    }


def check_paperbook(pdf_path: str, court: str = "DHC") -> dict:
    from src.filing.defects import check_pdf  # needs pypdf
    return check_pdf(pdf_path, court)


def suggest_paperbook_bookmarks(pdf_path: str) -> dict:
    from pypdf import PdfReader
    from src.filing.bookmarks import bookmarks_as_dicts, suggest_bookmarks
    from src.filing.pdftext import page_texts, pages_without_text
    texts = page_texts(PdfReader(pdf_path))
    return {
        "bookmarks": bookmarks_as_dicts(suggest_bookmarks(texts)),
        "pages_without_text": pages_without_text(texts),
        "note": "Draft bookmarks. Review the titles, then call bookmark_paperbook to write them.",
    }


def bookmark_paperbook(pdf_path: str, output_path: str, titles: Optional[str] = None) -> dict:
    from pypdf import PdfReader
    from src.filing.bookmarks import bookmarks_as_dicts, parse_manual, suggest_bookmarks, write_bookmarks
    from src.filing.pdftext import page_texts
    texts = page_texts(PdfReader(pdf_path))
    marks = parse_manual(titles, len(texts)) if titles else suggest_bookmarks(texts)
    write_bookmarks(pdf_path, output_path, marks)
    return {"output_path": output_path, "bookmarks": bookmarks_as_dicts(marks),
            "note": "A new file was written; the original is unchanged. Click-test every bookmark before filing."}


def prepare_sc_filing(draft_text: str, details: Optional[str] = None, output_path: Optional[str] = None) -> dict:
    from src.filing import workspace as w
    ws = w.extract(draft_text)
    if details:
        ws = w.apply_spec(ws, details)
    out = w.build(ws)
    out["details_spec"] = w.to_spec(ws)
    if output_path:
        w.write_docx(ws, output_path)
        out["output_path"] = output_path
    return out


def draft_vakalatnama(details: dict, output_path: Optional[str] = None) -> dict:
    from src.practice import vakalatnama as vk
    out = vk.build(details)
    if output_path:
        vk.write_docx(details, output_path)
        out["output_path"] = output_path
    return out


def make_fee_invoice(details: dict, output_path: Optional[str] = None) -> dict:
    from src.practice import invoice as inv
    out = inv.build(details)
    if output_path:
        inv.write_docx(details, output_path)
        out["output_path"] = output_path
    return out


def verify_case_citations(text: str) -> dict:
    results = verify_citations_against_dataset(text)
    return {
        "citations": [asdict(r) for r in results],
        "note": (
            "The verified index is currently a small seed list. UNVERIFIED_BLOCKED means the "
            "citation was not found in it and must be checked manually; it does not mean the "
            "citation is wrong."
        ),
    }
