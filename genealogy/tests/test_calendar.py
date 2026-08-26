from datetime import date
from unittest.mock import patch

from django.test import TestCase

from genealogy.models import Person
from genealogy.services.calendar import _safe_lunar_to_solar, next_anniversary


class AnniversaryTests(TestCase):
    def test_known_vietnamese_lunar_new_year(self):
        person = Person.objects.create(
            full_name="Nguyễn Văn Tết",
            memorial_day=1,
            memorial_month=1,
            memorial_calendar=Person.CalendarType.LUNAR,
        )
        item = next_anniversary(person, today=date(2026, 2, 16))
        self.assertEqual(item.solar_date, date(2026, 2, 17))
        self.assertEqual(item.days_until, 1)

    def test_solar_anniversary_rolls_to_next_year(self):
        person = Person.objects.create(
            full_name="Nguyễn Văn Dương",
            memorial_day=1,
            memorial_month=1,
            memorial_calendar=Person.CalendarType.SOLAR,
        )
        item = next_anniversary(person, today=date(2026, 1, 2))
        self.assertEqual(item.solar_date, date(2027, 1, 1))

    def test_known_tet_dates_across_three_years(self):
        known_dates = {
            date(2024, 2, 10): date(2024, 2, 9),
            date(2025, 1, 29): date(2025, 1, 28),
            date(2026, 2, 17): date(2026, 2, 16),
        }
        for expected, today in known_dates.items():
            with self.subTest(year=expected.year):
                person = Person.objects.create(
                    full_name=f"Tết {expected.year}",
                    memorial_day=1,
                    memorial_month=1,
                    memorial_calendar=Person.CalendarType.LUNAR,
                )
                self.assertEqual(next_anniversary(person, today=today).solar_date, expected)

    @patch("genealogy.services.calendar.lunar_to_solar")
    def test_lunar_day_30_falls_back_to_day_29(self, convert):
        expected = date(2026, 9, 10)
        convert.side_effect = [ValueError("month has 29 days"), expected]
        self.assertEqual(_safe_lunar_to_solar(2026, 7, 30, False), expected)
        self.assertEqual(convert.call_args_list[0].args[0].day, 30)
        self.assertEqual(convert.call_args_list[1].args[0].day, 29)

    @patch("genealogy.services.calendar.lunar_to_solar")
    def test_missing_leap_month_falls_back_to_regular_month(self, convert):
        expected = date(2026, 8, 20)
        convert.side_effect = [ValueError("no leap month"), ValueError("no leap month"), expected]
        self.assertEqual(_safe_lunar_to_solar(2026, 6, 15, True), expected)
        self.assertTrue(convert.call_args_list[0].args[0].leap)
        self.assertFalse(convert.call_args_list[2].args[0].leap)
