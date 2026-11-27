"""City Manager: reads the whole town and writes a status report. Claude writes it; rules are the fallback."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You are the City Manager of a simulated smart town.
You get a summary of every system. Write a short status report: two or three sentences,
naming the biggest risk and one action to take. Reply with JSON only, no markdown.
Format: {"report": "<two or three sentences>", "reason": "<the same report>"}"""


def _validate(data: dict) -> tuple[dict, str]:
    report = str(data["report"]).strip()
    if not report:
        raise ValueError("empty report")
    return {"report": report[:400]}, report[:400]


def _rules(summary: dict) -> tuple[dict, str]:
    report = (
        f"Power {summary['power_load_kw']} kW of {summary['power_capacity_kw']} kW ({summary['power_status']}). "
        f"Roads congestion {summary['roads_congestion']}. Water {summary['water_pct']}% full. "
        f"Waste {summary['waste_pct']}% full. Air AQI {summary['aqi']}. "
        f"{summary['open_complaints']} citizen complaints open."
    )
    return {"report": report}, report


class CityManager(Sector):
    name = "city_manager"
    title = "City Manager"
    prompt = PROMPT
    decide_every = 60

    def simulate(self, ctx: Ctx) -> None:
        self.metrics = {"reports_written": self.metrics.get("reports_written", 0)}

    def decide(self, ctx: Ctx) -> str:
        summary = {
            "power_load_kw": ctx.metric("power", "load_kw", 0),
            "power_capacity_kw": ctx.metric("power", "capacity_kw", 700),
            "power_status": ctx.metric("power", "status", "ok"),
            "roads_congestion": ctx.metric("roads", "congestion", 0),
            "water_pct": ctx.metric("water", "level_pct", 0),
            "waste_pct": ctx.metric("waste", "fill_pct", 0),
            "aqi": ctx.metric("air", "aqi", 0),
            "open_complaints": ctx.metric("citizens", "open_total", 0),
            "emergency_response_min": ctx.metric("emergency", "response_min", 0),
            "mall_footfall": ctx.metric("malls", "footfall", 0),
        }
        self.decision = decide_with(self.caller, summary, _validate, _rules)
        self.metrics["reports_written"] = self.metrics.get("reports_written", 0) + 1
        return f"City report ({self.decision['source']}): {self.decision['value']['report']}"

    def headline(self) -> str:
        return f"{self.metrics.get('reports_written', 0)} reports written"
