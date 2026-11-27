"""Power-hub decisions: how much to dim discretionary loads when demand is too high.

Homes are never dimmed. Malls and streetlights are. Claude picks the dimming
percentage; if Claude fails or gives a bad answer, the rules decide instead.
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from shared.llm import ClaudeCaller, strip_code_fences

MAX_SHED = 60
SYSTEM_PROMPT = (Path(__file__).parent / "prompts" / "shed.txt").read_text(encoding="utf-8")


@dataclass(frozen=True)
class ShedPlan:
    shed_percent: int
    reason: str
    source: str  # "claude" or "rules"

    def to_dict(self) -> dict:
        return asdict(self)


def rule_based_plan(
    load_kw: float,
    capacity_kw: float,
    discretionary_kw: float,
    reason_prefix: str = "",
) -> ShedPlan:
    """Dim just enough discretionary load to get back under capacity."""
    over = load_kw - capacity_kw
    if over <= 0 or discretionary_kw <= 0:
        return ShedPlan(0, f"{reason_prefix}Load is within capacity.", "rules")
    shed = min(MAX_SHED, math.ceil(over / discretionary_kw * 100))
    return ShedPlan(
        shed,
        f"{reason_prefix}Load {load_kw:.0f} kW is {over:.0f} kW over capacity; "
        f"dimming discretionary loads by {shed}%.",
        "rules",
    )


def parse_claude_reply(text: str) -> tuple[int, str]:
    """Validate Claude's JSON. Raises ValueError on anything unexpected."""
    data = json.loads(strip_code_fences(text))
    shed = int(data["shed_percent"])
    reason = str(data["reason"]).strip()
    if not 0 <= shed <= MAX_SHED:
        raise ValueError(f"shed_percent {shed} outside 0-{MAX_SHED}")
    if not reason:
        raise ValueError("empty reason")
    return shed, reason[:200]


def plan_power(
    load_kw: float,
    capacity_kw: float,
    discretionary_kw: float,
    hour: float,
    claude: ClaudeCaller | None = None,
) -> ShedPlan:
    if load_kw <= capacity_kw:
        # Within capacity: no need to ask anyone.
        return ShedPlan(0, "Load is within capacity.", "rules")
    if claude is None:
        return rule_based_plan(load_kw, capacity_kw, discretionary_kw)

    summary = {
        "load_kw": round(load_kw, 1),
        "capacity_kw": capacity_kw,
        "discretionary_kw": round(discretionary_kw, 1),
        "hour": round(hour, 1),
        "max_shed_percent": MAX_SHED,
    }
    try:
        shed, reason = parse_claude_reply(claude(json.dumps(summary)))
        return ShedPlan(shed, reason, "claude")
    except Exception as exc:  # any failure -> safe fallback
        return rule_based_plan(
            load_kw,
            capacity_kw,
            discretionary_kw,
            reason_prefix=f"Claude unavailable ({type(exc).__name__}); ",
        )
