"""
Professional fee invoice for advocates.

Fees and out-of-pocket expenses (court fee, clerkage, travel) are kept apart, advances
and TDS are set off, the total is written in words in Indian numbering, and the GST
position for legal services is stated according to who the client is:

- client is a business entity: GST, if applicable, is payable by the client under reverse
  charge (Notification No. 13/2017-Central Tax (Rate), entry 2);
- any other client: legal services by an advocate are exempt (Notification No.
  12/2017-Central Tax (Rate), entry 45).

Status: pending lawyer review; the advocate is responsible for the tax position.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Dict, List, Tuple

STATUS = "pending_lawyer_review"

FIELDS = [
    {"key": "adv_name", "label": "Advocate / firm name", "kind": "text", "profile": True},
    {"key": "adv_address", "label": "Office address", "kind": "textarea", "profile": True},
    {"key": "adv_contact", "label": "Phone and e-mail", "kind": "text", "profile": True},
    {"key": "adv_pan", "label": "PAN", "kind": "text", "profile": True},
    {"key": "adv_gstin", "label": "GSTIN (if registered)", "kind": "text", "profile": True},
    {"key": "bank", "label": "Bank details / UPI ID for payment", "kind": "textarea", "profile": True},
    {"key": "invoice_no", "label": "Invoice number", "kind": "text"},
    {"key": "invoice_date", "label": "Invoice date (dd.mm.yyyy)", "kind": "text"},
    {"key": "client_name", "label": "Client name", "kind": "text"},
    {"key": "client_address", "label": "Client address", "kind": "textarea"},
    {"key": "client_type", "label": "Client is", "kind": "select",
     "options": {"business": "A business entity (company, firm, LLP, proprietor for business)", "other": "An individual or other non-business client"}},
    {"key": "client_gstin", "label": "Client GSTIN (business clients)", "kind": "text"},
    {"key": "matter", "label": "Matter", "kind": "text", "hint": "W.P.(C) No. 1234 of 2026, Delhi High Court"},
    {"key": "fees", "label": "Professional fees: one per line as 'date | work done | amount'", "kind": "textarea",
     "hint": "05.12.2026 | Drafting and settling the writ petition | 50000\n09.12.2026 | Appearance (admission hearing) | 25000"},
    {"key": "expenses", "label": "Out-of-pocket expenses: one per line as 'description | amount'", "kind": "textarea",
     "hint": "Court fee and stamp | 500\nClerkage | 1000"},
    {"key": "advance", "label": "Advance already received (₹)", "kind": "text"},
    {"key": "tds", "label": "TDS deducted by the client (₹, if any)", "kind": "text"},
    {"key": "terms", "label": "Payment terms", "kind": "text", "hint": "Payable within 15 days", "profile": True},
]

UNITS = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
         "sixteen seventeen eighteen nineteen").split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def _two(n: int) -> str:
    return UNITS[n] if n < 20 else TENS[n // 10] + ("-" + UNITS[n % 10] if n % 10 else "")


def _three(n: int) -> str:
    h, r = divmod(n, 100)
    return " ".join(x for x in ((UNITS[h] + " hundred") if h else "", _two(r) if r else "") if x)


def _int_words(n: int) -> str:
    parts = []
    q, n = divmod(n, 10 ** 7)
    if q:
        parts.append(_int_words(q) + " crore")
    for unit, size in (("lakh", 10 ** 5), ("thousand", 1000)):
        q, n = divmod(n, size)
        if q:
            parts.append(_two(q) + " " + unit)
    if n:
        parts.append(_three(n))
    return " ".join(parts) or "zero"


def in_words(amount: float) -> str:
    """Indian numbering: 1234567.50 -> 'Rupees twelve lakh thirty-four thousand five hundred sixty-seven and paise fifty only'."""
    cents = int(round(amount * 100))
    rupees, paise = divmod(cents, 100)
    words = "Rupees " + _int_words(rupees)
    if paise:
        words += " and paise " + _two(paise)
    return words + " only"


def _amount(s: str) -> float:
    s = re.sub(r"[₹,\s]|Rs\.?|INR", "", s or "", flags=re.I)
    try:
        return round(float(s), 2) if s else 0.0
    except ValueError:
        return float("nan")


def _rows(text: str, cols: int) -> List[Tuple[List[str], float]]:
    out = []
    for ln in (text or "").splitlines():
        if not ln.strip():
            continue
        parts = [p.strip() for p in ln.split("|")]
        amt = _amount(parts[-1]) if len(parts) > 1 else float("nan")
        desc = parts[:-1] if len(parts) > 1 else parts
        desc = (desc + [""] * cols)[:cols]
        out.append((desc, amt))
    return out


def money(x: float) -> str:
    """Indian digit grouping: 1234567.5 -> '12,34,567.50'."""
    neg, x = x < 0, abs(x)
    whole, frac = f"{x:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    while len(head) > 2:
        tail = head[-2:] + "," + tail
        head = head[:-2]
    s = (head + "," + tail) if head else tail
    return ("-" if neg else "") + s + "." + frac


def financial_year(d: date) -> str:
    y = d.year if d.month >= 4 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def build(d: Dict[str, str]) -> dict:
    fees = _rows(d.get("fees", ""), 2)          # [date, work], amount
    expenses = _rows(d.get("expenses", ""), 1)  # [description], amount
    checks = []
    add = lambda r, t, m: checks.append({"result": r, "title": t, "message": m})
    for kind, rows in (("fee", fees), ("expense", expenses)):
        for desc, amt in rows:
            if amt != amt:  # NaN
                add("DEFECT", f"Unreadable {kind} line", f"'{' | '.join(x for x in desc if x)}': end each line with '| amount'.")
    fee_total = round(sum(a for _, a in fees if a == a), 2)
    exp_total = round(sum(a for _, a in expenses if a == a), 2)
    advance, tds = _amount(d.get("advance", "")), _amount(d.get("tds", ""))
    for label, v in (("Advance", advance), ("TDS", tds)):
        if v != v:
            add("DEFECT", f"{label} is not a number", "Enter digits only, for example 25000.")
    advance = advance if advance == advance else 0.0
    tds = tds if tds == tds else 0.0
    total = round(fee_total + exp_total, 2)
    due = round(total - advance - tds, 2)
    business = d.get("client_type") == "business"
    gst_note = ("Legal services by an advocate to a business entity: GST, if applicable, is payable by the recipient "
                "under the reverse charge mechanism (Notification No. 13/2017-Central Tax (Rate), entry 2). No GST is charged on this invoice."
                if business else
                "Legal services by an advocate to a person other than a business entity are exempt from GST "
                "(Notification No. 12/2017-Central Tax (Rate), entry 45).")
    if not fees:
        add("DEFECT", "No professional fee lines", "Add at least one line as 'date | work done | amount'.")
    for k, label in (("adv_name", "Advocate name"), ("invoice_no", "Invoice number"), ("client_name", "Client name"), ("matter", "Matter")):
        if not d.get(k):
            add("CHECK", f"{label} blank", "Fill this in before sending the invoice.")
    if not d.get("adv_pan"):
        add("CHECK", "PAN not stated", "Clients deducting TDS will need your PAN.")
    if business and not d.get("client_gstin"):
        add("CHECK", "Client GSTIN blank", "Business clients paying GST under reverse charge usually want their GSTIN on the invoice.")
    if tds and not business:
        add("CHECK", "TDS entered for a non-business client", "Individuals not carrying on business usually do not deduct TDS; check.")
    if due < 0:
        add("CHECK", "Advance exceeds the bill", f"₹{money(-due)} is refundable to the client, or can be carried to the next invoice.")
    if not checks:
        add("OK", "Invoice is complete", "Check the amounts and the tax position before sending.")
    return {
        "fees": [{"date": a[0], "work": a[1], "amount": money(x)} for a, x in fees if x == x],
        "expenses": [{"description": a[0], "amount": money(x)} for a, x in expenses if x == x],
        "fee_total": money(fee_total), "expense_total": money(exp_total), "total": money(total),
        "advance": money(advance), "tds": money(tds), "due": money(max(due, 0)), "due_words": in_words(max(due, 0)),
        "gst_note": gst_note, "checks": checks, "status": STATUS,
        "notice": "The advocate is responsible for the invoice and the tax position. Pending lawyer review.",
    }


def write_docx(d: Dict[str, str], path: str) -> None:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    out = build(d)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(11)

    p = doc.add_paragraph(d.get("adv_name") or "")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p.runs:
        p.runs[0].bold = True
        p.runs[0].font.size = Pt(15)
    for ln in [d.get("adv_address", ""), d.get("adv_contact", ""),
               "PAN: " + d["adv_pan"] if d.get("adv_pan") else "", "GSTIN: " + d["adv_gstin"] if d.get("adv_gstin") else ""]:
        for sub in ln.splitlines():
            doc.add_paragraph(sub).alignment = WD_ALIGN_PARAGRAPH.CENTER
    h = doc.add_paragraph("INVOICE: PROFESSIONAL FEES")
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    h.runs[0].bold = True
    doc.add_paragraph(f"Invoice No.: {d.get('invoice_no') or '____'}    Date: {d.get('invoice_date') or '____'}")
    doc.add_paragraph("To: " + (d.get("client_name") or "____"))
    for sub in (d.get("client_address") or "").splitlines():
        doc.add_paragraph(sub)
    if d.get("client_gstin"):
        doc.add_paragraph("Client GSTIN: " + d["client_gstin"])
    doc.add_paragraph("Matter: " + (d.get("matter") or "____"))

    def table(head, rows, total_label, total):
        t = doc.add_table(rows=1, cols=len(head))
        t.style = "Table Grid"
        for c, x in zip(t.rows[0].cells, head):
            c.text = x
        for r in rows:
            cells = t.add_row().cells
            for c, x in zip(cells, r):
                c.text = x
        cells = t.add_row().cells
        cells[-2].text, cells[-1].text = total_label, total

    doc.add_paragraph("A. Professional fees")
    table(["S. No.", "Date", "Work done", "Amount (₹)"],
          [[str(i), r["date"], r["work"], r["amount"]] for i, r in enumerate(out["fees"], 1)], "Total fees", out["fee_total"])
    if out["expenses"]:
        doc.add_paragraph("B. Out-of-pocket expenses (reimbursement)")
        table(["S. No.", "Description", "Amount (₹)"],
              [[str(i), r["description"], r["amount"]] for i, r in enumerate(out["expenses"], 1)], "Total expenses", out["expense_total"])
    doc.add_paragraph("")
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    for k, v in (("Total (A + B)", out["total"]), ("Less: advance received", out["advance"]),
                 ("Less: TDS deducted", out["tds"]), ("Amount payable", out["due"])):
        c = t.add_row().cells
        c[0].text, c[1].text = k, "₹ " + v
    doc.add_paragraph(out["due_words"]).runs[0].bold = True
    doc.add_paragraph(out["gst_note"])
    if d.get("terms"):
        doc.add_paragraph("Terms: " + d["terms"])
    if d.get("bank"):
        doc.add_paragraph("Payment details:")
        for sub in d["bank"].splitlines():
            doc.add_paragraph(sub)
    doc.add_paragraph("")
    doc.add_paragraph("(" + (d.get("adv_name") or "Advocate") + ")")
    doc.save(path)
