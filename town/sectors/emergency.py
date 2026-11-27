"""Ambulances: emergencies come in at random. Claude picks the route; the route's traffic sets the response time."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with
from town.world import JUNCTIONS

PROMPT = """You route ambulances in a simulated smart town. The hospital is at the centre of the road grid.
Choose which junction the ambulance should pass through. Pick the one with the shortest queue,
unless it is the junction with the incident. Reply with JSON only, no markdown.
Format: {"route_via": "<junction-1|junction-2|junction-3|junction-4>", "reason": "<one short sentence>"}"""


def _queues(ctx: Ctx) -> dict[str, int]:
    junctions = ctx.metric("roads", "junctions", {})
    return {j: info.get("queue", 0) for j, info in junctions.items()}


def _validate(data: dict) -> tuple[dict, str]:
    route = str(data["route_via"])
    reason = str(data["reason"]).strip()
    if route not in JUNCTIONS:
        raise ValueError(f"route_via {route!r} is not a junction")
    if not reason:
        raise ValueError("empty reason")
    return {"route_via": route}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    queues = summary["queue_by_junction"]
    best = min(queues, key=queues.get) if queues else JUNCTIONS[0]
    return {"route_via": best}, f"{best} has the shortest queue."


class Emergency(Sector):
    name = "emergency"
    title = "Hospital & ambulances"
    prompt = PROMPT
    decide_every = 30

    def __init__(self) -> None:
        super().__init__()
        self.incident_at: str | None = None
        self.minutes_left = 0

    def simulate(self, ctx: Ctx) -> None:
        if self.minutes_left > 0:
            self.minutes_left -= 1
            if self.minutes_left == 0:
                self.incident_at = None
        elif ctx.rng.random() < 0.003:
            self.incident_at = ctx.rng.choice(JUNCTIONS)
            self.minutes_left = 15
        route = ctx.value(self.name, "route_via", JUNCTIONS[0])
        queue = _queues(ctx).get(route, 0)
        self.metrics = {
            "incident_at": self.incident_at or "none",
            "route_via": route,
            "queue_on_route": queue,
            "response_min": round(4 + queue / 10, 1),
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {"incident_at": self.incident_at or "none", "queue_by_junction": _queues(ctx)}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        route = self.decision["value"]["route_via"]
        return f"Ambulances: route via {route} ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"response {self.metrics.get('response_min', 0)} min"
