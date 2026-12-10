import json
import unittest

from src import mcp_tools


class TestMcpTools(unittest.TestCase):
    def assertJsonable(self, value):
        json.dumps(value)

    def test_criminal_law_check(self):
        out = mcp_tools.check_criminal_law_references("Section 420 IPC", "2024-09-10")
        self.assertJsonable(out)
        self.assertEqual(out["findings"][0]["level"], "ERROR")
        self.assertEqual(out["findings"][0]["new_section"], "318(4)")

    def test_bad_date_is_explained(self):
        with self.assertRaises(ValueError):
            mcp_tools.check_criminal_law_references("Section 420 IPC", "10/09/2024")

    def test_list_presets(self):
        out = mcp_tools.list_limitation_presets()
        self.assertJsonable(out)
        self.assertIn("ARB_34_3", [p["id"] for p in out["presets"]])

    def test_limitation_with_preset(self):
        out = mcp_tools.calculate_limitation("2026-01-10", preset_id="ARB_34_3",
                                             court_closed_dates=["2026-04-10"])
        self.assertJsonable(out)
        self.assertEqual(out["last_day"], "2026-04-11")

    def test_limitation_custom_period_with_exclusion(self):
        out = mcp_tools.calculate_limitation("2026-01-01", days=30,
                                             excluded_periods=[["2026-01-05", "2026-01-14"]])
        self.assertEqual(out["last_day"], "2026-02-10")

    def test_limitation_needs_a_period(self):
        with self.assertRaises(ValueError):
            mcp_tools.calculate_limitation("2026-01-01")

    def test_unknown_preset(self):
        with self.assertRaises(ValueError):
            mcp_tools.calculate_limitation("2026-01-01", preset_id="NOPE")

    def test_privacy_scan(self):
        out = mcp_tools.scan_for_personal_data("PAN ABCPE1234F")
        self.assertJsonable(out)
        self.assertEqual(out["findings"][0]["kind"], "PAN")

    def test_list_of_dates(self):
        out = mcp_tools.build_list_of_dates_and_events("On 04.05.2023, notice issued. Reply filed on 20th May 2023.")
        self.assertJsonable(out)
        self.assertEqual([e["display_date"] for e in out["events"]], ["04.05.2023", "20.05.2023"])
        self.assertEqual(out["flagged"], 1)
        self.assertIn("LIST OF DATES AND EVENTS", out["court_format"])

    def test_paperbook_tools(self):
        try:
            import pypdf  # noqa: F401
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest("pypdf and reportlab needed")
        import os, tempfile
        from tests.make_sample_paperbook import build
        with tempfile.TemporaryDirectory() as tmp:
            pdf = build(os.path.join(tmp, "s.pdf"))
            sug = mcp_tools.suggest_paperbook_bookmarks(pdf)
            self.assertJsonable(sug)
            self.assertTrue(any(b["title"] == "Prayer" for b in sug["bookmarks"]))
            out = mcp_tools.bookmark_paperbook(pdf, os.path.join(tmp, "o.pdf"))
            self.assertJsonable(out)
            rep = mcp_tools.check_paperbook(out["output_path"], "DHC")
            self.assertJsonable(rep)
            self.assertEqual({f["rule_id"]: f["result"] for f in rep["findings"]}["PRAYER_BOOKMARK"], "OK")

    def test_sc_filing(self):
        from tests.test_workspace import DRAFT
        out = mcp_tools.prepare_sc_filing(DRAFT, "aor: A. Advocate")
        self.assertJsonable(out)
        self.assertEqual(out["details"]["aor"], "A. Advocate")
        self.assertIn("OFFICE REPORT ON LIMITATION", out["office_report"])

    def test_vakalatnama_and_invoice(self):
        from tests.test_practice import INV, VK
        self.assertJsonable(mcp_tools.draft_vakalatnama(VK))
        out = mcp_tools.make_fee_invoice(INV)
        self.assertJsonable(out)
        self.assertEqual(out["due"], "49,000.00")

    def test_citations(self):
        out = mcp_tools.verify_case_citations("(1978) 1 SCC 248 and (2017) 10 SCC 1")
        self.assertJsonable(out)
        self.assertEqual([c["status"] for c in out["citations"]], ["VERIFIED", "UNVERIFIED_BLOCKED"])


if __name__ == "__main__":
    unittest.main()
