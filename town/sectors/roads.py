"""Roads: four junctions. Signals are set by Claude (or rules). Mall visitors and air-quality limits change the traffic."""
from __future__ import annotations

from statistics import fmean

from sectors.roads.brain import SYSTEM_PROMPT, plan_signal
from sectors.roads.forecast import moving_average
from sectors.roads.simulator import JUNCTIONS, base_load
from town.base import Ctx, Sector

MALL_JUNCTION = "junction-4"
MAX_VPM = 60
CARS_CLEARED_PER_GREEN_SECOND = 0.6  # rough throughput of one lane


class Roads(Sector):
    name = "roads"
    title = "Roads & signals"
    prompt = SYSTEM_PROMPT  # used by the signal brain
    decide_every = 15

    def __init__(self) -> None:
        super().__init__()
        self.history: dict[str, list[int]] = {j: [] for j in JUNCTIONS}
        self.green: dict[str, int] = {j: 45 for j in JUNCTIONS}
        self.reasons: dict[str, str] = {j: "Starting up." for j in JUNCTIONS}
        self.sources: dict[str, str] = {j: "rules" for j in JUNCTIONS}

    def simulate(self, ctx: Ctx) -> None:
        cut = ctx.value("air", "traffic_cut_percent", 0) / 100
        visitors = ctx.metric("malls", "footfall", 0)
        junctions = {}
        for junction in JUNCTIONS:
            cars = base_load(ctx.hour) * ctx.rng.uniform(0.7, 1.3) * MAX_VPM
            if junction == MALL_JUNCTION:
                cars += visitors / 20  # visitors arriving by car
            cars = max(0, min(MAX_VPM, round(cars * (1 - cut))))
            self.history[junction] = (self.history[junction] + [cars])[-5:]
            queue = max(0, round(cars - self.green[junction] * CARS_CLEARED_PER_GREEN_SECOND))
            junctions[junction] = {
                "vehicles_per_min": cars,
                "green_seconds": self.green[junction],
                "queue": queue,
            }
        total = sum(j["vehicles_per_min"] for j in junctions.values())
        self.metrics = {
            "junctions": junctions,
            "total_vpm": total,
            "total_queue": sum(j["queue"] for j in junctions.values()),
            "congestion": round(total / (len(JUNCTIONS) * MAX_VPM), 2),
            "power_kw": 8.0,
        }

    def decide(self, ctx: Ctx) -> str:
        for junction in JUNCTIONS:
            counts = self.history[junction]
            plan = plan_signal(junction, counts[-1] if counts else 0,
                               moving_average(counts), claude=self.caller)
            self.green[junction] = plan.green_seconds
            self.reasons[junction] = plan.reason
            self.sources[junction] = plan.source
        kinds = set(self.sources.values())
        source = kinds.pop() if len(kinds) == 1 else "mixed"
        self.decision = {
            "value": {"green_seconds": dict(self.green)},
            "source": source,
            "reason": "Signal timing set for all four junctions.",
        }
        return f"Roads: green times {self.green} ({source})."

    def headline(self) -> str:
        return f"{self.metrics.get('total_vpm', 0)} veh/min · queue {self.metrics.get('total_queue', 0)}"
