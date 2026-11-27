"""Simple forecast for traffic. Good enough to start; swap for ML in Phase 3."""
from __future__ import annotations

from statistics import fmean


def moving_average(values: list[int], window: int = 3) -> float | None:
    """Average of the last `window` readings, or None if there are none."""
    if not values:
        return None
    return round(fmean(values[-window:]), 1)
