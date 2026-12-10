import os
import tempfile
import unittest

from src.practice import invoice as inv
from src.practice import vakalatnama as vk

VK = {"court": "SCI", "case_no": "SLP(C) No. ____ of 2026", "petitioner": "Fictional Traders Pvt Ltd",
      "respondent": "Union of India", "role": "Petitioner(s)",
      "clients": "Fictional Traders Pvt Ltd, through its Director Mr. A. Example\nB. Example",
      "advocates": "A. Advocate | D/1234/2020\nC. Counsel", "aor_code": "9999", "date": "10.12.2026", "place": "New Delhi"}

INV = {"adv_name": "A. Advocate", "adv_pan": "ABCDE1234F", "invoice_no": "AA/2026-27/001", "invoice_date": "10.12.2026",
       "client_name": "Fictional Traders Pvt Ltd", "client_type": "business", "matter": "W.P.(C) No. 1 of 2026",
       "fees": "05.12.2026 | Drafting the writ petition | 50,000\n09.12.2026 | Appearance | 25000",
       "expenses": "Court fee | 500\nClerkage | 1000", "advance": "20000", "tds": "7500"}


class VakalatnamaTest(unittest.TestCase):
    def test_plural_and_memo(self):
        out = vk.build(VK)
        self.assertIn("We, Fictional Traders", out["body"][0])
        self.assertIn("Advocates", out["body"][0])
        self.assertIn("MEMO OF APPEARANCE", out["memo"])
        self.assertIn("only on our express written instructions", out["body"][2])
        titles = [c["title"] for c in out["checks"]]
        self.assertIn("Enrolment number missing for C. Counsel", titles)
        self.assertIn("Signing for a company or other body", titles)

    def test_sci_needs_aor(self):
        out = vk.build({**VK, "aor_code": ""})
        self.assertIn("AOR code missing", [c["title"] for c in out["checks"]])

    def test_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            vk.write_docx({**VK, "money": "yes"}, os.path.join(tmp, "v.docx"))
            self.assertGreater(os.path.getsize(os.path.join(tmp, "v.docx")), 5000)


class InvoiceTest(unittest.TestCase):
    def test_totals_and_words(self):
        out = inv.build(INV)
        self.assertEqual(out["fee_total"], "75,000.00")
        self.assertEqual(out["total"], "76,500.00")
        self.assertEqual(out["due"], "49,000.00")
        self.assertEqual(out["due_words"], "Rupees forty-nine thousand only")
        self.assertIn("reverse charge", out["gst_note"])

    def test_non_business_is_exempt_and_bad_lines_flagged(self):
        out = inv.build({**INV, "client_type": "other", "fees": "Drafting | abc"})
        self.assertIn("exempt", out["gst_note"])
        titles = [c["title"] for c in out["checks"]]
        self.assertIn("Unreadable fee line", titles)
        self.assertIn("TDS entered for a non-business client", titles)

    def test_words_large(self):
        self.assertEqual(inv.in_words(12345678.05), "Rupees one crore twenty-three lakh forty-five thousand six hundred seventy-eight and paise five only")
        self.assertEqual(inv.money(1234567.5), "12,34,567.50")

    def test_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            inv.write_docx(INV, os.path.join(tmp, "i.docx"))
            self.assertGreater(os.path.getsize(os.path.join(tmp, "i.docx")), 5000)


if __name__ == "__main__":
    unittest.main()
