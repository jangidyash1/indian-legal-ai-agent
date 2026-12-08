"""
List of Dates generator for Indian pleadings.

Reads the facts of a matter (pasted text, OCR output or a draft) and produces the
"List of Dates and Events" that Indian writ petitions, SLPs and appeals require:
every dated event, in chronological order, with the paragraph it came from.

Deterministic: no language model is used, so nothing is invented. Each date is taken
from the text exactly as written, and anything uncertain is flagged:
- numeric dates are read in the Indian order (DD.MM.YYYY); where day and month could be
  swapped (04.05.2024), the entry is flagged for checking;
- two-digit years are flagged;
- month-only dates ("in March 2024") are listed and flagged.

Usage:
    python -m src.chronology.builder --file facts.txt
    python -m src.chronology.builder --file facts.txt --format markdown
"""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional, Tuple

MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3, "april": 4, "apr": 4,
    "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7, "august": 8, "aug": 8,
    "september": 9, "sept": 9, "sep": 9, "october": 10, "oct": 10, "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}
_MONTH = r"(?P<{name}>" + "|".join(sorted(MONTHS, key=len, reverse=True)) + r")\.?"
_ORD = r"(?:st|nd|rd|th)?"

PATTERNS = [
    ("iso", re.compile(r"(?<![\d.])(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})(?![\d])")),
    ("numeric", re.compile(r"(?<![\d.\w])(?P<d>\d{1,2})[./-](?P<m>\d{1,2})[./-](?P<y>\d{4}|\d{2})(?![\d])")),
    ("day_month_year", re.compile(
        rf"(?<!\d)(?P<d>\d{{1,2}}){_ORD}\s+(?:day\s+of\s+)?{_MONTH.format(name='mon')},?\s+(?P<y>\d{{4}})(?!\d)",
        re.IGNORECASE)),
    ("month_day_year", re.compile(
        rf"\b{_MONTH.format(name='mon')}\s+(?P<d>\d{{1,2}}){_ORD},?\s+(?P<y>\d{{4}})(?!\d)", re.IGNORECASE)),
    ("month_year", re.compile(rf"\b{_MONTH.format(name='mon')},?\s+(?P<y>\d{{4}})(?!\d)", re.IGNORECASE)),
]

_ABBREVIATIONS = "".join(
    rf"(?<!\b{a}\.)"
    for a in ("No", "Nos", "Dr", "Mr", "Mrs", "Ms", "Ltd", "vs", "v", "Sh", "Smt", "p", "pp", "para", "s", "ss", "art", "Ann", "Hon'ble", "Co", "St")
)
_SENTENCE_END = re.compile(r"(?<=[.;?!])" + _ABBREVIATIONS + r"\s+(?=[A-Z(\"'“])")
_PARA_NUMBER = re.compile(r"^\s*(?:\(?(\d{1,3}|[a-z]|[ivx]{1,5})[.)]|Para(?:graph)?\s+(\d{1,3})[.:]?)\s+", re.IGNORECASE)
_LEAD_IN = re.compile(r"^(?:that\s+)?(?:on|dated|by|vide|w\.e\.f\.)\s+(?:or\s+about\s+)?$", re.IGNORECASE)


@dataclass
class DatedEvent:
    date: str                 # ISO date used for sorting (YYYY-MM-DD)
    display_date: str         # as it should appear in the list (DD.MM.YYYY or Month YYYY)
    event: str
    source: str               # e.g. "para 5"
    original: str             # the date exactly as written
    flags: List[str] = field(default_factory=list)


def _year(raw: str, flags: List[str]) -> int:
    if len(raw) == 2:
        flags.append(f"Two-digit year '{raw}' read as {2000 + int(raw) if int(raw) < 50 else 1900 + int(raw)}; check.")
        return 2000 + int(raw) if int(raw) < 50 else 1900 + int(raw)
    return int(raw)


