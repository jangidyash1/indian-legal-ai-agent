import os
import shutil
import tempfile
import unittest

try:
    import pypdf  # noqa: F401
    import reportlab  # noqa: F401
    HAVE_PDF = True
except ImportError:  # the filing tools need pypdf; the tests also need reportlab
    HAVE_PDF = False


@unittest.skipUnless(HAVE_PDF, "pypdf and reportlab are needed for the filing tests")
class TestFiling(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.make_sample_paperbook import build
        cls.tmp = tempfile.mkdtemp()
        cls.pdf = build(os.path.join(cls.tmp, "sample.pdf"))
        cls.scanned = build(os.path.join(cls.tmp, "scanned.pdf"), blank_pages=(12,))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def texts(self, path):
        from pypdf import PdfReader
        from src.filing.pdftext import page_texts
        return page_texts(PdfReader(path))

    def test_suggested_bookmarks_follow_registry_style(self):
        from src.filing.bookmarks import suggest_bookmarks
        labels = [m.label() for m in suggest_bookmarks(self.texts(self.pdf))]
        self.assertIn("Synopsis and List of Dates (pp. 6–7)", labels)
        self.assertIn("Prayer (p. 10)", labels)
        self.assertIn("Affidavit in support of Writ Petition (p. 11)", labels)
        self.assertIn("Annexure P-2: Copy of representation dated 15.01.2024 (p. 13)", labels)
        self.assertIn("Application u/s 151 CPC for exemption (p. 14)", labels)
        self.assertFalse(any("colly" in label.lower() for label in labels))

    def test_headings_only_when_there_is_no_index(self):
        from src.filing.bookmarks import suggest_bookmarks
        texts = self.texts(self.pdf)
        texts[0] = "COVER PAGE\nIn the High Court of Delhi"
        titles = [m.title for m in suggest_bookmarks(texts)]
        self.assertIn("Prayer", titles)
        self.assertIn("Vakalatnama", titles)
        self.assertTrue(any(t.startswith("Annexure P-1") for t in titles))

    def test_write_and_read_back(self):
        from pypdf import PdfReader
        from src.filing.bookmarks import read_bookmarks, suggest_bookmarks, write_bookmarks
        out = os.path.join(self.tmp, "bm.pdf")
        marks = suggest_bookmarks(self.texts(self.pdf))
        write_bookmarks(self.pdf, out, marks)
        reader = PdfReader(out)
        back = read_bookmarks(reader)
        self.assertEqual([b["page"] for b in back], [m.start for m in marks])
        self.assertEqual(reader.trailer["/Root"]["/PageMode"], "/UseOutlines")
        self.assertEqual(len(reader.pages), 16)

    def test_manual_titles(self):
        from src.filing.bookmarks import parse_manual
        marks = parse_manual("Index | 1\nPetition (Colly) | 3\nAffidavit | 5", 6)
        self.assertEqual([m.label() for m in marks],
                         ["Index (pp. 1–2)", "Petition (pp. 3–4)", "Affidavit in support of Petition (pp. 5–6)"])
        with self.assertRaises(ValueError):
            parse_manual("no separator here", 6)

    def test_pages_needing_ocr(self):
        from src.filing.pdftext import pages_without_text
        self.assertEqual(pages_without_text(self.texts(self.scanned)), [12])

    def test_defects_before_and_after_bookmarking(self):
        from src.filing.bookmarks import suggest_bookmarks, write_bookmarks
        from src.filing.defects import check_pdf
        before = {f["rule_id"]: f["result"] for f in check_pdf(self.pdf, "DHC")["findings"]}
        self.assertEqual(before["BOOKMARKS_PRESENT"], "DEFECT")
        self.assertEqual(before["NO_COLLY"], "DEFECT")
        self.assertEqual(before["PLACEHOLDERS"], "DEFECT")
        self.assertEqual(before["IMPLEAD_BY_DESIGNATION"], "CHECK")
        self.assertEqual(before["VAKALATNAMA"], "OK")
        out = os.path.join(self.tmp, "ready.pdf")
        write_bookmarks(self.pdf, out, suggest_bookmarks(self.texts(self.pdf)))
        after = {f["rule_id"]: f["result"] for f in check_pdf(out, "DHC")["findings"]}
        for rule in ("BOOKMARKS_PRESENT", "BOOKMARKS_OPEN_RIGHT_PAGE", "BOOKMARK_PAGE_NUMBERS", "PRAYER_BOOKMARK"):
            self.assertEqual(after[rule], "OK", rule)

    def test_scanned_page_is_a_defect(self):
        from src.filing.defects import check_pdf
        f = {f["rule_id"]: f for f in check_pdf(self.scanned, "DHC")["findings"]}
        self.assertEqual(f["SEARCHABLE"]["result"], "DEFECT")
        self.assertEqual(f["SEARCHABLE"]["pages"], [12])

    def test_supreme_court_rules_apply(self):
        from src.filing.defects import check_pdf
        report = check_pdf(self.pdf, "SCI")
        ids = {f["rule_id"] for f in report["findings"]}
        self.assertIn("SCI_LISTING_PROFORMA", ids)
        self.assertNotIn("PD201_INDEX", ids)
        self.assertTrue(report["manual_checklist"])

    def test_bad_court(self):
        from src.filing.defects import check_texts
        with self.assertRaises(ValueError):
            check_texts([], [], "XYZ")

    def test_ocr_refuses_to_overwrite_original(self):
        from src.filing.pdftext import ocr_available, ocr_pdf
        if not ocr_available():
            self.skipTest("OCRmyPDF not installed")
        with self.assertRaises(ValueError):
            ocr_pdf(self.pdf, self.pdf)


if __name__ == "__main__":
    unittest.main()
