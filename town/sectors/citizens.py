"""Citizen services: complaints come in from residents. Claude decides which category to clear first."""
from __future__ import annotations

from town.base import Ctx, Sector, decide_with

PROMPT = """You triage resident complaints for a simulated smart town.
Pick the category with the most urgent backlog to clear first.
Categories: lights, water, waste, traffic, power. Reply with JSON only, no markdown.
Format: {"handle_first": "<lights|water|waste|traffic|power>", "reason": "<one short sentence>"}"""

CATEGORIES = ["lights", "water", "waste", "traffic", "power"]
RESOLVE_PER_DECISION = 5


def _validate(data: dict) -> tuple[dict, str]:
    first = str(data["handle_first"])
    reason = str(data["reason"]).strip()
    if first not in CATEGORIES:
        raise ValueError(f"handle_first {first!r} is not a category")
    if not reason:
        raise ValueError("empty reason")
    return {"handle_first": first}, reason[:200]


def _rules(summary: dict) -> tuple[dict, str]:
    backlog = summary["open_by_category"]
    first = max(backlog, key=backlog.get)
    return {"handle_first": first}, f"Biggest backlog is {first}."


class Citizens(Sector):
    name = "citizens"
    title = "Citizen services"
    prompt = PROMPT
    decide_every = 30

    def __init__(self) -> None:
        super().__init__()
        self.queue = {c: 0 for c in CATEGORIES}
        self.resolved = 0

    def simulate(self, ctx: Ctx) -> None:
        if ctx.rng.random() < 0.05:
            self.queue[ctx.rng.choice(CATEGORIES)] += 1
        self.metrics = {
            "open_total": sum(self.queue.values()),
            "resolved_total": self.resolved,
            **{f"open_{c}": n for c, n in self.queue.items()},
        }

    def decide(self, ctx: Ctx) -> str:
        self.decision = decide_with(self.caller, {"open_by_category": dict(self.queue)},
                                    _validate, _rules)
        first = self.decision["value"]["handle_first"]
        done = min(RESOLVE_PER_DECISION, self.queue[first])
        self.queue[first] -= done
        self.resolved += done
        return f"Citizens: cleared {done} {first} complaint(s) ({self.decision['source']}). {self.decision['reason']}"

    def headline(self) -> str:
        return f"{self.metrics.get('open_total', 0)} open complaints"
