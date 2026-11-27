"""Shops: stock that sells down with mall footfall. Restocking uses simple rules."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with


def _validate(data: dict) -> tuple[dict, str]:
    units = int(data["restock_units"])
    return {"restock_units": units}, str(data.get("reason", ""))[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    if summary["stock_units"] < 150:
        return {"restock_units": 300}, "Stock is low; restocking 300 units."
    return {"restock_units": 0}, "Stock is fine; no restock needed."


class Shops(Sector):
    name = "shops"
    title = "Shops"
    decide_every = 60  # rules only: restocking is simple enough not to need Claude

    def __init__(self) -> None:
        super().__init__()
        self.stock = 500

    def simulate(self, ctx: Ctx) -> None:
        sales = round(ctx.metric("malls", "footfall", 0) * 0.03)
        self.stock = max(0, self.stock - sales)
        self.metrics = {"stock_units": self.stock, "sales_per_min": sales, "power_kw": 10.0}

    def decide(self, ctx: Ctx) -> str:
        self.decision = decide_with(None, {"stock_units": self.stock}, _validate, _rules)
        units = self.decision["value"]["restock_units"]
        self.stock += units
        return f"Shops: restock {units} units. {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('stock_units', 0)} units in stock"
