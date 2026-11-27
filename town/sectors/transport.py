"""Transport: buses. Delays rise with congestion, and the bus frequency follows the delay."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with
from town.world import homes_curve


def _validate(data: dict) -> tuple[dict, str]:
    buses = int(data["buses_per_hour"])
    return {"buses_per_hour": buses}, str(data.get("reason", ""))[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    if summary["avg_delay_min"] > 6:
        return {"buses_per_hour": 10}, "Buses are running late; add services."
    return {"buses_per_hour": 6}, "Buses are on time; keep the normal frequency."


class Transport(Sector):
    name = "transport"
    title = "Buses"
    decide_every = 60  # rules only

    def __init__(self) -> None:
        super().__init__()
        self.buses_per_hour = 6

    def simulate(self, ctx: Ctx) -> None:
        congestion = ctx.metric("roads", "congestion", 0)
        self.metrics = {
            "buses_per_hour": self.buses_per_hour,
            "avg_delay_min": round(2 + congestion * 12, 1),
            "passengers_per_min": round(200 + 300 * homes_curve(ctx.hour)),
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {"avg_delay_min": self.metrics.get("avg_delay_min", 0)}
        self.decision = decide_with(None, summary, _validate, _rules)
        self.buses_per_hour = self.decision["value"]["buses_per_hour"]
        return f"Buses: {self.buses_per_hour} per hour. {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('buses_per_hour', 0)} buses/h · {self.metrics.get('avg_delay_min', 0)} min delay"
