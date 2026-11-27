"""Signal-timing decisions for the roads sector.

Claude proposes a green-light duration. Every answer is validated, and any
failure (no API key, network error, bad JSON, out-of-range value) falls back
to a rule-based plan, so the town never stops.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from shared.llm import ClaudeCaller, strip_code_fences

MIN_GREEN = 15
MAX_GREEN = 90
PEAK_VEHICLES_PER_MIN = 60
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "signal.txt").read_text(encoding="utf-8")


@dataclass(frozen=True)
class SignalPlan:
    junction_id: str
    green_seconds: int
    reason: str
    source: str  # "claude" or "rules"

    def to_dict(self) -> dict:
        return asdict(self)


def rule_based_plan(
    junction_id: str,
    vehicles_per_min: int,
    forecast: float | None = None,
    reason_prefix: str = "",
) -> SignalPlan:
    """Green time grows linearly with traffic. Used when Claude is unavailable."""
    load = max(vehicles_per_min, forecast or 0)
    share = min(load, PEAK_VEHICLES_PER_MIN) / PEAK_VEHICLES_PER_MIN
    green = round(MIN_GREEN + (MAX_GREEN - MIN_GREEN) * share)
    return SignalPlan(
        junction_id=junction_id,
        green_seconds=green,
        reason=f"{reason_prefix}Green scaled to about {load:.0f} vehicles/min.",
        source="rules",
    )


def parse_claude_reply(text: str) -> tuple[int, str]:
    """Validate Claude's JSON. Raises ValueError on anything unexpected."""
    data = json.loads(strip_code_fences(text))
    green = int(data["green_seconds"])
    reason = str(data["reason"]).strip()
    if not MIN_GREEN <= green <= MAX_GREEN:
        raise ValueError(f"green_seconds {green} outside {MIN_GREEN}-{MAX_GREEN}")
    if not reason:
        raise ValueError("empty reason")
    return green, reason[:200]


def plan_signal(
    junction_id: str,
    vehicles_per_min: int,
    forecast: float | None = None,
    claude: ClaudeCaller | None = None,
) -> SignalPlan:
    if claude is None:
        return rule_based_plan(junction_id, vehicles_per_min, forecast)

    summary = {
        "junction": junction_id,
        "vehicles_per_min": vehicles_per_min,
        "forecast_vehicles_per_min": forecast,
    }
    try:
        green, reason = parse_claude_reply(claude(json.dumps(summary)))
        return SignalPlan(junction_id, green, reason, source="claude")
    except Exception as exc:  # any failure -> safe fallback, never crash the town
        return rule_based_plan(
            junction_id,
            vehicles_per_min,
            forecast,
            reason_prefix=f"Claude unavailable ({type(exc).__name__}); ",
        )
