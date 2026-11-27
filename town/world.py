"""Daily curves that decide how busy each part of the town is. All numbers are simulated."""
from __future__ import annotations

import math

DAY_MINUTES = 1440
START_MINUTE = 6 * 60  # the town wakes up at 06:00 on day 1
JUNCTIONS = ["junction-1", "junction-2", "junction-3", "junction-4"]


def hour_of_day(minute: int) -> float:
    return (minute % DAY_MINUTES) / 60


def clock_label(minute: int) -> str:
    day = minute // DAY_MINUTES + 1
    hours, mins = divmod(minute % DAY_MINUTES, 60)
    return f"Day {day}, {hours:02d}:{mins:02d}"


def _bump(hour: float, centre: float, width: float) -> float:
    """A smooth peak around `centre`, between 0 and 1."""
    return math.exp(-((hour - centre) ** 2) / width)


def footfall_curve(hour: float) -> float:
    """Mall visitors peak in the evening, around 19:30."""
    return 0.08 + _bump(hour, 19.5, 6)


def homes_curve(hour: float) -> float:
    """Homes use the most power in the morning and the evening."""
    return 0.4 + 0.6 * max(_bump(hour, 8, 4), _bump(hour, 20, 6))


def streetlight_curve(hour: float) -> float:
    """Streetlights are bright at night and dim during the day."""
    return 1.0 if hour < 6 or hour >= 18 else 0.2


def cafe_curve(hour: float) -> float:
    """Cafés peak at breakfast, lunch, and the afternoon."""
    return min(1.0, 0.1 + _bump(hour, 9, 3) + _bump(hour, 13, 3) + _bump(hour, 17, 4))


def cinema_curve(hour: float) -> float:
    """Cinema crowds come in the late evening."""
    return _bump(hour, 20.5, 5)


def ev_need_curve(hour: float) -> float:
    """Electric cars need charging most in the evening."""
    return 0.2 + _bump(hour, 19, 8)
