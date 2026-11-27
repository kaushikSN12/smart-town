"""Power hub: adds up the demand of every sector. When demand is over capacity, it dims malls and streetlights."""
from __future__ import annotations

from sectors.power.brain import SYSTEM_PROMPT, plan_power
from town.base import Ctx, Sector

CAPACITY_KW = 700.0


class Power(Sector):
    name = "power"
    title = "Power hub"
    prompt = SYSTEM_PROMPT
    decide_every = 30

    def simulate(self, ctx: Ctx) -> None:
        others = [s for s in ctx.sectors.values() if s is not self]
        load = sum(s.metrics.get("power_kw", 0) for s in others)
        dimmable_raw = sum(s.metrics.get("dimmable_raw_kw", 0) for s in others)
        dimmable_actual = sum(s.metrics.get("dimmable_actual_kw", 0) for s in others)
        raw_load = load - dimmable_actual + dimmable_raw  # what demand would be with no dimming
        shed = ctx.value(self.name, "shed_percent", 0)
        if shed > 0:
            status = "dimming"
        else:
            status = "overloaded" if load > CAPACITY_KW else "ok"
        self.metrics = {
            "load_kw": round(load, 1),
            "raw_load_kw": round(raw_load, 1),
            "dimmable_raw_kw": round(dimmable_raw, 1),
            "capacity_kw": CAPACITY_KW,
            "shed_percent": shed,
            "status": status,
        }

    def decide(self, ctx: Ctx) -> str:
        plan = plan_power(self.metrics["raw_load_kw"], CAPACITY_KW,
                          self.metrics["dimmable_raw_kw"], ctx.hour, claude=self.caller)
        self.decision = {"value": {"shed_percent": plan.shed_percent},
                         "source": plan.source, "reason": plan.reason}
        return f"Power hub: shed {plan.shed_percent}% ({plan.source}). {plan.reason}"

    def headline(self) -> str:
        return f"{self.metrics.get('load_kw', 0)} / {CAPACITY_KW:g} kW · {self.metrics.get('status', '')}"
