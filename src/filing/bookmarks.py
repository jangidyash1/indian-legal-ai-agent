"""
Court-ready bookmarks for an Indian e-filing paperbook.

Bookmarks follow the conventions that registries (for example the Delhi High Court) ask for:
- one bookmark per document, in paperbook order, opening the document's first page;
- the page range in every title: "Synopsis (pp. 11–13)", "Court Fee (p. 10)";
- the Prayer as its own bookmark, separate from the petition;
- applications named with the provision: "CM Appl. u/s 151 CPC for exemption (pp. 54–55)";
- each annexure named by its number and contents, never "Colly";
- built last, on the final paginated PDF, so every bookmark opens the right page.

Sections are found in two ways: from the paperbook's INDEX (preferred, since it carries the
registry's own titles and page numbers), and from headings on each page. The result is a
draft list that the user can review and edit before it is written into the PDF.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Sequence, Tuple

from pypdf import PdfReader, PdfWriter

KEEP_UPPER = {
    "CPC", "BNSS", "BNS", "BSA", "IPC", "CRPC", "CR.P.C.", "PMLA", "NDPS", "UAPA", "SC", "ST", "MCC",
    "NEET", "NEET-PG", "UOI", "GNCTD", "DDA", "MCD", "NCT", "CM", "CRL", "WP(C)", "W.P.(C)", "SLP",
    "FIR", "ED", "CBI", "RBI", "SEBI", "IBC", "NCLT", "NCLAT", "DRT", "GST", "PAN", "OA", "LPA", "RFA",
    "FAO", "CS", "OS", "AOR", "II", "III", "IV", "VI", "VII", "VIII", "IX", "XI", "XII",
}

SECTION_PATTERNS: List[Tuple[str, str]] = [
    (r"^INDEX\b", "Index"),
    (r"^LISTING PRO\s?-?FORMA", "Listing Proforma"),
    (r"^OFFICE REPORT", "Office Report"),
    (r"^URGENT APPLICATION", "Urgent Application"),
    (r"^NOTICE OF MOTION", "Notice of Motion"),
    (r"^MEMO OF PARTIES", "Memo of Parties"),
    (r"^COURT FEES?\b", "Court Fee"),
    (r"^SYNOPSIS AND LIST OF DATES", "Synopsis and List of Dates"),
    (r"^SYNOPSIS\b", "Synopsis"),
    (r"^LIST OF DATES", "List of Dates and Events"),
    (r"^(?:CIVIL |CRIMINAL )?WRIT PETITION\b.*", None),
    (r"^(?:PETITION FOR )?SPECIAL LEAVE PETITION\b.*", None),
    (r"^(?:CRIMINAL |CIVIL )?(?:MISC\.? )?(?:PETITION|APPEAL)\b.*UNDER\b.*", None),
    (r"^PRAYER\b", "Prayer"),
    (r"^AFFIDAVIT OF SERVICE", "Affidavit of Service"),
    (r"^AFFIDAVIT\b", "Affidavit"),
    (r"^(?:CM |CRL\.? M\.? )?APPLICATION\b.*", None),
    (r"^VAKALATNAMA", "Vakalatnama"),
    (r"^MEMO OF APPEARANCE", "Memo of Appearance"),
    (r"^PROOF OF SERVICE", "Proof of Service"),
    (r"^CERTIFICATE\b", "Certificate"),
]
ANNEXURE = re.compile(r"^ANNEXURE[\s\-–:]*([A-Z]{1,2})\s*[-–]?\s*(\d{1,3})\b", re.IGNORECASE)
COLLY = re.compile(r"\s*\(?\bcolly\.?\)?", re.IGNORECASE)
INDEX_LINE = re.compile(
    r"^\s*(\d{1,3})[.)]?\s+(.+?)\s*[.…\s]*\s(\d{1,4})(?:\s*(?:-|–|to)\s*(\d{1,4}))?\s*$"
)


@dataclass
class Bookmark:
    title: str
    start: int            # 1-based PDF page
    end: int = 0          # filled in by finalise()
    source: str = ""      # "index", "heading" or "manual"

    def label(self) -> str:
        pages = f"p. {self.start}" if self.start == self.end else f"pp. {self.start}–{self.end}"
        return f"{self.title} ({pages})"


def _smart_title(text: str) -> str:
    """Title-cases ALL-CAPS headings while keeping legal abbreviations and 'u/s'."""
    text = re.sub(r"\s+", " ", text).strip(" .:-–")
    if text != text.upper():
        return text
    small = {"of", "and", "the", "for", "to", "in", "on", "under", "with", "by", "a", "an", "dated", "read"}
    out = []
    for i, word in enumerate(text.split(" ")):
        bare = word.strip("(),;:")
        if bare.upper() in KEEP_UPPER or re.fullmatch(r"[A-Z]-?\d+", bare) or re.fullmatch(r"\d+[A-Z]?", bare):
            out.append(word)
        elif word.lower() in ("u/s", "r/w"):
            out.append(word.lower())
        elif i and word.lower() in small:
            out.append(word.lower())
        else:
            out.append(word.capitalize())
    return " ".join(out)


def clean_title(title: str) -> str:
    title = COLLY.sub("", title)
    title = re.sub(r"\b(?:APPLICATION|Application) (?:UNDER|under) (?:SECTION|Section) ", "Application u/s ", title)
    title = re.sub(r"\s+", " ", title).strip(" ,.-–")
    return _smart_title(title)


def _top_lines(text: str, n: int = 6) -> List[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    return lines[:n]


def detect_from_headings(texts: Sequence[str]) -> List[Bookmark]:
    """Finds the first page of each document from the headings at the top of each page."""
    marks: List[Bookmark] = []
    last_main = "Petition"
    for page_no, text in enumerate(texts, 1):
        for idx, line in enumerate(_top_lines(text)):
            upper = line.upper()
            ann = ANNEXURE.match(upper)
            if ann:
                label = f"Annexure {ann.group(1).upper()}-{ann.group(2)}"
                rest = [l for l in _top_lines(text, 8)[idx + 1: idx + 3]
                        if not re.match(r"^(TRUE|TYPED)\s+COPY\.?$", l, re.IGNORECASE)]
                desc = re.sub(r"^(?:A\s+)?(?:TRUE|TYPED)\s+COPY\s+OF\s+(?:THE\s+)?", "", rest[0], flags=re.IGNORECASE) if rest else ""
                marks.append(Bookmark(f"{label}: {clean_title(desc)}" if desc else label, page_no, source="heading"))
                break
            matched = False
            for pattern, fixed in SECTION_PATTERNS:
                if re.match(pattern, upper):
                    if fixed == "Affidavit":
                        title = "Affidavit"
                    else:
                        title = fixed or clean_title(line)
                    if fixed is None:
                        last_main = "the Application" if upper.startswith(("APPLICATION", "CM ", "CRL")) else "the Petition"
                    if not (marks and marks[-1].title == title and marks[-1].start == page_no - 1 and fixed in (
                            "Index", "Synopsis", "List of Dates and Events", "Memo of Parties", "Vakalatnama")):
                        marks.append(Bookmark(title, page_no, source="heading"))
                    matched = True
                    break
            if matched:
                break
    # continuation pages repeating the same heading are not new documents
    deduped: List[Bookmark] = []
    for m in marks:
        if deduped and deduped[-1].title == m.title and m.title in ("Index", "Synopsis", "Memo of Parties", "Vakalatnama", "List of Dates and Events"):
            continue
        deduped.append(m)
    return deduped


def parse_index(texts: Sequence[str], search_pages: int = 4) -> List[Tuple[str, int, Optional[int]]]:
    """Reads (title, first page, last page or None) from an INDEX in the first few pages."""
    entries: List[Tuple[str, int, Optional[int]]] = []
    for text in texts[:search_pages]:
        if not re.search(r"^\s*INDEX\b", text, re.IGNORECASE | re.MULTILINE):
            continue
        for line in text.splitlines():
            m = INDEX_LINE.match(line)
            if m and not re.search(r"page\s*no", line, re.IGNORECASE):
                entries.append((m.group(2), int(m.group(3)), int(m.group(4)) if m.group(4) else None))
    return entries


def _best_offset(entries: List[Tuple[str, int, Optional[int]]], texts: Sequence[str]) -> int:
    """Index page numbers may not equal PDF pages; pick the offset that best matches headings."""
    def score(offset: int) -> int:
        hits = 0
        for title, page, _ in entries:
            p = page + offset
            if 1 <= p <= len(texts):
                key = re.sub(r"[^a-z0-9 ]", " ", title.lower()).split()
                top = " ".join(_top_lines(texts[p - 1], 8)).lower()
                if key and sum(w in top for w in key[:3]) >= min(2, len(key[:3])):
                    hits += 1
        return hits
    return max(range(-6, 7), key=lambda o: (score(o), -abs(o)))


def from_index(texts: Sequence[str]) -> List[Tuple[Bookmark, int]]:
    """Bookmarks from the index, each with the last page the index gives for it."""
    entries = parse_index(texts)
    if not entries:
        return []
    offset = _best_offset(entries, texts)
    out = []
    for t, p, e in entries:
        if 1 <= p + offset <= len(texts):
            out.append((Bookmark(clean_title(t), p + offset, source="index"), (e or p) + offset))
    return out


def suggest_bookmarks(texts: Sequence[str]) -> List[Bookmark]:
    """Index entries where available, plus any headings (e.g. Prayer) the index does not list."""
    indexed = from_index(texts)
    headed = detect_from_headings(texts)
    if not indexed:
        marks = headed
    else:
        marks = [m for m, _ in indexed]
        starts = {m.start for m in marks}
        inside = {p for m, end in indexed for p in range(m.start + 1, end + 1)}
        for h in headed:
            if h.title == "Prayer" or (h.start not in starts and h.start not in inside):
                marks.append(h)
    if not any(m.start == 1 for m in marks) and texts:
        marks.append(Bookmark("Index" if re.search(r"\bINDEX\b", texts[0], re.IGNORECASE) else "Opening page", 1, source="heading"))
    return finalise(marks, len(texts))


def finalise(marks: List[Bookmark], total_pages: int) -> List[Bookmark]:
    """Sorts, removes duplicates and fills in each bookmark's last page."""
    marks = sorted(marks, key=lambda m: (m.start, m.title != "Prayer"))
    unique: List[Bookmark] = []
    for m in marks:
        m.title = clean_title(m.title)
        if not (1 <= m.start <= total_pages):
            continue
        if unique and unique[-1].start == m.start and unique[-1].title.lower() == m.title.lower():
            continue
        unique.append(m)
    for i, m in enumerate(unique):
        nxt = next((u.start for u in unique[i + 1:] if u.start > m.start), total_pages + 1)
        m.end = max(m.start, nxt - 1)
    _name_affidavits(unique)
    return unique


