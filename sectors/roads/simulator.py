"""Roads sector: the junction list and the daily traffic curve.

Vehicle counts are built in town/world.py, where roads, malls and power interact.
"""
from __future__ import annotations

import math

JUNCTIONS = ["junction-1", "junction-2", "junction-3", "junction-4"]


def base_load(hour: float) -> float:
    """Traffic level from 0.1 (dead of night) to 1.0 (rush hour, 9 AM and 6 PM)."""
    morning = math.exp(-((hour - 9) ** 2) / 4)
    evening = math.exp(-((hour - 18) ** 2) / 4)
    return max(0.1, min(1.0, 0.2 + 0.8 * max(morning, evening)))
