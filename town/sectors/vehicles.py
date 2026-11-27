"""Vehicles: electric car charging. Claude limits how many EVs charge at once so the power hub doesn't overload."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with
from town.world import ev_need_curve

PROMPT = """You manage EV charging in a simulated smart town.
Cars that need charge will charge up to a limit. Set the limit so the power hub stays within capacity.
If power is stretched, set a lower limit. If power has room, allow more charging.
Keep the limit between 0 and 300. Reply with JSON only, no markdown.
Format: {"max_charging": <integer from 0 to 300>, "reason": "<one short sentence>"}"""

FLEET = 300
EVS = 120
KW_PER_CHARGER = 2.0


def _validate(data: dict) -> tuple[dict, str]:
    cap = int(data["max_charging"])
    reason = str(data["reason"]).strip()
    if not 0 <= cap <= 300:
        raise ValueError(f"max_charging {cap} outside 0-300")
    if not reason:
        raise ValueError("empty reason")
    return {"max_charging": cap}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    if summary["power_status"] != "ok":
        return {"max_charging": 40}, "Power is stretched; limit EV charging to 40 cars."
    return {"max_charging": 120}, "Power has room; charge up to 120 cars."


class Vehicles(Sector):
    name = "vehicles"
    title = "Vehicles"
    prompt = PROMPT
    decide_every = 30

    def __init__(self) -> None:
        super().__init__()
        self.alerts = 0

    def simulate(self, ctx: Ctx) -> None:
        cap = ctx.value(self.name, "max_charging", 120)
        needing = round(EVS * 0.5 * ev_need_curve(ctx.hour))
        charging = min(needing, cap)
        if ctx.rng.random() < 0.002:
            self.alerts += 1
        self.metrics = {
            "fleet": FLEET,
            "vehicles_on_roads": ctx.metric("roads", "total_vpm", 0),
            "evs_needing_charge": needing,
            "charging_now": charging,
            "power_kw": round(charging * KW_PER_CHARGER, 1),
            "maintenance_alerts": self.alerts,
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {
            "evs_needing_charge": self.metrics.get("evs_needing_charge", 0),
            "town_load_kw": ctx.metric("power", "load_kw", 0),
            "capacity_kw": ctx.metric("power", "capacity_kw", 700),
            "power_status": ctx.metric("power", "status", "ok"),
        }
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        cap = self.decision["value"]["max_charging"]
        return f"Vehicles: up to {cap} EVs may charge ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('charging_now', 0)} EVs charging"