def _short(title: str) -> str:
    return re.sub(r"\s+under Article .*$", "", title) if title.startswith("Writ Petition") else title


def _name_affidavits(marks: List[Bookmark]) -> None:
    """'Affidavit' becomes 'Affidavit in support of <the document it follows>'."""
    main = None
    for m in marks:
        low = m.title.lower()
        if low.startswith(("affidavit in support", "affidavit of service")):
            continue
        if low == "affidavit":
            if main:
                m.title = f"Affidavit in support of {_short(main)}"
            continue
        if low.startswith(("annexure", "prayer", "index", "vakalatnama", "memo", "court fee", "notice of motion")):
            continue
        main = m.title


def parse_manual(spec: str, total_pages: int) -> List[Bookmark]:
    """Reads lines of 'Title | start page' written by the user."""
    marks = []
    for n, line in enumerate(spec.splitlines(), 1):
        if not line.strip():
            continue
        if "|" not in line:
            raise ValueError(f"Line {n}: use 'Title | page', got {line!r}")
        title, page = line.rsplit("|", 1)
        marks.append(Bookmark(title.strip(), int(page.strip()), source="manual"))
    return finalise(marks, total_pages)


def write_bookmarks(src: str, dst: str, marks: List[Bookmark]) -> str:
    """Writes a copy of src with exactly these bookmarks (old ones replaced), opening with the bookmark pane."""
    reader = PdfReader(src)
    writer = PdfWriter()
    writer.append(reader, import_outline=False)
    for m in marks:
        writer.add_outline_item(m.label(), m.start - 1)
    writer.page_mode = "/UseOutlines"
    with open(dst, "wb") as fh:
        writer.write(fh)
    return dst


def read_bookmarks(reader: PdfReader) -> List[Dict]:
    out = []
    def walk(items, level):
        for item in items:
            if isinstance(item, list):
                walk(item, level + 1)
            else:
                try:
                    page = reader.get_destination_page_number(item) + 1
                except Exception:
                    page = None
                out.append({"title": item.title, "page": page, "level": level})
    walk(reader.outline, 0)
    return out


def bookmarks_as_dicts(marks: List[Bookmark]) -> List[Dict]:
    return [dict(asdict(m), label=m.label()) for m in marks]
