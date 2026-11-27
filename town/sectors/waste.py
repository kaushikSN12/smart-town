"""Waste: bins across town. Claude sends garbage trucks; each truck empties a load."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You plan garbage collection for a simulated smart town.
Send trucks to bins that are getting full. Each truck empties about 1200 kg.
Send no more than 4 trucks at once. Reply with JSON only, no markdown.
Format: {"trucks": <integer from 0 to 4>, "reason": "<one short sentence>"}"""

CAPACITY_KG = 5000
TRUCK_KG = 1200


def _validate(data: dict) -> tuple[dict, str]:
    trucks = int(data["trucks"])
    reason = str(data["reason"]).strip()
    if not 0 <= trucks <= 4:
        raise ValueError(f"trucks {trucks} outside 0-4")
    if not reason:
        raise ValueError("empty reason")
    return {"trucks": trucks}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    trucks = min(4, int(summary["fill_kg"] // TRUCK_KG))
    return {"trucks": trucks}, f"Sending {trucks} truck(s) to the fullest bins."


class Waste(Sector):
    name = "waste"
    title = "Waste bins"
    prompt = PROMPT
    decide_every = 30

    def __init__(self) -> None:
        super().__init__()
        self.fill = 1500.0
        self.overflow = 0.0

    def simulate(self, ctx: Ctx) -> None:
        generated = sum(ctx.metric(s, "waste_kg_min", 0) for s in ("homes", "malls", "cafes"))
        self.fill += generated
        if self.fill > CAPACITY_KG:
            self.overflow += self.fill - CAPACITY_KG
            self.fill = CAPACITY_KG
        self.metrics = {
            "fill_kg": round(self.fill),
            "fill_pct": round(self.fill / CAPACITY_KG * 100, 1),
            "generated_kg_min": round(generated, 2),
            "overflow_kg": round(self.overflow),
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {"fill_kg": round(self.fill), "capacity_kg": CAPACITY_KG}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        trucks = self.decision["value"]["trucks"]
        self.fill = max(0.0, self.fill - trucks * TRUCK_KG)
        return f"Waste: {trucks} truck(s) sent ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('fill_pct', 0)}% full"
