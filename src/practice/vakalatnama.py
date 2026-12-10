"""
Vakalatnama generator: Supreme Court of India (with memo of appearance by the
Advocate-on-Record), Delhi High Court, or any other court or tribunal.

The wording is this project's own plain-English drafting of the usual powers; courts and
Bar Councils have their own requirements (welfare stamps, court fee, format), which the
checks remind the lawyer about. Status: pending lawyer review.
"""

from __future__ import annotations

from typing import Dict, List

STATUS = "pending_lawyer_review"

COURTS = {
    "SCI": ("IN THE SUPREME COURT OF INDIA", "Supreme Court of India"),
    "DHC": ("IN THE HIGH COURT OF DELHI AT NEW DELHI", "Delhi High Court"),
    "OTHER": ("", "Other court or tribunal"),
}

# Form schema used by the web app: key, label, kind, hint/options.
FIELDS = [
    {"key": "court", "label": "Court", "kind": "select", "options": {k: v[1] for k, v in COURTS.items()}},
    {"key": "court_name", "label": "Court name (only for 'Other')", "kind": "text", "hint": "IN THE COURT OF THE DISTRICT JUDGE, JODHPUR"},
    {"key": "case_no", "label": "Case number", "kind": "text", "hint": "W.P.(C) No. ____ of 2026"},
    {"key": "petitioner", "label": "Petitioner / appellant (title)", "kind": "text"},
    {"key": "respondent", "label": "Respondent (title)", "kind": "text"},
    {"key": "role", "label": "Clients appear as", "kind": "select",
     "options": {r: r for r in ("Petitioner(s)", "Respondent(s)", "Appellant(s)", "Applicant(s)", "Plaintiff(s)", "Defendant(s)", "Complainant(s)", "Accused")}},
    {"key": "clients", "label": "Client(s) signing: one per line (name, and capacity for a company)", "kind": "textarea",
     "hint": "Fictional Traders Pvt Ltd, through its Director Mr. A. Example"},
    {"key": "advocates", "label": "Advocate(s): one per line as 'Name | Enrolment No.'", "kind": "textarea", "hint": "A. Advocate | D/1234/2020", "profile": True},
    {"key": "aor_code", "label": "AOR code (Supreme Court)", "kind": "text", "profile": True},
    {"key": "address", "label": "Chamber / office address for service", "kind": "textarea", "profile": True},
    {"key": "contact", "label": "Phone and e-mail", "kind": "text", "profile": True},
    {"key": "compromise", "label": "Authorise compromise / withdrawal", "kind": "check"},
    {"key": "money", "label": "Authorise receiving money on the client's behalf", "kind": "check"},
    {"key": "place", "label": "Place", "kind": "text", "hint": "New Delhi", "profile": True},
    {"key": "date", "label": "Date (dd.mm.yyyy)", "kind": "text"},
]


def _lines(v: str) -> List[str]:
    return [ln.strip() for ln in (v or "").splitlines() if ln.strip()]


def _advocates(v: str) -> List[tuple]:
    out = []
    for ln in _lines(v):
        name, _, enrol = ln.partition("|")
        out.append((name.strip(), enrol.strip()))
    return out


def check(d: Dict[str, str]) -> List[dict]:
    f = []
    add = lambda r, t, m: f.append({"result": r, "title": t, "message": m})
    if not _lines(d.get("clients", "")):
        add("DEFECT", "No client named", "Add the name of every client who will sign.")
    advs = _advocates(d.get("advocates", ""))
    if not advs:
        add("DEFECT", "No advocate named", "Add at least one advocate as 'Name | Enrolment No.'.")
    for name, enrol in advs:
        if not enrol:
            add("CHECK", f"Enrolment number missing for {name}", "Courts expect the enrolment number of every advocate accepting the vakalatnama.")
    if d.get("court") == "SCI":
        if not d.get("aor_code"):
            add("DEFECT", "AOR code missing", "In the Supreme Court the vakalatnama is filed by an Advocate-on-Record, with a memo of appearance.")
    if d.get("court") == "OTHER" and not d.get("court_name"):
        add("DEFECT", "Court name missing", "Enter the full name of the court or tribunal.")
    if d.get("court") in ("DHC", "OTHER"):
        add("CHECK", "Advocates' welfare stamp", "Affix the welfare stamp the State's Advocates Welfare Fund law requires, and any court fee on the vakalatnama, before filing.")
    for k, label in (("case_no", "Case number"), ("petitioner", "Petitioner"), ("respondent", "Respondent"), ("date", "Date")):
        if not d.get(k):
            add("CHECK", f"{label} blank", "Leave a blank only if it will be filled in by hand before filing.")
    if any(", through" in c or " through " in c for c in _lines(d.get("clients", ""))):
        add("CHECK", "Signing for a company or other body", "Keep the board resolution or authority letter ready; registries and opposite parties often ask for it.")
    if not f:
        add("OK", "Nothing missing", "Check the names against the memo of parties before the clients sign.")
    return f


