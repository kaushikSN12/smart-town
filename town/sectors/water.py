"""Water: a town tank with pumps. Claude sets the pump rate and reports leaks. Pumping uses power."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You run the water pumps for a simulated smart town.
The tank should stay near 70 percent. Pump more when the tank is low or demand is high.
Report a leak when one is detected. Pump rate is in thousand litres per minute, from 0 to 20.
Reply with JSON only, no markdown.
Format: {"pump_kl_min": <number from 0 to 20>, "leak_alert": <true or false>, "reason": "<one short sentence>"}"""

CAPACITY_KL = 10000
TARGET_KL = 7000


def _validate(data: dict) -> tuple[dict, str]:
    pump = float(data["pump_kl_min"])
    leak = bool(data["leak_alert"])
    reason = str(data["reason"]).strip()
    if not 0 <= pump <= 20:
        raise ValueError(f"pump_kl_min {pump} outside 0-20")
    if not reason:
        raise ValueError("empty reason")
    return {"pump_kl_min": round(pump, 2), "leak_alert": leak}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    level = summary["level_kl"]
    pump = min(20.0, max(0.0, summary["demand_kl_min"] + (TARGET_KL - level) / 60))
    reason = "Pumping to hold the tank near 70 percent."
    if summary["leak_detected"]:
        reason = "Leak suspected. " + reason
    return {"pump_kl_min": round(pump, 2), "leak_alert": summary["leak_detected"]}, reason


class Water(Sector):
    name = "water"
    title = "Water tank"
    prompt = PROMPT
    decide_every = 30

    def __init__(self) -> None:
        super().__init__()
        self.level = 7000.0
        self.leak = 0.0
        self.leak_minutes = 0

    def simulate(self, ctx: Ctx) -> None:
        if self.leak_minutes > 0:
            self.leak_minutes -= 1
            if self.leak_minutes == 0:
                self.leak = 0.0
        elif ctx.rng.random() < 0.001:
            self.leak, self.leak_minutes = 3.0, 30
        demand = sum(ctx.metric(s, "water_kl_min", 0) for s in ("homes", "malls", "cafes"))
        pump = ctx.value(self.name, "pump_kl_min", 5.0)
        self.level = max(0.0, min(CAPACITY_KL, self.level + pump - demand - self.leak))
        self.metrics = {
            "level_kl": round(self.level),
            "level_pct": round(self.level / CAPACITY_KL * 100, 1),
            "demand_kl_min": round(demand, 2),
            "pump_kl_min": pump,
            "leak_kl_min": self.leak,
            "power_kw": round(pump * 0.5, 1),
        }

    def decide(self, ctx: Ctx) -> str:
        summary = {
            "level_kl": round(self.level),
            "capacity_kl": CAPACITY_KL,
            "demand_kl_min": self.metrics.get("demand_kl_min", 0),
            "leak_detected": self.leak > 0,
        }
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        pump = self.decision["value"]["pump_kl_min"]
        return f"Water: pump {pump} kL/min ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('level_pct', 0)}% full"
