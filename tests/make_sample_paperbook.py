"""
Builds a small, entirely fictitious Delhi High Court writ paperbook for the tests.

No real party, case or document is used. Run directly to write sample_paperbook.pdf.
"""

from __future__ import annotations

import sys

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

PAGES = [
    ["INDEX",
     "S.No. Particulars Page No.",
     "1. Urgent Application 2",
     "2. Notice of Motion 3",
     "3. Memo of Parties 4",
     "4. Court Fee 5",
     "5. Synopsis and List of Dates 6-7",
     "6. Writ Petition under Article 226 of the Constitution of India 8-10",
     "7. Affidavit 11",
     "8. Annexure P-1: Copy of impugned order dated 10.01.2024 12",
     "9. Annexure P-2 (Colly): Copy of representation dated 15.01.2024 13",
     "10. Application under Section 151 CPC for exemption 14",
     "11. Affidavit 15",
     "12. Vakalatnama 16",
     "Notes: (i) point of law at pp. __ (ii) Articles 14 and 21"],
    ["URGENT APPLICATION", "The Registrar, High Court of Delhi.", "Kindly treat the accompanying petition as urgent."],
    ["NOTICE OF MOTION", "Advance copy served on the counsel for the respondents."],
    ["MEMO OF PARTIES", "ABC Traders Pvt. Ltd. ... Petitioner", "Versus", "Union of India ... Respondent No. 1",
     "Shri Rakesh Example, Deputy Director ... Respondent No. 2"],
    ["COURT FEE", "Court fee of Rs. 50 affixed."],
    ["SYNOPSIS AND LIST OF DATES", "The petitioner challenges an order dated 10.01.2024."],
    ["LIST OF DATES", "10.01.2024 Impugned order passed."],
    ["WRIT PETITION UNDER ARTICLE 226 OF THE CONSTITUTION OF INDIA",
     "1. The petitioner is a company. The impugned order is at Annexure P-1."],
    ["2. The representation is at Annexure P-2. No alternative remedy is available."],
    ["PRAYER", "It is most respectfully prayed that this Hon'ble Court may quash the impugned order."],
    ["AFFIDAVIT", "I, the deponent, verify that the contents are true."],
    ["ANNEXURE P-1", "TRUE COPY", "True copy of the impugned order dated 10.01.2024"],
    ["ANNEXURE P-2", "True copy of representation dated 15.01.2024"],
    ["APPLICATION UNDER SECTION 151 CPC FOR EXEMPTION FROM FILING CERTIFIED COPIES",
     "The applicant seeks exemption from filing certified copies."],
    ["AFFIDAVIT", "I, the deponent, verify the application."],
    ["VAKALATNAMA", "I appoint the advocate below.", "Advocate, Enrolment No. D/1234/2020"],
]


def build(path: str, blank_pages: tuple = ()) -> str:
    c = canvas.Canvas(path, pagesize=A4)
    _, height = A4
    for n, lines in enumerate(PAGES, 1):
        if n not in blank_pages:
            y = height - 72
            for line in lines:
                c.drawString(72, y, line)
                y -= 18
        else:
            c.rect(72, height - 300, 400, 200)  # a "scanned" page with no text layer
        c.drawString(290, 30, str(n))
        c.showPage()
    c.save()
    return path


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "sample_paperbook.pdf")