def _parse(kind: str, m: re.Match) -> Optional[Tuple[date, str, List[str]]]:
    flags: List[str] = []
    try:
        if kind == "month_year":
            d = date(int(m["y"]), MONTHS[m["mon"].lower().rstrip(".")], 1)
            flags.append("Month only; exact day not stated.")
            return d, d.strftime("%B %Y"), flags
        month = int(m["m"]) if kind in ("iso", "numeric") else MONTHS[m["mon"].lower().rstrip(".")]
        day, year = int(m["d"]), _year(m["y"], flags)
        d = date(year, month, day)
        if kind == "numeric" and day <= 12 and month <= 12 and day != month:
            flags.append(f"'{m.group(0)}' read as day {day}, month {month} (Indian DD.MM order); check.")
        return d, d.strftime("%d.%m.%Y"), flags
    except (ValueError, KeyError):
        return None


def find_dates(text: str) -> List[Tuple[int, int, date, str, List[str]]]:
    """Returns (start, end, date, display, flags) for every date, without overlaps."""
    found: List[Tuple[int, int, date, str, List[str]]] = []
    for kind, pattern in PATTERNS:
        for m in pattern.finditer(text):
            if any(m.start() < e and m.end() > s for s, e, *_ in found):
                continue
            parsed = _parse(kind, m)
            if parsed:
                found.append((m.start(), m.end(), *parsed))
    return sorted(found)


def _paragraphs(text: str) -> List[Tuple[str, str]]:
    """Splits text into (label, paragraph) using blank lines or numbered paragraphs."""
    blocks = [b.strip() for b in re.split(r"\n\s*\n|\n(?=\s*\(?\d{1,3}[.)]\s)", text) if b.strip()]
    out = []
    for i, block in enumerate(blocks, 1):
        m = _PARA_NUMBER.match(block)
        label = f"para {m.group(1) or m.group(2)}" if m and (m.group(1) or "").isdigit() or (m and m.group(2)) else f"para {i}"
        out.append((label, _PARA_NUMBER.sub("", block, count=1) if m else block))
    return out


def _tidy(sentence: str, start: int, end: int) -> str:
    """Removes a leading 'On <date>,' so the event reads cleanly in the list."""
    before = sentence[:start].strip(" ,")
    if _LEAD_IN.match(before + " ") or before == "":
        rest = sentence[end:].lstrip(" ,:-–")
        if rest:
            sentence = rest[0].upper() + rest[1:]
    sentence = re.sub(r"\s+", " ", sentence).strip()
    return sentence if sentence.endswith((".", "?", "!")) else sentence.rstrip(";,") + "."


def build_list_of_dates(text: str) -> List[DatedEvent]:
    events: List[DatedEvent] = []
    seen = set()
    for label, para in _paragraphs(text):
        for sentence in _SENTENCE_END.split(" ".join(para.split())):
            dates = find_dates(sentence)
            for idx, (s, e, d, display, flags) in enumerate(dates):
                event = _tidy(sentence, s, e) if idx == 0 else re.sub(r"\s+", " ", sentence).strip()
                key = (d, event)
                if key in seen:
                    continue
                seen.add(key)
                events.append(DatedEvent(d.isoformat(), display, event, label, sentence[s:e], flags))
    return sorted(events, key=lambda ev: ev.date)


def to_markdown(events: List[DatedEvent]) -> str:
    lines = ["| Date | Particulars | Source |", "|:--|:--|:--|"]
    for ev in events:
        note = f" *({' '.join(ev.flags)})*" if ev.flags else ""
        lines.append(f"| {ev.display_date} | {ev.event.replace('|', '/')}{note} | {ev.source} |")
    return "\n".join(lines)


def to_court_text(events: List[DatedEvent]) -> str:
    lines = ["LIST OF DATES AND EVENTS", "", f"{'DATE':<16}PARTICULARS", ""]
    for ev in events:
        lines.append(f"{ev.display_date:<16}{ev.event}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a List of Dates from the facts of a matter")
    parser.add_argument("--file", required=True, help="Plain-text file with the facts")
    parser.add_argument("--format", choices=["text", "markdown"], default="text")
    args = parser.parse_args()
    events = build_list_of_dates(Path(args.file).read_text(encoding="utf-8"))
    if not events:
        print("No dates found.")
        return
    print(to_markdown(events) if args.format == "markdown" else to_court_text(events))
    flagged = [ev for ev in events if ev.flags]
    if flagged and args.format == "text":
        print("\nCheck these entries:")
        for ev in flagged:
            print(f"- {ev.display_date} ({ev.source}): {' '.join(ev.flags)}")
    print("\nDraft aid: check every date and event against the record before filing.")


if __name__ == "__main__":
    main()
