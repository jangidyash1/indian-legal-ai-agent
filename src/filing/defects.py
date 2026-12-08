"""
Registry defect checker for e-filed paperbooks (pilot: Delhi High Court and Supreme Court).

Runs the checks in data/defect_rules.json against a PDF before filing and reports, for each
rule, OK, DEFECT (very likely to be objected to) or CHECK (needs a human look), with the
pages concerned. It reads the PDF locally; nothing is uploaded.

The checks look at the text and bookmarks of the PDF. They cannot see signatures, stamps or
the e-filing dashboard, so a clean report is not a guarantee: the manual checklist for the
court is printed with every report.

Usage:
    python -m src.cli defects --pdf petition.pdf --court DHC
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from pypdf import PdfReader

from src.filing.bookmarks import read_bookmarks
from src.filing.pdftext import page_texts, pages_without_text

DEFAULT_RULES = Path(__file__).resolve().parents[2] / "data" / "defect_rules.json"
COURTS = {"DHC": "Delhi High Court", "SCI": "Supreme Court of India"}


@dataclass
class Finding:
    rule_id: str
    title: str
    result: str                  # OK | DEFECT | CHECK
    message: str
    pages: List[int] = field(default_factory=list)
    basis: str = ""
    status: str = ""


@dataclass
class Doc:
    texts: List[str]
    bookmarks: List[Dict]

    @property
    def full(self) -> str:
        return "\n".join(self.texts)

    def pages_matching(self, pattern: str, flags=re.IGNORECASE) -> List[int]:
        rx = re.compile(pattern, flags)
        return [i for i, t in enumerate(self.texts, 1) if rx.search(t)]

    def heading_pages(self, pattern: str) -> List[int]:
        rx = re.compile(pattern, re.IGNORECASE)
        out = []
        for i, t in enumerate(self.texts, 1):
            top = [l.strip() for l in t.splitlines() if l.strip()][:6]
            if any(rx.match(l) for l in top):
                out.append(i)
        return out


Result = tuple  # (result, message, pages)


def _searchable(d: Doc) -> Result:
    missing = pages_without_text(d.texts)
    if not missing:
        return "OK", "All pages have a text layer.", []
    return "DEFECT", f"{len(missing)} page(s) have no searchable text. OCR the PDF before filing.", missing


def _bookmarks_present(d: Doc) -> Result:
    if d.bookmarks:
        return "OK", f"{len(d.bookmarks)} bookmarks found.", []
    return "DEFECT", "The PDF has no bookmarks. Add one per document (the bookmark tool can draft them).", []


def _bookmarks_order(d: Doc) -> Result:
    pages = [b["page"] for b in d.bookmarks if b["level"] == 0]
    if not pages:
        return "CHECK", "No bookmarks to check.", []
    bad = [b for b in d.bookmarks if b["page"] is None]
    out_of_order = [pages[i] for i in range(1, len(pages)) if pages[i] < pages[i - 1]]
    stated = []
    for b in d.bookmarks:
        m = re.search(r"\(pp?\.\s*(\d+)", b["title"])
        if m and b["page"] and int(m.group(1)) != b["page"]:
            stated.append(b["page"])
    if bad:
        return "DEFECT", f"{len(bad)} bookmark(s) do not point to any page.", []
    if out_of_order:
        return "DEFECT", "Bookmarks are not in paperbook order.", out_of_order
    if stated:
        return "DEFECT", "Some bookmarks state page numbers that differ from the page they open. Rebuild them on the final PDF.", stated
    return "OK", "Bookmarks are in order and open the pages their titles state.", []


def _bookmark_page_numbers(d: Doc) -> Result:
    if not d.bookmarks:
        return "CHECK", "No bookmarks to check.", []
    missing = [b["page"] for b in d.bookmarks if not re.search(r"\(pp?\.\s*\d", b["title"])]
    if missing:
        return "DEFECT", f"{len(missing)} bookmark title(s) do not state page numbers, e.g. 'Synopsis (pp. 11–13)'.", [p for p in missing if p]
    return "OK", "Every bookmark states its pages.", []


def _prayer_bookmark(d: Doc) -> Result:
    has_prayer_text = d.heading_pages(r"^PRAYER\b")
    if any(re.match(r"\s*prayer", b["title"], re.IGNORECASE) for b in d.bookmarks):
        return "OK", "Prayer has its own bookmark.", []
    if has_prayer_text:
        return "DEFECT", "The Prayer has no separate bookmark.", has_prayer_text
    return "CHECK", "No Prayer heading found; check that the prayer is clearly marked.", []


def _no_colly(d: Doc) -> Result:
    pages = d.pages_matching(r"\bcolly\b")
    marks = [b["page"] for b in d.bookmarks if re.search(r"\bcolly\b", b["title"], re.IGNORECASE)]
    if pages or marks:
        return "DEFECT", "'Colly' used. Describe each document instead (e.g. 'Copy of notice dated … with list of candidates').", sorted(set(pages + [m for m in marks if m]))
    return "OK", "No 'Colly' found.", []


PD201_NOTES = {
    "point of law": r"point[s]? of law",
    "statute and rules": r"\b(?:statute|act|rules?|articles?)\b",
    "earlier/connected cases": r"(?:similar|earlier|previous|connected|same) (?:case|matter|petition)|no (?:other|similar) (?:case|petition)",
    "caveat": r"\bcaveat\b",
    "alternative remedy": r"alternat(?:ive|e) remedy",
    "validity of Act/Rule challenged": r"\bvalidity\b|\bvires\b",
    "copy supplied to official respondents": r"(?:copy|copies).{0,40}(?:supplied|served|given)|advance (?:copy|service)",
    "MP/MLA involved": r"\bM\.?P\.?\b|\bM\.?L\.?A\.?\b|member of (?:parliament|legislative)",
    "hard and soft copy identical": r"hard\s*copy|soft\s*copy",
}


def _pd201_index(d: Doc) -> Result:
    front = "\n".join(d.texts[:4])
    if not re.search(r"\bINDEX\b", front, re.IGNORECASE):
        return "DEFECT", "No index on the opening pages. PD 201 requires the prescribed index as the opening sheet.", []
    missing = [name for name, rx in PD201_NOTES.items() if not re.search(rx, front, re.IGNORECASE)]
    if missing:
        return "DEFECT" if len(missing) > 3 else "CHECK", "Index notes possibly missing: " + "; ".join(missing) + ".", [1]
    return "OK", "Index and notes (i)-(ix) appear to be present.", []


def _provision_of_law(d: Doc) -> Result:
    heads = d.heading_pages(r"^(?:CIVIL |CRIMINAL )?(?:WRIT PETITION|PETITION|APPLICATION|SPECIAL LEAVE PETITION)\b")
    bare = []
    for p in heads:
        top = " ".join(l.strip() for l in d.texts[p - 1].splitlines()[:4])
        if not re.search(r"\b(?:ARTICLE|SECTION|ORDER|RULE|U/S|UNDER)\b", top, re.IGNORECASE):
            bare.append(p)
    if not heads:
        return "CHECK", "No petition or application headings found to check.", []
    if bare:
        return "DEFECT", "Heading does not name the provision of law (e.g. 'under Article 226 of the Constitution of India').", bare
    return "OK", "Headings name the provision of law.", []


PLACEHOLDER = r"\bpp?\.\s*_{2,}|\[\s*●\s*\]|\[\s*\]|\bX{3,}\b|_{3,}\s*(?:dated|days?|of)\b|\bTBD\b|<\s*insert"


def _placeholders(d: Doc) -> Result:
    pages = d.pages_matching(PLACEHOLDER)
    if pages:
        return "DEFECT", "Blanks or placeholders left in the text (e.g. 'pp. __', '[●]').", pages
    return "OK", "No placeholders found.", []


def _annexure_sequence(d: Doc) -> Result:
    found = {}
    for p in d.heading_pages(r"^ANNEXURE"):
        top = " ".join(d.texts[p - 1].splitlines()[:3])
        m = re.search(r"ANNEXURE[\s\-–:]*([A-Z]{1,2})\s*[-–]?\s*(\d{1,3})", top, re.IGNORECASE)
        if m:
            found.setdefault(m.group(1).upper(), []).append((int(m.group(2)), p))
    if not found:
        return "CHECK", "No annexure headings found at the top of pages.", []
    problems, pages = [], []
    for series, items in found.items():
        nums = [n for n, _ in items]
        dups = sorted({n for n in nums if nums.count(n) > 1})
        gaps = sorted(set(range(1, max(nums) + 1)) - set(nums))
        if dups:
            problems.append(f"{series}-{', '.join(map(str, dups))} repeated")
            pages += [p for n, p in items if n in dups]
        if gaps:
            problems.append(f"{series}-{', '.join(map(str, gaps))} missing")
        if nums != sorted(nums):
            problems.append(f"{series} series out of order")
    if problems:
        return "DEFECT", "Annexures: " + "; ".join(problems) + ".", sorted(set(pages))
    return "OK", "Annexures numbered in sequence.", []


def _affidavits(d: Doc) -> Result:
    main = d.heading_pages(r"^(?:CIVIL |CRIMINAL )?(?:WRIT PETITION|SPECIAL LEAVE PETITION|PETITION|(?:CM |CRL\.? M\.? )?APPLICATION)\b")
    affs = d.heading_pages(r"^AFFIDAVIT\b(?! OF SERVICE)")
    if len(affs) < len(main):
        return "DEFECT", f"{len(main)} petition/application(s) but only {len(affs)} affidavit(s).", main
    return "OK", f"{len(affs)} affidavit(s) for {len(main)} petition/application(s).", []


def _vakalatnama(d: Doc) -> Result:
    pages = d.heading_pages(r"^VAKALAT")
    if not pages:
        return "DEFECT", "No vakalatnama found.", []
    text = "\n".join(d.texts[p - 1] for p in pages)
    if not re.search(r"enrol|[A-Z]{1,3}\s*/\s*\d{1,6}\s*/\s*\d{4}", text, re.IGNORECASE):
        return "CHECK", "Vakalatnama found, but no enrolment number detected. Check counsel's identification below the client's signature.", pages
    return "OK", "Vakalatnama with enrolment number found.", []


def _implead_by_name(d: Doc) -> Result:
    pages = d.heading_pages(r"^MEMO OF PARTIES")
    if not pages:
        return "CHECK", "No memo of parties found.", []
    text = "\n".join(d.texts[p - 1] for p in pages)
    named = re.findall(r"(?:Shri|Sh\.|Smt\.|Mr\.|Ms\.|Mrs\.|Dr\.)\s+[A-Z][a-z]+[^\n]{0,60}Respondent", text)
    if named:
        return "CHECK", "An official may be impleaded by name. Implead by designation, or explain why the person is named.", pages
    return "OK", "No respondent appears to be impleaded by personal name.", []


def _urgent_undertaking(d: Doc) -> Result:
    pages = d.heading_pages(r"^URGENT APPLICATION")
    if not pages:
        return "OK", "No urgent application.", []
    text = "\n".join(d.texts[p - 1] for p in pages)
    if re.search(r"intimat|nominated counsel|standing counsel", text, re.IGNORECASE):
        return "OK", "Urgent application mentions intimation to counsel.", []
    return "CHECK", "Urgent application may lack the undertaking to intimate the listing date to the nominated counsel.", pages


def _notice_of_motion(d: Doc) -> Result:
    if d.heading_pages(r"^NOTICE OF MOTION") or d.pages_matching(r"advance (?:copy|service)"):
        return "OK", "Notice of motion / advance service found.", []
    return "CHECK", "No notice of motion or proof of advance service found.", []


def _presence(pattern: str, ok: str, missing: str) -> Callable[[Doc], Result]:
    def check(d: Doc) -> Result:
        pages = d.pages_matching(pattern)
        return ("OK", ok, []) if pages else ("CHECK", missing, [])
    return check


CHECKS: Dict[str, Callable[[Doc], Result]] = {
    "searchable": _searchable,
    "bookmarks_present": _bookmarks_present,
    "bookmarks_order": _bookmarks_order,
    "bookmark_page_numbers": _bookmark_page_numbers,
    "prayer_bookmark": _prayer_bookmark,
    "no_colly": _no_colly,
    "pd201_index": _pd201_index,
    "provision_of_law": _provision_of_law,
    "placeholders": _placeholders,
    "annexure_sequence": _annexure_sequence,
    "affidavits": _affidavits,
    "vakalatnama": _vakalatnama,
    "implead_by_name": _implead_by_name,
    "urgent_undertaking": _urgent_undertaking,
    "notice_of_motion": _notice_of_motion,
    "sci_listing_proforma": _presence(r"listing\s+pro\s?-?forma", "Listing proforma found.", "No listing proforma found."),
    "sci_synopsis": _presence(r"synopsis", "Synopsis found.", "No synopsis and list of dates found."),
    "sci_certificate": _presence(r"confined (?:only )?to the pleadings|certified that the (?:special leave )?petition is confined",
                                 "Certificate found.", "No certificate that the petition is confined to the pleadings below found."),
    "sci_impugned": _presence(r"impugned (?:judgment|order)", "Impugned judgment/order referred to.", "No impugned judgment or order found."),
    "sci_aor": _presence(r"advocate[\s-]*on[\s-]*record|\bAOR\b", "Advocate-on-Record named.", "No Advocate-on-Record or memo of appearance found."),
}


def load_rules(path: Optional[str] = None) -> Dict:
    return json.loads(Path(path or DEFAULT_RULES).read_text(encoding="utf-8"))


def check_texts(texts: List[str], bookmarks: List[Dict], court: str = "DHC", rules_path: Optional[str] = None) -> Dict:
    court = court.upper()
    if court not in COURTS:
        raise ValueError(f"court must be one of {', '.join(COURTS)}")
    data = load_rules(rules_path)
    doc = Doc(texts, bookmarks)
    findings = []
    for rule in data["rules"]:
        if court not in rule["courts"]:
            continue
        result, message, pages = CHECKS[rule["check"]](doc)
        findings.append(Finding(rule["id"], rule["title"], result, message, pages, rule["basis"], rule["status"]))
    counts = {r: sum(f.result == r for f in findings) for r in ("DEFECT", "CHECK", "OK")}
    return {
        "court": COURTS[court],
        "pages": len(texts),
        "summary": counts,
        "findings": [asdict(f) for f in findings],
        "manual_checklist": data["manual_checklist"].get(court, []),
        "notice": "Pilot. Automated checks read text and bookmarks only; they cannot see signatures, stamps or "
                  "the e-filing dashboard. Check the court's current practice directions before filing.",
    }


def check_pdf(path: str, court: str = "DHC") -> Dict:
    reader = PdfReader(path)
    return check_texts(page_texts(reader), read_bookmarks(reader), court)


def format_report(report: Dict) -> str:
    lines = [f"Defect check: {report['court']} ({report['pages']} pages)",
             f"{report['summary']['DEFECT']} defect(s), {report['summary']['CHECK']} to check, {report['summary']['OK']} OK", ""]
    order = {"DEFECT": 0, "CHECK": 1, "OK": 2}
    for f in sorted(report["findings"], key=lambda f: order[f["result"]]):
        pages = f" [pp. {', '.join(map(str, f['pages'][:12]))}]" if f["pages"] else ""
        lines.append(f"[{f['result']}] {f['title']}: {f['message']}{pages}")
    lines += ["", "Also check by hand:"] + [f"- {item}" for item in report["manual_checklist"]]
    lines += ["", report["notice"]]
    return "\n".join(lines)
