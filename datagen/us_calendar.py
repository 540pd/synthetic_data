"""US time behaviour for the generator: local time zones, weekly and daily rhythm, the US holiday / retail calendar,
seasonal basket effects and email send days.

Holiday dates follow US calendar rules (e.g. Memorial Day = last Monday of May), so any extract year works.
Behaviour is drawn in the customer's local time and returned as naive UTC, which is how the sources deliver it.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")

# Share of activity by local weekday (Mon..Sun) and local hour (0..23). Snack orders lean Thu-Sun and evenings;
# browsing peaks on weekday evenings and weekend late mornings; almost nothing between midnight and 6am.
WEEKDAY = {
    "order":   [0.11, 0.11, 0.12, 0.15, 0.17, 0.19, 0.15],
    "session": [0.14, 0.14, 0.14, 0.14, 0.13, 0.15, 0.16],
}
HOUR = {
    "order":   [0.2, 0.1, 0.05, 0.05, 0.05, 0.1, 0.3, 0.8, 1.0, 1.2, 1.5, 1.8, 2.4, 2.2, 1.6, 1.6, 2.0, 3.0, 4.2, 5.4, 6.0, 5.2, 3.4, 1.2],
    "session": [0.4, 0.2, 0.1, 0.05, 0.05, 0.2, 0.6, 1.6, 2.2, 2.0, 2.0, 2.2, 3.0, 2.6, 2.0, 2.0, 2.4, 3.2, 4.4, 5.6, 6.2, 5.6, 3.8, 1.6],
}
WEEKEND_HOURS_SHIFT = 1          # weekend mornings start an hour later


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """n-th weekday (0 = Monday) of a month; n = -1 for the last one."""
    if n > 0:
        d = date(year, month, 1)
        d += timedelta(days=(weekday - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    d = date(year, month, calendar.monthrange(year, month)[1])
    return d - timedelta(days=(d.weekday() - weekday) % 7)


@dataclass
class Event:
    key: str
    name: str
    day: date                           # the holiday itself
    start: date                         # effect window (shopping / browsing build-up)
    end: date
    order_uplift: float = 1.0           # multiplies the chance of an order on a day in the window
    session_uplift: float = 1.0
    day_of_uplift: float = 1.0          # on the holiday itself (people are busy celebrating, not shopping)
    content: list[str] = field(default_factory=list)   # raw content topics that become more likely in the window


def us_events(year: int) -> list[Event]:
    mothers = nth_weekday(year, 5, 6, 2)
    memorial = nth_weekday(year, 5, 0, -1)
    fathers = nth_weekday(year, 6, 6, 3)
    july4 = date(year, 7, 4)
    labor = nth_weekday(year, 9, 0, 1)
    halloween = date(year, 10, 31)
    veterans = date(year, 11, 11)
    thanksgiving = nth_weekday(year, 11, 3, 4)
    christmas = date(year, 12, 25)
    return [
        Event("mothers_day", "Mother's Day", mothers, mothers - timedelta(days=7), mothers - timedelta(days=1), 1.3, 1.2, 0.7, ["gifting_ideas"]),
        Event("memorial_day", "Memorial Day weekend", memorial, memorial - timedelta(days=3), memorial, 1.4, 1.1, 0.8, ["indulgence_treats"]),
        Event("fathers_day", "Father's Day", fathers, fathers - timedelta(days=5), fathers - timedelta(days=1), 1.15, 1.1, 0.8, ["gifting_ideas"]),
        Event("july_4", "Independence Day", july4, july4 - timedelta(days=6), july4, 1.7, 1.2, 0.4, ["indulgence_treats"]),
        Event("back_to_school", "Back to school", nth_weekday(year, 8, 0, 1), nth_weekday(year, 8, 0, 1), labor - timedelta(days=3), 1.15, 1.1, 1.0, []),
        Event("labor_day", "Labor Day weekend", labor, labor - timedelta(days=3), labor, 1.4, 1.1, 0.8, ["indulgence_treats"]),
        Event("halloween", "Halloween", halloween, halloween - timedelta(days=21), halloween, 1.5, 1.2, 0.6, ["indulgence_treats", "gifting_ideas"]),
        Event("veterans_day", "Veterans Day", veterans, veterans, veterans, 1.0, 1.05, 1.0, []),
        Event("thanksgiving", "Thanksgiving build-up", thanksgiving, thanksgiving - timedelta(days=10), thanksgiving, 1.35, 1.25, 0.3, ["recipes", "gifting_ideas"]),
        Event("holiday_season", "Holiday season", christmas, thanksgiving + timedelta(days=1), christmas, 1.5, 1.3, 0.3, ["gifting_ideas", "recipes"]),
    ]


_cache: dict[int, list[Event]] = {}


def events_on(d: date) -> list[Event]:
    if d.year not in _cache:
        _cache[d.year] = us_events(d.year)
    return [e for e in _cache[d.year] if e.start <= d <= e.end]


def day_weight(kind: str, d: date) -> float:
    w = WEEKDAY[kind][d.weekday()]
    for e in events_on(d):
        w *= (e.day_of_uplift if d == e.day else (e.order_uplift if kind == "order" else e.session_uplift))
    return w


def local_to_utc(local: datetime, tz: str) -> datetime:
    return local.replace(tzinfo=ZoneInfo(tz)).astimezone(UTC).replace(tzinfo=None)


def event_days(keys, d0: date, d1: date) -> list[date]:
    """Days between d0 and d1 that fall inside the windows of the named events."""
    out = set()
    for y in range(d0.year, d1.year + 1):
        for e in us_events(y):
            if e.key in keys:
                out |= {e.start + timedelta(days=i) for i in range((e.end - e.start).days + 1)}
    return sorted(d for d in out if d0 <= d <= d1)


def pick_datetime(rng, kind: str, d0: date, d1: date, tz: str, avoid: list[date] = (), min_gap_days: int = 0,
                  last_utc: date | None = None, only_days: list[date] | None = None, exclude_days=(),
                  only_hours: list[int] | None = None) -> datetime:
    """A UTC datetime whose local day and hour follow the weekly / daily rhythm and the holiday calendar.

    Days within min_gap_days of a date in `avoid` are excluded (replenishment spacing); the UTC result never falls after
    last_utc (data_through)."""
    days = only_days if only_days else [d0 + timedelta(days=i) for i in range((d1 - d0).days + 1)]
    days = [d for d in days if d not in set(exclude_days)] or days
    ok = [d for d in days if all(abs((d - a).days) >= min_gap_days for a in avoid)] or days
    w = [day_weight(kind, d) for d in ok]
    for _ in range(50):
        d = ok[int(rng.choice(len(ok), p=[x / sum(w) for x in w]))]
        hours = HOUR[kind][:]
        if d.weekday() >= 5:
            hours = [hours[0]] + hours[:-1] if WEEKEND_HOURS_SHIFT else hours
        if only_hours:                                       # a phase that orders at set local hours (HS10)
            hours = [x if i in only_hours else 0 for i, x in enumerate(hours)]
            hours = hours if sum(hours) else [1 if i in only_hours else 0 for i in range(24)]
        h = int(rng.choice(24, p=[x / sum(hours) for x in hours]))
        local = datetime.combine(d, time(h, int(rng.integers(0, 60)), int(rng.integers(0, 60))))
        utc = local_to_utc(local, tz)
        if last_utc is None or utc.date() <= last_utc:
            return utc
    return local_to_utc(datetime.combine(min(d1, last_utc or d1), time(12, 0)), tz)


def email_send_days(d0: date, d1: date, weekdays=(1, 3)) -> list[date]:
    """Newsletter sends (Tuesday and Thursday by default) plus a send three days before each holiday."""
    days = {d0 + timedelta(days=i) for i in range((d1 - d0).days + 1) if (d0 + timedelta(days=i)).weekday() in weekdays}
    for y in range(d0.year, d1.year + 1):
        for e in us_events(y):
            s = e.day - timedelta(days=3)
            if d0 <= s <= d1:
                days.add(s)
    return sorted(days)


def local_hour(utc: datetime, tz: str) -> int:
    return utc.replace(tzinfo=UTC).astimezone(ZoneInfo(tz)).hour


def local_date(utc: datetime, tz: str) -> date:
    return utc.replace(tzinfo=UTC).astimezone(ZoneInfo(tz)).date()
