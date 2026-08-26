import calendar
from dataclasses import dataclass
from datetime import date

from lunar_vn import LunarDate, lunar_to_solar, solar_to_lunar

from genealogy.models import Person


@dataclass(frozen=True)
class UpcomingAnniversary:
    person: Person
    solar_date: date
    days_until: int
    lunar_label: str
    solar_label: str


def _safe_solar_date(year, month, day):
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(day, last_day))


def _safe_lunar_to_solar(year, month, day, leap):
    attempts = [(day, leap), (min(day, 29), leap)]
    if leap:
        attempts.extend([(day, False), (min(day, 29), False)])
    for candidate_day, candidate_leap in attempts:
        try:
            return lunar_to_solar(LunarDate(candidate_day, month, year, candidate_leap))
        except (ValueError, IndexError):
            continue
    return None


def next_anniversary(person, today=None):
    today = today or date.today()
    if not person.memorial_day or not person.memorial_month:
        return None
    if person.memorial_calendar == Person.CalendarType.SOLAR:
        for year in (today.year, today.year + 1):
            solar = _safe_solar_date(year, person.memorial_month, person.memorial_day)
            if solar >= today:
                lunar = solar_to_lunar(solar)
                return UpcomingAnniversary(
                    person=person,
                    solar_date=solar,
                    days_until=(solar - today).days,
                    lunar_label=f"{lunar.day}/{lunar.month} âm lịch",
                    solar_label=f"{solar.day}/{solar.month}/{solar.year} dương lịch",
                )
        return None

    current_lunar_year = solar_to_lunar(today).year
    for lunar_year in (current_lunar_year, current_lunar_year + 1):
        solar = _safe_lunar_to_solar(
            lunar_year,
            person.memorial_month,
            person.memorial_day,
            person.memorial_is_leap_month,
        )
        if solar and solar >= today:
            leap_text = " nhuận" if person.memorial_is_leap_month else ""
            return UpcomingAnniversary(
                person=person,
                solar_date=solar,
                days_until=(solar - today).days,
                lunar_label=f"{person.memorial_day}/{person.memorial_month}{leap_text} âm lịch",
                solar_label=f"{solar.day}/{solar.month}/{solar.year} dương lịch",
            )
    return None


def upcoming_anniversaries(days=30, today=None):
    today = today or date.today()
    items = []
    queryset = Person.objects.filter(
        deleted_at__isnull=True,
        memorial_day__isnull=False,
        memorial_month__isnull=False,
    )
    for person in queryset:
        item = next_anniversary(person, today=today)
        if item and item.days_until <= days:
            items.append(item)
    return sorted(items, key=lambda item: (item.solar_date, item.person.full_name))
