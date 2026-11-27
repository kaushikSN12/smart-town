"""Cinema (PVR-style): tickets and screens. Claude sets the ticket price; higher prices sell fewer tickets."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with
from town.world import cinema_curve

PROMPT = """You set ticket prices for a cinema in a simulated smart town.
Demand is shown as occupancy. Raise the price when seats are selling well, lower it when the hall is quiet.
Keep the multiplier between 0.8 and 1.5. Reply with JSON only, no markdown.
Format: {"price_multiplier": <number from 0.8 to 1.5>, "reason": "<one short sentence>"}"""


def _validate(data: dict) -> tuple[dict, str]:
    price = float(data["price_multiplier"])
    reason = str(data["reason"]).strip()
    if not 0.8 <= price <= 1.5:
        raise ValueError(f"price_multiplier {price} outside 0.8-1.5")
    if not reason:
        raise ValueError("empty reason")
    return {"price_multiplier": round(price, 2)}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    if summary["occupancy_pct"] > 70:
        return {"price_multiplier": 1.2}, "Seats are selling well; raise the price a little."
    return {"price_multiplier": 0.9}, "The hall is quiet; lower the price to fill seats."


class Cinema(Sector):
    name = "cinema"
    title = "Cinema"
    prompt = PROMPT
    decide_every = 60

    def simulate(self, ctx: Ctx) -> None:
        demand = cinema_curve(ctx.hour)
        price = ctx.value(self.name, "price_multiplier", 1.0)
        occupancy = min(1.0, demand * (1.3 - 0.2 * price))
        self.metrics = {
            "tickets_per_min": round(4 * demand * (1.3 - 0.2 * price), 1),
            "occupancy_pct": round(occupancy * 100),
            "price_multiplier": price,
            "power_kw": 50.0 if demand > 0.3 else 5.0,
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {"occupancy_pct": self.metrics.get("occupancy_pct", 0),
                   "hour": round(ctx.hour, 1)}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        return f"Cinema: price x{self.decision['value']['price_multiplier']} ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('occupancy_pct', 0)}% seats sold"