def build(d: Dict[str, str]) -> dict:
    court = d.get("court") or "OTHER"
    heading = COURTS.get(court, COURTS["OTHER"])[0] or (d.get("court_name") or "IN THE COURT OF ____________").upper()
    clients = _lines(d.get("clients", "")) or ["____________"]
    many = len(clients) > 1
    i, my = ("We", "our") if many else ("I", "my")
    advs = _advocates(d.get("advocates", "")) or [("____________", "")]
    adv_names = ", ".join(n for n, _ in advs)
    role = d.get("role") or "Petitioner(s)"
    if not many:
        role = role.replace("(s)", "")
    title = [heading, d.get("case_no") or "____ No. ______ of ______", "IN THE MATTER OF:",
             f"{d.get('petitioner') or '____________'}    …Petitioner(s)/Appellant(s)", "VERSUS",
             f"{d.get('respondent') or '____________'}    …Respondent(s)", "", "VAKALATNAMA"]
    body = [
        f"{i}, {', '.join(clients)}, the {role} in the above matter, appoint and retain {adv_names}, "
        f"Advocate{'s (together and separately)' if len(advs) > 1 else ''}, to act, appear and plead for {'us' if many else 'me'} in this matter "
        f"and in every application, review or execution proceeding connected with it, until it is finally decided.",
        f"For this purpose the Advocate{'s' if len(advs) > 1 else ''} may: file and sign pleadings, applications, affidavits (to be sworn by {'us' if many else 'me'}), "
        "replies and written submissions; file, inspect and take back documents; apply for and receive certified copies; "
        "engage or instruct other advocates, including senior counsel, with " + my + " consent; and take every step needed to conduct the matter.",
    ]
    body.append(
        f"{i} authorise the Advocate{'s' if len(advs) > 1 else ''} to compromise, settle or withdraw the matter."
        if d.get("compromise") == "yes" else
        f"The matter may be compromised, settled or withdrawn only on {my} express written instructions.")
    body.append(
        f"{i} authorise the Advocate{'s' if len(advs) > 1 else ''} to deposit and receive money on {my} behalf and to give receipts for it."
        if d.get("money") == "yes" else
        f"The Advocate{'s' if len(advs) > 1 else ''} may deposit court fees and costs, but may not receive money on {my} behalf without {my} written authority.")
    body.append(f"{i} agree to ratify everything done by the Advocate{'s' if len(advs) > 1 else ''} under this authority. "
                f"{i} will attend court when required and will keep the Advocate{'s' if len(advs) > 1 else ''} informed and instructed. "
                f"If {'we' if many else 'I'} fail to do so, the Advocate{'s' if len(advs) > 1 else ''} will not be responsible for the consequences.")
    sign = [f"Signed by the above-named {role} at {d.get('place') or '________'} on {d.get('date') or '__________'}:"]
    sign += [f"{c}    (Signature) ____________" for c in clients]
    accept = ["ACCEPTED", "Executant" + ("s" if many else "") + " identified by me."]
    accept += [f"{n}, Advocate{(' (Enrolment No. ' + e + ')') if e else ''}    ____________" for n, e in advs]
    if court == "SCI" and d.get("aor_code"):
        accept.append(f"Advocate-on-Record, AOR Code {d.get('aor_code')}")
    accept += [d.get("address") or "", d.get("contact") or ""]
    memo = []
    if court == "SCI":
        memo = [COURTS["SCI"][0], d.get("case_no") or "____ No. ______ of ______",
                f"{d.get('petitioner') or '____________'}    …Petitioner(s)", "VERSUS", f"{d.get('respondent') or '____________'}    …Respondent(s)",
                "", "MEMO OF APPEARANCE", "To,", "The Registrar,", "Supreme Court of India, New Delhi.", "",
                "Sir/Madam,", f"Please enter my appearance on behalf of the {role} in the above matter.", "",
                "Yours faithfully,", "", advs[0][0], f"Advocate-on-Record for the {role}, AOR Code {d.get('aor_code') or '____'}",
                d.get("address") or "", d.get("contact") or "", f"Dated: {d.get('date') or '__________'}"]
    return {"title": title, "body": body, "sign": sign, "accept": accept, "memo": memo, "checks": check(d),
            "status": STATUS, "notice": "Draft vakalatnama: check against the court's current format, welfare stamp and court fee rules before filing."}


def write_docx(d: Dict[str, str], path: str) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.shared import Pt

    out = build(d)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(13)
    for ln in out["title"]:
        p = doc.add_paragraph(ln)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if ln == "VAKALATNAMA":
            p.runs[0].bold = True
    for para in out["body"]:
        p = doc.add_paragraph(para)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    doc.add_paragraph("")
    for ln in out["sign"]:
        doc.add_paragraph(ln)
    doc.add_paragraph("")
    for ln in out["accept"]:
        if ln:
            p = doc.add_paragraph(ln)
            if ln == "ACCEPTED":
                p.runs[0].bold = True
    if out["memo"]:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        for ln in out["memo"]:
            p = doc.add_paragraph(ln)
            if ln in ("MEMO OF APPEARANCE",) or out["memo"].index(ln) < 5:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.save(path)
