"""Homes: power, water and waste from 1,200 households, following the daily home curve."""
from town.base import Ctx, Sector
from town.world import homes_curve


class Homes(Sector):
    name = "homes"
    title = "Homes"

    def simulate(self, ctx: Ctx) -> None:
        level = homes_curve(ctx.hour)
        self.metrics = {
            "households": 1200,
            "power_kw": round(300 * level, 1),
            "water_kl_min": round(1.2 * level, 2),
            "waste_kg_min": round(1.5 * level, 2),
        }

    def headline(self) -> str:
        return f"{self.metrics.get('power_kw', 0)} kW · {self.metrics.get('households', 1200)} homes"
