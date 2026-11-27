"""Streetlights: bright at night, dim during the day. The power hub can dim them when demand is too high."""
from town.base import Ctx, Sector
from town.world import streetlight_curve

LIGHTS = 1000
KW_PER_LIGHT = 0.15


class Streetlights(Sector):
    name = "streetlights"
    title = "Streetlights"

    def simulate(self, ctx: Ctx) -> None:
        shed = ctx.value("power", "shed_percent", 0) / 100
        level = streetlight_curve(ctx.hour)
        raw_kw = LIGHTS * KW_PER_LIGHT * level
        actual_kw = raw_kw * (1 - shed)
        self.metrics = {
            "lights_on": round(LIGHTS * level * (1 - shed)),
            "power_kw": round(actual_kw, 1),
            "dimmable_raw_kw": round(raw_kw, 1),
            "dimmable_actual_kw": round(actual_kw, 1),
        }

    def headline(self) -> str:
        return f"{self.metrics.get('lights_on', 0)} lights on"
