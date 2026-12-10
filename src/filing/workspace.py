"""
Filing workspace (pilot: Supreme Court of India).

From the text of a draft (an SLP, writ petition, review or transfer petition) it extracts
the matter details, lets the lawyer correct them, and then:

1. drafts the Index (Part I: paper book; Part II: file only), the Office Report on
   Limitation, the cover page of the paper book and the Proforma for First Listing; and
2. cross-checks them: annexure numbering, annexures cited in the List of Dates against the
   body, limitation (with any certified-copy time under s. 12(2), Limitation Act) against
   the applications filed, and blanks left in the details.

The layouts are written from the Supreme Court Rules, 2013 and the forms the Court
publishes; they are this project's own text, not a copy of any other tool. Every output is
a draft for the Advocate-on-Record to settle. Status: pending lawyer review.

Usage:
    python -m src.cli workspace draft.docx --out filing_set.docx
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from src.limitation.engine import Period, compute_deadline

STATUS = "pending_lawyer_review"

# Proceedings: heading, jurisdiction, limitation in days from the impugned order (None: no
# period under the Rules), and the basis. Pending lawyer review.
PROCEEDINGS: Dict[str, dict] = {
    "SLP(C)": {"title": "SPECIAL LEAVE PETITION (CIVIL)", "jurisdiction": "CIVIL APPELLATE JURISDICTION",
               "days": 90, "basis": "Supreme Court Rules, 2013, Order XXI: 90 days from the judgment or order"},
    "SLP(Crl)": {"title": "SPECIAL LEAVE PETITION (CRIMINAL)", "jurisdiction": "CRIMINAL APPELLATE JURISDICTION",
                 "days": 90, "basis": "Supreme Court Rules, 2013, Order XXII: 90 days from the judgment or order"},
    "SLP(C)-cert": {"title": "SPECIAL LEAVE PETITION (CIVIL)", "jurisdiction": "CIVIL APPELLATE JURISDICTION",
                    "days": 60, "basis": "Supreme Court Rules, 2013, Order XXI: 60 days from refusal of a certificate of fitness"},
    "SLP(Crl)-cert": {"title": "SPECIAL LEAVE PETITION (CRIMINAL)", "jurisdiction": "CRIMINAL APPELLATE JURISDICTION",
                      "days": 60, "basis": "Supreme Court Rules, 2013, Order XXII: 60 days from refusal of a certificate of fitness"},
    "Review": {"title": "REVIEW PETITION", "jurisdiction": "CIVIL APPELLATE JURISDICTION",
               "days": 30, "basis": "Supreme Court Rules, 2013, Order XLVII: 30 days from the judgment or order"},
    "WP(C)": {"title": "WRIT PETITION (CIVIL)", "jurisdiction": "CIVIL ORIGINAL JURISDICTION",
              "days": None, "basis": "Article 32: no period under the Rules (delay and laches may still apply)"},
    "WP(Crl)": {"title": "WRIT PETITION (CRIMINAL)", "jurisdiction": "CRIMINAL ORIGINAL JURISDICTION",
                "days": None, "basis": "Article 32: no period under the Rules (delay and laches may still apply)"},
    "TP(C)": {"title": "TRANSFER PETITION (CIVIL)", "jurisdiction": "CIVIL ORIGINAL JURISDICTION",
              "days": None, "basis": "No period under the Rules"},
    "TP(Crl)": {"title": "TRANSFER PETITION (CRIMINAL)", "jurisdiction": "CRIMINAL ORIGINAL JURISDICTION",
                "days": None, "basis": "No period under the Rules"},
}

FIELDS = [  # key, label (the order of the editable details)
    ("proceeding", "Proceeding (" + ", ".join(PROCEEDINGS) + ")"),
    ("year", "Year of filing"),
    ("petitioner", "Petitioner(s), first named"),
    ("petitioner_count", "Number of petitioners"),
    ("respondent", "Respondent(s), first named"),
    ("respondent_count", "Number of respondents"),
    ("impugned_court", "Court or tribunal below"),
    ("impugned_case", "Case number below"),
    ("impugned_date", "Date of impugned judgment/order (dd.mm.yyyy)"),
    ("impugned_nature", "Impugned order: final or interim"),
    ("judges", "Judge(s) below"),
    ("copy_applied", "Certified copy applied on (dd.mm.yyyy, blank if not applied)"),
    ("copy_ready", "Certified copy ready on (dd.mm.yyyy)"),
    ("filing_date", "Intended date of filing (dd.mm.yyyy)"),
    ("act", "Central/State Act involved"),
    ("section", "Section(s)"),
    ("category", "Subject category (SC classification)"),
    ("aor", "Advocate-on-Record (name)"),
    ("aor_code", "AOR code"),
]

DATE_RX = r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})"
MONTHS = "january february march april may june july august september october november december".split()


@dataclass
class Workspace:
    details: Dict[str, str] = field(default_factory=dict)
    annexures: List[Tuple[str, str]] = field(default_factory=list)   # (label, description)
    applications: List[str] = field(default_factory=list)
    lod_annexures: List[str] = field(default_factory=list)            # labels cited in List of Dates
    body_annexures: List[str] = field(default_factory=list)           # labels cited outside it


# ---------------------------------------------------------------- extraction

def _date(text: str) -> Optional[date]:
    text = (text or "").strip()
    m = re.fullmatch(DATE_RX, text)
    if m:
        d, mo, y = map(int, m.groups())
        try:
            return date(y, mo, d)
        except ValueError:
            return None
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})", text)
    if m and m.group(2).lower() in MONTHS:
        try:
            return date(int(m.group(3)), MONTHS.index(m.group(2).lower()) + 1, int(m.group(1)))
        except ValueError:
            return None
    return None


def _fmt(d: Optional[date]) -> str:
    return d.strftime("%d.%m.%Y") if d else ""


def _norm_label(n: str) -> str:
    return "P-" + n.lstrip("0")


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip(" .,:;-")


def extract(text: str) -> Workspace:
    """Best-effort extraction from the draft. Every value must be checked by the lawyer."""
    t = text.replace("\r", "")
    ws = Workspace()
    d = {k: "" for k, _ in FIELDS}
    up = t.upper()

    if "SPECIAL LEAVE PETITION" in up:
        d["proceeding"] = "SLP(Crl)" if "CRIMINAL" in up[:3000] else "SLP(C)"
    elif "REVIEW PETITION" in up[:3000]:
        d["proceeding"] = "Review"
    elif "TRANSFER PETITION" in up[:3000]:
        d["proceeding"] = "TP(Crl)" if "CRIMINAL" in up[:3000] else "TP(C)"
    elif "WRIT PETITION" in up[:3000]:
        d["proceeding"] = "WP(Crl)" if "CRIMINAL" in up[:3000] else "WP(C)"
    if d["proceeding"].startswith("SLP") and re.search(r"refus\w+ (?:of )?(?:the )?certificate", t, re.I):
        d["proceeding"] += "-cert"
    d["year"] = str(date.today().year)

    # Parties: "NAME ... Petitioner(s)" / "NAME ... Respondent(s)" (first occurrence of each).
    for role, key in (("PETITIONER", "petitioner"), ("RESPONDENT", "respondent")):
        m = re.search(r"([^\n]{3,200}?)\s*(?:\.{2,}|…)\s*" + role + r"(?:\(S\)|S)?\b", t, re.I)
        if m:
            d[key] = _clean(re.sub(r"^(?:IN THE MATTER OF|BETWEEN|AND|VERSUS)\s*:?", "", m.group(1), flags=re.I))
        d[key + "_count"] = str(len(set(re.findall(r"\b" + role + r"\s+NO\.?\s*(\d+)", up))) or (1 if d[key] else ""))

    # Impugned order.
    m = re.search(r"impugned[^.]{0,60}?(?:judgment|order)[^.]{0,80}?dated\s+(\d{1,2}[./-]\d{1,2}[./-]\d{4}|\d{1,2}(?:st|nd|rd|th)?\s+[A-Z][a-z]+,?\s+\d{4})", t, re.I)
    if m:
        d["impugned_date"] = _fmt(_date(m.group(1)))
        window = t[m.start(): m.start() + 400]
        d["impugned_nature"] = "interim" if re.search(r"\binterim\b", window, re.I) else "final"
        hc = re.search(r"(High Court of [A-Z][A-Za-z ]+?(?: at [A-Z][a-z]+(?: [A-Z][a-z]+)*)?|[A-Z][A-Za-z ]+ Tribunal)(?=[ ,.]|$)", window)
        case = re.search(r"((?:[A-Z][A-Za-z.()]*\s?){1,4}No\.?\s*[\d/]+\s*of\s*\d{4})", window)
        if hc:
            d["impugned_court"] = _clean(hc.group(1))
        if case:
            d["impugned_case"] = _clean(case.group(1))
    if not d["impugned_court"]:
        hc = re.search(r"High Court of [A-Z][A-Za-z ]+?(?: at [A-Z][a-z]+(?: [A-Z][a-z]+)*)?(?=[ ,.]|$)", t)
        d["impugned_court"] = _clean(hc.group(0)) if hc else ""
    m = re.search(r"(?:Hon'?ble|coram)[^\n]{0,20}?((?:Mr\.|Ms\.|Mrs\.)?\s*Justice[^\n.;]{3,120})", t, re.I)
    if m:
        d["judges"] = _clean(m.group(1))
    m = re.search(r"\b(?:under|u/s)\s+Sections?\s+([\dA-Z(), &/-]+?)\s+of\s+(?:the\s+)?([A-Z][A-Za-z ,()]+?Act,?\s*\d{4})", t)
    if m:
        d["section"], d["act"] = _clean(m.group(1)), _clean(m.group(2))
    d["filing_date"] = _fmt(date.today())
    ws.details = d

    # Annexures, with the description from the sentence that introduces them.
    lod = re.search(r"LIST OF DATES(.*?)(?:\n\s*(?:IN THE SUPREME COURT|SPECIAL LEAVE PETITION|WRIT PETITION|TRANSFER PETITION|REVIEW PETITION)\b|\Z)", t, re.S | re.I)
    lod_span = lod.span(1) if lod else (0, 0)
    seen: Dict[str, str] = {}
    for m in re.finditer(r"ANNEXURE[\s-]*P[\s-]*(\d+)", t, re.I):
        label = _norm_label(m.group(1))
        (ws.lod_annexures if lod_span[0] <= m.start() < lod_span[1] else ws.body_annexures).append(label)
        if seen.get(label):
            continue
        before = t[max(0, m.start() - 300): m.start()]
        after = t[m.end(): m.end() + 160]
        desc = ""
        dms = list(re.finditer(r"cop(?:y|ies)\s+of\s+(?:the\s+)?(.{5,150}?)\s*(?:is|are|has been|have been)\s+(?:annexed|marked|filed|enclosed)\b[^\n]*$", before, re.I))
        dm = dms[-1] if dms else None
        if dm:
            desc = dm.group(1)
        else:
            am = re.match(r"\s*[:\-–]\s*([^\n]{5,150})", after)
            desc = am.group(1) if am else ""
        desc = _clean(desc)
        if desc:
            desc = "True copy of the " + desc if not desc.lower().startswith(("true copy", "copy")) else desc[0].upper() + desc[1:]
        seen[label] = desc
    ws.annexures = sorted(seen.items(), key=lambda kv: int(kv[0][2:]))
    ws.lod_annexures = sorted(set(ws.lod_annexures), key=lambda s: int(s[2:]))
    ws.body_annexures = sorted(set(ws.body_annexures), key=lambda s: int(s[2:]))

    apps = []
    for m in re.finditer(r"(?:^|\n)\s*(?:I\.A\.\s*No\.?[^\n]{0,20}\n\s*)?(APPLICATION\s+(?:FOR|SEEKING|UNDER)\s+[^\n]{5,160})", t, re.I):
        a = _clean(m.group(1))
        a = a[0] + a[1:].lower() if a.isupper() else a
        if a.lower() not in {x.lower() for x in apps}:
            apps.append(a)
    ws.applications = apps
    return ws


# ------------------------------------------------------------ editable spec

def to_spec(ws: Workspace) -> str:
    lines = [f"{k}: {ws.details.get(k, '')}" for k, _ in FIELDS]
    lines += [f"annexure {lab}: {desc}" for lab, desc in ws.annexures]
    lines += [f"application: {a}" for a in ws.applications]
    return "\n".join(lines)


def from_spec(spec: str, base: Optional[Workspace] = None) -> Workspace:
    ws = Workspace(details={k: "" for k, _ in FIELDS})
    if base:
        ws.lod_annexures, ws.body_annexures = base.lod_annexures, base.body_annexures
    for raw in spec.splitlines():
        if ":" not in raw:
            continue
        key, value = raw.split(":", 1)
        key, value = key.strip(), value.strip()
        m = re.fullmatch(r"annexure\s+P?-?\s*(\d+)", key, re.I)
        if m:
            ws.annexures.append((_norm_label(m.group(1)), value))
        elif key.lower() == "application":
            if value:
                ws.applications.append(value)
        elif key in ws.details:
            ws.details[key] = value
    return ws


def apply_spec(ws: Workspace, spec: str) -> Workspace:
    """Override some details: only the keys given change; annexure or application lines, if
    any are given, replace that whole list."""
    over = from_spec(spec)
    given = {ln.split(":", 1)[0].strip() for ln in spec.splitlines() if ":" in ln}
    out = from_spec(to_spec(ws), ws)
    out.details.update({k: v for k, v in over.details.items() if k in given})
    if over.annexures:
        out.annexures = over.annexures
    if over.applications:
        out.applications = over.applications
    return out


# ------------------------------------------------------------------- checks

def limitation(ws: Workspace) -> dict:
    d = ws.details
    p = PROCEEDINGS.get(d.get("proceeding", ""))
    if not p:
        return {"status": "unknown", "message": "Choose the proceeding to work out limitation."}
    if p["days"] is None:
        return {"status": "none", "message": p["basis"], "basis": p["basis"]}
    start, filing = _date(d.get("impugned_date", "")), _date(d.get("filing_date", "")) or date.today()
    if not start:
        return {"status": "unknown", "message": "Enter the date of the impugned order to work out limitation."}
    excluded = []
    a, r = _date(d.get("copy_applied", "")), _date(d.get("copy_ready", ""))
    if a and r and r >= a:
        excluded.append((a, r))
    res = compute_deadline(start, Period(days=p["days"]), excluded, source=p["basis"], verification_status=STATUS)
    delay = (filing - res.last_day).days
    out = {"basis": p["basis"], "last_day": _fmt(res.last_day), "steps": res.steps, "excluded_days": res.excluded_days,
           "delay_days": max(0, delay), "status": "within" if delay <= 0 else "delay"}
    out["message"] = (f"Within time: the last day is {out['last_day']}." if delay <= 0 else
                      f"Delay of {delay} day(s): the last day was {out['last_day']}. An application for condonation of delay is needed.")
    out["message"] += " If the Court is closed on the last day, filing on the reopening day is in time; check the Court's calendar."
    return out


def check(ws: Workspace) -> List[dict]:
    f: List[dict] = []
    add = lambda level, title, msg: f.append({"result": level, "title": title, "message": msg})
    d = ws.details
    for key, label in FIELDS:
        if not d.get(key) and key not in ("copy_applied", "copy_ready", "judges", "act", "section", "category"):
            add("CHECK", f"{label}: blank", "Fill this in; it carries into the cover page, index and proforma.")
    nums = [int(lab[2:]) for lab, _ in ws.annexures]
    if nums and nums != list(range(1, len(nums) + 1)):
        add("DEFECT", "Annexures are not numbered in sequence", f"Found {', '.join('P-%d' % n for n in nums)}; expected P-1 to P-{len(nums)} with no gaps.")
    for lab, desc in ws.annexures:
        if not desc:
            add("CHECK", f"Annexure {lab}: no description", "Describe the document and its date (avoid 'Colly').")
        if re.search(r"\bcolly\b", desc, re.I):
            add("DEFECT", f"Annexure {lab}: 'Colly'", "Describe each document separately instead of 'Colly'.")
    if ws.lod_annexures and ws.body_annexures:
        only_lod = sorted(set(ws.lod_annexures) - set(ws.body_annexures), key=lambda s: int(s[2:]))
        only_body = sorted(set(ws.body_annexures) - set(ws.lod_annexures), key=lambda s: int(s[2:]))
        if only_lod:
            add("CHECK", "Annexures in the List of Dates but not in the petition", ", ".join(only_lod))
        if only_body:
            add("CHECK", "Annexures in the petition but not in the List of Dates", ", ".join(only_body))
    lim = limitation(ws)
    apps = " ".join(ws.applications).lower()
    if lim["status"] == "delay" and "condon" not in apps:
        add("DEFECT", "Delay without an application for condonation", lim["message"])
    if lim["status"] == "within" and "condon" in apps:
        add("CHECK", "Application for condonation of delay, but the petition seems within time", lim["message"])
    if d.get("proceeding", "").startswith("SLP") and not d.get("copy_applied") and "certified copy" not in apps:
        add("CHECK", "No certified copy, and no application for exemption from filing it",
            "File the certified copy of the impugned order, or an application for exemption from filing it.")
    if not f:
        add("OK", "No inconsistencies found", "Still check every document against the Rules before filing.")
    return f


# -------------------------------------------------------------- documents

def _title_block(d: Dict[str, str]) -> List[str]:
    p = PROCEEDINGS.get(d.get("proceeding", ""), {"title": "PETITION", "jurisdiction": ""})
    lines = ["IN THE SUPREME COURT OF INDIA", p["jurisdiction"], f"{p['title']} No. ________ OF {d.get('year') or '____'}"]
    if d.get("proceeding", "").startswith(("SLP", "Review")):
        nature = "interim" if d.get("impugned_nature") == "interim" else "final"
        lines.append(f"(Arising out of the impugned {nature} judgment and order dated {d.get('impugned_date') or '__________'} "
                     f"passed by the {d.get('impugned_court') or '__________'} in {d.get('impugned_case') or '__________'})")
    return lines


def _parties(d: Dict[str, str]) -> List[Tuple[str, str]]:
    pe = (d.get("petitioner") or "__________") + (" & Ors." if d.get("petitioner_count", "1") not in ("", "1") else "")
    re_ = (d.get("respondent") or "__________") + (" & Ors." if d.get("respondent_count", "1") not in ("", "1") else "")
    return [(pe, "…Petitioner(s)"), ("VERSUS", ""), (re_, "…Respondent(s)")]


def index_rows(ws: Workspace) -> List[Tuple[str, str, str]]:
    """(particulars, part, remarks). Part I: paper book; Part II: file only."""
    d = ws.details
    rows = [("Office Report on Limitation", "I", ""), ("Listing Proforma", "I", ""),
            ("Cover page of the paper book", "II", ""), ("Index of Record of Proceedings", "II", ""),
            ("Limitation report prepared by the Registry", "II", ""), ("Defect list", "II", ""), ("Note sheet", "II", ""),
            ("Synopsis and List of Dates", "I", "")]
    if d.get("proceeding", "").startswith(("SLP", "Review")):
        rows.append((f"Copy of the impugned {d.get('impugned_nature') or 'final'} judgment and order dated "
                     f"{d.get('impugned_date') or '__________'} passed by the {d.get('impugned_court') or '__________'} "
                     f"in {d.get('impugned_case') or '__________'}", "I", ""))
    p = PROCEEDINGS.get(d.get("proceeding", ""), {"title": "Petition"})
    rows.append((p["title"].title().replace("(Civil)", "(Civil)") + " with affidavit", "I", ""))
    for lab, desc in ws.annexures:
        rows.append((f"Annexure {lab}: {desc or '__________'}", "I", ""))
    for a in ws.applications:
        rows.append((f"I.A. No. ______ of {d.get('year') or '____'}: {a}, with affidavit", "I", ""))
    rows += [("Filing memo", "II", ""), ("Vakalatnama and memo of appearance", "II", "")]
    return rows


def office_report(ws: Workspace) -> List[str]:
    lim = limitation(ws)
    d = ws.details
    within = "☑" if lim["status"] in ("within", "none") else "☐"
    delayed = "☑" if lim["status"] == "delay" else "☐"
    delay = str(lim.get("delay_days") or "____")
    return [
        "OFFICE REPORT ON LIMITATION",
        f"{within} 1. The petition is within time.",
        f"{delayed} 2. The petition is barred by time and there is delay of {delay if delayed == '☑' else '____'} days in filing it "
        f"against the order dated {d.get('impugned_date') or '__________'}, and an application for condonation of "
        f"{delay if delayed == '☑' else '____'} days' delay has been filed.",
        "☐ 3. There is delay of ____ days in refiling the petition, and an application for condonation of ____ days' delay in refiling has been filed.",
        "",
        "BRANCH OFFICER",
        f"New Delhi; Dated: {d.get('filing_date') or '__________'}",
        "",
        "Working (for the Advocate-on-Record; not part of the report): " + lim["message"] + (" " + " ".join(lim.get("steps", [])) if lim.get("steps") else ""),
    ]


def proforma(ws: Workspace) -> List[Tuple[str, str]]:
    d = ws.details
    crim = "Crl" in d.get("proceeding", "")
    return [
        ("The case pertains to", f"Act: {d.get('act') or '____'}; Section: {d.get('section') or '____'}"),
        ("Impugned order", f"{d.get('impugned_nature') or 'final'} order dated {d.get('impugned_date') or '____'}"),
        ("Court / tribunal below", d.get("impugned_court") or "____"),
        ("Name(s) of judge(s)", d.get("judges") or "____"),
        ("1. Nature of matter", "Criminal" if crim else "Civil"),
        ("2. Petitioner / appellant No. 1", d.get("petitioner") or "____"),
        ("   E-mail ID / mobile phone number", "____"),
        ("3. Respondent No. 1", d.get("respondent") or "____"),
        ("   E-mail ID / mobile phone number", "____"),
        ("4. Main category classification / sub-classification", d.get("category") or "____"),
        ("5. Not to be listed before", "____"),
        ("6. Similar disposed of / pending matters, with citation", "____"),
        ("7. Criminal matters: surrender; FIR No. and date; police station; sentence; period undergone", "____" if crim else "Not applicable"),
        ("8. Land acquisition matters (notification dates)", "____"),
        ("9. Tax matters (tax effect)", "____"),
        ("10. Special category of first petitioner (senior citizen, SC/ST, woman/child, disabled, legal aid, in custody)", "____"),
        ("11. Vehicle number (motor accident claims)", "____"),
        ("Date", d.get("filing_date") or "____"),
        ("Advocate-on-Record", f"{d.get('aor') or '____'} (AOR code {d.get('aor_code') or '____'})"),
    ]


def cover_page(ws: Workspace) -> List[str]:
    d = ws.details
    lines = _title_block(d) + ["", "IN THE MATTER OF:"]
    lines += [f"{a}    {b}".rstrip() for a, b in _parties(d)]
    for a in ws.applications:
        lines += ["", f"WITH I.A. No. ______ of {d.get('year') or '____'}", f"({a})"]
    lines += ["", "PAPER BOOK", "(FOR INDEX KINDLY SEE INSIDE)", "",
              f"ADVOCATE FOR THE PETITIONER(S): {d.get('aor') or '__________'} (AOR code {d.get('aor_code') or '____'})"]
    return lines


def build(ws: Workspace) -> dict:
    return {"details": ws.details, "annexures": ws.annexures, "applications": ws.applications,
            "limitation": limitation(ws), "checks": check(ws), "index": index_rows(ws),
            "office_report": office_report(ws), "cover_page": cover_page(ws), "proforma": proforma(ws),
            "status": STATUS,
            "notice": "Drafts for the Advocate-on-Record to settle against the Supreme Court Rules, 2013 and the Court's current forms. Not legal advice."}


def write_docx(ws: Workspace, path: str) -> None:
    """One .docx with the four documents, each starting on a new page (needs python-docx)."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.shared import Pt

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(14)

    def centred(lines):
        for ln in lines:
            p = doc.add_paragraph(ln)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def page_break():
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    out = build(ws)
    for ln in out["office_report"]:
        p = doc.add_paragraph(ln)
        if ln in ("OFFICE REPORT ON LIMITATION",):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    page_break()
    centred(["PROFORMA FOR FIRST LISTING"])
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    for k, v in out["proforma"]:
        c = t.add_row().cells
        c[0].text, c[1].text = k, v
    page_break()
    centred(out["cover_page"])
    page_break()
    centred(_title_block(ws.details) + ["", "INDEX"])
    t = doc.add_table(rows=1, cols=4)
    t.style = "Table Grid"
    for c, h in zip(t.rows[0].cells, ("S. No.", "Particulars of document", "Page No. of part to which it belongs (Part I / Part II)", "Remarks")):
        c.text = h
    for i, (part, which, rem) in enumerate(out["index"], 1):
        c = t.add_row().cells
        c[0].text, c[1].text, c[2].text, c[3].text = str(i), part, f"Part {which}: ____", rem
    doc.add_paragraph("")
    doc.add_paragraph("Draft prepared with an open-source aid; to be settled by the Advocate-on-Record. Pending lawyer review.")
    doc.save(path)


def text_from_docx(path: str) -> str:
    from docx import Document
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text for c in row.cells))
    return "\n".join(parts)
