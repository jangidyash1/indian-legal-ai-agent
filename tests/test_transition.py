import unittest
from datetime import date

from src.statutes.transition import lint


class TestTransitionLinter(unittest.TestCase):
    def test_finds_common_reference_styles(self):
        text = (
            "FIR under Sections 420, 406 and 120B IPC. Application u/s 438 Cr.P.C. "
            "Certificate under Section 65B of the Indian Evidence Act, 1872. "
            "Complaint under S. 156(3) CrPC."
        )
        found = {(f.old_act, f.old_section) for f in lint(text)}
        self.assertEqual(
            found,
            {("IPC", "420"), ("IPC", "406"), ("IPC", "120B"), ("CrPC", "438"),
             ("IEA", "65B"), ("CrPC", "156(3)")},
        )

    def test_read_with_style(self):
        found = {f.old_section for f in lint("Sections 420/406 IPC r/w 34 I.P.C.")}
        self.assertEqual(found, {"420", "406", "34"})

    def test_maps_to_new_provision(self):
        f = lint("Section 420 of the Indian Penal Code")[0]
        self.assertEqual((f.new_act, f.new_section), ("BNS", "318(4)"))

    def test_ipc_after_commencement_is_error(self):
        f = lint("Section 302 IPC", offence_date=date(2024, 8, 15))[0]
        self.assertEqual(f.level, "ERROR")
        self.assertIn("103(1)", f.message)

    def test_ipc_before_commencement_is_info(self):
        f = lint("Section 302 IPC", offence_date=date(2024, 6, 30))[0]
        self.assertEqual(f.level, "INFO")

    def test_procedural_reference_needs_check(self):
        f = lint("bail under Section 439 CrPC", offence_date=date(2025, 1, 1))[0]
        self.assertEqual(f.level, "CHECK")
        self.assertEqual(f.new_section, "483")

    def test_unmapped_section_is_reported_not_guessed(self):
        f = lint("Section 999 IPC")[0]
        self.assertEqual(f.mapping_status, "no_mapping_in_dataset")
        self.assertIsNone(f.new_section)

    def test_new_law_references_are_ignored(self):
        self.assertEqual(lint("Section 318(4) BNS and Section 482 BNSS"), [])


if __name__ == "__main__":
    unittest.main()
