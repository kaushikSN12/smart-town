"""Parking: 300 slots near the mall. Claude sets the hourly rate; higher rates keep some cars away."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You set hourly parking rates for a town car park in a simulated smart town.
A higher rate keeps some cars away. Aim to keep the car park from being full for long.
Keep the rate between 5 and 40. Reply with JSON only, no markdown.
Format: {"hourly_rate": <integer from 5 to 40>, "reason": "<one short sentence>"}"""

SLOTS = 300


def _validate(data: dict) -> tuple[dict, str]:
    rate = int(data["hourly_rate"])
    reason = str(data["reason"]).strip()
    if not 5 <= rate <= 40:
        raise ValueError(f"hourly_rate {rate} outside 5-40")
    if not reason:
        raise ValueError("empty reason")
    return {"hourly_rate": rate}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    if summary["occupancy_pct"] > 80:
        return {"hourly_rate": 20}, "Car park is nearly full; raise the rate."
    return {"hourly_rate": 10}, "Car park has room; keep the rate low."


class Parking(Sector):
    name = "parking"
    title = "Parking"
    prompt = PROMPT
    decide_every = 30

    def simulate(self, ctx: Ctx) -> None:
        rate = ctx.value(self.name, "hourly_rate", 10)
        demand = ctx.metric("malls", "footfall", 0) * 0.3 + ctx.metric("transport", "passengers_per_min", 0) * 0.05
        keep_away = max(0.5, 1 - (rate - 10) * 0.02)
        occupied = min(SLOTS, round(demand * keep_away))
        self.metrics = {
            "slots": SLOTS,
            "occupied": occupied,
            "occupancy_pct": round(occupied / SLOTS * 100),
            "hourly_rate": rate,
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {"occupancy_pct": self.metrics.get("occupancy_pct", 0), "hour": round(ctx.hour, 1)}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        rate = self.decision["value"]["hourly_rate"]
        return f"Parking: ₹{rate}/hour ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('occupancy_pct', 0)}% full · ₹{self.metrics.get('hourly_rate', 0)}/h"
