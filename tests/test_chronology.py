import unittest

from src.chronology.builder import build_list_of_dates, find_dates, to_court_text, to_markdown

FACTS = """1. The Petitioner was appointed by order dated 15.03.2018.

2. On 04.05.2023, a show cause notice was issued. Dr. Sharma replied on 20th May 2023.

3. In August 2023, an inquiry officer was appointed. The report was submitted on September 12, 2023.

4. By the impugned order dated 2024-01-10, the Petitioner was dismissed.

5. The appeal dated 01/02/24 remains pending."""


class TestListOfDates(unittest.TestCase):
    def setUp(self):
        self.events = build_list_of_dates(FACTS)

    def test_all_formats_found_and_sorted(self):
        self.assertEqual(
            [e.date for e in self.events],
            ["2018-03-15", "2023-05-04", "2023-05-20", "2023-08-01", "2023-09-12", "2024-01-10", "2024-02-01"],
        )

    def test_display_in_indian_format(self):
        self.assertEqual(self.events[0].display_date, "15.03.2018")
        self.assertEqual(self.events[3].display_date, "August 2023")

    def test_leading_on_date_is_removed(self):
        self.assertEqual(self.events[1].event, "A show cause notice was issued.")

    def test_abbreviation_does_not_split_sentence(self):
        self.assertTrue(self.events[2].event.startswith("Dr. Sharma"))

    def test_paragraph_source(self):
        self.assertEqual(self.events[4].source, "para 3")
        self.assertEqual(self.events[6].source, "para 5")

    def test_ambiguous_and_uncertain_dates_are_flagged(self):
        by_date = {e.date: e for e in self.events}
        self.assertTrue(any("DD.MM" in f for f in by_date["2023-05-04"].flags))
        self.assertTrue(any("Month only" in f for f in by_date["2023-08-01"].flags))
        self.assertTrue(any("Two-digit year" in f for f in by_date["2024-02-01"].flags))
        self.assertEqual(by_date["2018-03-15"].flags, [])

    def test_not_dates(self):
        text = ("Section 156(3) CrPC; (2008) 1 SCC 1; 2023 INSC 1014; Rs. 10.50 lakh; "
                "call 98765 43210; version 1.2; 31.02.2024 is invalid.")
        self.assertEqual(find_dates(text), [])

    def test_outputs(self):
        self.assertIn("LIST OF DATES AND EVENTS", to_court_text(self.events))
        self.assertIn("| 15.03.2018 |", to_markdown(self.events))

    def test_empty(self):
        self.assertEqual(build_list_of_dates("No dates here."), [])


if __name__ == "__main__":
    unittest.main()
