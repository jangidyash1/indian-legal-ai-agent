import unittest
from datetime import date

from src.limitation.engine import Period, compute_deadline, compute_from_preset, load_presets


class TestLimitationEngine(unittest.TestCase):
    def test_days_period_excludes_start_day(self):
        r = compute_deadline(date(2026, 3, 1), Period(days=30), closed_days=[date(2000, 1, 1)])
        self.assertEqual(r.last_day, date(2026, 3, 31))

    def test_months_period_ends_on_corresponding_date(self):
        r = compute_deadline(date(2026, 1, 10), Period(months=3))
        self.assertEqual(r.last_day, date(2026, 4, 10))

    def test_years_period(self):
        r = compute_deadline(date(2023, 5, 15), Period(years=3))
        self.assertEqual(r.last_day, date(2026, 5, 15))

    def test_month_end_is_clamped_and_flagged(self):
        r = compute_deadline(date(2026, 1, 31), Period(months=1))
        self.assertEqual(r.last_day, date(2026, 2, 28))
        self.assertTrue(any("does not exist" in w for w in r.warnings))

    def test_leap_year(self):
        r = compute_deadline(date(2024, 2, 29), Period(years=1))
        self.assertEqual(r.last_day, date(2025, 2, 28))

    def test_excluded_time_is_added(self):
        r = compute_deadline(
            date(2026, 1, 1), Period(days=30),
            excluded_ranges=[(date(2026, 1, 5), date(2026, 1, 14))],
        )
        self.assertEqual(r.excluded_days, 10)
        self.assertEqual(r.last_day, date(2026, 2, 10))

    def test_court_closed_moves_to_reopening_day(self):
        closed = [date(2026, 4, 10), date(2026, 4, 11), date(2026, 4, 12)]
        r = compute_deadline(date(2026, 1, 10), Period(months=3), closed_days=closed)
        self.assertEqual(r.period_end, date(2026, 4, 10))
        self.assertEqual(r.last_day, date(2026, 4, 13))

    def test_no_closures_supplied_warns(self):
        r = compute_deadline(date(2026, 1, 10), Period(days=10))
        self.assertTrue(any("s. 4" in w for w in r.warnings))

    def test_invalid_excluded_range(self):
        with self.assertRaises(ValueError):
            compute_deadline(date(2026, 1, 1), Period(days=1),
                             excluded_ranges=[(date(2026, 1, 5), date(2026, 1, 1))])

    def test_section_34_preset_with_outer_limit(self):
        r = compute_from_preset("ARB_34_3", date(2026, 1, 10))
        self.assertEqual(r.last_day, date(2026, 4, 10))
        self.assertTrue(any("2026-05-10" in w for w in r.warnings))
        self.assertEqual(r.verification_status, "pending_lawyer_review")

    def test_all_presets_have_source_and_status(self):
        for p in load_presets().values():
            self.assertTrue(p["source"])
            self.assertIn(p["verification_status"], {"pending_lawyer_review", "verified"})


if __name__ == "__main__":
    unittest.main()
