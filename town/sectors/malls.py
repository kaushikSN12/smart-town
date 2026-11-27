"""Town Mall: visitors, power and waste. Lighting can be dimmed by the power hub, which cuts footfall too."""
from town.base import Ctx, Sector
from town.world import footfall_curve


class Mall(Sector):
    name = "malls"
    title = "Town Mall"

    def simulate(self, ctx: Ctx) -> None:
        shed = ctx.value("power", "shed_percent", 0) / 100
        raw_visitors = round(800 * footfall_curve(ctx.hour) * ctx.rng.uniform(0.9, 1.1))
        visitors = round(raw_visitors * (1 - shed))
        raw_kw = raw_visitors * 0.25
        actual_kw = raw_kw * (1 - shed)
        self.metrics = {
            "footfall": visitors,
            "power_kw": round(actual_kw, 1),
            "dimmable_raw_kw": round(raw_kw, 1),
            "dimmable_actual_kw": round(actual_kw, 1),
            "water_kl_min": round(visitors * 0.001, 3),
            "waste_kg_min": round(visitors * 0.002, 2),
        }

    def headline(self) -> str:
        return f"{self.metrics.get('footfall', 0)} visitors"
