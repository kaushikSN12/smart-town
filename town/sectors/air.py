"""Air quality: AQI from traffic and power use. When it's bad, Claude restricts traffic and issues health alerts."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You manage air quality for a simulated smart town.
You can cut traffic (0 to 30 percent) to reduce pollution, and issue a health alert.
Alert levels: "none", "sensitive" (for people with breathing problems), "everyone".
Reply with JSON only, no markdown.
Format: {"traffic_cut_percent": <integer from 0 to 30>, "alert": "<none|sensitive|everyone>", "reason": "<one short sentence>"}"""

ALERTS = ("none", "sensitive", "everyone")


def _validate(data: dict) -> tuple[dict, str]:
    cut = int(data["traffic_cut_percent"])
    alert = str(data["alert"])
    reason = str(data["reason"]).strip()
    if not 0 <= cut <= 30:
        raise ValueError(f"traffic_cut_percent {cut} outside 0-30")
    if alert not in ALERTS:
        raise ValueError(f"alert {alert!r} not one of {ALERTS}")
    if not reason:
        raise ValueError("empty reason")
    return {"traffic_cut_percent": cut, "alert": alert}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    aqi = summary["aqi"]
    if aqi > 150:
        return {"traffic_cut_percent": 25, "alert": "everyone"}, "Unhealthy air; cut traffic 25 percent."
    if aqi > 100:
        return {"traffic_cut_percent": 10, "alert": "sensitive"}, "Poor air; cut traffic 10 percent."
    return {"traffic_cut_percent": 0, "alert": "none"}, "Air is fine."


class Air(Sector):
    name = "air"
    title = "Air quality"
    prompt = PROMPT
    decide_every = 30

    def simulate(self, ctx: Ctx) -> None:
        congestion = ctx.metric("roads", "congestion", 0)
        power_ratio = ctx.metric("power", "load_kw", 0) / ctx.metric("power", "capacity_kw", 700)
        aqi = round(30 + congestion * 90 + power_ratio * 50 + ctx.rng.uniform(-5, 5))
        self.metrics = {"aqi": aqi, "congestion": congestion, "power_ratio": round(power_ratio, 2)}

    def decide(self, ctx: Ctx) -> str:
        summary = {"aqi": self.metrics.get("aqi", 0),
                   "congestion": self.metrics.get("congestion", 0),
                   "power_ratio": self.metrics.get("power_ratio", 0)}
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        cut = self.decision["value"]["traffic_cut_percent"]
        return f"Air: traffic cut {cut}%, alert {self.decision['value']['alert']} ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"AQI {self.metrics.get('aqi', 0)}"
