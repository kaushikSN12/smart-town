"""Cafés: how much food to prepare. Claude picks the multiplier. Over-preparing creates waste."""
from __future__ import annotations

from statistics import fmean

from town.base import Ctx, Sector, decide_with
from town.world import cafe_curve

PROMPT = """You manage the cafés in a simulated smart town.
Choose how much to prepare relative to expected demand: a number from 0.6 to 1.4.
Preparing too much creates food waste. Preparing too little loses sales.
Reply with JSON only, no markdown.
Format: {"prep_multiplier": <number from 0.6 to 1.4>, "reason": "<one short sentence>"}"""


def _validate(data: dict) -> tuple[dict, str]:
    mult = float(data["prep_multiplier"])
    reason = str(data["reason"]).strip()
    if not 0.6 <= mult <= 1.4:
        raise ValueError(f"prep_multiplier {mult} outside 0.6-1.4")
    if not reason:
        raise ValueError("empty reason")
    return {"prep_multiplier": round(mult, 2)}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    avg = summary["avg_orders_per_min"]
    if avg > 90:
        return {"prep_multiplier": 1.2}, "Orders are high; prepare a little extra."
    if avg < 50:
        return {"prep_multiplier": 0.8}, "Orders are low; prepare less to cut waste."
    return {"prep_multiplier": 1.0}, "Orders are normal."


class Cafes(Sector):
    name = "cafes"
    title = "Cafés"
    prompt = PROMPT
    decide_every = 15

    def __init__(self) -> None:
        super().__init__()
        self.recent: list[int] = []

    def simulate(self, ctx: Ctx) -> None:
        mult = ctx.value(self.name, "prep_multiplier", 1.0)
        orders = round(80 * cafe_curve(ctx.hour) + 0.02 * ctx.metric("malls", "footfall", 0))
        self.recent = (self.recent + [orders])[-5:]
        waste = max(0.0, orders * mult - orders) * 0.05
        self.metrics = {
            "orders_per_min": orders,
            "prep_multiplier": mult,
            "power_kw": round(orders * 0.05, 1),
            "water_kl_min": round(orders * 0.001, 3),
            "waste_kg_min": round(waste, 2),
        }

    def decide(self, ctx: Ctx) -> str:
        avg = round(fmean(self.recent), 1) if self.recent else 0
        summary = {"avg_orders_per_min": avg, "hour": round(ctx.hour, 1),
                   "mall_footfall": ctx.metric("malls", "footfall", 0)}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        value = self.decision["value"]["prep_multiplier"]
        return f"Cafés: prep x{value} ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('orders_per_min', 0)} orders/min"
