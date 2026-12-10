import os
import tempfile
import unittest

from src.filing import workspace as w

DRAFT = """SYNOPSIS AND LIST OF DATES
The petitioner challenges the impugned final judgment and order dated 10.01.2026 passed by the High Court of Delhi at New Delhi in W.P.(C) No. 1234 of 2025, coram Hon'ble Mr. Justice A. Example.
12.03.2024  The licence was cancelled. A true copy of the cancellation order dated 12.03.2024 is annexed as ANNEXURE P-1.
15.03.2024  The petitioner made a representation. ANNEXURE P-2.
IN THE SUPREME COURT OF INDIA
CIVIL APPELLATE JURISDICTION
SPECIAL LEAVE PETITION (CIVIL) No. ____ OF 2026
IN THE MATTER OF:
Fictional Traders Pvt Ltd ... Petitioner
VERSUS
Union of India ... Respondent No. 1
State Licensing Authority ... Respondent No. 2
1. A true copy of the cancellation order dated 12.03.2024 is annexed as ANNEXURE P-1.
2. A true copy of the representation dated 15.03.2024 is annexed as ANNEXURE P-2.
3. A true copy of the reply dated 01.04.2024 is annexed as ANNEXURE P-3.
APPLICATION FOR CONDONATION OF DELAY
APPLICATION FOR EXEMPTION FROM FILING CERTIFIED COPY OF THE IMPUGNED ORDER
"""


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.ws = w.extract(DRAFT)

    def test_extraction(self):
        d = self.ws.details
        self.assertEqual(d["proceeding"], "SLP(C)")
        self.assertEqual(d["petitioner"], "Fictional Traders Pvt Ltd")
        self.assertEqual(d["respondent"], "Union of India")
        self.assertEqual(d["respondent_count"], "2")
        self.assertEqual(d["impugned_date"], "10.01.2026")
        self.assertEqual(d["impugned_court"], "High Court of Delhi at New Delhi")
        self.assertEqual(d["impugned_case"], "W.P.(C) No. 1234 of 2025")
        self.assertEqual([a for a, _ in self.ws.annexures], ["P-1", "P-2", "P-3"])
        self.assertEqual(self.ws.annexures[0][1], "True copy of the cancellation order dated 12.03.2024")
        self.assertEqual(len(self.ws.applications), 2)

    def test_spec_round_trip(self):
        again = w.from_spec(w.to_spec(self.ws), self.ws)
        self.assertEqual(again.details, self.ws.details)
        self.assertEqual(again.annexures, self.ws.annexures)

    def test_limitation_and_checks(self):
        ws = w.from_spec(w.to_spec(self.ws), self.ws)
        ws.details["filing_date"] = "20.04.2026"           # 90 days from 10.01.2026 is 10.04.2026
        lim = w.limitation(ws)
        self.assertEqual(lim["last_day"], "10.04.2026")
        self.assertEqual(lim["delay_days"], 10)
        titles = [c["title"] for c in w.check(ws)]
        self.assertNotIn("Delay without an application for condonation", titles)
        self.assertIn("Annexures in the petition but not in the List of Dates", titles)   # P-3
        ws.applications = []
        self.assertIn("Delay without an application for condonation", [c["title"] for c in w.check(ws)])

    def test_certified_copy_time_is_excluded(self):
        ws = w.from_spec(w.to_spec(self.ws), self.ws)
        ws.details.update(copy_applied="12.01.2026", copy_ready="21.01.2026", filing_date="15.04.2026")
        lim = w.limitation(ws)
        self.assertEqual(lim["excluded_days"], 10)
        self.assertEqual(lim["status"], "within")

    def test_apply_spec_overrides_only_given_keys(self):
        ws = w.apply_spec(self.ws, "aor: A. Advocate\nimpugned_date: 11.01.2026")
        self.assertEqual(ws.details["aor"], "A. Advocate")
        self.assertEqual(ws.details["impugned_date"], "11.01.2026")
        self.assertEqual(ws.details["petitioner"], "Fictional Traders Pvt Ltd")
        self.assertEqual(len(ws.annexures), 3)

    def test_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "set.docx")
            w.write_docx(self.ws, path)
            text = w.text_from_docx(path)
            for needle in ("OFFICE REPORT ON LIMITATION", "PROFORMA FOR FIRST LISTING", "PAPER BOOK", "INDEX",
                           "Annexure P-2: True copy of the representation dated 15.03.2024"):
                self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
