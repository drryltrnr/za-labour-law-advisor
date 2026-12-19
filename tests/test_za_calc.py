"""Known-answer tests for skills/za-labour-law-advisor/scripts/za_calc.py.

Dates are checked against the Public Holidays Act Schedule 1 and s 2(1), the
Interpretation Act s 4 and CCMA Rule 3. Money tests use made-up maximum and
minimum figures on purpose: the skill carries no current figure.
"""
import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "skills" / "za-labour-law-advisor" / "scripts"))
import za_calc as z  # noqa: E402

D = dt.date


class Holidays(unittest.TestCase):
    def test_easter(self):
        for year, day in [(2024, D(2024, 3, 31)), (2025, D(2025, 4, 20)), (2026, D(2026, 4, 5)), (2027, D(2027, 3, 28))]:
            self.assertEqual(z.easter_sunday(year), day)

    def test_2026_list(self):
        h = z.public_holidays(2026)
        self.assertIn(D(2026, 4, 3), h)    # Good Friday
        self.assertIn(D(2026, 4, 6), h)    # Family Day
        self.assertIn(D(2026, 8, 10), h)   # 9 Aug is a Sunday -> Monday, s 2(1)
        self.assertIn(D(2026, 12, 16), h)
        self.assertEqual(len(h), 13)

    def test_christmas_on_sunday(self):
        h = z.public_holidays(2022)       # 25 Dec 2022 was a Sunday
        self.assertIn(D(2022, 12, 26), h)
        self.assertIn(D(2022, 12, 27), h)  # observed Monday is pushed past Day of Goodwill

    def test_new_year_on_sunday(self):
        self.assertIn(D(2023, 1, 2), z.public_holidays(2023))

    def test_declared_day(self):
        self.assertTrue(z.is_holiday(D(2026, 12, 18), [D(2026, 12, 18)]))
        self.assertFalse(z.is_holiday(D(2026, 12, 18)))


class Deadlines(unittest.TestCase):
    def test_ulp_90_days(self):
        self.assertEqual(z.deadline(D(2026, 6, 3), days=90)["last_day"], "2026-09-01")

    def test_statute_saturday_not_moved(self):
        self.assertEqual(z.deadline(D(2026, 12, 14), days=5, rule="statute")["last_day"], "2026-12-19")

    def test_ccma_saturday_moved(self):
        self.assertEqual(z.deadline(D(2026, 12, 14), days=5, rule="ccma")["last_day"], "2026-12-21")

    def test_statute_sunday_moved(self):
        self.assertEqual(z.deadline(D(2026, 12, 15), days=5, rule="statute")["last_day"], "2026-12-21")

    def test_dismissal_30_days_on_sunday(self):
        self.assertEqual(z.deadline(D(2026, 11, 20), days=30)["last_day"], "2026-12-21")

    def test_christmas_chain(self):
        # 25 Dec Fri (PH), 26 Sat (PH), 27 Sun: s 4 skips all three
        self.assertEqual(z.deadline(D(2026, 12, 20), days=5, rule="statute")["last_day"], "2026-12-28")
        self.assertEqual(z.deadline(D(2026, 12, 20), days=5, rule="ccma")["last_day"], "2026-12-28")

    def test_public_holiday_midweek(self):
        self.assertEqual(z.deadline(D(2026, 12, 11), days=5, rule="statute")["last_day"], "2026-12-17")

    def test_months(self):
        self.assertEqual(z.deadline(D(2025, 8, 14), months=12)["last_day"], "2026-08-14")
        self.assertEqual(z.deadline(D(2024, 2, 29), months=12)["last_day"], "2025-02-28")
        self.assertEqual(z.deadline(D(2026, 1, 23), months=36)["last_day"], "2029-01-23")

    def test_month_end_on_sunday_warns(self):
        r = z.deadline(D(2025, 8, 9), months=12)  # 9 Aug 2026 is a Sunday and a public holiday
        self.assertEqual(r["last_day"], "2026-08-09")
        self.assertTrue(any("previous working day" in w for w in r["warnings"]))


class TTD(unittest.TestCase):
    def test_capped(self):
        r = z.ttd(10000, 15, 30, maximum=6000, minimum=1000)
        self.assertEqual(r["monthly_after_limits"], "6000.00")
        self.assertEqual(r["ttd_for_period"], "3000.00")

    def test_within_limits_part_month(self):
        r = z.ttd(9800, 24, 30, maximum=40000, minimum=1000)
        self.assertEqual(r["seventy_five_percent"], "7350.00")
        self.assertEqual(r["ttd_for_period"], "5880.00")

    def test_floor(self):
        r = z.ttd(2000, 30, 30, maximum=40000, minimum=1800)
        self.assertEqual(r["ttd_for_period"], "1800.00")
        self.assertFalse(any("below the minimum itself" in n for n in r["notes"]))

    def test_earnings_below_minimum_flagged(self):
        r = z.ttd(1000, 30, 30, maximum=40000, minimum=1800)
        self.assertTrue(any("below the minimum itself" in n for n in r["notes"]))

    def test_bad_days(self):
        with self.assertRaises(ValueError):
            z.ttd(1000, 31, 30, maximum=2, minimum=1)


class Overpayment(unittest.TestCase):
    def test_gross_v_net(self):
        r = z.overpayment(18000, 12000, 14200, 9900, remuneration=12000)
        self.assertEqual(r["gross_overpayment"], "6000.00")
        self.assertEqual(r["net_received_in_excess"], "4300.00")
        self.assertEqual(r["withheld_from_excess"], "1700.00")
        self.assertEqual(r["nmwa_s5_4_cap_per_period"], "3000.00")

    def test_negative_flagged(self):
        r = z.overpayment(12000, 12000, 9000, 9900)
        self.assertIn("negative", r["notes"][0])


class CLI(unittest.TestCase):
    def test_main_runs(self):
        self.assertEqual(z.main(["deadline", "--event", "2026-06-03", "--days", "90"]), 0)


if __name__ == "__main__":
    unittest.main()
